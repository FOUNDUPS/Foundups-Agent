"""Tests for R05.1 closed economy, R05-AF-01..06 hardening, 1000-seed conservation,
ups_unit_conversion integration, and self-contained OOXML workbook parity.
"""

from __future__ import annotations

import hashlib
import random
from copy import deepcopy
from fractions import Fraction
from pathlib import Path

import pytest

from modules.foundups.simulator.economics.btc_reserve import (
    BTCReserve,
    CryptoRates,
)
from modules.foundups.simulator.economics.r05_closed_economy import (
    CANONICAL_ORIG_WORKBOOK_SHA256,
    FOUNDUP_FI_SUPPLY_CAP,
    HISTORICAL_R05_CANDIDATE_SHA256,
    Budget,
    Ledger,
    admit_scenario_inputs,
    model_case,
    nat,
    resolve_sats_per_ups,
    verify_workbook_sha256,
)
from modules.foundups.simulator.economics.r05_workbook_parity import (
    DEFAULT_R05_BUDGETS,
    DEFAULT_R05_SCENARIOS,
    build_synthetic_r05_workbook,
    mutate_workbook_cell,
    verify_r05_workbook_parity,
)
from modules.foundups.simulator.economics.ups_unit_conversion import (
    GENESIS_SATS_PER_UPS,
    SATS_PER_BTC,
    UnitConvention,
    quote_from_btc_reserve,
)

BUDGETS = list(DEFAULT_R05_BUDGETS)


def funded_ledger() -> Ledger:
    ledger = Ledger(1_000)
    ledger.receive("r", "fill1", "F1", 1_500_000_000)
    ledger.external_cost("c", "F1", 500_000_000)
    ledger.sweep("s", "F1", 1_000_000_000, 1_000_000_000, 0)
    ledger.mint("m", 1_000_000)
    return ledger


# ---------------------------------------------------------------------------
# 1. Core 32+ R05 Closed-Economy Ledger & Scenario Scenarios
# ---------------------------------------------------------------------------


def test_01_backing_inflow() -> None:
    ledger = funded_ledger()
    assert (ledger.reserve, ledger.supply, ledger.headroom) == (1_000_000_000, 1_000_000, 0)
    assert ledger.valid()


def test_02_no_mint_without_backing() -> None:
    with pytest.raises(ValueError):
        Ledger(1_000).mint("m", 1)


def test_03_mint_overcap_rollback() -> None:
    ledger = funded_ledger()
    before = deepcopy(ledger)
    with pytest.raises(ValueError):
        ledger.mint("more", 1)
    assert ledger == before


def test_04_idempotent_replay() -> None:
    ledger = funded_ledger()
    before = deepcopy(ledger)
    assert ledger.receive("r", "fill1", "F1", 1_500_000_000) is False
    assert ledger.mint("m", 1_000_000) is False
    assert ledger == before


def test_05_conflicting_replay_rejected() -> None:
    with pytest.raises(ValueError):
        funded_ledger().receive("r", "fill1", "F1", 2)


def test_06_same_fill_new_event_id_rejected() -> None:
    with pytest.raises(ValueError):
        funded_ledger().receive("new", "fill1", "F1", 1_500_000_000)


def test_07_restricted_escrow_isolated_from_reserve() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "fill", "F1", 5_000, "restricted")
    assert ledger.reserve == 0
    assert ledger.headroom == 0
    assert ledger.restricted_balance("F1", "fill") == 5_000
    assert ledger.refund_due_balance("F1", "fill") == 5_000
    assert ledger.valid()


def test_08_mismatched_restricted_detected_by_audit() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 5_000, "restricted")
    ledger.postings.append(("bad", "sat", "restricted_cash:F1:f", "earned:F1", 1))
    audit = ledger.audit()
    assert audit["restricted_delta"] == 1
    assert audit["restricted_per_key_ok"] is False
    assert ledger.valid() is False


def test_09_refund_targeted_to_venture_and_fill() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 5_000, "restricted")
    assert ledger.refund("x", "F1", "f", 4_000) is True
    assert ledger.restricted_balance("F1", "f") == 1_000
    assert ledger.refund_due_balance("F1", "f") == 1_000
    assert ledger.valid()
    assert ledger.refund("x", "F1", "f", 4_000) is False


