# -*- coding: utf-8 -*-
"""Asynchronous Layer 3 (Multi-Endpoint WAN) & Layer 4 (Staged DNS/TCP/TLS/HTTPS) Probes.

Extracted from `o2ing_probes.py` to enforce strict `WSP_62` <= 500 lines per file.
"""

from __future__ import annotations

import asyncio
import ctypes
import os
import socket
import ssl
import statistics
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import psutil  # type: ignore
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore

DEFAULT_WAN_ENDPOINTS: Tuple[Tuple[str, str, int], ...] = (
    ("cloudflare_1_1_1_1", "1.1.1.1", 443),
    ("google_8_8_8_8", "8.8.8.8", 443),
)

DEFAULT_HTTPS_TARGETS: Tuple[Tuple[str, str, int, str], ...] = (
    ("youtube_edge", "www.youtube.com", 443, "/generate_204"),
    ("voice_peer_edge", "chatgpt.com", 443, "/"),
)


def parse_wan_endpoints_env(raw: Optional[str]) -> Tuple[Tuple[str, str, int], ...]:
    """Parse `YT_O2ING_WAN_ENDPOINTS` (`label=host:port,label2=host2:port2`)."""
    if not raw or not raw.strip():
        return DEFAULT_WAN_ENDPOINTS
    parsed: List[Tuple[str, str, int]] = []
    for idx, part in enumerate(raw.split(","), 1):
        token = part.strip()
        if not token:
            continue
        label, host_port = token.split("=", 1) if "=" in token else (f"endpoint_{idx}", token)
        host, _, port_s = host_port.strip().rpartition(":")
        if host and port_s.isdigit():
            parsed.append((label.strip() or f"endpoint_{idx}", host.strip(), int(port_s)))
    return tuple(parsed) if len(parsed) >= 2 else DEFAULT_WAN_ENDPOINTS


def parse_https_targets_env(raw: Optional[str]) -> Tuple[Tuple[str, str, int, str], ...]:
    """Parse `YT_O2ING_HTTPS_TARGETS` (`label=host:port/path,...`)."""
    if not raw or not raw.strip():
        return DEFAULT_HTTPS_TARGETS
    parsed: List[Tuple[str, str, int, str]] = []
    for idx, part in enumerate(raw.split(","), 1):
        token = part.strip()
        if not token:
            continue
        label, rest = token.split("=", 1) if "=" in token else (f"target_{idx}", token)
        if "/" in rest:
            host_port, req_path = rest.split("/", 1)
            req_path = "/" + req_path
        else:
            host_port, req_path = rest, "/"
        if ":" in host_port:
            host, _, port_s = host_port.rpartition(":")
            port = int(port_s) if port_s.isdigit() else 443
        else:
            host, port = host_port, 443
        if host.strip():
            parsed.append((label.strip() or f"target_{idx}", host.strip(), port, req_path))
    return tuple(parsed) if parsed else DEFAULT_HTTPS_TARGETS


async def _tcp_rtt_once(host: str, port: int, timeout_sec: float) -> Optional[float]:
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    writer: Optional[asyncio.StreamWriter] = None
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout_sec)
        return round((loop.time() - t0) * 1000.0, 2)
    except Exception:
        return None
    finally:
        if writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass


async def _probe_single_wan_endpoint(
    label: str, host: str, port: int, samples: int, timeout_sec: float
) -> Dict[str, Any]:
    rtts: List[float] = []
    total = max(1, int(samples))
    for i in range(total):
        rtt = await _tcp_rtt_once(host, port, timeout_sec)
        if rtt is not None:
            rtts.append(rtt)
        if i + 1 < total:
            await asyncio.sleep(0.03)
    failures = total - len(rtts)
    loss_bp = int(round((failures / float(total)) * 10000.0))
    if rtts:
        rtt_min, rtt_max, rtt_avg = round(min(rtts), 2), round(max(rtts), 2), round(statistics.mean(rtts), 2)
        jitter = round(rtt_max - rtt_min, 2) if len(rtts) >= 2 else 0.0
    else:
        rtt_min = rtt_max = rtt_avg = jitter = None
    return {
        "label": label, "endpoint": f"{host}:{port}", "samples": total, "received": len(rtts),
        "loss_bp": loss_bp, "loss_pct": round(loss_bp / 100.0, 2),
        "rtt_min_ms": rtt_min, "rtt_avg_ms": rtt_avg, "rtt_max_ms": rtt_max, "jitter_ms": jitter,
    }


