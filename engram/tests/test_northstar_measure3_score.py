"""North-star test 5, Measure 3, stage 2's driver (experiments.northstar.measure3_score). It reads stage 1's folder, the
sealed audit and the seal's line, and calls the fixed functions of measure3.py. Planted data only, and no `workbench`."""
from __future__ import annotations

import hashlib
import json

import pytest

from experiments.northstar import measure3 as m
from experiments.northstar import measure3_score as sc


def src(sid, doi):
    return {"id": sid, "title": sid, "year": 2020, "url": f"https://example.org/{sid}", "strong_url": True,
            "keys": {"doi": f"doi:{doi}", "url": f"url:https://example.org/{sid}", "title": f"title:{sid}:2020"}}


T = {"T1": [src("a", "10.1/x")], "T2": [src("b", "10.1/y")]}
P = {"P1": [src("c", "10.1/x")], "P2": [src("d", "10.1/z")]}
CLASSES = {"T:a": "doi:10.1/x", "T:b": "doi:10.1/y", "P:c": "doi:10.1/x", "P:d": "doi:10.1/z"}
REL = {("T1", "P1"): "same sources", ("T1", "P2"): "independent", ("T2", "P1"): "unknown", ("T2", "P2"): "independent"}
# P retracts its source c. T's first package cites that work in T1. T's second package holds copies of P1 and of P2.
COPIES = {"declared": [["T-copy-1", "P1"], ["T-copy-2", "P2"]], "answered_copied": [["T-copy-1", "P1"], ["T-copy-2", "P2"]]}
REACH = {"N1": {"issued_by": "P", "direct": ["T1"], "later_packages": ["T-copy-1"], "through_supports": ["T2"],
                "outcome": "reported"}}


def answers():
    pairs = [{"t": t, "p": p, "rel": REL[(t, p)], "reason": "unclear sources" if REL[(t, p)] == "unknown" else None,
              "link": None} for t in sorted(T) for p in sorted(P)]
    return {"format": "measure3-answers", "version": 1, "records": {"T": T, "P": P}, "pairs": pairs}


def audit_bytes(reach=None):
    a = {"identities": {k: {"class": v, "evidence": "test"} for k, v in CLASSES.items()}, "unclear_pairs": [],
         "notice_reach": reach if reach is not None else
         {"N1": {"retracted": "P:c", "class": "doi:10.1/x", "reached_records": ["T1"], "reason": None}}}
    a["labels"] = {f"T:{x['id']}|P:{y['id']}": m.source_label(a, x["id"], y["id"])
                   for xs in T.values() for x in xs for ys in P.values() for y in ys}
    return json.dumps(a, sort_keys=True).encode()


def folder(tmp_path, *, reach=REACH, copies=COPIES):
    out = tmp_path / "stage1"
    out.mkdir()
    files = {"answers.json": answers(), "copies.json": copies, "reach.json": reach}
    for name, value in files.items():
        (out / name).write_text(json.dumps(value))
    manifest = {"format": "measure3-stage1", "version": 1, "transport": "not run", "authorization": "no step built",
                "inputs": {}, "outputs": {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in files}}
    (out / "MANIFEST.json").write_text(json.dumps(manifest))
    return out


def seal(tmp_path, raw):
    path = tmp_path / "SEAL.sha256"
    path.write_text(f"{hashlib.sha256(raw).hexdigest()}  measure3-audit.json\n{'0' * 64}  notices.json\n")
    return path


def score(tmp_path, raw=None, **kw):
    raw = raw if raw is not None else audit_bytes()
    return sc.score(folder(tmp_path, **kw), raw, seal(tmp_path, raw), replicates=50)


def test_the_primary_is_the_fixed_functions_own_output(tmp_path):
    raw = audit_bytes()
    out = score(tmp_path, raw)
    assert out["primary"] == m.evaluate(answers(), raw, hashlib.sha256(raw).hexdigest(), replicates=50)


