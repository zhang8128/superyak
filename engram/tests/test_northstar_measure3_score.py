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
    reverse = [{k: r[k] for k in ("t", "p", "rel", "reason")} for r in answers()["pairs"]]
    files = {"answers.json": answers(), "copies.json": copies, "reverse.json": reverse, "reach.json": reach}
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
    """The planted stage 1 declares its own number of copies, and the real run's 6 is the default."""
    raw = raw if raw is not None else audit_bytes()
    declared = len(kw.get("copies", COPIES)["declared"])
    return sc.score(folder(tmp_path, **kw), raw, seal(tmp_path, raw), replicates=50, copies=declared)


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
    assert out["notices"]["N1"]["whole_set"] == {"expected": ["T-copy-1", "T1"], "missing": [], "extra": []}
    assert "Rio Grande's rule" in out["notices_rule"]


def test_a_copy_counts_when_any_of_its_originals_sources_is_in_the_class(tmp_path, monkeypatch):
    monkeypatch.setitem(P, "P1", [src("c", "10.1/x"), src("d", "10.1/z")])
    raw = audit_bytes({"N1": {"retracted": "P:d", "class": "doi:10.1/z", "reached_records": [], "reason": None}})
    reach = {"N1": {**REACH["N1"], "direct": [], "later_packages": ["T-copy-1", "T-copy-2"], "through_supports": []}}
    out = score(tmp_path, raw, reach=reach)
    assert out["notices"]["N1"]["later_packages"] == {"expected": ["T-copy-1", "T-copy-2"], "missing": [], "extra": []}


def test_a_missed_copy_and_an_extra_one_both_show(tmp_path):
    reach = {"N1": {**REACH["N1"], "later_packages": ["T-copy-2"]}}
    out = score(tmp_path, reach=reach)
    assert out["notices"]["N1"]["later_packages"] == {"expected": ["T-copy-1"], "missing": ["T-copy-1"],
                                                      "extra": ["T-copy-2"]}
    assert out["notices"]["N1"]["whole_set"] == {"expected": ["T-copy-1", "T1"], "missing": ["T-copy-1"],
                                                 "extra": ["T-copy-2"]}


def test_no_later_package_record_goes_to_the_audits_own_comparison(tmp_path):
    assert score(tmp_path)["notices"]["N1"]["first_package"] == {"missing": [], "extra": [], "through_supports": ["T2"]}


def test_a_total_miss_is_a_miss_and_never_an_idle_notice(tmp_path):
    quiet = {"N1": {**REACH["N1"], "direct": [], "later_packages": [], "through_supports": [], "outcome": "no impact"}}
    out = score(tmp_path, reach=quiet)
    assert out["notices_exercised"] is True
    assert out["notices"]["N1"]["whole_set"]["missing"] == ["T-copy-1", "T1"]


def test_a_reach_through_supports_alone_still_exercises_the_notice(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": "doi:10.1/x", "reached_records": [], "reason": None}})
    only = {"N1": {**REACH["N1"], "direct": [], "later_packages": []}}
    out = score(tmp_path, raw, reach=only, copies={"declared": [], "answered_copied": []})
    assert out["notices_exercised"] is True


def test_the_class_comes_from_the_identity_and_a_disagreement_is_shown(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": "10.1/x", "reached_records": ["T1"], "reason": None}})
    got = score(tmp_path, raw)["notices"]["N1"]
    assert got["later_packages"] == {"expected": ["T-copy-1"], "missing": [], "extra": []}
    assert got["class_disagreement"] == {"notice_reach": "10.1/x", "identity_used": "doi:10.1/x"}


def test_agreeing_classes_show_no_disagreement(tmp_path):
    assert "class_disagreement" not in score(tmp_path)["notices"]["N1"]


def test_a_retracted_source_on_the_other_side_than_its_issuer_is_refused(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "T:a", "class": "doi:10.1/x", "reached_records": ["T1"], "reason": None}})
    with pytest.raises(ValueError, match="N1 was issued by P"):
        score(tmp_path, raw)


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


