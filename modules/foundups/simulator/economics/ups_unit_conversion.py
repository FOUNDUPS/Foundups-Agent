"""Canonical UPS/Satoshi Unit Conversion & Valuation Quote Policy (WSP 26).

Separates five distinct economic domains that were previously conflated:
1. Integer satoshi ledger (``SatsAmount``, ``1 BTC = 100_000_000 sats``).
2. Sub-UPS accounting precision (``UPS_ATOMS_PER_UPS = 1_000_000``, precision only,
   distinct from valuation and satoshi balances).
3. Floating reserve/supply valuation quote (``ValuationQuote`` derived from
   ``BTCReserve`` via ``snapshot_simulator_quote``; genesis notional ratio
   ``1 BTC = 100_000 UPS`` = ``1_000 sats/UPS`` applies ONLY at genesis when
   ``total_ups_circulating == 0``, NEVER as a permanent peg or unconditional
   issuance/redemption guarantee).
4. Conservative scenario issuance authorization capacity
   (``authorized_issuance_capacity(reserve_sats, scenario_sats_per_ups)``),
   explicitly separate from floating ``reserve_ratio`` quotes and external
   settlement.
5. Isolated legacy ``1 sat = 1 UPS`` projection fixtures
   (``UnitConvention.LEGACY_ONE_SAT``), strictly rejected inside canonical
   ledger/quote/capacity paths and migrated only via explicit audited
   ``LegacyMigrationReceipt`` without silently rescaling held balances.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from fractions import Fraction
import math
from typing import Union

from .btc_reserve import BTCReserve, snapshot_simulator_quote

SATS_PER_BTC: int = 100_000_000
GENESIS_UPS_PER_BTC: int = 100_000
GENESIS_SATS_PER_UPS: int = SATS_PER_BTC // GENESIS_UPS_PER_BTC  # 1,000 sats/UPS (genesis only)
UPS_ATOMS_PER_UPS: int = 1_000_000  # Sub-unit precision only; not valuation or satoshis
LEGACY_ONE_SAT_PER_UPS: int = 1  # Strictly isolated under UnitConvention.LEGACY_ONE_SAT


class UnitConvention(str, Enum):
    """Explicit unit-interpretation convention."""

    WSP26_FLOATING_RESERVE = "wsp26_floating_reserve"
    LEGACY_ONE_SAT = "legacy_one_sat"


class RoundingMode(str, Enum):
    """Explicit rational-to-integer rounding modes."""

    FLOOR = "floor"
    CEIL = "ceil"
    EXACT = "exact"


def require_canonical_convention(unit_convention: UnitConvention) -> UnitConvention:
    """Reject LEGACY_ONE_SAT or unknown conventions in canonical ledger/quote paths."""
    if not isinstance(unit_convention, UnitConvention):
        raise ValueError(f"invalid unit_convention: {unit_convention!r}")
    if unit_convention == UnitConvention.LEGACY_ONE_SAT:
        raise ValueError(
            "UnitConvention.LEGACY_ONE_SAT is forbidden in canonical UPS/satoshi ledger and quote paths"
        )
    return unit_convention


def _to_nonnegative_fraction(
    value: Union[int, float, Decimal, Fraction],
    *,
    field_name: str = "amount",
) -> Fraction:
    """Parse exact finite non-negative rational value; reject bools, NaN, inf, negatives."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must not be bool")
    if isinstance(value, Fraction):
        result = value
    elif type(value) is int:
        result = Fraction(value, 1)
    elif isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{field_name} must be finite")
        try:
            result = Fraction(value)
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"invalid Decimal {field_name}: {value!r}") from exc
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"{field_name} must be finite")
        result = Fraction(str(value))
    else:
        raise ValueError(f"{field_name} must be int, float, Decimal, or Fraction")

    if result < 0:
        raise ValueError(f"{field_name} must be nonnegative")
    return result