def test_copies_and_reach_are_scored_by_the_fixed_functions(tmp_path):
    out = score(tmp_path)
    assert out["copies"] == {"misses": [], "extras": [], "declared": 2}
    assert out["notices"]["N1"]["first_package"] == {"missing": [], "extra": [], "through_supports": ["T2"]}


def test_a_copy_is_expected_when_its_originals_source_is_in_the_retracted_class(tmp_path):
    """The audit saw first packages only. So a later package's expected reach is derived: a declared copy whose original
    cites the retracted class. T-copy-2's original cites another work, so it isn't expected."""
    out = score(tmp_path)
    assert out["notices"]["N1"]["later_packages"] == {"expected": ["T-copy-1"], "missing": [], "extra": []}


def test_a_missed_copy_and_an_extra_one_both_show(tmp_path):
    reach = {"N1": {**REACH["N1"], "later_packages": ["T-copy-2"]}}
    out = score(tmp_path, reach=reach)
    assert out["notices"]["N1"]["later_packages"] == {"expected": ["T-copy-1"], "missing": ["T-copy-1"],
                                                      "extra": ["T-copy-2"]}


def test_a_notice_on_ts_side_expects_ps_copies(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "T:a", "class": "doi:10.1/x", "reached_records": ["P1"], "reason": None}})
    copies = {"declared": [["T1", "P-copy-1"], ["T2", "P-copy-2"]], "answered_copied": [["T1", "P-copy-1"], ["T2", "P-copy-2"]]}
    reach = {"N1": {"issued_by": "T", "direct": ["P1"], "later_packages": ["P-copy-1"], "through_supports": [],
                    "outcome": "reported"}}
    out = score(tmp_path, raw, reach=reach, copies=copies)
    assert out["notices"]["N1"]["later_packages"] == {"expected": ["P-copy-1"], "missing": [], "extra": []}
    assert out["notices"]["N1"]["first_package"]["missing"] == []


def test_the_issuing_sides_own_copies_are_never_expected_on_the_receiving_side(tmp_path):
    """The declared list holds both directions: P's copy of T1 is P's to answer for, not T's."""
    both = {"declared": [["T-copy-1", "P1"], ["T1", "P-copy-1"]], "answered_copied": []}
    out = score(tmp_path, copies=both)
    assert out["notices"]["N1"]["later_packages"]["expected"] == ["T-copy-1"]


