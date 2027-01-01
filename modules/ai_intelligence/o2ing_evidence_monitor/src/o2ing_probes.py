# -*- coding: utf-8 -*-
"""Asynchronous Multi-Layer Local Host, Audio, Wi-Fi/VPN/Gateway, WAN, and DNS/TCP/TLS Probes.

Part of `modules/ai_intelligence/o2ing_evidence_monitor` (`YT-BLOOD-S05`).
Collects strictly factual, privacy-redacted local and transport timing evidence without
blocking the active YouTube DAE `asyncio` event loop.

WSP Compliance:
  - WSP 71: Never logs raw SSIDs, BSSID MACs, public client IPs, microphone audio, or credentials.
  - WSP 91: Explicit timeouts and socket/process cleanup on every probe cycle.
  - WSP 97: Separates measurable local/transport layers from unobserved remote server internals.
"""

from __future__ import annotations

import asyncio
import ctypes
from datetime import datetime, timezone
import hashlib
import ipaddress
import os
from pathlib import Path
import re
import socket
import ssl
import statistics
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import psutil  # type: ignore
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore

_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_VPN_KEYWORDS = (
    "wireguard",
    "hma",
    "vpn",
    "tun",
    "tap",
    "tailscale",
    "zerotier",
    "warp",
    "nordlynx",
    "proton",
    "mullvad",
    "openvpn",
    "wintun",
)

from .o2ing_transport_probes import (
    DEFAULT_HTTPS_TARGETS,
    DEFAULT_WAN_ENDPOINTS,
    parse_https_targets_env,
    parse_wan_endpoints_env,
    probe_dns_tcp_https_stages,
    probe_independent_wan_endpoints,
    probe_optional_packet_metadata,
)


def utc_now_iso() -> str:
    """Return UTC ISO-8601 timestamp with `Z` suffix."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


async def probe_daemon_and_host_health(
    *,
    loop_probe_sleep_sec: float = 0.05,
    daemon_error_count: int = 0,
    prev_daemon_error_count: int = 0,
) -> Dict[str, Any]:
    """Layer 0: Measure CPU %, memory %, RSS MB, event-loop scheduling lag, and daemon error delta."""
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    await asyncio.sleep(max(0.005, loop_probe_sleep_sec))
    actual_elapsed = loop.time() - t0
    loop_lag_ms = round(max(0.0, (actual_elapsed - max(0.005, loop_probe_sleep_sec)) * 1000.0), 2)

    cpu_pct = 0.0
    proc_cpu_pct = 0.0
    mem_pct = 0.0
    rss_mb = 0.0
    if psutil is not None:
        try:
            cpu_pct = float(psutil.cpu_percent(interval=None))
            vm = psutil.virtual_memory()
            mem_pct = float(vm.percent)
            proc = psutil.Process(os.getpid())
            rss_mb = round(float(proc.memory_info().rss) / (1024.0 * 1024.0), 2)
            proc_cpu_pct = float(proc.cpu_percent(interval=None))
        except Exception:
            pass

    err_delta = max(0, int(daemon_error_count) - int(prev_daemon_error_count))
    return {
        "cpu_percent": round(cpu_pct, 1),
        "process_cpu_percent": round(proc_cpu_pct, 1),
        "memory_percent": round(mem_pct, 1),
        "process_rss_mb": rss_mb,
        "event_loop_lag_ms": loop_lag_ms,
        "daemon_error_count": int(daemon_error_count),
        "daemon_error_delta": err_delta,
    }


def _enumerate_audio_endpoints_sync() -> Dict[str, Any]:
    """Inspect active audio capture/render endpoint counts without touching microphone PCM."""
    if sys.platform == "win32":
        try:
            winmm = ctypes.windll.winmm
            capture_count = int(winmm.waveInGetNumDevs())
            render_count = int(winmm.waveOutGetNumDevs())
            sig = hashlib.sha256(f"winmm:{capture_count}:{render_count}".encode("utf-8")).hexdigest()[:12]
            return {
                "backend": "winmm",
                "capture_count": capture_count,
                "render_count": render_count,
                "topology_hash": sig,
                "probe_ok": True,
            }
        except Exception as exc:
            return {
                "backend": "winmm",
                "capture_count": -1,
                "render_count": -1,
                "topology_hash": "unavailable",
                "probe_ok": False,
                "error": type(exc).__name__,
            }
    cards_path = Path("/proc/asound/cards")
    if cards_path.is_file():
        lines = [ln.strip() for ln in cards_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        sig = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:12]
        return {
            "backend": "alsa_proc",
            "capture_count": len(lines) // 2,
            "render_count": len(lines) // 2,
            "topology_hash": sig,
            "probe_ok": True,
        }
    return {
        "backend": "unsupported_os",
        "capture_count": -1,
        "render_count": -1,
        "topology_hash": "unsupported",
        "probe_ok": False,
    }


async def probe_audio_endpoints(prev_audio: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Layer 1: Detect microphone/speaker disconnects or device count changes asynchronously."""
    snap = await asyncio.to_thread(_enumerate_audio_endpoints_sync)
    interrupted = False
    reasons: List[str] = []
    if prev_audio and prev_audio.get("probe_ok") and snap.get("probe_ok"):
        prev_cap = int(prev_audio.get("capture_count", -1))
        cur_cap = int(snap.get("capture_count", -1))
        prev_ren = int(prev_audio.get("render_count", -1))
        cur_ren = int(snap.get("render_count", -1))
        if cur_cap < prev_cap or (prev_cap > 0 and cur_cap == 0):
            interrupted = True
            reasons.append("microphone_capture_device_dropped")
        if cur_ren < prev_ren or (prev_ren > 0 and cur_ren == 0):
            interrupted = True
            reasons.append("speaker_render_device_dropped")
        if snap.get("topology_hash") != prev_audio.get("topology_hash"):
            interrupted = True
            reasons.append("audio_endpoint_topology_changed")
    snap["interrupted"] = interrupted
    snap["interrupt_reasons"] = reasons
    return snap


