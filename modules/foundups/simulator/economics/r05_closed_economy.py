"""R05.1 UPS-First Closed Economy & Hardened Double-Entry Ledger (WSP 26).

Integrates the offline R05 closed-economy ledger and scenario model directly
with ``ups_unit_conversion.py`` and ``BTCReserve``, resolving all six adversarial
findings (``R05-AF-01..06``):

- ``R05-AF-01``: Forbids ``venture:*`` accounts in generic ``Ledger.transfer()``,
  routing venture operating inflows/outflows through typed postings
  (``service``, ``pay_contributor``, ``venture_expense``, and venture-scoped
  ``demurrage``/``burn``) so ``ups_op`` revenue/expense/swept state derives
  strictly from ``postings`` and released ``ice:<v>`` seed capital can never
  leak into ``sweep_ups``.
- ``R05-AF-02``: Strict non-bool ``int`` non-blank admission via
  ``admit_scenario_inputs()`` matching Excel ``ISNUMBER`` / ``INT(x)=x`` parity.
- ``R05-AF-03``: Per-venture ``fi`` double-entry conservation, non-negative
  holder balances, and exact ``fi_issued`` reconciliation inside ``audit()``
  and ``valid()``.
- ``R05-AF-04``: Escrow segregation keyed by ``(venture, fill)``
  (``restricted_cash:<venture>:<fill>`` / ``refund_due:<venture>:<fill>``),
  targeted ``refund(eid, venture, fill, sats)``, and post-settlement
  ``reverse_earned_fill(eid, fill, venture, sats)`` posting against
  ``op:<venture>`` or ``chargeback_payable:<venture>`` (blocking future sweeps
  until recovered, never drawing permanent ``reserve``).
- ``R05-AF-05``: Explicit ``opening_launch_pool_ups`` carry-forward parameter in
  ``model_case()`` so carried unused launch pool capital remains deployable
  even when ``mint == 0``.
- ``R05-AF-06``: Full 64-character verified historical candidate workbook SHA-256
  constant ``HISTORICAL_R05_CANDIDATE_SHA256`` alongside verification helpers.

Offline closed accounting fixture only; no live execution, custody, USD peg, or
redemption guarantee.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple, Union

from .btc_reserve import BTCReserve
from .ups_unit_conversion import (
    GENESIS_SATS_PER_UPS,
    GENESIS_UPS_PER_BTC,
    SATS_PER_BTC,
    UnitConvention,
    ValuationQuote,
    authorized_issuance_capacity,
    quote_from_btc_reserve,
    require_canonical_convention,
)

CANONICAL_ORIG_WORKBOOK_SHA256: str = (
    "cd256f641c741d9caaf00f058345b891e35f10dc9ecdf40be8bd8b43f8b6ab3e"
)
HISTORICAL_R05_CANDIDATE_SHA256: str = (
    "7e73f2df68bc01141e8be888e9082d94979c85e95509a645043036b4c3b3b1b1"
)
FOUNDUP_FI_SUPPLY_CAP: int = 21_000_000
DEFAULT_SATS_PER_UPS: int = GENESIS_SATS_PER_UPS  # 1,000 sats/UPS at genesis


def nat(n: Any, positive: bool = False) -> int:
    """Validate that ``n`` is an exact built-in int (never bool/float) in range."""
    if type(n) is not int or n < int(positive):
        raise ValueError(
            "positive integer required" if positive else "nonnegative integer required"
        )
    return n


def sha256_file(path: Union[str, Path]) -> str:
    """Return lowercase 64-hex SHA-256 digest of a file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_workbook_sha256(
    path: Union[str, Path],
    expected_sha256: str = HISTORICAL_R05_CANDIDATE_SHA256,
) -> Tuple[bool, str]:
    """Compare workbook SHA-256 against a full 64-character hex digest."""
    if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
        raise ValueError("expected_sha256 must be a 64-character hex digest")
    actual = sha256_file(path)
    return actual == expected_sha256.lower(), actual