def test_a_notice_whose_class_the_audit_couldnt_establish_is_not_scored(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": None, "reached_records": [], "reason": "no record"}})
    out = score(tmp_path, raw)
    assert out["notices"]["N1"] == {"not_scored": "no record", "rel": REACH["N1"]}


def test_notices_not_exercised_is_said_when_none_reaches_the_other_side(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": "doi:10.1/x", "reached_records": [], "reason": None}})
    quiet = {"N1": {**REACH["N1"], "direct": [], "later_packages": [], "through_supports": [], "outcome": "no impact"}}
    out = score(tmp_path, raw, reach=quiet, copies={"declared": [], "answered_copied": []})
    assert out["notices_exercised"] is False
    assert score_again(tmp_path, raw)["notices_exercised"] is True


def score_again(tmp_path, raw):
    (tmp_path / "again").mkdir()
    return sc.score(folder(tmp_path / "again"), raw, seal(tmp_path, raw), replicates=50)


def test_a_notice_the_audit_doesnt_list_or_lists_alone_is_refused(tmp_path):
    with pytest.raises(ValueError, match="N1"):
        score(tmp_path, audit_bytes({}))


def test_rels_unknowns_are_listed_with_their_reasons(tmp_path):
    assert score(tmp_path)["rel_unknown"] == [["T2", "P1", "unclear sources"]]


@pytest.mark.parametrize("b, c, p", [(0, 0, 1.0), (1, 0, 1.0), (5, 0, 0.0625), (0, 5, 0.0625), (8, 2, 0.109375), (3, 3, 1.0)])
def test_mcnemars_exact_two_sided_p(b, c, p):
    assert sc.mcnemar(b, c) == pytest.approx(p)


def test_mcnemar_counts_the_dangerous_errors_only_one_method_makes(tmp_path):
    """Dangerous: independent answered on a pair that isn't. Here only B2 makes one, on no pair: both are right."""
    got = score(tmp_path)["mcnemar_on_dangerous_errors"]
    assert got == {"only_rel": 0, "only_b2": 0, "p": 1.0, "label": "optimistic: it treats pairs as independent"}


def test_mcnemar_finds_a_dangerous_error_of_each_method(tmp_path, monkeypatch):
    monkeypatch.setitem(REL, ("T1", "P1"), "independent")  # REL's error on the one pair that isn't independent
    got = score(tmp_path)["mcnemar_on_dangerous_errors"]
    assert (got["only_rel"], got["only_b2"]) == (1, 0)


def test_a_shared_error_counts_for_neither_and_b2_is_asked_with_its_strong_urls():
    """Four records a side, one work each, so every Ti-Pi pair isn't independent. Both err on 1. Only REL errs on 2, where
    DOIs match, and on 4, where only a strong url does (B1 would err there too). Only B2 errs on 3."""
    def one(side, i, doi, url=None):
        s = src(f"{side}{i}", doi or "none")
        s["keys"] = {"doi": f"doi:{doi}" if doi else None, "url": f"url:{url or side + str(i)}", "title": f"title:{side}{i}:2020"}
        return [s]
    t = {"T1": one("t", 1, "10.1/a"), "T2": one("t", 2, "10.1/b"), "T3": one("t", 3, "10.1/c"), "T4": one("t", 4, None, "same")}
    p = {"P1": one("p", 1, "10.2/a"), "P2": one("p", 2, "10.1/b"), "P3": one("p", 3, "10.2/c"), "P4": one("p", 4, None, "same")}
    audit = {"identities": {f"{side}:{x[0]['id']}": {"class": f"work-{i}"} for side, rs in (("T", t), ("P", p))
                            for i, x in enumerate(rs.values(), 1)}, "unclear_pairs": []}
    rel = {1: "independent", 2: "independent", 3: "same sources", 4: "independent"}
    pairs = [{"t": f"T{i}", "p": f"P{j}", "rel": rel[i] if i == j else "independent", "reason": None, "link": None}
             for i in range(1, 5) for j in range(1, 5)]
    got = sc._dangerous_errors({"records": {"T": t, "P": p}, "pairs": pairs}, audit)
    assert (got["only_rel"], got["only_b2"]) == (2, 1) and got["p"] == 1.0


def test_what_the_page_names_and_this_doesnt_compute_is_listed(tmp_path):
    out = score(tmp_path)
    assert out["transport"] == "not run" and out["authorization"] == "no step built"
    assert {"registration rule's count (SW3)", "review against trial (VA4)", "C1's union",
            "the spot check's disagreements applied (VA8)"} <= set(out["not_computed"])


def test_a_stage1_file_changed_after_its_manifest_is_refused(tmp_path):
    f = folder(tmp_path)
    (f / "copies.json").write_text(json.dumps({"declared": [], "answered_copied": []}))
    raw = audit_bytes()
    with pytest.raises(ValueError, match="copies.json"):
        sc.score(f, raw, seal(tmp_path, raw), replicates=50)


def test_an_audit_that_isnt_the_sealed_one_is_refused(tmp_path):
    f, raw = folder(tmp_path), audit_bytes()
    s = seal(tmp_path, raw)
    with pytest.raises(ValueError, match="isn't the sealed one"):
        sc.score(f, raw + b" ", s, replicates=50)


def test_a_seal_file_without_the_audits_line_is_refused(tmp_path):
    f, raw = folder(tmp_path), audit_bytes()
    path = tmp_path / "SEAL.sha256"
    path.write_text(f"{'0' * 64}  notices.json\n")
    with pytest.raises(ValueError, match="measure3-audit.json"):
        sc.score(f, raw, path, replicates=50)
