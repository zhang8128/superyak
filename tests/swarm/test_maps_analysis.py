"""The registered analysis (pre-registration 2026-12-02-maps-glue: "Per run, and the primary", "Claims tested",
"Exclusions"), written and tested before any run on seeds 6000 to 6019. Every row here is made up; none is data."""
from __future__ import annotations

import copy
import math
import random

import pytest

from swarm import independence
from swarm.maps import analysis as an
from swarm.ports import PortError

FIVE = ("chain", "sync", "A1", "A2", "A4")


def row(seed, agents, noise, *, sync=0.01, chain=0.02, a1=0.015, a2=0.012, a4=0.011, evaluated=40, raised=None):
    errors = None if raised else {"chain": chain, "sync": sync, "A1": a1, "A2": a2, "A4": a4}
    return {"seed": seed, "agents": agents, "noise": noise, "evaluated": evaluated, "errors": errors,
            "raised": raised}


def grid(**overrides):
    return [row(seed, agents, noise, **overrides) for seed in an.SEEDS for agents in an.AGENTS for noise in an.NOISES]


def replace(rows, seed, agents, noise, **changes):
    out = copy.deepcopy(rows)
    for r in out:
        if (r["seed"], r["agents"], r["noise"]) == (seed, agents, noise):
            r.update(changes)
    return out


def test_the_grid_and_bootstrap_are_the_registered_ones():
    assert list(an.SEEDS) == list(range(6000, 6020))
    assert an.AGENTS == (50, 150, 450) and an.NOISES == (1e-4, 1e-3, 1e-2)
    assert an.COMPARED == {"claim 1": "chain", "claim 2": "A1", "claim 3": "A2", "claim 5": "A4"}
    assert (an.RESAMPLES, an.BOOT_SEED, an.ALPHA, an.INTERVALS) == (10_000, 0, 0.05, 42)
    assert (an.MIN_EVALUATED, an.MIN_KEPT) == (10, 18)


def test_the_corrected_interval_is_the_sorted_means_entries_5_and_9994():
    ordered = list(range(an.RESAMPLES))
    low, high = an.corrected_quantiles()
    assert independence.quantile(ordered, low) == 5 and independence.quantile(ordered, high) == 9994


def test_a_full_grid_registers_42_intervals():
    report = an.analyze(grid())
    cells = sum(len(cell["claims"]) for cell in report["cells"].values())
    bands = sum(len(band["claims"]) for band in report["bands"].values())
    assert (cells, bands, cells + bands) == (36, 6, 42)


def test_a_paired_log_ratio_is_above_0_when_sync_is_better():
    report = an.analyze(grid(sync=0.01, chain=0.02))
    claim = report["cells"][(50, 1e-3)]["claims"]["claim 1"]
    assert claim["mean"] == pytest.approx(math.log(2))
    assert claim["verdict"] == "holds"


def test_a_claim_fails_when_the_plain_fit_is_better_and_ties_when_the_interval_crosses_0():
    report = an.analyze(grid(sync=0.02, chain=0.01))
    assert report["cells"][(150, 1e-2)]["claims"]["claim 1"]["verdict"] == "fails"
    rows = grid()
    for r in rows:  # chain better in half the runs and worse in the other half, by the same factor
        r["errors"]["chain"] = r["errors"]["sync"] * (2 if r["seed"] % 2 else 0.5)
    assert an.analyze(rows)["cells"][(150, 1e-2)]["claims"]["claim 1"]["verdict"] == "ties"


def test_each_cells_intervals_come_from_one_shared_draw_of_random_0_as_in_independence():
    rng = random.Random(5)
    rows = grid()
    for r in rows:
        for fit in FIVE:
            r["errors"][fit] = rng.uniform(0.005, 0.05)
    report = an.analyze(rows)
    cell = [r for r in rows if (r["agents"], r["noise"]) == (450, 1e-4)]
    d = {name: [math.log(r["errors"][fit] / r["errors"]["sync"]) for r in cell] for name, fit in an.COMPARED.items()}
    means = independence.resample_means(d, an.RESAMPLES, an.BOOT_SEED)
    low, high = an.corrected_quantiles()
    for name in an.COMPARED:
        got = report["cells"][(450, 1e-4)]["claims"][name]
        assert got["ci95"] == [independence.quantile(means[name], 0.025), independence.quantile(means[name], 0.975)]
        assert got["ci_corrected"] == [independence.quantile(means[name], low),
                                       independence.quantile(means[name], high)]


