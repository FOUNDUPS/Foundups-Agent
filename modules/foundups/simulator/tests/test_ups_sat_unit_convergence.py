"""Tests for WSP 26 UPS/satoshi unit convergence and cross-module parity."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import pytest

from modules.foundups.agent_market.src.fam_daemon import FAMDaemon
from modules.foundups.simulator.config import SimulatorConfig
from modules.foundups.simulator.economics.btc_reserve import (
    BTCReserve,
    BTCSourceType,
    snapshot_simulator_quote,
)
from modules.foundups.simulator.economics.demurrage import DemurrageEngine
from modules.foundups.simulator.economics.dynamic_fee_taper import (
    TIER_TREASURY_THRESHOLDS,
    get_tier_treasury_ups,
)
from modules.foundups.simulator.economics.ecosystem_revenue import to_wsp26_ups
from modules.foundups.simulator.economics.fee_revenue_tracker import FeeRevenueTracker
from modules.foundups.simulator.economics.smartdao_spawning import (
    DAOTier,
    LEGACY_ONE_SAT_SPAWN_THRESHOLDS,
    LEGACY_ONE_SAT_TIER_THRESHOLDS,
    SPAWN_THRESHOLDS,
    SmartDAOSpawningEngine,
    TIER_THRESHOLDS,
    get_spawn_thresholds,
    get_tier_thresholds,
    tier_treasury_sats,
)
from modules.foundups.simulator.economics.ten_year_projection import (
    calculate_angel_revenue,
    convert_legacy_ups_projection_to_wsp26,
)
from modules.foundups.simulator.economics.ups_unit_conversion import (
    GENESIS_SATS_PER_UPS,
    GENESIS_UPS_PER_BTC,
    LEGACY_ONE_SAT_PER_UPS,
    RoundingMode,
    SATS_PER_BTC,
    SatsAmount,
    UPS_ATOMS_PER_UPS,
    UnitConvention,
    UpsAmount,
    authorized_issuance_capacity,
    migrate_legacy_one_sat_record,
    quote_from_btc_reserve,
    sats_to_ups_at_quote,
    sats_to_ups_fraction,
    ups_to_sats_at_quote,
    ups_to_sats_fraction,
)
from modules.foundups.simulator.mesa_model import FoundUpsModel


def test_genesis_one_btc_equals_100k_ups_and_not_permanent_peg() -> None:
    reserve = BTCReserve()
    quote = quote_from_btc_reserve(reserve, context_id="test.genesis", tick=0)

    assert GENESIS_UPS_PER_BTC == 100_000
    assert GENESIS_SATS_PER_UPS == 1_000
    assert GENESIS_UPS_PER_BTC * GENESIS_SATS_PER_UPS == SATS_PER_BTC
    assert quote.branch == "genesis_notional"
    assert quote.is_genesis_notional is True
    assert quote.is_permanent_peg is False
    assert quote.is_unconditional_redemption is False
    assert quote.sats_per_ups == Fraction(1_000, 1)
    assert quote.ups_per_btc == Fraction(100_000, 1)

    assert sats_to_ups_at_quote(SATS_PER_BTC, quote, rounding=RoundingMode.EXACT) == 100_000
    assert ups_to_sats_at_quote(100_000, quote, rounding=RoundingMode.EXACT) == SATS_PER_BTC
    assert ups_to_sats_at_quote(1, quote, rounding=RoundingMode.EXACT) == 1_000


def test_non_genesis_floating_reserve_ratio_quotes() -> None:
    reserve = BTCReserve(total_btc=2.0, total_ups_circulating=100_000.0)
    quote = quote_from_btc_reserve(reserve, context_id="test.floating", tick=12)

    assert quote.branch == "reserve_ratio"
    assert quote.is_genesis_notional is False
    assert quote.sats_per_ups == Fraction(2_000, 1)
    assert quote.ups_per_btc == Fraction(50_000, 1)
    assert sats_to_ups_at_quote(SATS_PER_BTC, quote, rounding=RoundingMode.EXACT) == 50_000
    assert ups_to_sats_at_quote(1_000, quote, rounding=RoundingMode.EXACT) == 2_000_000

    # Fractional rational quote: 1 BTC backing 300,000 UPS => 333.333... sats/UPS
    diluted = BTCReserve(total_btc=1.0, total_ups_circulating=300_000.0)
    diluted_quote = quote_from_btc_reserve(diluted, context_id="test.diluted", tick=13)
    assert diluted_quote.sats_per_ups == Fraction(1_000, 3)
    assert ups_to_sats_at_quote(3, diluted_quote, rounding=RoundingMode.EXACT) == 1_000
    assert ups_to_sats_at_quote(1, diluted_quote, rounding=RoundingMode.FLOOR) == 333
    assert ups_to_sats_at_quote(1, diluted_quote, rounding=RoundingMode.CEIL) == 334
    with pytest.raises(ValueError):
        ups_to_sats_at_quote(1, diluted_quote, rounding=RoundingMode.EXACT)


def test_fail_closed_on_zero_or_invalid_reserve_supply_and_types() -> None:
    # Outstanding circulating UPS with zero reserve must fail closed.
    unbacked = BTCReserve(total_btc=0.0, total_ups_circulating=10.0)
    with pytest.raises(ValueError):
        quote_from_btc_reserve(unbacked, context_id="test.unbacked", tick=1)

    with pytest.raises(ValueError):
        quote_from_btc_reserve(BTCReserve(genesis_ups_per_btc=0.0), context_id="test.zero_gen", tick=0)

    with pytest.raises(ValueError):
        SatsAmount(-1)
    with pytest.raises(ValueError):
        SatsAmount(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        UpsAmount.from_ups(float("nan"))
    with pytest.raises(ValueError):
        UpsAmount.from_ups(-5)
    with pytest.raises(ValueError):
        authorized_issuance_capacity(100_000, 0)
    with pytest.raises(ValueError):
        authorized_issuance_capacity(100_000, 1000.0)  # type: ignore[arg-type]


def test_legacy_one_sat_rejected_in_canonical_conversion_and_capacity() -> None:
    quote = quote_from_btc_reserve(BTCReserve(), context_id="test.legacy_guard", tick=0)

    with pytest.raises(ValueError):
        sats_to_ups_at_quote(1_000, quote, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    with pytest.raises(ValueError):
        ups_to_sats_at_quote(1, quote, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    with pytest.raises(ValueError):
        authorized_issuance_capacity(100_000_000, 1_000, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    with pytest.raises(ValueError):
        sats_to_ups_fraction(1_000, quote, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    with pytest.raises(ValueError):
        ups_to_sats_fraction(1, quote, unit_convention=UnitConvention.LEGACY_ONE_SAT)

    assert LEGACY_ONE_SAT_PER_UPS == 1
    # Atoms are strictly precision-only (1,000,000 atoms/UPS), never satoshis (1,000 sats/UPS at genesis).
    atoms_one_ups = UpsAmount.from_ups(1)
    assert atoms_one_ups.atoms == UPS_ATOMS_PER_UPS
    assert ups_to_sats_at_quote(atoms_one_ups, quote, rounding=RoundingMode.EXACT) == GENESIS_SATS_PER_UPS


def test_cross_module_quote_agreement_and_zero_1000x_drift(tmp_path) -> None:
    daemon = FAMDaemon(data_dir=tmp_path, heartbeat_interval_sec=60.0, auto_start=False)
    model = FoundUpsModel(
        config=SimulatorConfig(
            num_founder_agents=0,
            num_user_agents=10,
            seed=42,
            agent_action_probability=0.0,
            agent_cooldown_ticks=0,
        ),
        fam_daemon=daemon,
    )

    reserve = model._btc_reserve
    reserve.receive_btc(1.5, BTCSourceType.SUBSCRIPTION, human_id="h0")
    reserve.route_ups_from_treasury(100_000.0)
    # 1.5 BTC / 100,000 UPS = 150,000,000 sats / 100,000 UPS = 1,500 sats/UPS
    raw_snap = snapshot_simulator_quote(reserve, context_id="mesa_model.quote", tick=0)
    model_quote = model._current_unit_quote("mesa_model.quote")
    conv_quote = quote_from_btc_reserve(reserve, context_id="mesa_model.quote", tick=0)

    assert model_quote.sats_per_ups == Fraction(*raw_snap.sats_per_ups) == conv_quote.sats_per_ups == Fraction(1_500, 1)
    assert model_quote.identity_sha256 == raw_snap.identity_sha256 == conv_quote.identity_sha256

    # Verify mesa_model._record_fee_from_trade uses 1,500 sats/UPS (not 1 sat/UPS)
    model._tick = 1
    model._record_fee_from_trade("f_cross", 1_000.0, source_ref="trade_cross")
    # 1,000 UPS * 1,500 sats/UPS = 1,500,000 sats volume => 2% DEX fee = 30,000 sats => 50% F_i = 15,000 sats
    fee_state = model._fee_tracker.get_foundup_state("f_cross")
    assert fee_state is not None
    assert fee_state.total_dex_volume_sats == 1_500_000
    assert fee_state.treasury_sats == 15_000

    # Legacy mode is forbidden in canonical mesa_model fee recording
    with pytest.raises(ValueError):
        model._record_fee_from_trade(
            "f_cross",
            100.0,
            source_ref="bad",
            unit_convention=UnitConvention.LEGACY_ONE_SAT,
        )

    # SmartDAO thresholds & MVP injection agree cleanly without 1,000x drift
    assert TIER_THRESHOLDS[DAOTier.F1_OPO]["treasury_ups"] == 100_000
    assert SPAWN_THRESHOLDS[DAOTier.F1_OPO] == 1_000
    assert SPAWN_THRESHOLDS[DAOTier.F2_GROWTH] == 10_000
    assert LEGACY_ONE_SAT_TIER_THRESHOLDS[DAOTier.F1_OPO]["treasury_ups"] == 100_000_000
    assert LEGACY_ONE_SAT_SPAWN_THRESHOLDS[DAOTier.F1_OPO] == 1_000_000
    assert get_tier_thresholds(UnitConvention.WSP26_FLOATING_RESERVE) is TIER_THRESHOLDS
    assert get_spawn_thresholds(UnitConvention.LEGACY_ONE_SAT) is LEGACY_ONE_SAT_SPAWN_THRESHOLDS

    assert tier_treasury_sats(DAOTier.F1_OPO, quote=conv_quote) == 150_000_000
    assert model._fee_tracker.get_foundup_treasury_ups("f_cross", conv_quote) == Fraction(10, 1)
    assert get_tier_treasury_ups("F1_OPO", quote_from_btc_reserve(BTCReserve(), context_id="gen", tick=0)) == 100_000.0
    assert to_wsp26_ups(TIER_TREASURY_THRESHOLDS["F1_OPO"], quote_from_btc_reserve(BTCReserve(), context_id="gen", tick=0)) == 100_000.0

    # DemurrageEngine & SmartDAOSpawningEngine agree with exact same BTCReserve quote
    demurrage = DemurrageEngine(btc_reserve=reserve)
    assert demurrage.quote_demurrage_sats(10.0) == 15_000

    engine = SmartDAOSpawningEngine(reserve=reserve)
    dao = engine.register_foundup("F_test")
    dao.tier = DAOTier.F1_OPO
    to_ops, to_spawn = engine.process_overflow("F_test", overflow_btc=1.5)
    # At 1,500 sats/UPS: 1.5 BTC = 150,000,000 sats = 100,000 UPS (80K ops / 20K spawn)
    assert to_ops == pytest.approx(80_000.0)
    assert to_spawn == pytest.approx(20_000.0)

    # _estimate_foundup_treasury_ups converts fee_state.treasury_sats (15,000 sats) -> 10 UPS, not 15,000 UPS
    ok, msg, fid = model._fam_bridge.create_foundup(name="MVP Unit Check", owner_id="founder_0", token_symbol="MUC")
    assert ok and fid is not None
    tile = model.state_store.get_state().foundups[fid]
    tile.mvp_treasury_injection_ups = 450.0
    model._record_fee_from_trade(fid, 1_000.0, source_ref="trade_fid")
    # 15,000 sats fee treasury -> 10.0 UPS + 450.0 UPS MVP = 460.0 UPS
    assert model._estimate_foundup_treasury_ups(fid) == pytest.approx(460.0)

    # _process_tide_epoch converts 450.0 UPS -> 450 * 1,500 = 675,000 sats (+ 15,000 fee sats = 690,000 sats)
    # Tide engine then tops up CRITICAL F1 FoundUp (target 100M, floor 5M) by exactly 5,000,000 - 690,000 = 4,310,000 sats
    model._tick = 100
    model._process_tide_epoch()
    tide_state = model._tide_engine.get_foundup_state(fid)
    assert tide_state is not None
    assert tide_state.treasury_sats == 5_000_000
    tide_in_events = [e for e in model.event_bus.get_events_by_type("tide_in", limit=10) if e.foundup_id == fid]
    assert tide_in_events and tide_in_events[-1].payload["amount_sats"] == 5_000_000 - 690_000


def test_btc_usd_price_mark_invariance() -> None:
    reserve_low = BTCReserve(total_btc=2.0, total_ups_circulating=100_000.0)
    reserve_low.btc_usd_price = 50_000.0

    reserve_high = BTCReserve(total_btc=2.0, total_ups_circulating=100_000.0)
    reserve_high.btc_usd_price = 500_000.0

    q_low = quote_from_btc_reserve(reserve_low, context_id="test.mark", tick=5)
    q_high = quote_from_btc_reserve(reserve_high, context_id="test.mark", tick=5)

    assert q_low.sats_per_ups == q_high.sats_per_ups == Fraction(2_000, 1)
    assert q_low.identity_sha256 == q_high.identity_sha256
    assert sats_to_ups_at_quote(SATS_PER_BTC, q_low) == sats_to_ups_at_quote(SATS_PER_BTC, q_high) == 50_000
    assert ups_to_sats_at_quote(1_234, q_low) == ups_to_sats_at_quote(1_234, q_high) == 2_468_000
    assert authorized_issuance_capacity(200_000_000, 5_000) == 40_000

    # ten_year_projection WSP26 UPS lanes (opo_staking_btc & pass_fees_btc) must be USD-mark invariant
    rev_50k = calculate_angel_revenue(
        angels=20,
        opos_this_year=10,
        unit_convention=UnitConvention.WSP26_FLOATING_RESERVE,
        quote=q_low,
        btc_price_usd=50_000,
    )
    rev_500k = calculate_angel_revenue(
        angels=20,
        opos_this_year=10,
        unit_convention=UnitConvention.WSP26_FLOATING_RESERVE,
        quote=q_high,
        btc_price_usd=500_000,
    )
    assert rev_50k["opo_staking_btc"] == rev_500k["opo_staking_btc"]
    assert rev_50k["pass_fees_btc"] == rev_500k["pass_fees_btc"]
    assert rev_50k["opo_staking_btc"] > 0


def test_reserve_inflows_capacity_conservation_and_legacy_migration() -> None:
    reserve = BTCReserve()
    reserve.receive_btc(1.0, BTCSourceType.SUBSCRIPTION, human_id="donor")
    assert reserve.total_btc == pytest.approx(1.0)
    # One-way Hotel California reserve rejects non-positive inflow without reducing reserve
    reserve.receive_btc(-5.0, BTCSourceType.SUBSCRIPTION, human_id="attacker")
    assert reserve.total_btc == pytest.approx(1.0)

    # Conservative scenario issuance capacity C = floor(B / rho), separate from reserve_ratio
    assert authorized_issuance_capacity(SatsAmount(100_000_000), 1_000) == 100_000
    assert authorized_issuance_capacity(SatsAmount(100_000_000), 5_000) == 20_000
    assert authorized_issuance_capacity(SatsAmount(99_999_999), 1_000, rounding=RoundingMode.FLOOR) == 99_999

    # Round-trip conservation under integer multiples
    genesis_q = quote_from_btc_reserve(BTCReserve(), context_id="test.conservation", tick=0)
    for ups_val in (1, 100, 16_000, 100_000):
        sats = ups_to_sats_at_quote(ups_val, genesis_q, rounding=RoundingMode.EXACT)
        assert sats_to_ups_at_quote(sats, genesis_q, rounding=RoundingMode.EXACT) == ups_val

    # Legacy 1 sat = 1 UPS migration produces explicit audited receipt without rescaling original
    receipt = migrate_legacy_one_sat_record(
        100_000_000,
        quote=genesis_q,
        policy_ref="MP-029-SIM-MIGRATION-TEST",
    )
    assert receipt.original_amount == Fraction(100_000_000, 1)
    assert receipt.original_unit_convention == UnitConvention.LEGACY_ONE_SAT
    assert receipt.target_unit_convention == UnitConvention.WSP26_FLOATING_RESERVE
    assert receipt.preserved_legacy_sats == Fraction(100_000_000, 1)
    assert receipt.equivalent_wsp26_ups == Fraction(100_000, 1)
    assert receipt.equivalent_wsp26_ups_floored == 100_000
    assert receipt.silently_rescaled is False

    proj_receipt = convert_legacy_ups_projection_to_wsp26(50_000, quote=genesis_q)
    assert proj_receipt.equivalent_wsp26_ups == Fraction(50, 1)

    with pytest.raises(ValueError):
        migrate_legacy_one_sat_record(1_000, quote=genesis_q, policy_ref="")