def test_10_refund_overdraw_atomic() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 5_000, "restricted")
    before = deepcopy(ledger)
    with pytest.raises(ValueError):
        ledger.refund("x", "F1", "f", 5_001)
    assert ledger == before


def test_11_financing_not_surplus() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 5_000, "financing")
    with pytest.raises(ValueError):
        ledger.sweep("s", "F1", 1, 0, 0)


def test_12_loss_and_buffer_guard() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 10_000)
    ledger.external_cost("c", "F1", 3_000)
    with pytest.raises(ValueError):
        ledger.sweep("s", "F1", 5_001, 7_000, 2_000)
    ledger.sweep("s", "F1", 5_000, 7_000, 2_000)
    assert ledger.bal("sat", "op:F1") == 2_000
    assert ledger.valid()


def test_13_cumulative_profit_cap() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 10_000)
    ledger.sweep("s", "F1", 5_000, 5_000, 0)
    with pytest.raises(ValueError):
        ledger.sweep("s2", "F1", 1, 5_000, 0)


def test_14_no_reserve_payout() -> None:
    with pytest.raises(ValueError):
        funded_ledger().external_cost("cost", "F1", 1)


def test_15_transfer_conserves_supply_and_reserve() -> None:
    ledger = funded_ledger()
    ledger.transfer("t", "hub", "member", 5)
    assert ledger.supply == 1_000_000
    assert ledger.reserve == 1_000_000_000
    assert ledger.valid()
    assert ledger.transfer("t", "hub", "member", 5) is False


def test_16_negative_and_bool_float_rejected() -> None:
    ledger = funded_ledger()
    for fn, args in [
        (ledger.transfer, ("t", "hub", "member", -1)),
        (ledger.transfer, ("t2", "hub", "member", True)),
        (ledger.burn, ("b", "hub", -1)),
        (ledger.mint, ("m2", -1)),
        (ledger.mint, ("m3", 1.5)),
        (ledger.external_cost, ("c2", "F1", -1)),
        (ledger.receive, ("r2", "f2", "F1", -1)),
        (ledger.demurrage, ("d", "member", -1)),
    ]:
        with pytest.raises(ValueError):
            fn(*args)


def test_17_over_100_percent_decay_rejected() -> None:
    ledger = funded_ledger()
    ledger.transfer("t", "hub", "member", 10)
    with pytest.raises(ValueError):
        ledger.demurrage("d", "member", 10_001)


def test_18_decay_and_burn() -> None:
    ledger = funded_ledger()
    ledger.transfer("t", "hub", "member", 100)
    ledger.demurrage("d", "member", 2_000)
    assert ledger.bal("ups", "member") == 80
    ledger.burn("b", "member", 10)
    assert ledger.reserve == 1_000_000_000
    assert ledger.headroom == 10
    assert ledger.supply == 999_990
    assert ledger.valid()


def test_19_mixed_budget() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 100_000)
    assert [b.required for b in BUDGETS] == [16_000, 35_000, 85_000]
    ledger.capitalize("a", BUDGETS[0], 16_000)
    ledger.capitalize("b", BUDGETS[1], 35_000)
    assert ledger.bal("ups", "ice:A") == 16_000
    assert ledger.bal("ups", "ice:B") == 35_000
    assert ledger.supply == 1_000_000
    assert ledger.valid()


def test_20_no_duplicate_child_capitalization() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("a", BUDGETS[0], 16_000)
    with pytest.raises(ValueError):
        ledger.capitalize("a2", BUDGETS[0], 16_000)