def test_claim_4_pairs_by_seed_across_agent_counts():
    rows = grid()
    for r in rows:  # sync halves from 50 to 450 agents; the chain doesn't move
        r["errors"]["sync"] = {50: 0.02, 150: 0.015, 450: 0.01}[r["agents"]]
        r["errors"]["chain"] = 0.03
    band = an.analyze(rows)["bands"][1e-3]["claims"]
    assert band["4a"]["mean"] == pytest.approx(math.log(2)) and band["4a"]["verdict"] == "holds"
    assert band["4b"]["mean"] == pytest.approx(math.log(2)) and band["4b"]["verdict"] == "holds"


def test_a_seed_whose_50_agent_world_placed_fewer_than_10_is_excluded_everywhere():
    rows = grid()
    for r in rows:
        if r["seed"] == 6003:
            r["evaluated"] = 9
    report = an.analyze(rows)
    assert all(cell["n"] == 19 for cell in report["cells"].values())
    assert all(band["n"] == 19 for band in report["bands"].values())
    assert [(e["seed"], e["noise"], e["agents"]) for e in report["exclusions"]] == [(6003, "all", "all")]


def test_a_seed_where_a_fit_raised_is_excluded_at_that_noise_for_all_agent_counts():
    rows = replace(grid(), 6007, 450, 1e-2, errors=None, raised={"fit": "A2", "reason": "singular system"})
    report = an.analyze(rows)
    assert [report["cells"][(agents, 1e-2)]["n"] for agents in an.AGENTS] == [19, 19, 19]
    assert [report["cells"][(agents, 1e-3)]["n"] for agents in an.AGENTS] == [20, 20, 20]
    assert report["bands"][1e-2]["n"] == 19 and report["bands"][1e-4]["n"] == 20
    [e] = report["exclusions"]
    assert (e["seed"], e["noise"], e["agents"], e["fit"], e["reason"]) == (6007, 1e-2, 450, "A2", "singular system")


def test_a_cell_with_fewer_than_18_kept_runs_is_incomplete_not_decided():
    rows = grid()
    for seed in (6000, 6001, 6002):
        rows = replace(rows, seed, 50, 1e-4, errors=None, raised={"fit": "sync", "reason": "made up"})
    report = an.analyze(rows)
    cell = report["cells"][(150, 1e-4)]
    assert cell["n"] == 17 and cell["status"] == "incomplete"
    assert all(claim["verdict"] == "incomplete" for claim in cell["claims"].values())
    assert report["bands"][1e-4]["status"] == "incomplete"
    assert report["cells"][(150, 1e-3)]["status"] == "complete"


def test_each_fits_geometric_mean_per_cell_is_reported():
    rows = grid()
    for r in rows:
        r["errors"]["sync"] = 0.01 if r["seed"] % 2 else 0.04
    geo = an.analyze(rows)["cells"][(50, 1e-2)]["geomean"]
    assert geo["sync"] == pytest.approx(0.02) and geo["chain"] == pytest.approx(0.02)


@pytest.mark.parametrize("bad", [0.0, -0.01, math.nan, math.inf, -math.inf, "0.01", None, True, 10**400])
def test_an_error_that_is_not_a_positive_finite_number_is_refused(bad):
    rows = grid()
    rows[5]["errors"]["A1"] = bad
    with pytest.raises(PortError, match="A1"):
        an.analyze(rows)


@pytest.mark.parametrize("field, value", [("seed", 5999), ("seed", 6020), ("agents", 100), ("noise", 3e-2),
                                          ("evaluated", -1), ("evaluated", 1.5), ("seed", True), ("noise", "1e-3")])
def test_a_row_outside_the_grid_is_refused(field, value):
    rows = grid()
    rows[0][field] = value
    with pytest.raises(PortError, match=f"row 0: {field}"):  # the row's own refusal, not the run it leaves missing
        an.analyze(rows)


