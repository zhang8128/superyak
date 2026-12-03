"""Rio Grande's follow-up 2 (f19dafa4): a hostile value is refused with a PortError, never a raw ValueError or
RecursionError, and the refusal's message stays short. A 5,001-digit whole number used to crash the refusal itself:
the message called repr on it, and Python converts at most 4,300 digits to text."""
from __future__ import annotations

import pytest

from swarm import ports, run, world

HUGE = [10**5000, -10**5000]
IDS = ["plus-1e5000", "minus-1e5000"]  # pytest builds ids with repr, which the same limit breaks


def tiny():
    return world.graph_world(seed=1, depth=2, width=2, branching=1, arrivals=1, round_trips=0.0)


def test_show_describes_a_huge_whole_number_by_its_digits_and_its_sign():
    assert ports.show(10**5000) == "a whole number of about 5001 digits"  # 10**5000 has 5,001 digits
    assert ports.show(-10**5000) == "a negative whole number of about 5001 digits"
    assert ports.show([10**5000]) == "a list holding a number too long to show"
    assert ports.show(7) == "7" and ports.show("a") == "'a'" and ports.show(True) == "True" and ports.show(-3) == "-3"


def test_show_cuts_a_long_value_and_says_so():
    text = ports.show("x" * 10**6)
    assert len(text) == ports.MAX_SHOWN and text.endswith("...")
    assert ports.show("x" * 98) == "'" + "x" * 98 + "'"   # a repr of exactly MAX_SHOWN characters is kept whole
    assert ports.show("x" * 99).endswith("...")


class TooDeepToShow:
    """Stands for a value nested past repr's limit. The limit moves with the Python version (9,998 levels on 3.13.5,
    996 on 3.11.2, and 20,000 still print on 3.14.8, Rio Grande measured), so the test raises repr's own error."""

    def __repr__(self) -> str:
        raise RecursionError("maximum recursion depth exceeded while getting the repr of an object")


def test_show_describes_a_value_too_deep_to_repr():
    assert ports.show(TooDeepToShow()) == "a TooDeepToShow nested too deeply to show"


def test_a_start_nested_deeper_than_repr_can_go_is_refused_with_a_port_error():
    """A caller's value whose repr runs out of recursion is still refused with a PortError, on every Python."""
    table = tiny()
    table["start"] = TooDeepToShow()
    with pytest.raises(ports.PortError, match="nested too deeply to show"):
        ports.check_world(table)


def test_no_refusal_in_the_swarm_modules_formats_a_value_with_repr():
    """Every refusal goes through ports.show, in every file under swarm/, subpackages too (follow-up 2 first read only
    swarm/*.py and missed maps/, Rio Grande found). Any !r counts, a cut one too: {x!r:.40} still runs repr on all of x
    first, so a value too deep to show raised RecursionError from the maps stages' own refusals (8014a1c8). The one !r
    left names an internal state, not an outside value."""
    from pathlib import Path
    root = Path(ports.__file__).parent
    files = sorted(root.rglob("*.py"))
    assert root / "maps" / "world.py" in files  # control: the search reaches the subpackage
    left = [f"{path.relative_to(root)}:{number}" for path in files
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
            if "!r" in line and "AssertionError" not in line]
    assert left == []


@pytest.mark.parametrize("value", HUGE, ids=IDS)
def test_a_huge_maps_setting_or_fit_name_is_refused_with_a_port_error(value):
    from swarm.maps import fits, stages as st, world as mw
    for call in (lambda: mw.nested(1, 5, value), lambda: mw.nested(1, 5, 0.0, radius=value),
                 lambda: mw.development(1, 5, value), lambda: mw.development(1, 5, 0.0, radius=value)):
        with pytest.raises(ports.PortError, match="digits"):
            call()
    small = mw.nested(1, 20, 0.0)
    g = st.graph(small.maps, fits.anchor(small.maps))
    with pytest.raises(ports.PortError, match="digits"):
        fits.frames(g, value)


@pytest.mark.parametrize("value", HUGE, ids=IDS)
def test_a_huge_whole_number_is_refused_with_a_port_error(value):
    with pytest.raises(ports.PortError, match="digits"):
        ports.whole("seed", value, 0, 5)


@pytest.mark.parametrize("value", HUGE, ids=IDS)
def test_a_huge_budget_and_a_huge_cost_are_refused(value):
    table = tiny()
    table["budget"] = value
    with pytest.raises(ports.PortError, match="digits"):
        ports.check_world(table)
    table = tiny()
    step = next(iter(table["states"]["S"]["step"].values()))
    step[2] = value
    with pytest.raises(ports.PortError, match="digits"):
        ports.check_world(table)


@pytest.mark.parametrize("value", HUGE, ids=IDS)
def test_a_huge_share_is_refused(value):
    with pytest.raises(ports.PortError, match="digits"):
        world.graph_world(seed=1, depth=2, width=2, branching=1, arrivals=1, round_trips=value)


@pytest.mark.parametrize("field", ["kind", "version", "start"])
def test_a_huge_top_field_gives_a_short_message(field):
    for value in HUGE + ["x" * 10**6]:
        table = tiny()
        table[field] = value
        with pytest.raises(ports.PortError) as caught:
            ports.check_world(table)
        assert len(str(caught.value)) < 300


DEEP = 100_000  # past json's limit on both Pythons we run (measured: 9,999 levels on 3.13.5, 994 on 3.11.2)


def test_a_deeply_nested_jsonl_line_is_refused(tmp_path):
    # The match text must not occur in tmp_path, which holds this test's own name ("deeply_nested").
    path = tmp_path / "w.jsonl"
    path.write_text('{"a": ' + "[" * DEEP + "]" * DEEP + "}\n")
    with pytest.raises(ports.PortError, match="nested too deeply to read"):
        list(ports.read_jsonl(path))
    path.write_text('{"a": [[[1]]]}\n')   # control: ordinary nesting reads
    assert list(ports.read_jsonl(path)) == [{"a": [[[1]]]}]


def test_a_deeply_nested_pipeline_is_refused(tmp_path):
    path = tmp_path / "p.json"
    path.write_text('{"a": ' + "[" * DEEP + "]" * DEEP + "}")
    with pytest.raises(ports.PortError, match="nested too deeply to read"):
        run.load_pipeline(path)
