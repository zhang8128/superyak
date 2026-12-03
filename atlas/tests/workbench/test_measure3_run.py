"""North-star test 5, Measure 3, the stage-1 driver (workbench.measure3_run). It calls the fixed functions of
measure3_answers.py over both packages of each side and every notice, and writes what stage 2 reads. Planted stores only."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ATLAS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ATLAS))
from tests.fixtures.claim_crossing import make_fixtures  # noqa: E402
from workbench import measure3_run as run  # noqa: E402
from workbench.measure3_answers import answers, copy_answers  # noqa: E402
from workbench.sourced import publish_sourced  # noqa: E402

FIXTURES = Path(make_fixtures.__file__).resolve().parent


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def notices(*ids):
    held = load("notices")
    return {i: held[i] for i in ids}


def sides():
    """T is the planted Tardis store. P is the planted Pi store and its corrected record, two packages of one issuer."""
    return [load("tardis")], [load("pi"), load("pi-corrected")]


def test_the_primary_pairs_come_from_the_first_packages_and_the_copies_from_all():
    t, p = sides()
    out = run.stage1(t, p, {"T": {}, "P": {}})
    assert out["answers"] == answers(t[0], p[0])
    assert out["copies"] == copy_answers(t, p)
    assert out["reach"] == {}


def test_a_notices_reach_is_read_on_the_other_side_and_splits_first_packages_from_later_ones():
    t, p = sides()
    out = run.stage1(t, p, {"T": {}, "P": notices("N1")}, also_held=[load("third")])
    assert out["reach"]["N1"] == {"issued_by": "P", "direct": ["T-lean-copy-a"], "later_packages": [],
                                  "through_supports": ["T-lean-a"], "outcome": "reported"}


def test_a_record_only_a_later_package_holds_is_split_from_the_firsts():
    """The audit saw first packages only, so a hit in a later one is never mixed into what it is scored against."""
    assert run.split({"b", "a", "copy"}, {"a", "b", "c"}) == (["a", "b"], ["copy"])
    assert run.split(set(), {"a"}) == ([], [])


def second_package(original_digest):
    """A second planted Tardis package: the Pi's P-lean-a copied twice, as Measure 3's second packages hold the other
    side's records, and two records of its own. T2-rekeyed is a copy whose source is keyed another way, so only its chain
    reaches it. T2-direct is no copy but cites the retracted work, so only the store's match reaches it, and it supports
    T2-rekeyed. T2-own rests on another source."""
    def source(i, doi, title):
        return {"id": i, "title": title, "url": f"https://doi.org/{doi}", "year": 2024, "citation": ""}

    def item(i, source_id):
        return {"id": i, "kind": "claim", "title": i, "summary": "A fictional result.", "context": {}, "facets": {},
                "status": "source_reported", "reviewed_by": "", "reviewed_at": "",
                "evidence": [{"source_id": source_id, "locator": "p1", "note": ""}]}
    bundle = {"schema_version": 1, "title": "Second",
              "relations": [{"id": "T2-rel", "subject": "T2-direct", "predicate": "supports", "object": "T2-rekeyed",
                             "context": {}, "evidence": [], "rationale": "", "reviewed_at": "", "reviewed_by": "",
                             "status": "proposed"}],
              "sources": [source("t2-a", "10.5555/superyak-fixture-lean-a-a", "Lean source A a"),
                          source("t2-c", "10.5555/superyak-fixture-keyed-another-way", "Keyed another way"),
                          source("t2-b", "10.5555/superyak-fixture-second-own", "A second package's own source")],
              "items": [item("T2-copy", "t2-a"), item("T2-own", "t2-b"), item("T2-rekeyed", "t2-c"),
                        item("T2-direct", "t2-a")]}
    own = load("tardis")
    return publish_sourced(bundle, {
        "issuer": own["descriptor"]["issuer"], "name": "Tardis, second", "issued_at": "2026-11-22T00:00:00Z",
        "origin": own["snapshot"]["payload"]["model"]["origin"], "context": own["snapshot"]["payload"]["context"],
        "item_ids": ["T2-copy", "T2-direct", "T2-own", "T2-rekeyed"],
        "copied_from": {"T2-copy": [original_digest], "T2-rekeyed": [original_digest]},
        "lineage": [own["snapshot"]["digest"]]})


def test_a_reached_copy_in_a_second_package_is_listed_apart_and_its_other_record_is_not_reached():
    t, p = sides()
    original = next(c for c in p[0]["claims"] if c["payload"]["sentence"]["record_id"] == "P-lean-a")
    out = run.stage1([t[0], second_package(original["digest"])], p, {"T": {}, "P": notices("N1")},
                     also_held=[load("third")])
    assert out["reach"]["N1"] == {"issued_by": "P", "direct": ["T-lean-copy-a"], "later_packages": ["T2-copy", "T2-direct", "T2-rekeyed"],
                                  "through_supports": ["T-lean-a"], "outcome": "reported"}
    assert ["T2-copy", "P-lean-a"] in out["copies"]["declared"]


def test_a_notice_from_the_receiving_side_itself_is_refused():
    t, p = sides()
    with pytest.raises(ValueError, match="N1 was issued by"):
        run.stage1(t, p, {"T": notices("N1"), "P": {}}, also_held=[load("third")])


def test_a_sides_outcome_is_the_strongest_of_its_packages():
    assert run.strongest({"no impact", "reported"}) == "reported"
    assert run.strongest({"no impact", "unclear"}) == "unclear"
    assert run.strongest({"no impact"}) == "no impact"


def test_two_notices_of_one_name_are_refused(monkeypatch):
    """Each side names its own notices, so the two sides could use one id."""
    t, p = sides()
    monkeypatch.setattr(run, "_reach", lambda *a: {})
    with pytest.raises(ValueError, match="Two notices are named N1"):
        run.stage1(t, p, {"T": {"N1": {"issuer": t[0]["descriptor"]["issuer"]}}, "P": notices("N1")})


def test_another_held_publication_is_checked_too():
    t, p = sides()
    bad = load("third")
    bad["snapshot"]["payload"]["model"]["items"][0]["title"] = "changed after sealing"
    with pytest.raises(ValueError):
        run.stage1(t, p, {"T": {}, "P": {}}, also_held=[bad])


def test_packages_of_two_issuers_on_one_side_are_refused():
    t, p = sides()
    with pytest.raises(ValueError, match="one issuer"):
        run.stage1([t[0], p[0]], p, {"T": {}, "P": {}})


def write(folder, **files):
    folder.mkdir()
    out = {}
    for name, value in files.items():
        (folder / f"{name}.json").write_text(json.dumps(value))
        out[name] = str(folder / f"{name}.json")
    return out


def args(f, out):
    return ["--t", f["T1"], "--p", f["P1"], f["P2"], "--t-notices", f["TN"], "--p-notices", f["PN"],
            "--also-held", f["third"], "--out", str(out)]


def files(tmp_path, **changed):
    t, p = sides()
    base = {"T1": t[0], "P1": p[0], "P2": p[1], "TN": {}, "PN": notices("N1"), "third": load("third")}
    return write(tmp_path / "in", **{**base, **changed})


def test_the_command_writes_three_files_and_a_manifest_of_inputs_and_outputs(tmp_path):
    f = files(tmp_path)
    run.main(args(f, tmp_path / "out"))
    written = sorted(x.name for x in (tmp_path / "out").iterdir())
    assert written == ["MANIFEST.json", "answers.json", "copies.json", "reach.json"]
    manifest = json.loads((tmp_path / "out" / "MANIFEST.json").read_text())
    for name in ("answers.json", "copies.json", "reach.json"):
        assert manifest["outputs"][name] == hashlib.sha256((tmp_path / "out" / name).read_bytes()).hexdigest()
    assert manifest["inputs"] == {Path(f[k]).name: hashlib.sha256(Path(f[k]).read_bytes()).hexdigest() for k in f}
    assert manifest["transport"] == "not run" and manifest["authorization"] == "no step built"


def test_the_files_are_sorted_json_so_another_machines_run_can_be_compared_byte_for_byte(tmp_path):
    run.main(args(files(tmp_path), tmp_path / "out"))
    for name in ("MANIFEST.json", "answers.json", "copies.json", "reach.json"):
        raw = (tmp_path / "out" / name).read_text()
        assert raw == json.dumps(json.loads(raw), indent=1, sort_keys=True) + "\n"


def test_two_input_files_of_one_name_are_refused(tmp_path):
    f = files(tmp_path)
    (tmp_path / "other").mkdir()
    twin = tmp_path / "other" / "T1.json"
    twin.write_bytes(Path(f["P2"]).read_bytes())
    with pytest.raises(ValueError, match="share a name"):
        run.main(args({**f, "P2": str(twin)}, tmp_path / "out"))
    assert not (tmp_path / "out").exists()


def test_two_runs_write_the_same_bytes(tmp_path):
    f = files(tmp_path)
    for name in ("a", "b"):
        run.main(args(f, tmp_path / name))
    for name in ("MANIFEST.json", "answers.json", "copies.json", "reach.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_an_existing_output_folder_is_refused_and_left_alone(tmp_path):
    f = files(tmp_path)
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "keep.txt").write_text("mine")
    with pytest.raises(FileExistsError):
        run.main(args(f, tmp_path / "out"))
    assert [x.name for x in (tmp_path / "out").iterdir()] == ["keep.txt"]


def test_a_package_that_fails_its_own_check_stops_the_run_before_anything_is_written(tmp_path):
    bad = load("pi-corrected")
    bad["snapshot"]["payload"]["model"]["items"][0]["title"] = "changed after sealing"
    f = files(tmp_path, P2=bad)
    with pytest.raises(ValueError):
        run.main(args(f, tmp_path / "out"))
    assert not (tmp_path / "out").exists()