async def probe_independent_wan_endpoints(
    endpoints: Sequence[Tuple[str, str, int]] = DEFAULT_WAN_ENDPOINTS,
    *,
    samples_per_endpoint: int = 3,
    timeout_sec: float = 1.2,
) -> Dict[str, Any]:
    """Layer 3: Repeated latency, jitter, and packet-loss probes across >= 2 independent WAN endpoints."""
    eps = list(endpoints)[:4] if len(endpoints) >= 2 else list(DEFAULT_WAN_ENDPOINTS)
    results = await asyncio.gather(
        *(_probe_single_wan_endpoint(lbl, h, p, samples_per_endpoint, timeout_sec) for lbl, h, p in eps)
    )
    ep1, ep2 = results[0], results[1]
    valid_avgs = [float(r["rtt_avg_ms"]) for r in results if r["rtt_avg_ms"] is not None]
    valid_jitters = [float(r["jitter_ms"]) for r in results if r["jitter_ms"] is not None]
    min_both_rtt = int(round(min(valid_avgs))) if len(valid_avgs) >= 2 else (999 if not valid_avgs else int(round(valid_avgs[0])))
    max_jitter = int(round(max(valid_jitters))) if valid_jitters else 0
    return {
        "endpoints": results,
        "ep1_loss_bp": int(ep1["loss_bp"]),
        "ep2_loss_bp": int(ep2["loss_bp"]),
        "corroborated_loss": bool(ep1["loss_bp"] > 0 and ep2["loss_bp"] > 0),
        "min_corroborated_rtt_ms": min_both_rtt,
        "max_jitter_ms": max_jitter,
    }


async def _probe_single_https_stage(
    label: str, host: str, port: int, req_path: str, timeout_sec: float
) -> Dict[str, Any]:
    loop = asyncio.get_running_loop()
    dns_ms = tcp_ms = tls_ms = https_ttfb_ms = None
    http_status: Optional[int] = None
    writer: Optional[asyncio.StreamWriter] = None
    try:
        t_dns = loop.time()
        infos = await asyncio.wait_for(
            loop.getaddrinfo(host, port, family=socket.AF_INET, type=socket.SOCK_STREAM),
            timeout=timeout_sec,
        )
        dns_ms = round((loop.time() - t_dns) * 1000.0, 2)
        if not infos:
            return {"label": label, "host": host, "ok": False, "failed_stage": "dns_empty", "dns_ms": dns_ms, "tcp_ms": None, "tls_ms": None, "https_ttfb_ms": None, "http_status": None}
        target_ip = infos[0][4][0]
        t_tcp = loop.time()
        reader, writer = await asyncio.wait_for(asyncio.open_connection(target_ip, port), timeout=timeout_sec)
        tcp_ms = round((loop.time() - t_tcp) * 1000.0, 2)
        ssl_ctx = ssl.create_default_context()
        t_tls = loop.time()
        new_transport = await asyncio.wait_for(
            loop.start_tls(writer.transport, writer.transport.get_protocol(), ssl_ctx, server_hostname=host),
            timeout=timeout_sec,
        )
        writer._transport = new_transport  # type: ignore[attr-defined]
        tls_ms = round((loop.time() - t_tls) * 1000.0, 2)
        t_http = loop.time()
        req = f"HEAD {req_path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: FoundUps-O2ingEvidenceMonitor/1.0\r\nConnection: close\r\n\r\n".encode("ascii", errors="ignore")
        writer.write(req)
        await asyncio.wait_for(writer.drain(), timeout=timeout_sec)
        status_line = await asyncio.wait_for(reader.readline(), timeout=timeout_sec)
        https_ttfb_ms = round((loop.time() - t_http) * 1000.0, 2)
        parts = status_line.decode("latin-1", errors="ignore").strip().split()
        if len(parts) >= 2 and parts[1].isdigit():
            http_status = int(parts[1])
        return {"label": label, "host": host, "ok": True, "failed_stage": None, "dns_ms": dns_ms, "tcp_ms": tcp_ms, "tls_ms": tls_ms, "https_ttfb_ms": https_ttfb_ms, "http_status": http_status}
    except Exception as exc:
        st = "dns" if dns_ms is None else ("tcp" if tcp_ms is None else ("tls" if tls_ms is None else "https"))
        return {"label": label, "host": host, "ok": False, "failed_stage": f"{st}:{type(exc).__name__}", "dns_ms": dns_ms, "tcp_ms": tcp_ms, "tls_ms": tls_ms, "https_ttfb_ms": https_ttfb_ms, "http_status": http_status}
    finally:
        if writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass


