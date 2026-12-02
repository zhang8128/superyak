"""Reading a finished grid folder into the registered analysis, written out as strict JSON (pre-registration
2026-12-02-maps-glue). swarm.maps.analysis is frozen (13ce9b9e, before data) and is called unchanged; this module only
reads the folder, refuses one the analysis must not read, and writes the result. Every row here is made up; none is
data.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from swarm.maps import analysis as an
from swarm.maps import drive, report
from swarm.ports import PortError

ROOT = Path(__file__).resolve().parents[2]
CLEAN = {"commit": "c" * 40, "dirty": False}


def row(seed, agents, noise, *, evaluated=40, raised=None):
    # Every made-up error moves with noise, and sync's fall with agents does too, so each cell and each band of
    # claim 4 differs: a mix-up of noise levels or agent counts in as_json can't pass (Rio Grande's survivor, eb1bef47).
    sync = 0.01 * (1 + 30 * noise) * (50 / agents) ** (0.5 + 10 * noise)
    errors = None if raised else {"chain": (0.02 + seed * 1e-6) * (1 + 60 * noise), "sync": sync,
                                  "A1": 0.015 * (1 + 20 * noise), "A2": 0.012 - agents * 1e-7, "A4": 0.011}
    return {"seed": seed, "agents": agents, "noise": noise, "evaluated": evaluated, "errors": errors,
            "raised": raised}


def rows():
    return [row(seed, agents, noise) for seed in an.SEEDS for agents in an.AGENTS for noise in an.NOISES]


def finished(tmp_path, grid_rows=None, **stamp_changes):
    folder = tmp_path / "grid"
    folder.mkdir()
    stamp = {"registered": drive.REGISTERED, "seeds": list(an.SEEDS), "agents": list(an.AGENTS),
             "noises": list(an.NOISES), "limit_mb": 2048, "timeout": None, **CLEAN, **stamp_changes}
    (folder / "run.json").write_text(json.dumps(stamp))
    (folder / "rows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in (rows() if grid_rows is None
                                                                               else grid_rows)))
    return folder


@pytest.fixture
def clean(monkeypatch):
    monkeypatch.setattr(report, "code", lambda: dict(CLEAN))


def test_the_written_analysis_is_the_frozen_analysis_of_the_rows(tmp_path, clean):
    out = tmp_path / "analysis"
    written = report.write(finished(tmp_path), out)
    on_disk = json.loads((out / "analysis.json").read_text(),
                         parse_constant=lambda c: pytest.fail(f"{c} in strict JSON"))
    assert on_disk == written
    assert written["analysis"] == report.as_json(an.analyze(rows()))
    assert written["grid"]["commit"] == CLEAN["commit"] and written["code"] == CLEAN
    assert written["registered"] == drive.REGISTERED


def test_as_json_keeps_every_cell_and_band_in_the_registered_order():
    result = an.analyze(rows())
    j = report.as_json(result)
    assert [(c["agents"], c["noise"]) for c in j["cells"]] == [(a, n) for a in an.AGENTS for n in an.NOISES]
    for c in j["cells"]:
        cell = result["cells"][(c["agents"], c["noise"])]
        assert c["claims"] == cell["claims"] and c["geomean"] == cell["geomean"] and c["n"] == cell["n"]
        assert c["evaluated"] == {str(s): v for s, v in cell["evaluated"].items()}
    assert [b["noise"] for b in j["bands"]] == list(an.NOISES)
    assert len({json.dumps(b["claims"], sort_keys=True) for b in j["bands"]}) == 3  # control: the bands differ
    assert len({json.dumps(c["claims"], sort_keys=True) for c in j["cells"]}) == 9  # and so do the cells
    assert all(b["claims"] == result["bands"][b["noise"]]["claims"] for b in j["bands"])
    assert j["exclusions"] == result["exclusions"]
    assert sum(len(c["claims"]) for c in j["cells"]) + sum(len(b["claims"]) for b in j["bands"]) == an.INTERVALS
    assert json.loads(json.dumps(j, allow_nan=False)) == j


def test_exclusions_travel_with_their_reasons(tmp_path, clean):
    grid_rows = [row(s, a, n, raised={"fit": "A2", "reason": "PortError: no tree"}) if (s, a, n) == (6003, 450, 1e-2)
                 else row(s, a, n) for s, a, n in ((r["seed"], r["agents"], r["noise"]) for r in rows())]
    written = report.write(finished(tmp_path, grid_rows), tmp_path / "analysis")
    assert written["analysis"]["exclusions"] == [{"seed": 6003, "noise": 1e-2, "agents": 450, "fit": "A2",
                                                  "reason": "PortError: no tree"}]
    assert [c["n"] for c in written["analysis"]["cells"] if c["noise"] == 1e-2] == [19, 19, 19]


def test_a_stopped_grid_is_refused_with_its_log(tmp_path, clean):
    folder = finished(tmp_path, rows()[:100])
    (folder / "stopped.log").write_text("MemoryError: Unable to allocate 9.00 GiB\n")
    with pytest.raises(PortError, match="stopped.*MemoryError: Unable to allocate 9.00 GiB"):
        report.write(folder, tmp_path / "analysis")
    assert not (tmp_path / "analysis").exists()


def test_an_empty_stopped_log_still_means_the_grid_stopped(tmp_path, clean):
    folder = finished(tmp_path)
    (folder / "stopped.log").write_text("")
    with pytest.raises(PortError, match="stopped"):
        report.write(folder, tmp_path / "analysis")


@pytest.mark.parametrize("change, said", [
    ({"registered": "another.md"}, "registered"),
    ({"dirty": True}, "uncommitted"),
    ({"seeds": list(range(9100, 9120))}, "seeds"),
    ({"agents": [50, 150]}, "agents"),
    ({"noises": [1e-3]}, "noises"),
    ({"measures": "swarm.maps.secondary"}, "secondary"),
])
def test_a_folder_that_is_not_the_registered_grid_is_refused(tmp_path, clean, change, said):
    with pytest.raises(PortError, match=said):
        report.write(finished(tmp_path, **change), tmp_path / "analysis")
    assert not (tmp_path / "analysis").exists()


def test_a_missing_run_is_refused_by_the_analysis_itself(tmp_path, clean):
    with pytest.raises(PortError, match="missing"):
        report.write(finished(tmp_path, rows()[1:]), tmp_path / "analysis")


def test_a_folder_with_no_stamp_or_no_rows_is_refused(tmp_path, clean):
    folder = finished(tmp_path)
    (folder / "rows.jsonl").unlink()
    with pytest.raises(PortError, match="rows.jsonl"):
        report.write(folder, tmp_path / "analysis")
    (folder / "run.json").unlink()
    with pytest.raises(PortError, match="run.json"):
        report.write(folder, tmp_path / "analysis")


def test_a_row_that_is_not_strict_json_is_refused(tmp_path, clean):
    folder = finished(tmp_path)
    text = (folder / "rows.jsonl").read_text().replace('"sync": 0.01', '"sync": NaN', 1)
    (folder / "rows.jsonl").write_text(text)
    with pytest.raises(PortError, match="line 1.*NaN"):
        report.write(folder, tmp_path / "analysis")


def test_uncommitted_analysis_code_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "code", lambda: {"commit": "abc", "dirty": True})
    with pytest.raises(PortError, match="uncommitted"):
        report.write(finished(tmp_path), tmp_path / "analysis")
    assert not (tmp_path / "analysis").exists()


def test_an_existing_output_folder_is_refused(tmp_path, clean):
    (tmp_path / "analysis").mkdir()
    with pytest.raises(PortError, match="already exists"):
        report.write(finished(tmp_path), tmp_path / "analysis")


def test_the_command_line(tmp_path, clean, capsys):
    folder = finished(tmp_path)
    assert report.main(["--grid", str(folder), "--out-dir", str(tmp_path / "a")]) == 0
    assert (tmp_path / "a" / "analysis.json").exists() and "analysis.json" in capsys.readouterr().out
    (folder / "stopped.log").write_text("")
    done = subprocess.run([sys.executable, "-m", "swarm.maps.report", "--grid", str(folder), "--out-dir",
                           str(tmp_path / "b")], cwd=ROOT, capture_output=True, text=True, timeout=120,
                          env={"PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    assert done.returncode == 1 and "stopped" in done.stderr and not (tmp_path / "b").exists()


@pytest.mark.parametrize("text", ["{", "[]", '"grid"', '{"registered": NaN}', "", "\ud800".encode("utf-8",
                                                                                                     "surrogatepass")])
def test_a_stamp_that_is_not_a_strict_json_object_is_refused(tmp_path, clean, text):
    folder = finished(tmp_path)
    if isinstance(text, bytes):
        (folder / "run.json").write_bytes(text)
    else:
        (folder / "run.json").write_text(text)
    with pytest.raises(PortError, match="run.json"):
        report.write(folder, tmp_path / "analysis")


def test_rows_that_are_not_utf_8_are_refused(tmp_path, clean):
    folder = finished(tmp_path)
    (folder / "rows.jsonl").write_bytes(b'{"seed": \xff}\n')
    with pytest.raises(PortError, match="rows.jsonl"):
        report.write(folder, tmp_path / "analysis")


@pytest.mark.parametrize("change", [{"registered": "x" * 100_000}, {"dirty": True, "commit": "x" * 100_000},
                                    {"measures": "x" * 100_000}, {"seeds": list(range(100_000))}])
def test_a_huge_value_in_the_stamp_is_refused_in_a_short_message(tmp_path, clean, change):
    with pytest.raises(PortError) as refused:
        report.write(finished(tmp_path, **change), tmp_path / "analysis")
    assert len(str(refused.value)) < 1_000


def test_a_nan_in_the_analysis_is_never_written(tmp_path, clean, monkeypatch):
    real = an.analyze

    def analyze(rows):
        result = real(rows)
        result["cells"][(50, 1e-4)]["claims"]["claim 1"]["mean"] = float("nan")
        return result

    monkeypatch.setattr(report.an, "analyze", analyze)
    with pytest.raises(ValueError, match="not JSON compliant"):
        report.write(finished(tmp_path), tmp_path / "analysis")
    assert not (tmp_path / "analysis").exists()