def _apply_rounding(value: Fraction, rounding: RoundingMode) -> int:
    """Convert non-negative Fraction to integer using declared RoundingMode."""
    if not isinstance(rounding, RoundingMode):
        raise ValueError(f"invalid rounding mode: {rounding!r}")
    if value < 0:
        raise ValueError("cannot round negative amount")
    if rounding == RoundingMode.FLOOR:
        return math.floor(value)
    if rounding == RoundingMode.CEIL:
        return math.ceil(value)
    # RoundingMode.EXACT
    if value.denominator != 1:
        raise ValueError(f"exact rounding failed: remainder in {value}")
    return int(value.numerator)


@dataclass(frozen=True, slots=True)
class SatsAmount:
    """Integer satoshi ledger quantity (1 BTC = 100,000,000 sats)."""

    sats: int

    def __post_init__(self) -> None:
        if type(self.sats) is not int or self.sats < 0:
            raise ValueError("SatsAmount.sats must be a nonnegative built-in int")

    def to_btc_fraction(self) -> Fraction:
        """Exact BTC rational representation."""
        return Fraction(self.sats, SATS_PER_BTC)

    @classmethod
    def from_btc(
        cls,
        btc: Union[int, float, Decimal, Fraction],
        *,
        rounding: RoundingMode = RoundingMode.EXACT,
    ) -> "SatsAmount":
        frac = _to_nonnegative_fraction(btc, field_name="btc")
        return cls(sats=_apply_rounding(frac * SATS_PER_BTC, rounding))


@dataclass(frozen=True, slots=True)
class UpsAmount:
    """UPS precision quantity stored as exact integer atoms (1 UPS = 1,000,000 atoms).

    Precision atoms are strictly distinct from satoshi balances and reserve valuation.
    """

    atoms: int

    def __post_init__(self) -> None:
        if type(self.atoms) is not int or self.atoms < 0:
            raise ValueError("UpsAmount.atoms must be a nonnegative built-in int")

    @property
    def ups_fraction(self) -> Fraction:
        """Exact UPS quantity as Fraction."""
        return Fraction(self.atoms, UPS_ATOMS_PER_UPS)

    @classmethod
    def from_ups(
        cls,
        ups: Union[int, float, Decimal, Fraction],
        *,
        rounding: RoundingMode = RoundingMode.FLOOR,
    ) -> "UpsAmount":
        frac = _to_nonnegative_fraction(ups, field_name="ups")
        return cls(atoms=_apply_rounding(frac * UPS_ATOMS_PER_UPS, rounding))

    @classmethod
    def from_atoms(cls, atoms: int) -> "UpsAmount":
        return cls(atoms=atoms)


@dataclass(frozen=True, slots=True)
class ValuationQuote:
    """Immutable floating/genesis reserve-to-UPS valuation observation.

    NOTE: ``sats_per_ups == 1_000`` at genesis is a starting-ratio observation only,
    NOT a permanent peg and NOT an unconditional issue or redemption guarantee.
    """

    branch: str
    sats_per_ups: Fraction
    reserve_sats: Fraction
    circulating_ups: Fraction
    genesis_ups_per_btc: Fraction
    context_id: str
    tick: int
    identity_sha256: str
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE
    is_permanent_peg: bool = False
    is_unconditional_redemption: bool = False

    def __post_init__(self) -> None:
        require_canonical_convention(self.unit_convention)
        if self.branch not in ("genesis_notional", "reserve_ratio"):
            raise ValueError(f"invalid ValuationQuote branch: {self.branch!r}")
        if not isinstance(self.sats_per_ups, Fraction) or self.sats_per_ups <= 0:
            raise ValueError("ValuationQuote.sats_per_ups must be a positive Fraction")
        if not isinstance(self.reserve_sats, Fraction) or self.reserve_sats < 0:
            raise ValueError("ValuationQuote.reserve_sats must be a nonnegative Fraction")
        if not isinstance(self.circulating_ups, Fraction) or self.circulating_ups < 0:
            raise ValueError("ValuationQuote.circulating_ups must be a nonnegative Fraction")
        if not isinstance(self.genesis_ups_per_btc, Fraction) or self.genesis_ups_per_btc <= 0:
            raise ValueError("ValuationQuote.genesis_ups_per_btc must be a positive Fraction")
        if self.is_permanent_peg or self.is_unconditional_redemption:
            raise ValueError("ValuationQuote cannot assert a permanent peg or unconditional redemption")

    @property
    def is_genesis_notional(self) -> bool:
        return self.branch == "genesis_notional"

    @property
    def ups_per_btc(self) -> Fraction:
        """Derived UPS per 1 BTC at this quote."""
        return Fraction(SATS_PER_BTC, 1) / self.sats_per_ups