async def probe_dns_tcp_https_stages(
    targets: Sequence[Tuple[str, str, int, str]] = DEFAULT_HTTPS_TARGETS,
    *,
    timeout_sec: float = 2.5,
) -> Dict[str, Any]:
    """Layer 4: Measure staged DNS resolution, TCP handshake, TLS upgrade, and HTTPS TTFB."""
    tgts = list(targets)[:3] if targets else list(DEFAULT_HTTPS_TARGETS)
    rows = await asyncio.gather(*(_probe_single_https_stage(lbl, h, p, path, timeout_sec) for lbl, h, p, path in tgts))
    dns_vals = [float(r["dns_ms"]) for r in rows if r["dns_ms"] is not None]
    tcp_vals = [float(r["tcp_ms"]) for r in rows if r["tcp_ms"] is not None]
    tls_https_vals = [float(r["tls_ms"] or 0.0) + float(r["https_ttfb_ms"] or 0.0) for r in rows if r["tls_ms"] is not None]
    failures = [r["failed_stage"] for r in rows if not r["ok"]]
    return {
        "targets": rows,
        "max_dns_ms": round(max(dns_vals), 2) if dns_vals else 0.0,
        "max_tcp_ms": round(max(tcp_vals), 2) if tcp_vals else 0.0,
        "max_tls_https_ms": round(max(tls_https_vals), 2) if tls_https_vals else 0.0,
        "stage_fail_count": len(failures),
        "failed_stages": failures,
    }


def _collect_socket_metadata_sync() -> Dict[str, Any]:
    admin_permitted = False
    if sys.platform == "win32":
        try:
            admin_permitted = bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            admin_permitted = False
    elif hasattr(os, "geteuid"):
        admin_permitted = os.geteuid() == 0

    state_counts: Dict[str, int] = {}
    packets_sent = packets_recv = 0
    if psutil is not None:
        try:
            net_io = psutil.net_io_counters()
            if net_io is not None:
                packets_sent, packets_recv = int(net_io.packets_sent), int(net_io.packets_recv)
            for conn in psutil.net_connections(kind="inet"):
                st = str(getattr(conn, "status", "NONE") or "NONE")
                state_counts[st] = state_counts.get(st, 0) + 1
        except Exception:
            state_counts["permission_limited"] = 1
    return {
        "mode": "metadata_counters_only", "raw_packet_capture_permitted": admin_permitted,
        "packets_sent": packets_sent, "packets_recv": packets_recv, "tcp_state_counts": state_counts,
    }


async def probe_optional_packet_metadata(enabled: bool = True) -> Dict[str, Any]:
    if not enabled:
        return {"mode": "disabled", "raw_packet_capture_permitted": False}
    return await asyncio.to_thread(_collect_socket_metadata_sync)