def test_21_no_frozen_spend_and_typed_venture_expense() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("a", BUDGETS[0], 16_000)
    for fn, args in [
        (ledger.transfer, ("x", "ice:A", "member", 1)),
        (ledger.demurrage, ("x", "ice:A", 100)),
        (ledger.burn, ("x", "ice:A", 1)),
        (ledger.release, ("x", "A", 1, False)),
    ]:
        with pytest.raises(ValueError):
            fn(*args)
    ledger.release("approved", "A", 100, True)
    # R05-AF-01: generic transfer from venture:A is forbidden; use typed venture_expense
    with pytest.raises(ValueError):
        ledger.transfer("pay", "venture:A", "member", 50)
    ledger.venture_expense("pay_vendor", "A", "supplier", 50)
    assert ledger.bal("ups", "venture:A") == 50
    assert ledger.bal("ups", "supplier") == 50
    assert ledger.ups_cost["A"] == 50
    assert ledger.valid()


def test_22_no_fi_on_funding_alone_and_cap_enforced() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("a", BUDGETS[0], 16_000)
    with pytest.raises(ValueError):
        ledger.issue_fi("fi", "A", 1, 0)
    ledger.issue_fi("fi", "A", 100, 100)
    assert ledger.fi_issued["A"] == 100
    with pytest.raises(ValueError):
        ledger.issue_fi("fi2", "A", 1, 100)
    with pytest.raises(ValueError):
        ledger.issue_fi("fi_over", "A", FOUNDUP_FI_SUPPLY_CAP, FOUNDUP_FI_SUPPLY_CAP + 100)
    assert ledger.valid()


def test_23_bad_budget_rejected() -> None:
    for b in (
        Budget("A", -1, 0, 0, 1, 0, 0),
        Budget("A", 0, 0, 0, 1, 0, 0),
        Budget("A", 1, 1, 1, 0, 1, 1),
    ):
        with pytest.raises(ValueError):
            _ = b.required


def test_24_capital_limit_enforced() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 15_999)
    with pytest.raises(ValueError):
        ledger.capitalize("a", BUDGETS[0], 15_999)


def test_25_price_invariance_1_btc_baseline() -> None:
    out = model_case(0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 100_000, 8_000, BUDGETS)
    assert out["funding"] == [("A", 16_000), ("B", 35_000)]
    assert out["carry"] == 29_000
    assert out["supply"] == 100_000


def test_26_more_btc_more_capacity() -> None:
    a = model_case(0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 8_000, BUDGETS)
    b = model_case(0, 0, 200_000_000, 0, 0, 200_000_000, 1_000, 1_000_000, 8_000, BUDGETS)
    assert b["supply"] > a["supply"]
    assert b["funded"] > a["funded"]