@dataclass(frozen=True, slots=True)
class LegacyMigrationReceipt:
    """Audited explicit conversion receipt from LEGACY_ONE_SAT to WSP26_FLOATING_RESERVE.

    Preserves the original legacy sat-tagged quantity untouched alongside the converted
    WSP_26 UPS valuation under a declared target quote and approved policy reference.
    """

    original_amount: Fraction
    original_unit_convention: UnitConvention
    target_unit_convention: UnitConvention
    conversion_factor_sats_per_ups: Fraction
    preserved_legacy_sats: Fraction
    equivalent_wsp26_ups: Fraction
    equivalent_wsp26_ups_floored: int
    context_id: str
    policy_ref: str
    silently_rescaled: bool = False


def quote_from_btc_reserve(
    reserve: BTCReserve,
    *,
    context_id: str = "simulator.unit_conversion",
    tick: int = 0,
) -> ValuationQuote:
    """Build exact canonical ValuationQuote from BTCReserve via snapshot_simulator_quote.

    BTC USD price marks are intentionally ignored so internal sat/UPS economics stay
    strictly invariant under USD exchange-rate changes.
    """
    snap = snapshot_simulator_quote(reserve, context_id=context_id, tick=tick)
    sats_per_ups = Fraction(snap.sats_per_ups[0], snap.sats_per_ups[1])
    reserve_btc = Fraction(snap.reserve_btc[0], snap.reserve_btc[1])
    circulating_ups = Fraction(snap.circulating_ups[0], snap.circulating_ups[1])
    genesis_ups_per_btc = Fraction(snap.genesis_ups_per_btc[0], snap.genesis_ups_per_btc[1])

    return ValuationQuote(
        branch=snap.branch,
        sats_per_ups=sats_per_ups,
        reserve_sats=reserve_btc * SATS_PER_BTC,
        circulating_ups=circulating_ups,
        genesis_ups_per_btc=genesis_ups_per_btc,
        context_id=snap.context_id,
        tick=snap.tick,
        identity_sha256=snap.identity_sha256,
        unit_convention=UnitConvention.WSP26_FLOATING_RESERVE,
        is_permanent_peg=False,
        is_unconditional_redemption=False,
    )


def _extract_sats_fraction(sats: Union[int, SatsAmount]) -> Fraction:
    if isinstance(sats, SatsAmount):
        return Fraction(sats.sats, 1)
    if type(sats) is not int or sats < 0:
        raise ValueError("sats must be SatsAmount or nonnegative built-in int")
    return Fraction(sats, 1)


def _extract_ups_fraction(ups: Union[int, float, Decimal, Fraction, UpsAmount]) -> Fraction:
    if isinstance(ups, UpsAmount):
        return ups.ups_fraction
    return _to_nonnegative_fraction(ups, field_name="ups")


def _require_quote(quote: ValuationQuote) -> ValuationQuote:
    if not isinstance(quote, ValuationQuote):
        raise ValueError("quote must be a ValuationQuote")
    require_canonical_convention(quote.unit_convention)
    return quote


