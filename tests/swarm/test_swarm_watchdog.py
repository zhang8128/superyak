"""The memory watchdog (spec, memory: macOS enforces no address-space limit, so Mac runs go inside a watchdog that polls
the run's resident memory and kills it above 2 GB; the watchdog has its own test).

Every child here bounds itself: it stops allocating at 600 MB and exits after its hold, so a broken watchdog costs at
most 600 MB and 20 seconds, never the machine.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from swarm import ports, watchdog

ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable
MB = 1024 * 1024

# argv: chunks of 10 MB (touched, not lazily mapped), then seconds to hold
GROW = """
import sys, time
chunks = []
for _ in range(min(int(sys.argv[1]), 60)):
    chunks.append(b"\\x01" * (10 * 1024 * 1024))
    time.sleep(0.01)
time.sleep(min(float(sys.argv[2]), 20))
"""


def grow(chunks, hold):
    return [PYTHON, "-c", GROW, str(chunks), str(hold)]


def gone(pid, within=3.0):
    """True once `pid` no longer exists (a zombie still answers kill 0, so wait for its reaper)."""
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def test_the_group_reading_sees_this_process_so_it_measures_something():
    assert watchdog.group_rss(os.getpgid(0)) > 10 * MB


def test_a_run_under_the_limit_finishes_with_its_own_exit_code_and_a_measured_peak():
    result = watchdog.run_watched(grow(5, 0.6), limit_bytes=500 * MB, poll=0.05)
    assert result.killed is None and result.returncode == 0
    assert 40 * MB <= result.peak_bytes <= 300 * MB


def test_the_child_exit_code_comes_through():
    result = watchdog.run_watched([PYTHON, "-c", "import sys; sys.exit(3)"], limit_bytes=500 * MB, poll=0.05)
    assert result.killed is None and result.returncode == 3


def test_a_run_over_the_limit_is_killed_soon_after_it_crosses():
    started = time.monotonic()
    result = watchdog.run_watched(grow(60, 20), limit_bytes=150 * MB, poll=0.05)
    assert result.killed == "memory" and result.returncode == -9
    assert 150 * MB < result.peak_bytes < 450 * MB
    assert time.monotonic() - started < 10


def test_a_grandchilds_memory_counts_and_the_grandchild_dies_with_the_run(tmp_path):
    pid_file = tmp_path / "grandchild.pid"
    parent = (
        "import subprocess, sys, time\n"
        f"child = subprocess.Popen({grow(60, 20)!r})\n"
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
        "child.wait()\n"
    )
    result = watchdog.run_watched([PYTHON, "-c", parent], limit_bytes=150 * MB, poll=0.05)
    assert result.killed == "memory"
    assert gone(int(pid_file.read_text()))


def test_a_process_left_running_after_a_clean_exit_is_killed_too(tmp_path):
    pid_file = tmp_path / "left.pid"
    parent = (
        "import subprocess\n"
        f"child = subprocess.Popen({grow(1, 20)!r})\n"
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
    )
    result = watchdog.run_watched([PYTHON, "-c", parent], limit_bytes=500 * MB, poll=0.05)
    assert result.killed is None and result.returncode == 0
    assert gone(int(pid_file.read_text()))


def test_a_run_past_its_timeout_is_killed():
    result = watchdog.run_watched(grow(0, 20), limit_bytes=500 * MB, poll=0.05, timeout=0.5)
    assert result.killed == "time" and result.returncode == -9
    assert result.seconds < 5


@pytest.mark.parametrize("field, value", [
    ("argv", []), ("argv", "python"), ("argv", [5]), ("argv", [""]), ("argv", [chr(0xD800)]),
    ("limit_bytes", 0), ("limit_bytes", -1), ("limit_bytes", True), ("limit_bytes", 2.5), ("limit_bytes", 2**60),
    ("poll", 0), ("poll", 0.001), ("poll", 100), ("poll", math.nan), ("poll", math.inf), ("poll", True), ("poll", "1"),
    ("timeout", 0), ("timeout", -1), ("timeout", math.nan), ("timeout", math.inf), ("timeout", True), ("timeout", 1e9),
])
def test_arguments_outside_their_range_are_refused_before_anything_starts(field, value):
    arguments = {"argv": [PYTHON, "-c", "pass"], "limit_bytes": 500 * MB, "poll": 0.05, "timeout": None, field: value}
    argv = arguments.pop("argv")
    with pytest.raises(ports.PortError, match=field):
        watchdog.run_watched(argv, **arguments)


# --- the command line -----------------------------------------------------------------------------------------------

def cli(*args, timeout=60):
    return subprocess.run([PYTHON, "-m", "swarm.watchdog", *args], cwd=ROOT, capture_output=True, text=True,
                          timeout=timeout)


def test_the_command_line_runs_the_tiny_pipeline_under_the_default_limit(tmp_path):
    done = cli("--", PYTHON, "-m", "swarm.run", "swarm/pipelines/tiny.json", str(tmp_path / "out"))
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "out" / "steps.jsonl").is_file()
    assert "peak" in done.stderr


def test_the_command_line_says_why_it_killed_a_run_and_exits_137():
    done = cli("--limit-mb", "150", "--", *grow(60, 20))
    assert done.returncode == 137
    assert "memory" in done.stderr


def test_the_command_line_passes_the_child_exit_code_through():
    done = cli("--", PYTHON, "-c", "import sys; sys.exit(5)")
    assert done.returncode == 5


@pytest.mark.parametrize("args", [(), ("--",), ("--limit-mb", "0", "--", "true"), ("--limit-mb", "x", "--", "true")])
def test_the_command_line_refuses_bad_arguments_with_usage_and_no_traceback(args):
    done = cli(*args)
    assert done.returncode == 2
    assert "usage" in done.stderr or "limit" in done.stderr
    assert "Traceback" not in done.stderr


def test_a_command_that_does_not_exist_exits_127_with_a_message():
    done = cli("--", "/nonexistent/swarm-command")
    assert done.returncode == 127
    assert "swarm-command" in done.stderr and "Traceback" not in done.stderr


# an anonymous mapping, written 1 MB at a time, then closed: macOS's allocator keeps freed large blocks resident, so
# `del` of bytes objects does not lower RSS, but munmap does (measured: 80 MB, then 20 MB)
RISE_AND_FALL = """
import mmap, time
m = mmap.mmap(-1, 60 * 1024 * 1024)
one = b"\\x01" * (1024 * 1024)
for i in range(60):
    m[i * 1024 * 1024:(i + 1) * 1024 * 1024] = one