def test_a_missing_or_repeated_run_is_refused():
    rows = grid()
    with pytest.raises(PortError, match="missing"):
        an.analyze(rows[1:])
    with pytest.raises(PortError, match="twice"):
        an.analyze(rows + [copy.deepcopy(rows[0])])


def test_a_row_must_have_all_five_errors_or_say_what_raised():
    rows = grid()
    del rows[3]["errors"]["A4"]
    with pytest.raises(PortError, match="A4"):
        an.analyze(rows)
    rows = replace(grid(), 6001, 50, 1e-3, raised={"fit": "nope", "reason": "x"}, errors=None)
    with pytest.raises(PortError, match="fit"):
        an.analyze(rows)
    rows = replace(grid(), 6001, 50, 1e-3, raised={"fit": "sync", "reason": "x" * 10_000}, errors=None)
    with pytest.raises(PortError, match="reason"):
        an.analyze(rows)
    with pytest.raises(PortError):
        an.analyze("not rows")
    with pytest.raises(PortError):
        an.analyze([grid()[0], "not a row"])


def test_a_row_cannot_evaluate_more_agents_than_it_has_or_hold_an_unknown_fit():
    with pytest.raises(PortError, match="evaluated"):
        an.analyze(replace(grid(), 6002, 50, 1e-4, evaluated=51))
    rows = grid()
    rows[2]["errors"]["A9"] = 0.01
    with pytest.raises(PortError, match="A9"):
        an.analyze(rows)
    rows = grid()
    rows[2]["errors"]["A3"] = 0.01  # the registered secondary fit is allowed
    an.analyze(rows)


def test_a_row_whose_fit_raised_holds_no_errors():
    rows = replace(grid(), 6001, 50, 1e-3, raised={"fit": "sync", "reason": "x"})
    with pytest.raises(PortError, match="raised"):
        an.analyze(rows)


def test_the_three_50_agent_rows_of_a_seed_must_agree_on_placement():
    with pytest.raises(PortError, match="seed 6004"):
        an.analyze(replace(grid(), 6004, 50, 1e-2, evaluated=39))


@pytest.mark.parametrize("agents, noise", [(150, 1e-4), (450, 1e-2), (150, 1e-3)])
def test_a_seed_evaluates_the_same_agents_at_every_agent_count(agents, noise):
    """The registration: "The same anchor and the same evaluated agents are used at 150 and 450 agents." A driver that
    evaluated each world's own placed agents would change what Claim 4 compares (Rio Grande, c0d21b8a)."""
    with pytest.raises(PortError, match="seed 6004"):
        an.analyze(replace(grid(), 6004, agents, noise, evaluated=41))


def test_a_driver_that_evaluates_every_agent_of_each_world_is_refused():
    rows = grid()  # Rio Grande's case: 48 placed at 50 agents, then all of their own at 150 and 450
    for r in rows:
        r["evaluated"] = {50: 48, 150: 150, 450: 450}[r["agents"]]
    with pytest.raises(PortError, match="same evaluated agents"):
        an.analyze(rows)


def test_a_row_with_an_extra_field_is_refused():
    rows = grid()
    rows[0]["note"] = "x"
    with pytest.raises(PortError, match="exactly"):
        an.analyze(rows)


@pytest.mark.parametrize("raised", [{"fit": "sync"}, {"fit": "sync", "reason": "x", "more": 1}, "sync", ["sync", "x"]])
def test_a_raised_field_that_is_not_fit_and_reason_is_refused(raised):
    with pytest.raises(PortError, match="raised must be"):
        an.analyze(replace(grid(), 6001, 50, 1e-3, errors=None, raised=raised))


def test_a_reason_may_hold_256_characters_and_no_more():
    an.analyze(replace(grid(), 6001, 50, 1e-3, errors=None, raised={"fit": "sync", "reason": "x" * 256}))
    for reason in ("x" * 257, ""):
        with pytest.raises(PortError, match="reason"):
            an.analyze(replace(grid(), 6001, 50, 1e-3, errors=None, raised={"fit": "sync", "reason": reason}))