def sats_to_ups_fraction(
    sats: Union[int, SatsAmount],
    quote: ValuationQuote,
    *,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> Fraction:
    """Convert integer satoshis to exact rational WSP_26 UPS at the given quote."""
    require_canonical_convention(unit_convention)
    _require_quote(quote)
    sats_frac = _extract_sats_fraction(sats)
    return sats_frac / quote.sats_per_ups


def sats_to_ups_at_quote(
    sats: Union[int, SatsAmount],
    quote: ValuationQuote,
    *,
    rounding: RoundingMode = RoundingMode.FLOOR,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> int:
    """Convert integer satoshis to whole integer WSP_26 UPS under declared rounding."""
    exact_ups = sats_to_ups_fraction(sats, quote, unit_convention=unit_convention)
    return _apply_rounding(exact_ups, rounding)


def ups_to_sats_fraction(
    ups: Union[int, float, Decimal, Fraction, UpsAmount],
    quote: ValuationQuote,
    *,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> Fraction:
    """Convert WSP_26 UPS to exact rational satoshis at the given quote."""
    require_canonical_convention(unit_convention)
    _require_quote(quote)
    ups_frac = _extract_ups_fraction(ups)
    return ups_frac * quote.sats_per_ups


def ups_to_sats_at_quote(
    ups: Union[int, float, Decimal, Fraction, UpsAmount],
    quote: ValuationQuote,
    *,
    rounding: RoundingMode = RoundingMode.FLOOR,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> int:
    """Convert WSP_26 UPS to integer satoshis under declared rounding."""
    exact_sats = ups_to_sats_fraction(ups, quote, unit_convention=unit_convention)
    return _apply_rounding(exact_sats, rounding)


def authorized_issuance_capacity(
    reserve_sats: Union[int, SatsAmount],
    scenario_sats_per_ups: Union[int, Decimal, Fraction],
    *,
    rounding: RoundingMode = RoundingMode.FLOOR,
    unit_convention: UnitConvention = UnitConvention.WSP26_FLOATING_RESERVE,
) -> int:
    """Compute conservative scenario issuance capacity C = floor(B / rho).

    Explicitly separates scenario issuance authorization bounds (parameterized by
    conservative rho = scenario_sats_per_ups) from floating reserve/supply valuation
    quotes and actual external settlement.
    """
    require_canonical_convention(unit_convention)
    reserve_frac = _extract_sats_fraction(reserve_sats)
    if type(scenario_sats_per_ups) is float:
        raise ValueError("scenario_sats_per_ups must be exact int, Decimal, or Fraction")
    rho_frac = _to_nonnegative_fraction(scenario_sats_per_ups, field_name="scenario_sats_per_ups")
    if rho_frac <= 0:
        raise ValueError("scenario_sats_per_ups must be positive")
    return _apply_rounding(reserve_frac / rho_frac, rounding)


def migrate_legacy_one_sat_record(
    legacy_ups_amount: Union[int, float, Decimal, Fraction],
    *,
    quote: ValuationQuote,
    policy_ref: str,
    context_id: str = "legacy_one_sat.migration",
) -> LegacyMigrationReceipt:
    """Produce an audited explicit conversion receipt for a LEGACY_ONE_SAT quantity.

    Never silently rescales live balances: preserves original ``1 sat/UPS`` semantics
    alongside the converted WSP_26 UPS figure and policy reference.
    """
    _require_quote(quote)
    if not isinstance(policy_ref, str) or not policy_ref.strip():
        raise ValueError("policy_ref must be a non-empty string")
    if not isinstance(context_id, str) or not context_id.strip():
        raise ValueError("context_id must be a non-empty string")

    orig_frac = _to_nonnegative_fraction(legacy_ups_amount, field_name="legacy_ups_amount")
    preserved_sats = orig_frac * LEGACY_ONE_SAT_PER_UPS
    equivalent_ups = preserved_sats / quote.sats_per_ups
    return LegacyMigrationReceipt(
        original_amount=orig_frac,
        original_unit_convention=UnitConvention.LEGACY_ONE_SAT,
        target_unit_convention=quote.unit_convention,
        conversion_factor_sats_per_ups=quote.sats_per_ups,
        preserved_legacy_sats=preserved_sats,
        equivalent_wsp26_ups=equivalent_ups,
        equivalent_wsp26_ups_floored=math.floor(equivalent_ups),
        context_id=context_id.strip(),
        policy_ref=policy_ref.strip(),
        silently_rescaled=False,
    )