def test_a_notice_whose_class_the_audit_couldnt_establish_is_not_scored(tmp_path, monkeypatch):
    """Its list of reached records is empty by design then, so a hit of REL's would be counted as an error."""
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": None, "reached_records": [], "reason": "no record"}})
    got = score(tmp_path, raw)["notices"]["N1"]
    assert got == {"not_scored": "no record", "rel": REACH["N1"],
                   "class_disagreement": {"notice_reach": None, "identity_used": "doi:10.1/x"}}
    monkeypatch.setitem(CLASSES, "P:c", None)
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": None, "reached_records": [], "reason": None}})
    (tmp_path / "b").mkdir()
    got = score(tmp_path / "b", raw)["notices"]["N1"]
    assert got == {"not_scored": "the retracted source's identity has no class", "rel": REACH["N1"]}
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": "doi:10.1/x", "reached_records": ["T1"], "reason": None}})
    (tmp_path / "c").mkdir()
    got = score(tmp_path / "c", raw)["notices"]["N1"]
    assert got["not_scored"] == "the retracted source's identity has no class" and "class_disagreement" in got


def test_notices_not_exercised_is_said_only_when_nothing_was_to_be_reached(tmp_path):
    raw = audit_bytes({"N1": {"retracted": "P:c", "class": "doi:10.1/x", "reached_records": [], "reason": None}})
    quiet = {"N1": {**REACH["N1"], "direct": [], "later_packages": [], "through_supports": [], "outcome": "no impact"}}
    assert score(tmp_path, raw, reach=quiet, copies={"declared": [], "answered_copied": []})["notices_exercised"] is False


def test_a_notice_the_audit_doesnt_list_or_lists_alone_is_refused(tmp_path):
    with pytest.raises(ValueError, match="N1"):
        score(tmp_path, audit_bytes({}))
    (tmp_path / "b").mkdir()
    with pytest.raises(ValueError, match="N1"):
        score(tmp_path / "b", reach={})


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


def test_an_undecided_pair_is_no_dangerous_error():
    audit = {"identities": {"T:a": {"class": None}, "P:c": {"class": "x"}}, "unclear_pairs": []}
    one = {"records": {"T": {"T1": [src("a", "10.1/x")]}, "P": {"P1": [src("c", "10.1/z")]}},
           "pairs": [{"t": "T1", "p": "P1", "rel": "independent", "reason": None, "link": None}]}
    one["records"]["P"]["P1"] = [src("c", "10.1/x")]  # B2 matches the DOI, so counting this pair would blame REL alone
    assert sc._dangerous_errors(one, audit)["only_rel"] == sc._dangerous_errors(one, audit)["only_b2"] == 0


def test_the_recovery_pair_is_found_whichever_side_cites_which(tmp_path, monkeypatch):
    monkeypatch.setitem(T, "T1", [src("a", "10.1101/2020.07.15.20151852")])
    monkeypatch.setitem(P, "P1", [src("c", "10.1056/nejmoa2022926")])
    got = score(tmp_path)["recovery_pair"]
    assert got == [{"t": "T1", "p": "P1", "sources": ["a", "c"], "rel": "same sources", "audit_label": "SAME",
                    "B1": "independent", "B2": "independent", "B3": "independent"}]
    monkeypatch.setitem(T, "T1", [src("a", "10.1056/nejmoa2022926")])
    monkeypatch.setitem(P, "P1", [src("c", "10.1101/2020.07.15.20151852")])
    (tmp_path / "b").mkdir()
    assert len(score(tmp_path / "b")["recovery_pair"]) == 1
    monkeypatch.setitem(P, "P1", [src("c", "10.1056/nejmoa2022926")])  # both cite the NEJM version: not the known pair
    (tmp_path / "c").mkdir()
    assert score(tmp_path / "c")["recovery_pair"] == []


def test_the_recovery_pair_is_empty_when_no_pair_cites_it(tmp_path):
    assert score(tmp_path)["recovery_pair"] == []


def test_item_3_is_reported_in_both_directions_and_a_difference_shows(tmp_path):
    out = score(tmp_path)["item3"]
    assert out["T over P"]["counts"] == {"same sources": 1, "independent": 2, "unknown": 1} == out["P over T"]["counts"]
    assert out["T over P"]["unknown"] == [["T2", "P1", "unclear sources"]]
    assert out["T over P"]["not_independent"] == [["T1", "P1", "same sources"]]
    assert out["differ"] == [] and out["copied_pairs"] == COPIES["answered_copied"]