@pytest.mark.parametrize("interval, verdict", [([0.0, 1.0], "ties"), ([1e-300, 1.0], "holds"), ([-1.0, 0.0], "ties"),
                                               ([-1.0, -1e-300], "fails"), ([-1.0, 1.0], "ties")])
def test_a_verdict_needs_the_corrected_interval_strictly_above_or_below_0(interval, verdict):
    assert an._verdict(interval) == verdict


def test_claim_4b_subtracts_the_chains_fall():
    rows = grid()
    for r in rows:  # sync and the chain both halve from 50 to 450 agents: sync falls no more than the chain
        r["errors"]["sync"] = {50: 0.02, 150: 0.015, 450: 0.01}[r["agents"]]
        r["errors"]["chain"] = {50: 0.04, 150: 0.03, 450: 0.02}[r["agents"]]
    band = an.analyze(rows)["bands"][1e-2]["claims"]
    assert band["4a"]["verdict"] == "holds"
    assert band["4b"]["mean"] == pytest.approx(0, abs=1e-12) and band["4b"]["verdict"] == "ties"
    for r in rows:  # the chain falls four times, sync twice
        r["errors"]["chain"] = {50: 0.08, 150: 0.04, 450: 0.02}[r["agents"]]
    band = an.analyze(rows)["bands"][1e-2]["claims"]
    assert band["4b"]["mean"] == pytest.approx(-math.log(2)) and band["4b"]["verdict"] == "fails"


def test_a_raise_on_a_seed_already_out_for_placement_is_still_reported():
    rows = grid()
    for r in rows:
        if r["seed"] == 6003:
            r["evaluated"] = 9
    rows = replace(rows, 6003, 150, 1e-2, errors=None, raised={"fit": "A1", "reason": "made up"})
    report = an.analyze(rows)
    assert [(e["seed"], e["noise"], e["agents"], e["fit"]) for e in report["exclusions"]] == [
        (6003, "all", "all", None), (6003, 1e-2, 150, "A1")]
    assert report["cells"][(150, 1e-2)]["n"] == 19


def test_each_cell_reports_its_kept_runs_evaluated_counts_by_seed():
    rows = grid()
    for r in rows:
        r["evaluated"] = 30 + r["seed"] - 6000
    rows = replace(rows, 6002, 150, 1e-3, errors=None, raised={"fit": "A4", "reason": "made up"})
    cell = an.analyze(rows)["cells"][(450, 1e-3)]
    assert cell["evaluated"] == {seed: 30 + seed - 6000 for seed in an.SEEDS if seed != 6002}


HOSTILE = [10**5000, -10**5000, "\ud800", "", [], {}, None, math.nan, -math.inf, 1e308, True, 6000.0, [6000]]


@pytest.mark.parametrize("field", ["seed", "agents", "noise", "evaluated"])
@pytest.mark.parametrize("value", HOSTILE, ids=[f"v{i}" for i in range(len(HOSTILE))])
def test_a_hostile_value_in_a_row_field_is_a_port_error(field, value):
    rows = grid()
    rows[7][field] = value  # 6000.0 equals row 7's seed but is a float, so it is refused too
    with pytest.raises(PortError, match=f"row 7: {field}"):
        an.analyze(rows)


@pytest.mark.parametrize("value", HOSTILE, ids=[f"v{i}" for i in range(len(HOSTILE))])
def test_a_hostile_raised_fit_reason_or_error_key_is_a_port_error(value):
    with pytest.raises(PortError, match="raised fit"):
        an.analyze(replace(grid(), 6001, 50, 1e-3, errors=None, raised={"fit": value, "reason": "x"}))
    with pytest.raises(PortError, match="raised reason"):
        an.analyze(replace(grid(), 6001, 50, 1e-3, errors=None, raised={"fit": "sync", "reason": value}))
    rows = grid()
    try:
        rows[4]["errors"][value] = 0.01
    except TypeError:  # an unhashable value can't be a key, so it can't reach the rows
        return
    with pytest.raises(PortError, match="not a fit of the grid"):
        an.analyze(rows)