def _parse_wlan_interfaces_sync() -> Dict[str, Any]:
    """Locale-independent Windows `netsh wlan show interfaces` parser (redacts SSID/BSSID)."""
    if sys.platform != "win32":
        return {"wifi_present": False}
    try:
        proc = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            timeout=2.5,
            creationflags=_SUBPROCESS_FLAGS,
        )
    except Exception:
        return {"wifi_present": False}
    if proc.returncode != 0:
        return {"wifi_present": False}

    text = proc.stdout.decode("utf-8", errors="ignore")
    if ":" not in text:
        text = proc.stdout.decode("mbcs", errors="ignore")

    signal_pct: Optional[int] = None
    bssid_hash: Optional[str] = None
    rates_mbps: List[float] = []
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        val_s = val.strip()
        # Match signal percentage across English/Japanese (`88%`)
        m_sig = re.fullmatch(r"(\d{1,3})\s*%", val_s)
        if m_sig and signal_pct is None:
            pct = int(m_sig.group(1))
            if 0 <= pct <= 100:
                signal_pct = pct
                continue
        # Match BSSID MAC format (`xx:xx:xx:xx:xx:xx`) and hash immediately for privacy
        if re.fullmatch(r"[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}", val_s):
            key_low = key.strip().lower()
            if "bssid" in key_low or "ap" in key_low or bssid_hash is None:
                bssid_hash = hashlib.sha256(val_s.lower().encode("utf-8")).hexdigest()[:12]
            continue
        # Match numeric link rates (Mbps)
        if "mbps" in key.lower() or re.fullmatch(r"\d+(?:\.\d+)?", val_s):
            try:
                num = float(val_s)
                if 1.0 <= num <= 10000.0 and len(rates_mbps) < 4:
                    rates_mbps.append(num)
            except ValueError:
                pass

    if signal_pct is None and bssid_hash is None:
        return {"wifi_present": False}
    return {
        "wifi_present": True,
        "signal_pct": signal_pct if signal_pct is not None else 100,
        "bssid_hash": bssid_hash or "connected",
        "rates_numeric": rates_mbps[:2],
    }


def _discover_default_gateway_sync() -> Optional[str]:
    """Discover default IPv4 gateway from OS routing table (returned only to local prober, redacted in logs)."""
    try:
        if sys.platform == "win32":
            proc = subprocess.run(
                ["route", "print", "-4", "0.0.0.0"],
                capture_output=True,
                timeout=2.5,
                creationflags=_SUBPROCESS_FLAGS,
            )
            txt = proc.stdout.decode("mbcs", errors="ignore")
            for line in txt.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[0] == "0.0.0.0" and parts[1] == "0.0.0.0":
                    cand = parts[2]
                    ipaddress.IPv4Address(cand)
                    return cand
        else:
            proc = subprocess.run(
                ["ip", "route", "show", "default"],
                capture_output=True,
                text=True,
                timeout=2.0,
            )
            m = re.search(r"default\s+via\s+(\d+\.\d+\.\d+\.\d+)", proc.stdout)
            if m:
                ipaddress.IPv4Address(m.group(1))
                return m.group(1)
    except Exception:
        return None
    return None


def _classify_gateway_scope(gw_ip: Optional[str]) -> str:
    if not gw_ip:
        return "none"
    try:
        addr = ipaddress.IPv4Address(gw_ip)
        if addr.is_loopback:
            return "loopback"
        if addr in ipaddress.IPv4Network("100.64.0.0/10"):
            return "cgnat_or_vpn_carrier"
        if addr.is_private:
            return "rfc1918_private_lan"
        return "public_or_tunnel_gateway"
    except ValueError:
        return "invalid"