def test_27_random_1000_model_case_conservation() -> None:
    rng = random.Random(20261214)
    for _ in range(1_000):
        rho = rng.choice([1, 777, 1_000, 5_000])
        old = rng.randrange(10_000_000)
        supply = rng.randrange(old // rho + 1)
        open_pool = rng.randrange(supply + 1)
        settled = rng.randrange(100_000_000)
        cost = rng.randrange(150_000_000)
        reinv = rng.randrange(10_001)
        res = model_case(
            old,
            supply,
            settled,
            cost,
            rng.randrange(100_000),
            rng.randrange(100_000_000),
            rho,
            rng.randrange(100_000_000),
            reinv,
            BUDGETS,
            opening_launch_pool_ups=open_pool,
        )
        assert (res["sat_delta"], res["ups_delta"]) == (0, 0)
        assert res["headroom"] >= 0
        assert res["carry"] >= 0
        assert res["pool"] == open_pool + (res["mint"] * reinv // 10_000)


def test_28_retire_frees_capacity_without_btc_out() -> None:
    ledger = funded_ledger()
    ledger.burn("b", "hub", 10)
    ledger.mint("again", 10)
    assert ledger.reserve == 1_000_000_000
    assert ledger.valid()


def test_29_financing_false_cap_rejected() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "F1", 10_000, "financing")
    with pytest.raises(ValueError):
        ledger.sweep("s", "F1", 1, 10_000, 0)


def test_30_internal_ups_earnings_not_new_reserve() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("a", BUDGETS[0], 16_000)
    ledger.release("rel", "A", 1_000, True)
    ledger.transfer("buy", "hub", "customer", 5_000)
    ledger.service("sale", "customer", "A", 500)
    ledger.pay_contributor("cost", "A", "worker", 100)
    ledger.sweep_ups("surplus", "A", 400, 400, 0)
    assert ledger.bal("ups", "venture:A") == 1_000
    assert ledger.supply == 1_000_000
    assert ledger.reserve == 1_000_000_000
    with pytest.raises(ValueError):
        ledger.sweep_ups("seedleak", "A", 1, 1_000, 0)
    assert ledger.service("sale", "customer", "A", 500) is False
    assert ledger.valid()


def test_31_pool_cannot_double_spend() -> None:
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("a", BUDGETS[0], 16_000)
    with pytest.raises(ValueError):
        ledger.capitalize("b", BUDGETS[1], 35_000)
    with pytest.raises(ValueError):
        ledger.transfer("t", "hub", "launch_pool", 100)


def test_32_cross_venture_profit_not_shared_before_sweep() -> None:
    ledger = Ledger(1_000)
    ledger.receive("r", "f", "A", 10_000)
    ledger.receive("r2", "f2", "B", 10_000, "financing")
    with pytest.raises(ValueError):
        ledger.sweep("s", "B", 10_000, 10_000, 0)


def test_33_json_and_sqlite_wal_persistence_roundtrip(tmp_path: Path) -> None:
    ledger = funded_ledger()
    ledger.receive("rest_a", "fa", "A", 2_500, "restricted")
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("cap_a", BUDGETS[0], 16_000)
    ledger.release("rel_a", "A", 1_000, True)
    ledger.transfer("t_cust", "hub", "cust", 5_000)
    ledger.service("srv_a", "cust", "A", 600)
    ledger.venture_expense("exp_a", "A", "vendor", 200)
    ledger.issue_fi("fi_a", "A", 5_000, 5_000)

    json_path = tmp_path / "ledger.json"
    sqlite_path = tmp_path / "ledger.db"
    ledger.save_json(json_path)
    ledger.save_sqlite(sqlite_path)

    loaded_json = Ledger.load_json(json_path)
    loaded_db = Ledger.load_sqlite(sqlite_path)
    assert loaded_json.to_dict() == ledger.to_dict()
    assert loaded_db.to_dict() == ledger.to_dict()
    assert loaded_json.valid() and loaded_db.valid()


# ---------------------------------------------------------------------------
# 2. Explicit R05-AF-01..06 Before/After Regression Suite
# ---------------------------------------------------------------------------


def test_af01_transfer_seed_leak_and_decay_burn_bypass_closed() -> None:
    """R05-AF-01: Generic transfer from venture:<v> blocked; seed never sweeps."""
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("cap_a", BUDGETS[0], 16_000)
    ledger.release("rel_a", "A", 1_000, True)
    ledger.transfer("fund_cust", "hub", "customer", 2_000)

    # Unpatched vulnerability pattern: generic transfer('untracked', 'venture:A', 'supplier', 400)
    # Previously allowed venture:A -> supplier without updating ups_cost, leaking 400 seed UPS.
    with pytest.raises(ValueError):
        ledger.transfer("untracked", "venture:A", "supplier", 400)
    with pytest.raises(ValueError):
        ledger.transfer("untracked_in", "customer", "venture:A", 100)

    # Patched path: typed venture_expense updates ups_exp:A strictly in postings
    ledger.venture_expense("exp_1", "A", "supplier", 400)
    ledger.service("sale_1", "customer", "A", 500)
    # True net = 500 - 400 = 100; attempting to sweep 500 (to leak 400 seed) must FAIL
    with pytest.raises(ValueError):
        ledger.sweep_ups("leak", "A", 500, 500, 0)
    ledger.sweep_ups("ok_sweep", "A", 100, 500, 0)
    assert ledger.bal("ups", "venture:A") == 1_000  # intact released seed capital!

    # Demurrage and burn on venture:<v> also debit ups_exp:<v> so they cannot create phantom net
    ledger.service("sale_2", "customer", "A", 1_000)
    ledger.demurrage("dec_a", "venture:A", 1_000)  # 10% of 2000 = 200
    ledger.burn("burn_a", "venture:A", 100)
    # Remaining net earned on sale_2 is 1000 - 200 - 100 = 700
    with pytest.raises(ValueError):
        ledger.sweep_ups("leak_post_decay", "A", 701, 10_000, 0)
    ledger.sweep_ups("ok_post_decay", "A", 700, 10_000, 0)
    assert ledger.bal("ups", "venture:A") == 1_000
    assert ledger.valid()


def test_af02_strict_integer_and_nonblank_admission_rejects_fractional_and_blank() -> None:
    """R05-AF-02: Fractional floats, blanks, bools, and strings return HOLD."""
    base_args = [0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 8_000]
    assert admit_scenario_inputs(*base_args, budgets=BUDGETS).status == "PASS"

    invalid_variants = [
        ("fractional_settled", 2, 100_000_000.75),
        ("fractional_mint", 7, 99_999.5),
        ("whole_float_rejected", 2, 100_000_000.0),
        ("blank_settled", 2, None),
        ("bool_open", 0, True),
        ("string_cost", 3, "0"),
        ("zero_rho", 6, 0),
        ("reinvest_over_100pct", 8, 10_001),
    ]
    for label, idx, bad_val in invalid_variants:
        mutated = list(base_args)
        mutated[idx] = bad_val
        res = admit_scenario_inputs(*mutated, budgets=BUDGETS)
        assert res.status == "HOLD", f"expected HOLD for {label}, got {res}"
        with pytest.raises(ValueError):
            model_case(*mutated, budgets=BUDGETS)  # type: ignore[arg-type]

    # Over-backed opening_ups
    assert admit_scenario_inputs(
        100_000_000, 100_001, 0, 0, 0, 0, 1_000, 0, 8_000, BUDGETS
    ).status == "HOLD"


def test_af03_fi_double_entry_conservation_catches_rogue_postings() -> None:
    """R05-AF-03: Ledger.audit() and valid() verify fi postings per FoundUp."""
    ledger = funded_ledger()
    ledger.allocate_launch_pool("pool", 16_000)
    ledger.capitalize("cap_a", BUDGETS[0], 16_000)
    ledger.issue_fi("fi_1", "A", 100, 100)
    assert ledger.valid()

    # Attack 1: insider negative-balance unbacked credit (counterexample from §9.8)
    attack1 = deepcopy(ledger)
    attack1.postings.append(("bad_fi", "fi", "treasury:A", "insider:A", 50_000_000))
    audit1 = attack1.audit()
    assert audit1["fi_nonnegative"] is False
    assert attack1.valid() is False

    # Attack 2: unissued bypass exceeding fi_issued and 21M cap
    attack2 = deepcopy(ledger)
    attack2.postings.append(("bad_fi2", "fi", "treasury:A", "unissued:A", 50_000_000))
    audit2 = attack2.audit()
    assert audit2["fi_registry_sync"] is False
    assert attack2.valid() is False

    # Attack 3: unattached cross-account posting breaking per-venture conservation
    attack3 = deepcopy(ledger)
    attack3.postings.append(("bad_fi3", "fi", "treasury:A", "rogue_global", 10))
    assert attack3.audit()["fi_registry_sync"] is False
    assert attack3.valid() is False


def test_af04_restricted_escrow_isolation_and_earned_fill_reversal() -> None:
    """R05-AF-04: Restricted funds isolated by (venture, fill); chargebacks never hit reserve."""
    ledger = Ledger(1_000)
    ledger.receive("ra", "fillA", "A", 5_000, "restricted")
    ledger.receive("rb", "fillB", "B", 1_000, "restricted")

    # Venture B cannot drain Venture A's restricted escrow
    with pytest.raises(ValueError):
        ledger.refund("bad_ref", "B", "fillB", 2_000)
    # Wrong fill under A also rejected
    with pytest.raises(ValueError):
        ledger.refund("wrong_fill", "A", "fillB", 500)

    ledger.refund("ok_ref_b", "B", "fillB", 1_000)
    assert ledger.restricted_balance("A", "fillA") == 5_000
    assert ledger.restricted_balance("B", "fillB") == 0
    assert ledger.valid()

    # Post-settlement earned reversal / chargeback after earned sats swept to permanent reserve
    ledger.receive("ea1", "earnA1", "A", 10_000, "earned")
    ledger.sweep("sw_a", "A", 10_000, 10_000, 0)
    reserve_before = ledger.reserve
    assert reserve_before == 10_000

    # Partial 4_000 reversal creates chargeback_payable:A, NEVER touches permanent reserve
    ledger.reverse_earned_fill("cb1", "earnA1", "A", 4_000)
    assert ledger.reserve == reserve_before
    assert ledger.chargeback_balance("A") == 4_000
    assert ledger.valid()

    # New earned revenue cannot be swept while chargeback_payable:A > 0
    ledger.receive("ea2", "earnA2", "A", 6_000, "earned")
    with pytest.raises(ValueError):
        ledger.sweep("sw_blocked", "A", 1_000, 10_000, 0)

    # Recover chargeback from op:A, then sweep remaining 2_000 realized net surplus cleanly
    ledger.recover_chargeback("rec1", "A", 4_000)
    assert ledger.chargeback_balance("A") == 0
    ledger.sweep("sw_after_rec", "A", 2_000, 20_000, 0)
    assert ledger.reserve == 12_000
    assert ledger.valid()


def test_af05_launch_pool_carry_forward_when_mint_is_zero() -> None:
    """R05-AF-05: Carried opening_launch_pool_ups remains deployable even if mint == 0."""
    out = model_case(
        open_sats=100_000_000,
        opening_ups=100_000,
        settled_sats=0,
        operating_cost_sats=0,
        buffer_sats=0,
        eligible_profit_cap_sats=0,
        sats_per_ups=1_000,
        requested_mint=0,
        reinvest_bps=8_000,
        budgets=BUDGETS,
        opening_launch_pool_ups=29_000,
    )
    assert out["mint"] == 0
    assert out["pool"] == 29_000
    assert out["funding"] == [("A", 16_000)]
    assert out["committed"] == 16_000
    assert out["carry"] == 13_000
    assert out["sat_delta"] == 0
    assert out["ups_delta"] == 0

    # Invalid opening_launch_pool_ups > opening_ups returns HOLD and raises ValueError
    assert admit_scenario_inputs(
        100_000_000,
        100_000,
        0,
        0,
        0,
        0,
        1_000,
        0,
        8_000,
        BUDGETS,
        opening_launch_pool_ups=100_001,
    ).status == "HOLD"
    with pytest.raises(ValueError):
        model_case(
            100_000_000,
            100_000,
            0,
            0,
            0,
            0,
            1_000,
            0,
            8_000,
            BUDGETS,
            opening_launch_pool_ups=100_001,
        )


def test_af06_full_64_char_candidate_sha256_constant_and_helper(tmp_path: Path) -> None:
    """R05-AF-06: Exact 64-hex SHA-256 constant verified; truncated digests fail."""
    assert len(HISTORICAL_R05_CANDIDATE_SHA256) == 64
    assert len(CANONICAL_ORIG_WORKBOOK_SHA256) == 64
    assert HISTORICAL_R05_CANDIDATE_SHA256 == (
        "7e73f2df68bc01141e8be888e9082d94979c85e95509a645043036b4c3b3b1b1"
    )
    dummy = tmp_path / "dummy.xlsx"
    dummy.write_bytes(b"synthetic-bytes")
    digest = hashlib.sha256(b"synthetic-bytes").hexdigest()
    assert verify_workbook_sha256(dummy, digest) == (True, digest)
    assert verify_workbook_sha256(dummy, HISTORICAL_R05_CANDIDATE_SHA256) == (False, digest)
    with pytest.raises(ValueError):
        verify_workbook_sha256(dummy, digest[:63])


# ---------------------------------------------------------------------------
# 3. 200+ Stateful Multi-Venture Conservation Fuzz Matrix
# ---------------------------------------------------------------------------


def test_stateful_200_step_ledger_invariants() -> None:
    rng = random.Random(20261214)
    ledger = Ledger(1_000)
    ventures = ("A", "B")
    members = ("alice", "bob", "vendor")
    budget_map = {"A": BUDGETS[0], "B": BUDGETS[1]}
    seq = 0

    for _ in range(200):
        seq += 1
        op = rng.choice(
            [
                "receive_earned",
                "receive_fin",
                "receive_rest",
                "ext_cost",
                "sweep",
                "mint",
                "alloc_pool",
                "capitalize",
                "release",
                "transfer",
                "service",
                "pay_contrib",
                "expense",
                "sweep_ups",
                "demurrage",
                "burn",
                "issue_fi",
            ]
        )
        v = rng.choice(ventures)
        eid = f"e{seq}"
        try:
            if op == "receive_earned":
                ledger.receive(eid, f"f{seq}", v, rng.randint(1_000, 200_000), "earned")
            elif op == "receive_fin":
                ledger.receive(eid, f"f{seq}", v, rng.randint(1_000, 100_000), "financing")
            elif op == "receive_rest":
                ledger.receive(eid, f"f{seq}", v, rng.randint(1_000, 50_000), "restricted")
            elif op == "ext_cost":
                ledger.external_cost(eid, v, rng.randint(500, 50_000))
            elif op == "sweep":
                ledger.sweep(eid, v, rng.randint(1_000, 100_000), 1_000_000, 0)
            elif op == "mint":
                ledger.mint(eid, rng.randint(1, 50))
            elif op == "alloc_pool":
                ledger.allocate_launch_pool(eid, rng.randint(1, 20_000))
            elif op == "capitalize":
                b = budget_map[v]
                ledger.capitalize(eid, b, b.required)
            elif op == "release":
                ledger.release(eid, v, rng.randint(1, 5_000), True)
            elif op == "transfer":
                ledger.transfer(eid, "hub", rng.choice(members), rng.randint(1, 50))
            elif op == "service":
                ledger.service(eid, rng.choice(members), v, rng.randint(1, 30))
            elif op == "pay_contrib":
                ledger.pay_contributor(eid, v, rng.choice(members), rng.randint(1, 20))
            elif op == "expense":
                ledger.venture_expense(eid, v, "vendor", rng.randint(1, 20))
            elif op == "sweep_ups":
                ledger.sweep_ups(eid, v, rng.randint(1, 20), 10_000, 0)
            elif op == "demurrage":
                ledger.demurrage(eid, rng.choice(members + (f"venture:{v}",)), 500)
            elif op == "burn":
                ledger.burn(eid, rng.choice(members + ("hub",)), rng.randint(1, 10))
            elif op == "issue_fi":
                ledger.issue_fi(eid, v, rng.randint(1, 1_000), 50_000)
        except ValueError:
            pass
        assert ledger.valid()


# ---------------------------------------------------------------------------
# 4. Self-Contained OOXML Workbook Parity + Mutated HOLD Cases (252+ Cells)
# ---------------------------------------------------------------------------


def test_ooxml_workbook_252_cell_parity_and_carry_forward(tmp_path: Path) -> None:
    wb_path = tmp_path / "r05_parity.xlsx"
    build_synthetic_r05_workbook(wb_path)

    report = verify_r05_workbook_parity(wb_path)
    assert report.ok, f"Unexpected parity errors: {report.errors}"
    assert report.scenarios_checked == len(DEFAULT_R05_SCENARIOS) == 14
    assert report.pass_scenarios == 14
    assert report.hold_scenarios == 0
    assert report.numeric_cells_verified == 14 * 18 == 252
    assert report.admission_cells_verified == 14
    assert report.budget_cells_verified == 3


def test_ooxml_workbook_mutated_invalid_inputs_produce_hold_in_both(tmp_path: Path) -> None:
    base_wb = tmp_path / "base.xlsx"
    build_synthetic_r05_workbook(base_wb)

    mutations = [
        ("fractional_settled", "R05 UPS scenarios", "D6", 100_000_000.75),
        ("fractional_mint", "R05 UPS scenarios", "I6", 99_999.5),
        ("blank_settled", "R05 UPS scenarios", "D6", None),
        ("bool_settled", "R05 UPS scenarios", "D6", True),
        ("negative_cost", "R05 UPS scenarios", "E6", -1),
        ("excess_launch_pool", "R05 UPS scenarios", "K19", 100_001),
        ("fractional_budget", "R05 UPS budgets", "B5", 8_000.5),
        ("blank_budget", "R05 UPS budgets", "B5", None),
    ]
    for label, sheet, cell_ref, bad_val in mutations:
        mutated_wb = tmp_path / f"mut_{label}.xlsx"
        mutate_workbook_cell(base_wb, mutated_wb, sheet, cell_ref, bad_val)
        report = verify_r05_workbook_parity(mutated_wb)
        assert report.ok, f"Parity mismatch on {label}: {report.errors}"
        assert report.hold_scenarios >= 1, f"Expected HOLD for {label}"


# ---------------------------------------------------------------------------
# 5. Integration with ups_unit_conversion & BTCReserve
# ---------------------------------------------------------------------------


def test_integration_btc_reserve_quote_and_usd_price_invariance() -> None:
    # Genesis: 1 BTC = 100,000 UPS => 1,000 sats/UPS
    gen_reserve = BTCReserve()
    gen_ledger = Ledger.from_btc_reserve(gen_reserve)
    assert gen_ledger.sats_per_ups == GENESIS_SATS_PER_UPS == 1_000

    # Zero supply valuation quote stays genesis_notional
    q0 = gen_ledger.valuation_quote(tick=0)
    assert q0.branch == "genesis_notional"
    assert q0.sats_per_ups == Fraction(1_000, 1)
    assert q0.is_permanent_peg is False
    assert q0.is_unconditional_redemption is False

    # Floating non-genesis quote from BTCReserve: 2 BTC / 100,000 UPS = 2,000 sats/UPS
    floating_reserve_low_usd = BTCReserve(
        total_btc=2.0,
        total_ups_circulating=100_000.0,
        crypto_rates=CryptoRates(btc_usd_price=50_000.0),
    )
    floating_reserve_high_usd = BTCReserve(
        total_btc=2.0,
        total_ups_circulating=100_000.0,
        crypto_rates=CryptoRates(btc_usd_price=250_000.0),
    )
    l_low = Ledger.from_btc_reserve(floating_reserve_low_usd)
    l_high = Ledger.from_btc_reserve(floating_reserve_high_usd)
    assert l_low.sats_per_ups == l_high.sats_per_ups == 2_000

    # Receive 2 BTC (200,000,000 sats) -> capacity at 2,000 sats/UPS is 100,000 UPS regardless of USD mark
    for ldg in (l_low, l_high):
        ldg.receive("r", "fill_btc", "F1", 2 * SATS_PER_BTC)
        ldg.sweep("s", "F1", 2 * SATS_PER_BTC, 2 * SATS_PER_BTC, 0)
        assert ldg.headroom_via_conversion() == 100_000
        ldg.mint("m", 50_000)
        assert ldg.valuation_quote().branch == "reserve_ratio"
        assert ldg.valuation_quote().sats_per_ups == Fraction(4_000, 1)
    assert l_low.to_dict() == l_high.to_dict()

    # Non-integer floating quote rejected without explicit integer scenario rate
    diluted = BTCReserve(total_btc=1.0, total_ups_circulating=300_000.0)
    with pytest.raises(ValueError):
        Ledger.from_btc_reserve(diluted)

    # Legacy 1 sat = 1 UPS convention strictly rejected everywhere in canonical R05
    with pytest.raises(ValueError):
        Ledger(1_000, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    with pytest.raises(ValueError):
        resolve_sats_per_ups(1, unit_convention=UnitConvention.LEGACY_ONE_SAT)
    assert (
        admit_scenario_inputs(
            0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 8_000, BUDGETS,
            unit_convention=UnitConvention.LEGACY_ONE_SAT,
        ).status
        == "HOLD"
    )
    assert nat(5) == 5
    # Unused quote_from_btc_reserve sanity alignment
    assert quote_from_btc_reserve(floating_reserve_low_usd).sats_per_ups == Fraction(2_000, 1)