time.sleep(0.6)
m.close()
time.sleep(0.6)
"""


def test_the_peak_is_the_highest_reading_not_the_last():
    result = watchdog.run_watched([PYTHON, "-c", RISE_AND_FALL], limit_bytes=500 * MB, poll=0.05)
    assert result.killed is None and result.peak_bytes >= 60 * MB


@pytest.mark.parametrize("args", [(), ("--",), ("--limit-mb", "100")])
def test_the_command_line_with_no_command_says_to_give_one_after_the_dashes(args):
    done = cli(*args)
    assert done.returncode == 2 and "after --" in done.stderr


def test_the_command_line_says_when_it_killed_a_run_for_time():
    done = cli("--timeout", "0.5", "--", *grow(0, 20))
    assert done.returncode == 137 and "past 0.5 s" in done.stderr


def test_the_command_line_maps_a_child_killed_by_a_signal_to_128_plus_the_signal():
    done = cli("--", PYTHON, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)")
    assert done.returncode == 128 + 15


# --- the child's exact peak, from wait4 (ru_maxrss: bytes on macOS, kilobytes on Linux) -----------------------------

QUICK = "import time\nblock = b'\\x01' * (60 * 1024 * 1024)\ntime.sleep(0.01)\n"


def test_a_run_too_short_to_poll_still_gets_its_exact_peak():
    result = watchdog.run_watched([PYTHON, "-c", QUICK], limit_bytes=500 * MB, poll=1.0)
    assert result.killed is None and result.returncode == 0
    assert 60 * MB <= result.child_peak_bytes <= 400 * MB  # both ends: a wrong unit is 1024 times off either way


def test_a_killed_run_still_gets_its_exact_peak():
    result = watchdog.run_watched(grow(60, 20), limit_bytes=150 * MB, poll=0.05)
    assert result.killed == "memory"
    assert 150 * MB < result.child_peak_bytes < 700 * MB


def test_the_exact_peak_is_at_least_the_polled_one_for_a_single_process():
    result = watchdog.run_watched(grow(5, 0.6), limit_bytes=500 * MB, poll=0.05)
    assert result.child_peak_bytes >= result.peak_bytes > 0


def test_the_command_line_reports_the_exact_peak():
    done = cli("--", PYTHON, "-c", QUICK)
    assert done.returncode == 0
    line = next(line for line in done.stderr.splitlines() if "exact" in line)
    assert int(line.split("exact peak ")[1].split(" MB")[0]) >= 60


def test_the_popen_object_learns_the_return_code_so_it_never_waits_on_the_pid_again(monkeypatch):
    made = []
    real = subprocess.Popen

    def capture(*args, **kwargs):
        made.append(real(*args, **kwargs))
        return made[-1]

    monkeypatch.setattr(watchdog.subprocess, "Popen", capture)
    result = watchdog.run_watched([PYTHON, "-c", "import sys; sys.exit(4)"], limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 4 and made[0].returncode == 4


# --- the command's exact CPU time, from the same wait4, and its output kept in a file -------------------------------

def test_the_exact_cpu_time_counts_work_and_not_waiting():
    spin = "import time\nend = time.process_time() + 0.3\nwhile time.process_time() < end:\n    pass\n"
    busy = watchdog.run_watched([PYTHON, "-c", spin], limit_bytes=500 * MB, poll=0.05)
    idle = watchdog.run_watched([PYTHON, "-c", "import time; time.sleep(0.5)"], limit_bytes=500 * MB, poll=0.05)
    assert 0.25 <= busy.child_cpu_seconds <= 2.0
    assert 0 < idle.child_cpu_seconds < 0.25


def test_the_output_file_holds_the_commands_stdout_and_stderr(tmp_path):
    out = tmp_path / "output.txt"
    code = "import sys; print('to stdout'); print('to stderr', file=sys.stderr)"
    result = watchdog.run_watched([PYTHON, "-c", code], limit_bytes=500 * MB, poll=0.05, output=out)
    assert result.returncode == 0
    text = out.read_text(encoding="utf-8")
    assert "to stdout" in text and "to stderr" in text


def test_the_exact_cpu_time_counts_system_time_too():
    syscalls = "import os, time\nend = time.process_time() + 0.4\nwhile time.process_time() < end:\n    os.stat('.')\n"
    result = watchdog.run_watched([PYTHON, "-c", syscalls], limit_bytes=500 * MB, poll=0.05)
    assert result.child_cpu_seconds >= 0.35  # user time alone is well short of this for a loop of system calls