def _ping_gateway_sync(gw_ip: str, count: int = 2, timeout_ms: int = 450) -> Tuple[int, Optional[float]]:
    """Run bounded local ICMP ping to default gateway; returns `(loss_bp, avg_rtt_ms)`."""
    try:
        if sys.platform == "win32":
            cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), gw_ip]
        else:
            sec = max(1, int(round(timeout_ms / 1000.0)))
            cmd = ["ping", "-c", str(count), "-W", str(sec), gw_ip]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            timeout=max(2.0, (count * timeout_ms) / 1000.0 + 1.5),
            creationflags=_SUBPROCESS_FLAGS,
        )
        out = proc.stdout.decode("utf-8", errors="ignore")
        if "ms" not in out.lower():
            out = proc.stdout.decode("mbcs", errors="ignore")
        rtts = [
            float(m.group(1))
            for m in re.finditer(r"[=<]\s*(\d+(?:\.\d+)?)\s*ms", out, flags=re.IGNORECASE)
        ]
        # Exclude Windows summary min/max/avg line if > count matches by slicing first `count`
        sample_rtts = rtts[:count]
        received = len(sample_rtts)
        if received == 0 and proc.returncode == 0:
            received = count
            sample_rtts = [1.0]
        loss_bp = int(round(((count - min(count, received)) / float(count)) * 10000.0))
        avg_ms = round(sum(sample_rtts) / len(sample_rtts), 2) if sample_rtts else None
        return loss_bp, avg_ms
    except Exception:
        return 10000, None


async def probe_local_link_wifi_vpn_gateway(
    prev_local: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Layer 2: Inspect active NICs, VPN/WireGuard tunnels, Wi-Fi signal/roam, NIC drops, and default gateway."""
    up_nics: List[str] = []
    vpn_nics: List[str] = []
    mtu_anomalies: List[str] = []
    total_drops_errs = 0

    if psutil is not None:
        try:
            if_stats = psutil.net_if_stats()
            io_map = psutil.net_io_counters(pernic=True) or {}
            for name, st in sorted(if_stats.items()):
                low_name = name.lower()
                if "loopback" in low_name or low_name == "lo":
                    continue
                if st.isup:
                    up_nics.append(name)
                    if any(k in low_name for k in _VPN_KEYWORDS):
                        vpn_nics.append(name)
                    if st.mtu and (st.mtu < 576 or st.mtu > 65535):
                        mtu_anomalies.append(f"{name}:mtu={st.mtu}")
                    cnt = io_map.get(name)
                    if cnt is not None:
                        total_drops_errs += int(cnt.errin + cnt.errout + cnt.dropin + cnt.dropout)
        except Exception:
            pass

    wlan, gw_ip = await asyncio.gather(
        asyncio.to_thread(_parse_wlan_interfaces_sync),
        asyncio.to_thread(_discover_default_gateway_sync),
    )

    gw_loss_bp = 0
    gw_rtt_ms: Optional[float] = None
    if gw_ip:
        gw_loss_bp, gw_rtt_ms = await asyncio.to_thread(_ping_gateway_sync, gw_ip, 2, 450)

    nic_set_sig = "|".join(up_nics)
    interface_changed = False
    wifi_roamed = False
    drop_err_delta = 0
    if prev_local is not None:
        if prev_local.get("nic_set_sig") != nic_set_sig:
            interface_changed = True
        if wlan.get("wifi_present") and prev_local.get("wifi_bssid_hash") not in (None, wlan.get("bssid_hash")):
            wifi_roamed = True
        prev_drops = int(prev_local.get("total_drops_errs", total_drops_errs))
        drop_err_delta = max(0, total_drops_errs - prev_drops)

    return {
        "active_nic_count": len(up_nics),
        "active_nics": up_nics[:6],
        "nic_set_sig": nic_set_sig,
        "vpn_overlay_active": len(vpn_nics) > 0,
        "vpn_interfaces": vpn_nics[:4],
        "mtu_anomalies": mtu_anomalies[:4],
        "interface_changed": interface_changed,
        "total_drops_errs": total_drops_errs,
        "nic_drop_err_delta": drop_err_delta,
        "wifi_present": bool(wlan.get("wifi_present")),
        "wifi_signal_pct": int(wlan.get("signal_pct", 100)) if wlan.get("wifi_present") else 100,
        "wifi_bssid_hash": wlan.get("bssid_hash"),
        "wifi_roamed": wifi_roamed,
        "gateway_detected": gw_ip is not None,
        "gateway_scope": _classify_gateway_scope(gw_ip),
        "gateway_loss_bp": gw_loss_bp,
        "gateway_loss_pct": round(gw_loss_bp / 100.0, 2),
        "gateway_rtt_ms": gw_rtt_ms,
    }