def test_a_different_answer_in_the_second_direction_is_listed():
    rows = answers()["pairs"]
    turned = [{**r, "rel": "overlapping"} if (r["t"], r["p"]) == ("T1", "P1") else r for r in rows]
    got = sc._directions({"answers": answers(), "reverse": turned, "copies": COPIES})
    assert got["differ"] == [["T1", "P1", "same sources", "overlapping"]]
    assert got["P over T"]["counts"] == {"overlapping": 1, "independent": 2, "unknown": 1}
    assert got["P over T"]["not_independent"] == [["T1", "P1", "overlapping"]]


def test_the_default_is_the_pages_6_copies_and_a_missing_second_package_is_refused(tmp_path):
    raw = audit_bytes()
    with pytest.raises(ValueError, match="2 declared copies, not 6"):
        sc.score(folder(tmp_path), raw, seal(tmp_path, raw), replicates=50)


def test_the_default_bootstrap_is_the_pages_ten_thousand():
    import inspect
    assert inspect.signature(sc.score).parameters["replicates"].default == m.REPLICATES == 10_000


def test_sides_or_packages_mixed_up_are_refused_in_words(tmp_path):
    f, raw = folder(tmp_path), audit_bytes()
    stage = json.loads((f / "answers.json").read_text())
    stage["records"]["T"]["T1"][0]["id"] = "c"  # P's source id, under T
    (f / "answers.json").write_text(json.dumps(stage))
    manifest = json.loads((f / "MANIFEST.json").read_text())
    manifest["outputs"]["answers.json"] = hashlib.sha256((f / "answers.json").read_bytes()).hexdigest()
    (f / "MANIFEST.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="T:c; are the sides or the packages mixed up"):
        sc.score(f, raw, seal(tmp_path, raw), replicates=50, copies=2)


def test_the_result_names_its_audit_and_stage_1_files_and_warns(tmp_path):
    raw = audit_bytes()
    out = score(tmp_path, raw)
    assert out["audit_sha256"] == hashlib.sha256(raw).hexdigest()
    assert set(out["stage1_outputs"]) == {"answers.json", "copies.json", "reverse.json", "reach.json"}
    assert "not for a public repository" in out["private"] and out["replicates"] == 50


def command(tmp_path, out):
    raw = audit_bytes()
    (tmp_path / "audit.json").write_bytes(raw)
    return ["--stage1", str(folder(tmp_path)), "--audit", str(tmp_path / "audit.json"),
            "--seal", str(seal(tmp_path, raw)), "--out", str(out), "--expect-copies", "2"]


def test_the_command_writes_one_file_and_never_overwrites(tmp_path, monkeypatch):
    monkeypatch.setattr(sc.m, "REPLICATES", 50)
    out = tmp_path / "results.json"
    args = command(tmp_path, out)
    sc.main(args)
    assert json.loads(out.read_text())["copies"]["declared"] == 2
    before = out.read_bytes()
    with pytest.raises(FileExistsError):
        sc.main(args)
    assert out.read_bytes() == before


def test_the_command_refuses_an_output_inside_a_git_checkout(tmp_path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    with pytest.raises(ValueError, match="inside the git checkout"):
        sc.main(command(tmp_path, tmp_path / "repo" / "results.json"))
    assert [x.name for x in (tmp_path / "repo").iterdir()] == [".git"]


def test_what_the_page_names_and_this_doesnt_compute_is_listed(tmp_path):
    out = score(tmp_path)
    assert out["transport"] == "not run" and out["authorization"] == "no step built"
    assert {"registration rule's count (SW3)", "review against trial (VA4)", "C1's union",
            "the spot check's disagreements applied (VA8)", "comparison with Tardis's run (V4)"} <= set(out["not_computed"])


@pytest.mark.parametrize("name", ["answers.json", "copies.json", "reverse.json", "reach.json"])
def test_a_stage1_file_changed_after_its_manifest_is_refused(tmp_path, name):
    f, raw = folder(tmp_path), audit_bytes()
    (f / name).write_bytes((f / name).read_bytes() + b" ")
    with pytest.raises(ValueError, match=name):
        sc.score(f, raw, seal(tmp_path, raw), replicates=50, copies=2)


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