def resolve_sats_per_ups(
    sats_per_ups: Optional[int] = None,
    *,
    quote: Optional[ValuationQuote] = None,
    reserve: Optional[BTCReserve] = None,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> int:
    """Resolve an exact positive integer scenario ``sats_per_ups`` rate.

    Rejects ``UnitConvention.LEGACY_ONE_SAT``, bools, floats, and ambiguous
    non-integer rational quotes. Defaults to ``GENESIS_SATS_PER_UPS`` (1,000).
    """
    require_canonical_convention(unit_convention)
    if quote is not None and reserve is not None:
        raise ValueError("provide at most one of quote or reserve")
    if reserve is not None:
        quote = quote_from_btc_reserve(reserve, context_id="r05.closed_economy")
    if quote is not None:
        if not isinstance(quote, ValuationQuote):
            raise ValueError("quote must be a ValuationQuote")
        require_canonical_convention(quote.unit_convention)
        if quote.sats_per_ups.denominator != 1:
            raise ValueError(
                f"non-integer ValuationQuote sats_per_ups={quote.sats_per_ups} "
                "cannot silently truncate in integer scenario ledger"
            )
        resolved = int(quote.sats_per_ups.numerator)
        if sats_per_ups is not None:
            nat(sats_per_ups, True)
            if sats_per_ups != resolved:
                raise ValueError(
                    f"explicit sats_per_ups={sats_per_ups} disagrees with quote={resolved}"
                )
        return nat(resolved, True)
    if sats_per_ups is not None:
        return nat(sats_per_ups, True)
    return DEFAULT_SATS_PER_UPS


@dataclass(frozen=True)
class AdmissionResult:
    """Result of strict R05 scenario input admission (``PASS`` or ``HOLD``)."""

    status: str
    reason: str = "ok"

    @property
    def admitted(self) -> bool:
        return self.status == "PASS"

    def assert_admitted(self) -> None:
        if not self.admitted:
            raise ValueError(self.reason)


@dataclass(frozen=True)
class Budget:
    """Stage-specific FoundUp UPS launch budget (no USD denomination)."""

    id: str
    development: int
    compute_per_period: int
    service_per_period: int
    periods: int
    compliance: int
    contingency: int

    @property
    def required(self) -> int:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("missing id")
        for amt in (
            self.development,
            self.compute_per_period,
            self.service_per_period,
            self.compliance,
            self.contingency,
        ):
            nat(amt)
        nat(self.periods, True)
        total = (
            self.development
            + self.periods * (self.compute_per_period + self.service_per_period)
            + self.compliance
            + self.contingency
        )
        return nat(total, True)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "development": self.development,
            "compute_per_period": self.compute_per_period,
            "service_per_period": self.service_per_period,
            "periods": self.periods,
            "compliance": self.compliance,
            "contingency": self.contingency,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Budget":
        return cls(
            id=str(data["id"]),
            development=int(data["development"]),
            compute_per_period=int(data["compute_per_period"]),
            service_per_period=int(data["service_per_period"]),
            periods=int(data["periods"]),
            compliance=int(data["compliance"]),
            contingency=int(data["contingency"]),
        )


def admit_scenario_inputs(
    open_sats: Any,
    opening_ups: Any,
    settled_sats: Any,
    operating_cost_sats: Any,
    buffer_sats: Any,
    eligible_profit_cap_sats: Any,
    sats_per_ups: Any,
    requested_mint: Any,
    reinvest_bps: Any,
    budgets: Sequence[Budget],
    *,
    opening_launch_pool_ups: Any = 0,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> AdmissionResult:
    """Validate all scenario and budget inputs identically to Excel admission.

    Rejects blanks (``None``), ``bool``, ``float`` (including fractional and
    whole-valued floats), strings, negatives, zero ``sats_per_ups``,
    ``reinvest_bps > 10000``, ``opening_ups * sats_per_ups > open_sats``,
    ``opening_launch_pool_ups > opening_ups``, invalid budgets, and
    ``UnitConvention.LEGACY_ONE_SAT``.
    """
    if not isinstance(unit_convention, UnitConvention):
        return AdmissionResult("HOLD", f"invalid unit_convention: {unit_convention!r}")
    if unit_convention == UnitConvention.LEGACY_ONE_SAT:
        return AdmissionResult("HOLD", "LEGACY_ONE_SAT forbidden in canonical R05")

    named_nonneg = (
        ("open_sats", open_sats),
        ("opening_ups", opening_ups),
        ("settled_sats", settled_sats),
        ("operating_cost_sats", operating_cost_sats),
        ("buffer_sats", buffer_sats),
        ("eligible_profit_cap_sats", eligible_profit_cap_sats),
        ("requested_mint", requested_mint),
        ("reinvest_bps", reinvest_bps),
        ("opening_launch_pool_ups", opening_launch_pool_ups),
    )
    for name, val in named_nonneg:
        if type(val) is not int:
            return AdmissionResult("HOLD", f"{name} must be exact integer, got {type(val).__name__}")
        if val < 0:
            return AdmissionResult("HOLD", f"{name} must be nonnegative")

    if type(sats_per_ups) is not int or sats_per_ups <= 0:
        return AdmissionResult("HOLD", "sats_per_ups must be positive exact integer")
    if reinvest_bps > 10_000:
        return AdmissionResult("HOLD", "reinvest_bps exceeds 10000")
    if opening_ups * sats_per_ups > open_sats:
        return AdmissionResult("HOLD", "opening_ups exceeds opening reserve backing capacity")
    if opening_launch_pool_ups > opening_ups:
        return AdmissionResult("HOLD", "opening_launch_pool_ups exceeds opening_ups")

    if not isinstance(budgets, Sequence) or isinstance(budgets, (str, bytes)):
        return AdmissionResult("HOLD", "budgets must be a sequence")
    seen_ids: Set[str] = set()
    for idx, b in enumerate(budgets):
        if not isinstance(b, Budget):
            return AdmissionResult("HOLD", f"budget[{idx}] must be Budget")
        if not isinstance(b.id, str) or not b.id.strip():
            return AdmissionResult("HOLD", f"budget[{idx}] missing id")
        if b.id in seen_ids:
            return AdmissionResult("HOLD", f"duplicate budget id {b.id!r}")
        seen_ids.add(b.id)
        for fname, fval in (
            ("development", b.development),
            ("compute_per_period", b.compute_per_period),
            ("service_per_period", b.service_per_period),
            ("compliance", b.compliance),
            ("contingency", b.contingency),
        ):
            if type(fval) is not int or fval < 0:
                return AdmissionResult("HOLD", f"budget {b.id}.{fname} must be nonnegative exact int")
        if type(b.periods) is not int or b.periods <= 0:
            return AdmissionResult("HOLD", f"budget {b.id}.periods must be positive exact int")
        if b.required <= 0:
            return AdmissionResult("HOLD", f"budget {b.id}.required must be positive")

    return AdmissionResult("PASS", "ok")


def _encode_payload(payload: Tuple[Any, ...]) -> Any:
    """Serialize payload tuples cleanly for JSON storage and canonical comparison."""
    out: List[Any] = []
    for item in payload:
        if isinstance(item, Budget):
            out.append({"__budget__": item.to_dict()})
        elif isinstance(item, tuple):
            out.append({"__tuple__": _encode_payload(item)})
        else:
            out.append(item)
    return out


def _decode_payload(raw: Any) -> Tuple[Any, ...]:
    out: List[Any] = []
    for item in raw:
        if isinstance(item, dict) and "__budget__" in item:
            out.append(Budget.from_dict(item["__budget__"]))
        elif isinstance(item, dict) and "__tuple__" in item:
            out.append(_decode_payload(item["__tuple__"]))
        else:
            out.append(item)
    return tuple(out)


@dataclass
class Ledger:
    """Closed-economy integer sat/UPS/F_i double-entry ledger (R05.1).

    Permanent BTC backing sits exclusively in ``sat:reserve`` and cannot fund
    external vendor bills or chargeback reversals. Restricted escrow is keyed
    by ``(venture, fill)``; venture operating UPS balances cannot leave via
    generic ``transfer()``; and ``fi`` postings are conserved per FoundUp up to
    ``21,000,000``.
    """

    sats_per_ups: Optional[int] = None
    postings: List[Tuple[str, str, str, str, int]] = field(default_factory=list)
    events: Dict[str, Tuple[Any, ...]] = field(default_factory=dict)
    plans: Dict[str, int] = field(default_factory=dict)
    fi_issued: Dict[str, int] = field(default_factory=dict)
    confirmed_fills: Set[str] = field(default_factory=set)
    earned_fills: Dict[Tuple[str, str], int] = field(default_factory=dict)
    reversed_earned_fills: Dict[Tuple[str, str], int] = field(default_factory=dict)
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE
    quote: Optional[ValuationQuote] = field(default=None, repr=False)
    reserve_source: Optional[BTCReserve] = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self.sats_per_ups = resolve_sats_per_ups(
            self.sats_per_ups,
            quote=self.quote,
            reserve=self.reserve_source,
            unit_convention=self.unit_convention,
        )

    @classmethod
    def from_btc_reserve(
        cls,
        btc_reserve: BTCReserve,
        *,
        scenario_sats_per_ups: Optional[int] = None,
        unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
    ) -> "Ledger":
        """Construct a Ledger anchored to a ``BTCReserve`` genesis/floating quote."""
        if scenario_sats_per_ups is not None:
            rate = resolve_sats_per_ups(
                scenario_sats_per_ups, unit_convention=unit_convention
            )
            return cls(sats_per_ups=rate, unit_convention=unit_convention)
        return cls(reserve_source=btc_reserve, unit_convention=unit_convention)

    def bal(self, unit: str, account: str) -> int:
        return sum(
            n * (int(d == account) - int(c == account))
            for _, u, d, c, n in self.postings
            if u == unit
        )

    @property
    def reserve(self) -> int:
        return self.bal("sat", "reserve")

    @property
    def supply(self) -> int:
        return -self.bal("ups", "issued")

    @property
    def headroom(self) -> int:
        assert self.sats_per_ups is not None
        return (
            authorized_issuance_capacity(
                self.reserve,
                self.sats_per_ups,
                unit_convention=self.unit_convention,
            )
            - self.supply
        )

    def headroom_via_conversion(self) -> int:
        """Explicit headroom calculation delegated via ``ups_unit_conversion``."""
        return self.headroom

    def valuation_quote(
        self,
        *,
        context_id: str = "simulator.r05_closed_economy",
        tick: int = 0,
    ) -> ValuationQuote:
        """Return exact ``Fraction`` reserve/supply ``ValuationQuote`` (WSP 26).

        At zero supply this reports the genesis notional ratio
        (``1,000 sats/UPS`` = ``100,000 UPS/BTC``); at positive supply it floats
        as ``reserve_sats / supply`` independently of USD exchange rates.
        """
        require_canonical_convention(self.unit_convention)
        if self.supply == 0:
            branch = "genesis_notional"
            rate = Fraction(GENESIS_SATS_PER_UPS, 1)
        elif self.reserve > 0:
            branch = "reserve_ratio"
            rate = Fraction(self.reserve, self.supply)
        else:
            raise ValueError("cannot derive floating reserve_ratio quote with zero reserve")

        payload = json.dumps(
            {
                "branch": branch,
                "context_id": context_id,
                "reserve_sats": self.reserve,
                "supply_ups": self.supply,
                "tick": tick,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("ascii")
        return ValuationQuote(
            branch=branch,
            sats_per_ups=rate,
            reserve_sats=Fraction(self.reserve, 1),
            circulating_ups=Fraction(self.supply, 1),
            genesis_ups_per_btc=Fraction(GENESIS_UPS_PER_BTC, 1),
            context_id=context_id,
            tick=tick,
            identity_sha256=hashlib.sha256(payload).hexdigest(),
            unit_convention=self.unit_convention,
            is_permanent_peg=False,
            is_unconditional_redemption=False,
        )

    def wallets(self) -> Set[str]:
        return {
            a
            for _, u, d, c, _ in self.postings
            if u == "ups"
            for a in (d, c)
            if a != "issued"
        }

    def restricted_balance(
        self,
        venture: Optional[str] = None,
        fill: Optional[str] = None,
    ) -> int:
        """Return segregated restricted cash sats, optionally filtered by venture/fill."""
        accounts = {
            a
            for _, u, d, c, _ in self.postings
            if u == "sat"
            for a in (d, c)
            if a.startswith("restricted_cash:")
        }
        total = 0
        for acct in accounts:
            _, v, f = acct.split(":", 2)
            if venture is not None and v != venture:
                continue
            if fill is not None and f != fill:
                continue
            total += self.bal("sat", acct)
        return total

    def refund_due_balance(
        self,
        venture: Optional[str] = None,
        fill: Optional[str] = None,
    ) -> int:
        """Return segregated refundable liability sats, optionally filtered."""
        accounts = {
            a
            for _, u, d, c, _ in self.postings
            if u == "sat"
            for a in (d, c)
            if a.startswith("refund_due:")
        }
        total = 0
        for acct in accounts:
            _, v, f = acct.split(":", 2)
            if venture is not None and v != venture:
                continue
            if fill is not None and f != fill:
                continue
            total += -self.bal("sat", acct)
        return total

    def chargeback_balance(self, venture: str) -> int:
        """Return unrecovered post-settlement chargeback liability for ``venture``."""
        return -self.bal("sat", f"chargeback_payable:{venture}")

    @property
    def ups_revenue(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for _, u, d, c, _ in self.postings:
            if u == "ups_op":
                for acct in (d, c):
                    if acct.startswith("ups_rev:"):
                        v = acct.split(":", 1)[1]
                        out[v] = -self.bal("ups_op", acct)
        return {k: v for k, v in out.items() if v != 0}

    @property
    def ups_cost(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for _, u, d, c, _ in self.postings:
            if u == "ups_op":
                for acct in (d, c):
                    if acct.startswith("ups_exp:"):
                        v = acct.split(":", 1)[1]
                        out[v] = self.bal("ups_op", acct)
        return {k: v for k, v in out.items() if v != 0}

    @property
    def ups_swept(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for _, u, d, c, _ in self.postings:
            if u == "ups_op":
                for acct in (d, c):
                    if acct.startswith("ups_swept:"):
                        v = acct.split(":", 1)[1]
                        out[v] = self.bal("ups_op", acct)
        return {k: v for k, v in out.items() if v != 0}

    def audit(self) -> Dict[str, Any]:
        wallets = self.wallets()
        sat_accounts = {
            a
            for _, u, d, c, _ in self.postings
            if u == "sat"
            for a in (d, c)
        }
        restricted_cash_accts = {
            a for a in sat_accounts if a.startswith("restricted_cash:")
        }
        refund_due_accts = {a for a in sat_accounts if a.startswith("refund_due:")}
        chargeback_accts = {
            a for a in sat_accounts if a.startswith("chargeback_payable:")
        }

        restricted = sum(self.bal("sat", a) for a in restricted_cash_accts)
        refundable = sum(-self.bal("sat", a) for a in refund_due_accts)
        chargebacks = sum(-self.bal("sat", a) for a in chargeback_accts)

        # Verify each restricted (venture, fill) escrow matches its own liability (AF-04)
        restricted_keys = {
            a.split(":", 1)[1] for a in restricted_cash_accts | refund_due_accts
        }
        # Catch legacy global restricted accounts if directly injected
        legacy_restricted = self.bal("sat", "restricted_cash")
        legacy_refund_due = -self.bal("sat", "refund_due")
        per_key_deltas = [
            self.bal("sat", f"restricted_cash:{k}")
            - (-self.bal("sat", f"refund_due:{k}"))
            for k in restricted_keys
        ]
        if legacy_restricted != 0 or legacy_refund_due != 0:
            per_key_deltas.append(legacy_restricted - legacy_refund_due)

        assets = sum(
            self.bal("sat", a)
            for a in sat_accounts
            if a == "reserve"
            or a == "restricted_cash"
            or a.startswith("restricted_cash:")
            or a.startswith("op:")
        )
        liabilities = refundable + legacy_refund_due + chargebacks
        earned = -sum(
            self.bal("sat", a) for a in sat_accounts if a.startswith("earned:")
        )
        financing = -sum(
            self.bal("sat", a) for a in sat_accounts if a.startswith("financing:")
        )
        paid = sum(
            self.bal("sat", a) for a in sat_accounts if a.startswith("external_cost:")
        )

        # R05-AF-03: fi double-entry & per-venture conservation inspection
        fi_accounts = {
            a
            for _, u, d, c, _ in self.postings
            if u == "fi"
            for a in (d, c)
        }
        fi_ventures = {
            a.split(":", 1)[1] for a in fi_accounts if ":" in a
        } | set(self.fi_issued.keys())
        fi_nonnegative = all(
            self.bal("fi", a) >= 0
            for a in fi_accounts
            if not a.startswith("unissued:")
        )
        fi_global_trial = sum(self.bal("fi", a) for a in fi_accounts)
        fi_per_venture_ok = True
        for v in fi_ventures:
            unissued_amt = -self.bal("fi", f"unissued:{v}")
            holder_sum = sum(
                self.bal("fi", a)
                for a in fi_accounts
                if a != f"unissued:{v}" and a.endswith(f":{v}")
            )
            if holder_sum != unissued_amt:
                fi_per_venture_ok = False
            if unissued_amt != self.fi_issued.get(v, 0):
                fi_per_venture_ok = False
            if not (0 <= unissued_amt <= FOUNDUP_FI_SUPPLY_CAP):
                fi_per_venture_ok = False

        # R05-AF-01: ups_op trial balance & venture seed protection
        ups_op_accounts = {
            a
            for _, u, d, c, _ in self.postings
            if u == "ups_op"
            for a in (d, c)
        }
        ups_op_trial = sum(self.bal("ups_op", a) for a in ups_op_accounts)
        venture_wallets = {w for w in wallets if w.startswith("venture:")} | {
            f"venture:{v}"
            for a in ups_op_accounts
            for v in [a.split(":", 1)[1]]
        }
        venture_seed_safe = True
        for vw in venture_wallets:
            v = vw.split(":", 1)[1]
            released_seed = sum(
                n
                for _, u, d, c, n in self.postings
                if u == "ups" and d == f"venture:{v}" and c == f"ice:{v}"
            )
            rev = -self.bal("ups_op", f"ups_rev:{v}")
            exp = self.bal("ups_op", f"ups_exp:{v}")
            swept = self.bal("ups_op", f"ups_swept:{v}")
            if self.bal("ups", vw) != released_seed + rev - exp - swept:
                venture_seed_safe = False
            if self.bal("ups", vw) < max(0, released_seed - max(0, exp - rev)):
                venture_seed_safe = False

        sat_nonneg_vals = (
            [self.reserve, restricted, refundable, chargebacks]
            + [self.bal("sat", a) for a in sat_accounts if a.startswith("op:")]
            + [self.bal("sat", a) for a in restricted_cash_accts]
            + [-self.bal("sat", a) for a in refund_due_accts]
            + [-self.bal("sat", a) for a in chargeback_accts]
        )
        ups_nonneg_vals = [self.supply] + [self.bal("ups", a) for a in wallets]

        return {
            "sat_trial": assets - liabilities - earned - financing + paid,
            "restricted_delta": (restricted + legacy_restricted)
            - (refundable + legacy_refund_due),
            "restricted_per_key_ok": all(d == 0 for d in per_key_deltas)
            and legacy_restricted == 0
            and legacy_refund_due == 0,
            "ups_trial": sum(self.bal("ups", a) for a in wallets) - self.supply,
            "ups_op_trial": ups_op_trial,
            "venture_seed_safe": venture_seed_safe,
            "fi_trial": fi_global_trial,
            "fi_registry_sync": fi_per_venture_ok,
            "headroom": self.headroom,
            "nonnegative": min(sat_nonneg_vals + ups_nonneg_vals) >= 0,
            "fi_nonnegative": fi_nonnegative,
            "fi_cap": all(
                0 <= v <= FOUNDUP_FI_SUPPLY_CAP for v in self.fi_issued.values()
            ),
        }

    def valid(self) -> bool:
        a = self.audit()
        return (
            a["sat_trial"] == 0
            and a["restricted_delta"] == 0
            and a["restricted_per_key_ok"]
            and a["ups_trial"] == 0
            and a["ups_op_trial"] == 0
            and a["venture_seed_safe"]
            and a["fi_trial"] == 0
            and a["fi_registry_sync"]
            and a["headroom"] >= 0
            and a["nonnegative"]
            and a["fi_nonnegative"]
            and a["fi_cap"]
        )

    def _replay(self, eid: str, payload: Tuple[Any, ...]) -> bool:
        if not isinstance(eid, str) or not eid:
            raise ValueError("event id required")
        if eid not in self.events:
            return False
        if self.events[eid] != payload:
            raise ValueError("conflicting replay")
        return True

    def _event(
        self,
        eid: str,
        payload: Tuple[Any, ...],
        posts: Sequence[Tuple[str, str, str, int]],
        *,
        plan: Optional[Tuple[str, int]] = None,
        fi: Optional[Tuple[str, int]] = None,
        fill: Optional[str] = None,
        earned_fill: Optional[Tuple[str, str, int]] = None,
        reversed_fill: Optional[Tuple[str, str, int]] = None,
    ) -> bool:
        if self._replay(eid, payload):
            return False
        if fill is not None and fill in self.confirmed_fills:
            raise ValueError("duplicate external fill")

        old_len = len(self.postings)
        old_plans = self.plans.copy()
        old_fi = self.fi_issued.copy()
        old_fills = self.confirmed_fills.copy()
        old_earned = self.earned_fills.copy()
        old_reversed = self.reversed_earned_fills.copy()
        try:
            for unit, d, c, n in posts:
                nat(n, True)
                if unit not in ("sat", "ups", "ups_op", "fi") or d == c or not d or not c:
                    raise ValueError("invalid posting")
                self.postings.append((eid, unit, d, c, n))
            if plan is not None:
                self.plans[plan[0]] = plan[1]
            if fi is not None:
                self.fi_issued[fi[0]] = fi[1]
            if fill is not None:
                self.confirmed_fills.add(fill)
            if earned_fill is not None:
                v, f, s = earned_fill
                self.earned_fills[(v, f)] = self.earned_fills.get((v, f), 0) + s
            if reversed_fill is not None:
                v, f, s = reversed_fill
                self.reversed_earned_fills[(v, f)] = (
                    self.reversed_earned_fills.get((v, f), 0) + s
                )
            if not self.valid():
                raise ValueError("trial balance / funding gate")
        except Exception:
            self.postings = self.postings[:old_len]
            self.plans = old_plans
            self.fi_issued = old_fi
            self.confirmed_fills = old_fills
            self.earned_fills = old_earned
            self.reversed_earned_fills = old_reversed
            raise
        self.events[eid] = payload
        return True

    def receive(
        self,
        eid: str,
        fill: str,
        venture: str,
        sats: int,
        kind: str = "earned",
    ) -> bool:
        nat(sats, True)
        if (
            not isinstance(fill, str)
            or not fill
            or not isinstance(venture, str)
            or not venture
            or ":" in fill
            or ":" in venture
            or kind not in ("earned", "financing", "restricted")
        ):
            raise ValueError("settlement classification required")
        payload = ("receive", fill, venture, sats, kind)
        if self._replay(eid, payload):
            return False
        if kind == "restricted":
            debit = f"restricted_cash:{venture}:{fill}"
            credit = f"refund_due:{venture}:{fill}"
            earned_arg = None
        else:
            debit = f"op:{venture}"
            credit = f"{kind}:{venture}"
            earned_arg = (venture, fill, sats) if kind == "earned" else None
        return self._event(
            eid,
            payload,
            [("sat", debit, credit, sats)],
            fill=fill,
            earned_fill=earned_arg,
        )

    def refund(self, eid: str, venture: str, fill: str, sats: int) -> bool:
        """Refund restricted escrow strictly from ``(venture, fill)`` (AF-04)."""
        nat(sats, True)
        if not isinstance(venture, str) or not venture or not isinstance(fill, str) or not fill:
            raise ValueError("venture and fill required for restricted refund")
        payload = ("refund", venture, fill, sats)
        if self._replay(eid, payload):
            return False
        cash_acct = f"restricted_cash:{venture}:{fill}"
        due_acct = f"refund_due:{venture}:{fill}"
        if sats > min(self.bal("sat", cash_acct), -self.bal("sat", due_acct)):
            raise ValueError("refund exceeds liability for (venture, fill)")
        return self._event(eid, payload, [("sat", due_acct, cash_acct, sats)])

    def reverse_earned_fill(
        self,
        eid: str,
        fill: str,
        venture: str,
        sats: int,
    ) -> bool:
        """Post post-settlement earned fill reversal / chargeback (AF-04).

        Draws ``op:<venture>`` first and records any swept shortfall as
        ``chargeback_payable:<venture>``, blocking future sweeps for ``venture``
        until recovered. Never withdraws from permanent ``reserve``.
        """
        nat(sats, True)
        if not isinstance(fill, str) or not fill or not isinstance(venture, str) or not venture:
            raise ValueError("fill and venture required for reversal")
        payload = ("reverse_earned_fill", fill, venture, sats)
        if self._replay(eid, payload):
            return False
        key = (venture, fill)
        orig = self.earned_fills.get(key, 0)
        rev_prior = self.reversed_earned_fills.get(key, 0)
        if orig <= 0 or rev_prior + sats > orig:
            raise ValueError("reversal exceeds confirmed earned fill")

        op_avail = self.bal("sat", f"op:{venture}")
        from_op = min(sats, op_avail)
        deficit = sats - from_op
        posts: List[Tuple[str, str, str, int]] = []
        if from_op > 0:
            posts.append(("sat", f"earned:{venture}", f"op:{venture}", from_op))
        if deficit > 0:
            posts.append(
                ("sat", f"earned:{venture}", f"chargeback_payable:{venture}", deficit)
            )
        return self._event(
            eid,
            payload,
            posts,
            reversed_fill=(venture, fill, sats),
        )

    def recover_chargeback(self, eid: str, venture: str, sats: int) -> bool:
        """Apply operating BTC in ``op:<venture>`` toward ``chargeback_payable:<venture>``."""
        nat(sats, True)
        if not isinstance(venture, str) or not venture:
            raise ValueError("venture required")
        payload = ("recover_chargeback", venture, sats)
        if self._replay(eid, payload):
            return False
        owed = self.chargeback_balance(venture)
        op_avail = self.bal("sat", f"op:{venture}")
        if sats > min(owed, op_avail):
            raise ValueError("recovery exceeds chargeback owed or operating BTC")
        return self._event(
            eid,
            payload,
            [("sat", f"chargeback_payable:{venture}", f"op:{venture}", sats)],
        )

    def external_cost(self, eid: str, venture: str, sats: int) -> bool:
        nat(sats, True)
        if not isinstance(venture, str) or not venture:
            raise ValueError("venture required")
        payload = ("external_cost", venture, sats)
        if self._replay(eid, payload):
            return False
        if sats > self.bal("sat", f"op:{venture}"):
            raise ValueError("operating BTC insufficient; reserve unavailable")
        return self._event(
            eid, payload, [("sat", f"external_cost:{venture}", f"op:{venture}", sats)]
        )

    def sweep(
        self,
        eid: str,
        venture: str,
        sats: int,
        earned_net_cap: int,
        required_op_buffer: int,
    ) -> bool:
        for n in (sats, earned_net_cap, required_op_buffer):
            nat(n)
        nat(sats, True)
        if not isinstance(venture, str) or not venture:
            raise ValueError("venture required")
        payload = ("sweep", venture, sats, earned_net_cap, required_op_buffer)
        if self._replay(eid, payload):
            return False
        if self.chargeback_balance(venture) > 0:
            raise ValueError("chargeback recovery pending; sweeps blocked")
        prior = sum(
            p[4]
            for p in self.postings
            if p[1:4] == ("sat", "reserve", f"op:{venture}")
        )
        actual = max(
            0,
            -self.bal("sat", f"earned:{venture}")
            - self.bal("sat", f"external_cost:{venture}"),
        )
        allowed = min(
            max(0, min(earned_net_cap, actual) - prior),
            max(0, self.bal("sat", f"op:{venture}") - required_op_buffer),
        )
        if sats > allowed:
            raise ValueError("not realized unrestricted surplus")
        return self._event(eid, payload, [("sat", "reserve", f"op:{venture}", sats)])

    def mint(self, eid: str, amount: int) -> bool:
        nat(amount, True)
        payload = ("mint", amount)
        if self._replay(eid, payload):
            return False
        if amount > self.headroom:
            raise ValueError("backing exhausted")
        return self._event(eid, payload, [("ups", "hub", "issued", amount)])

    def transfer(self, eid: str, src: str, dst: str, amount: int) -> bool:
        """Move liquid non-venture UPS between wallets without creating supply (AF-01)."""
        nat(amount, True)
        payload = ("transfer", src, dst, amount)
        if self._replay(eid, payload):
            return False
        if (
            not isinstance(src, str)
            or not isinstance(dst, str)
            or not src
            or not dst
            or src == dst
            or src in ("issued", "launch_pool")
            or dst in ("issued", "launch_pool")
            or src.startswith(("ice:", "venture:"))
            or dst.startswith(("ice:", "venture:"))
        ):
            raise ValueError("invalid liquid transfer")
        if self.bal("ups", src) < amount:
            raise ValueError("insufficient liquid UPS")
        return self._event(eid, payload, [("ups", dst, src, amount)])

    def allocate_launch_pool(self, eid: str, amount: int) -> bool:
        nat(amount, True)
        payload = ("allocate_launch_pool", amount)
        if self._replay(eid, payload):
            return False
        if amount > self.bal("ups", "hub"):
            raise ValueError("insufficient budget")
        return self._event(eid, payload, [("ups", "launch_pool", "hub", amount)])

    def capitalize(self, eid: str, budget: Budget, available_limit: int) -> bool:
        if not isinstance(budget, Budget):
            raise ValueError("Budget required")
        n = budget.required
        nat(available_limit)
        payload = ("capitalize", budget, n, available_limit)
        if self._replay(eid, payload):
            return False
        if budget.id in self.plans or n > min(
            self.bal("ups", "launch_pool"), available_limit
        ):
            raise ValueError("not funded or already committed")
        return self._event(
            eid,
            payload,
            [("ups", f"ice:{budget.id}", "launch_pool", n)],
            plan=(budget.id, n),
        )

    def release(self, eid: str, venture: str, amount: int, approved: bool) -> bool:
        nat(amount, True)
        payload = ("release", venture, amount, approved)
        if self._replay(eid, payload):
            return False
        if (
            approved is not True
            or venture not in self.plans
            or amount > self.bal("ups", f"ice:{venture}")
        ):
            raise ValueError("unapproved release")
        return self._event(
            eid, payload, [("ups", f"venture:{venture}", f"ice:{venture}", amount)]
        )

    def service(self, eid: str, payer: str, venture: str, amount: int) -> bool:
        """Settle internal UPS service receipt into ``venture:<v>`` and ``ups_op`` (AF-01)."""
        nat(amount, True)
        payload = ("service", payer, venture, amount)
        if self._replay(eid, payload):
            return False
        dst = f"venture:{venture}"
        if (
            not isinstance(venture, str)
            or not venture
            or not isinstance(payer, str)
            or not payer
            or payer in ("hub", "issued", "launch_pool", dst)
            or payer.startswith("ice:")
            or self.bal("ups", payer) < amount
        ):
            raise ValueError("invalid service settlement")
        posts: List[Tuple[str, str, str, int]] = [
            ("ups", dst, payer, amount),
            ("ups_op", f"ups_op_cash:{venture}", f"ups_rev:{venture}", amount),
        ]
        if payer.startswith("venture:"):
            pv = payer.removeprefix("venture:")
            posts.append(("ups_op", f"ups_exp:{pv}", f"ups_op_cash:{pv}", amount))
        return self._event(eid, payload, posts)

    def pay_contributor(
        self,
        eid: str,
        venture: str,
        member: str,
        amount: int,
    ) -> bool:
        """Pay contributor in UPS from ``venture:<v>`` with tracked ``ups_exp:<v>`` (AF-01)."""
        nat(amount, True)
        payload = ("pay_contributor", venture, member, amount)
        if self._replay(eid, payload):
            return False
        src = f"venture:{venture}"
        if (
            not isinstance(venture, str)
            or not venture
            or not isinstance(member, str)
            or not member
            or member in ("issued", "hub", "launch_pool", src)
            or member.startswith(("ice:", "venture:"))
            or amount > self.bal("ups", src)
        ):
            raise ValueError("invalid contributor cost")
        posts = [
            ("ups", member, src, amount),
            ("ups_op", f"ups_exp:{venture}", f"ups_op_cash:{venture}", amount),
        ]
        return self._event(eid, payload, posts)

    def venture_expense(
        self,
        eid: str,
        venture: str,
        vendor: str,
        amount: int,
    ) -> bool:
        """Record general operating UPS expense from ``venture:<v>`` (AF-01)."""
        nat(amount, True)
        payload = ("venture_expense", venture, vendor, amount)
        if self._replay(eid, payload):
            return False
        src = f"venture:{venture}"
        if (
            not isinstance(venture, str)
            or not venture
            or not isinstance(vendor, str)
            or not vendor
            or vendor in ("issued", "hub", "launch_pool", src)
            or vendor.startswith(("ice:", "venture:"))
            or amount > self.bal("ups", src)
        ):
            raise ValueError("invalid venture operating expense")
        posts = [
            ("ups", vendor, src, amount),
            ("ups_op", f"ups_exp:{venture}", f"ups_op_cash:{venture}", amount),
        ]
        return self._event(eid, payload, posts)

    def sweep_ups(
        self,
        eid: str,
        venture: str,
        amount: int,
        verified_net_cap: int,
        buffer: int,
    ) -> bool:
        for n in (amount, verified_net_cap, buffer):
            nat(n)
        nat(amount, True)
        payload = ("sweep_ups", venture, amount, verified_net_cap, buffer)
        if self._replay(eid, payload):
            return False
        src = f"venture:{venture}"
        rev = -self.bal("ups_op", f"ups_rev:{venture}")
        exp = self.bal("ups_op", f"ups_exp:{venture}")
        prior = self.bal("ups_op", f"ups_swept:{venture}")
        earned = max(0, rev - exp)
        if amount > min(
            max(0, min(earned, verified_net_cap) - prior),
            max(0, self.bal("ups", src) - buffer),
        ):
            raise ValueError("not UPS operating surplus")
        posts = [
            ("ups", "hub", src, amount),
            ("ups_op", f"ups_swept:{venture}", f"ups_op_cash:{venture}", amount),
        ]
        return self._event(eid, payload, posts)

    def demurrage(self, eid: str, src: str, bps: int) -> bool:
        nat(bps)
        payload = ("demurrage", src, bps)
        if self._replay(eid, payload):
            return False
        if (
            not isinstance(src, str)
            or not src
            or src in ("hub", "issued", "launch_pool")
            or src.startswith("ice:")
            or bps > 10_000
        ):
            raise ValueError("invalid decay")
        n = self.bal("ups", src) * bps // 10_000
        if n <= 0:
            return self._event(eid, payload, [])
        posts: List[Tuple[str, str, str, int]] = [("ups", "hub", src, n)]
        if src.startswith("venture:"):
            v = src.removeprefix("venture:")
            posts.append(("ups_op", f"ups_exp:{v}", f"ups_op_cash:{v}", n))
        return self._event(eid, payload, posts)

    def burn(self, eid: str, src: str, n: int) -> bool:
        nat(n, True)
        payload = ("burn", src, n)
        if self._replay(eid, payload):
            return False
        if (
            not isinstance(src, str)
            or not src
            or src in ("issued", "launch_pool")
            or src.startswith("ice:")
            or n > self.bal("ups", src)
        ):
            raise ValueError("invalid burn")
        posts: List[Tuple[str, str, str, int]] = [("ups", "issued", src, n)]
        if src.startswith("venture:"):
            v = src.removeprefix("venture:")
            posts.append(("ups_op", f"ups_exp:{v}", f"ups_op_cash:{v}", n))
        return self._event(eid, payload, posts)

    def issue_fi(
        self,
        eid: str,
        venture: str,
        amount: int,
        verified_release_cap: int,
    ) -> bool:
        nat(amount, True)
        nat(verified_release_cap)
        payload = ("issue_fi", venture, amount, verified_release_cap)
        if self._replay(eid, payload):
            return False
        old = self.fi_issued.get(venture, 0)
        if venture not in self.plans or old + amount > min(
            FOUNDUP_FI_SUPPLY_CAP, verified_release_cap
        ):
            raise ValueError("unverified release or cap exceeded")
        return self._event(
            eid,
            payload,
            [("fi", f"treasury:{venture}", f"unissued:{venture}", amount)],
            fi=(venture, old + amount),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": "r05.1",
            "sats_per_ups": self.sats_per_ups,
            "unit_convention": self.unit_convention.value,
            "postings": [list(p) for p in self.postings],
            "events": {k: _encode_payload(v) for k, v in self.events.items()},
            "plans": dict(self.plans),
            "fi_issued": dict(self.fi_issued),
            "confirmed_fills": sorted(self.confirmed_fills),
            "earned_fills": [
                [v, f, s] for (v, f), s in sorted(self.earned_fills.items())
            ],
            "reversed_earned_fills": [
                [v, f, s] for (v, f), s in sorted(self.reversed_earned_fills.items())
            ],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Ledger":
        ledger = cls(
            sats_per_ups=int(data["sats_per_ups"]),
            unit_convention=UnitConvention(data.get("unit_convention", UnitConvention.WSP26_FLOATING_RESERVE.value)),
            postings=[
                (str(p[0]), str(p[1]), str(p[2]), str(p[3]), int(p[4]))
                for p in data.get("postings", [])
            ],
            events={
                str(k): _decode_payload(v)
                for k, v in data.get("events", {}).items()
            },
            plans={str(k): int(v) for k, v in data.get("plans", {}).items()},
            fi_issued={str(k): int(v) for k, v in data.get("fi_issued", {}).items()},
            confirmed_fills=set(str(f) for f in data.get("confirmed_fills", [])),
            earned_fills={
                (str(v), str(f)): int(s) for v, f, s in data.get("earned_fills", [])
            },
            reversed_earned_fills={
                (str(v), str(f)): int(s)
                for v, f, s in data.get("reversed_earned_fills", [])
            },
        )
        if not ledger.valid():
            raise ValueError("loaded Ledger failed conservation audit")
        return ledger

    def save_json(self, path: Union[str, Path]) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(self.to_dict(), sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        return out

    @classmethod
    def load_json(cls, path: Union[str, Path]) -> "Ledger":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)

    def save_sqlite(self, path: Union[str, Path], *, snapshot_key: str = "default") -> Path:
        db_path = Path(path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        conn = sqlite3.connect(str(db_path), isolation_level=None)
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS r05_ledger_snapshots (
                    snapshot_key TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT INTO r05_ledger_snapshots (snapshot_key, state_json)
                VALUES (?, ?)
                ON CONFLICT(snapshot_key) DO UPDATE SET state_json = excluded.state_json
                """,
                (snapshot_key, payload),
            )
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()
        return db_path

    @classmethod
    def load_sqlite(
        cls,
        path: Union[str, Path],
        *,
        snapshot_key: str = "default",
    ) -> "Ledger":
        conn = sqlite3.connect(str(path), isolation_level=None)
        try:
            row = conn.execute(
                "SELECT state_json FROM r05_ledger_snapshots WHERE snapshot_key = ?",
                (snapshot_key,),
            ).fetchone()
            if row is None:
                raise KeyError(f"missing R05 snapshot_key={snapshot_key!r}")
            return cls.from_dict(json.loads(row[0]))
        finally:
            conn.close()


def model_case(
    open_sats: int,
    opening_ups: int,
    settled_sats: int,
    operating_cost_sats: int,
    buffer_sats: int,
    eligible_profit_cap_sats: int,
    sats_per_ups: int,
    requested_mint: int,
    reinvest_bps: int,
    budgets: Sequence[Budget],
    opening_launch_pool_ups: int = 0,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> Dict[str, Any]:
    """Deterministic closed-economy epoch scenario evaluator (R05.1).

    Includes ``opening_launch_pool_ups`` carry-forward (``R05-AF-05``) so
    prior unallocated launch pool UPS remains deployable even when
    ``mint == 0``, while enforcing exact sat/UPS conservation and strict
    non-bool integer admission (``R05-AF-02``).
    """
    admit_scenario_inputs(
        open_sats,
        opening_ups,
        settled_sats,
        operating_cost_sats,
        buffer_sats,
        eligible_profit_cap_sats,
        sats_per_ups,
        requested_mint,
        reinvest_bps,
        budgets,
        opening_launch_pool_ups=opening_launch_pool_ups,
        unit_convention=unit_convention,
    ).assert_admitted()

    pay = min(settled_sats, operating_cost_sats)
    unpaid = operating_cost_sats - pay
    sweep = (
        min(max(0, eligible_profit_cap_sats), max(0, settled_sats - pay - buffer_sats))
        if unpaid == 0
        else 0
    )
    reserve = open_sats + sweep
    retained = settled_sats - pay - sweep
    cap = reserve // sats_per_ups
    mint = min(requested_mint, max(0, cap - opening_ups))
    supply = opening_ups + mint
    opening_non_pool_ups = opening_ups - opening_launch_pool_ups
    mint_to_pool = mint * reinvest_bps // 10_000
    pool = opening_launch_pool_ups + mint_to_pool
    avail = pool
    funded: List[Tuple[str, int]] = []
    for budget in budgets:
        n = budget.required
        if n <= avail:
            avail -= n
            funded.append((budget.id, n))
    total = pool - avail
    return {
        "paid": pay,
        "unpaid": unpaid,
        "sweep": sweep,
        "reserve": reserve,
        "operating_retained": retained,
        "cap": cap,
        "mint": mint,
        "supply": supply,
        "headroom": cap - supply,
        "opening_launch_pool_ups": opening_launch_pool_ups,
        "opening_non_pool_ups": opening_non_pool_ups,
        "pool": pool,
        "committed": total,
        "carry": avail,
        "funded": len(funded),
        "funding": funded,
        "sat_delta": open_sats + settled_sats - pay - reserve - retained,
        "ups_delta": supply
        - opening_non_pool_ups
        - (mint - mint_to_pool)
        - total
        - avail,
    }


__all__ = [
    "AdmissionResult",
    "Budget",
    "CANONICAL_ORIG_WORKBOOK_SHA256",
    "DEFAULT_SATS_PER_UPS",
    "FOUNDUP_FI_SUPPLY_CAP",
    "HISTORICAL_R05_CANDIDATE_SHA256",
    "Ledger",
    "admit_scenario_inputs",
    "model_case",
    "nat",
    "resolve_sats_per_ups",
    "sha256_file",
    "verify_workbook_sha256",
]
