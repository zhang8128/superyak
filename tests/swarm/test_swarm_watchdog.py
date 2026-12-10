"""The memory watchdog (spec, memory: macOS enforces no address-space limit, so Mac runs go inside a watchdog that polls
the run's resident memory and kills it above 2 GB; the watchdog has its own test).

Every child here bounds itself: it stops allocating at 600 MB and exits after its hold, so a broken watchdog costs at
most 600 MB and 20 seconds, never the machine.
"""
from __future__ import annotations

import math
import os
import signal
import subprocess
import sys
import threading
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
    assert result.seconds < 10  # the left process holds 20 s: had it kept a pipe the watchdog reads, this would wait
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
    # ps's resident size and wait4's peak count slightly different pages on Linux: with a small parent, wait4 read 528
    # to 768 KB below the polled peak in 40 of 40 runs on the Pi (Rio Grande, 166815a8). The launcher removes the floor
    # that used to hide it, so the two may differ by a few MB.
    assert result.child_peak_bytes >= result.peak_bytes - 4 * MB and result.peak_bytes > 0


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
    assert result.returncode == 4 and made[0].returncode is not None  # made[0] is the launcher, reaped and known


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


# --- the launcher (Rio Grande's item 2, 301b02f6, and its list, 166815a8) ---------------------------------------
# On Linux a child started straight from a process reported that process's peak as its own: 316 MB for a child that
# does nothing, under a 300 MB parent. Through a small launcher it reads its own: 13.3 MB
# (docs/superpowers/results/2026-12-02-child-peak-floor).

TOUCH = "b = bytearray({mb} << 20); b[::4096] = b'x' * len(b[::4096])"


@pytest.mark.parametrize("child_mb, low, high", [(0, 0, 100), (50, 50, 150)])
def test_a_child_of_a_large_parent_reads_its_own_peak(child_mb, low, high):
    held = bytearray(300 * MB)
    held[::4096] = b"x" * len(held[::4096])  # every page touched, so this process's peak is past 300 MB
    try:
        result = watchdog.run_watched([PYTHON, "-I", "-S", "-c", TOUCH.format(mb=child_mb)], limit_bytes=1500 * MB,
                                      poll=0.05)
    finally:
        del held
    assert result.returncode == 0 and result.killed is None
    assert low * MB <= result.child_peak_bytes < high * MB


def launch(argv):
    """Start the launcher by hand, as the watchdog does.

    Returns the launcher, its report as text lines, and the go pipe's write end."""
    report_r, report_w = os.pipe()
    go_r, go_w = os.pipe()
    launcher = subprocess.Popen([PYTHON, "-I", "-S", str(watchdog.LAUNCHER), str(report_w), str(go_r), "-", "--",
                                 *argv],
                                pass_fds=(report_w, go_r), start_new_session=True)
    os.close(report_w)
    os.close(go_r)
    return launcher, os.fdopen(report_r), go_w


def test_the_command_waits_for_the_watchdogs_go_and_never_starts_without_it(tmp_path):
    marker = tmp_path / "ran"
    launcher, report, go_w = launch([PYTHON, "-c", f"open({str(marker)!r}, 'w')"])
    line = report.readline()
    assert line.startswith("pid ")
    pid = int(line.split()[1])
    assert os.getpgid(pid) == pid  # already in a session of its own when its pid is reported
    time.sleep(0.3)
    assert not marker.exists()
    os.kill(launcher.pid, signal.SIGKILL)  # the launcher dies with the pid sent and no go given
    launcher.wait()
    os.close(go_w)  # as when the watchdog dies too
    assert gone(pid) and not marker.exists()
    report.close()


def test_with_the_go_the_command_runs_and_its_end_is_reported(tmp_path):
    marker = tmp_path / "ran"
    launcher, report, go_w = launch([PYTHON, "-c", f"open({str(marker)!r}, 'w'); raise SystemExit(6)"])
    assert report.readline().startswith("pid ")
    os.write(go_w, b"g")
    os.close(go_w)
    end = report.readline().split()
    assert end[0] == "end" and os.waitstatus_to_exitcode(int(end[1])) == 6 and int(end[2]) > 0
    assert marker.exists() and launcher.wait(10) == 6
    report.close()


def test_the_launcher_dying_mid_run_kills_the_command_and_raises_a_fault(tmp_path, monkeypatch):
    pid_file = tmp_path / "command.pid"
    made = []
    real = subprocess.Popen

    def capture(*args, **kwargs):
        made.append(real(*args, **kwargs))
        return made[-1]

    monkeypatch.setattr(watchdog.subprocess, "Popen", capture)
    command = [PYTHON, "-c", f"import os, time; open({str(pid_file)!r}, 'w').write(str(os.getpid())); time.sleep(20)"]
    killer = threading.Timer(1.5, lambda: os.kill(made[0].pid, signal.SIGKILL))
    killer.start()
    try:
        with pytest.raises(watchdog.Fault, match="launcher"):
            watchdog.run_watched(command, limit_bytes=500 * MB, poll=0.05)
    finally:
        killer.cancel()
    assert gone(int(pid_file.read_text()))


def test_the_command_line_reports_a_fault_with_exit_125_never_0():
    assert watchdog.FAULT_EXIT == 125  # as timeout(1) does when it fails itself


def test_the_command_inherits_no_pipe_of_the_watchdog_or_the_launcher(tmp_path):
    out = tmp_path / "fds"
    code = ("import os\nheld = []\nfor fd in range(3, 1024):\n    try:\n        os.fstat(fd)\n"
            "        held.append(fd)\n    except OSError:\n        pass\n"
            f"open({str(out)!r}, 'w').write(repr(held))\n")
    result = watchdog.run_watched([PYTHON, "-c", code], limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 0
    assert out.read_text() == "[]"


def test_the_command_sees_its_own_environment_directory_and_python_flags(tmp_path, monkeypatch):
    out = tmp_path / "seen"
    monkeypatch.setenv("PYTHONSWARMWATCHDOGTEST", "kept")
    monkeypatch.chdir(tmp_path)
    code = ("import os, sys\n" f"open({str(out)!r}, 'w').write(repr([os.environ.get('PYTHONSWARMWATCHDOGTEST'), "
            "os.getcwd(), sys.flags.isolated, sys.flags.no_site]))\n")
    result = watchdog.run_watched([PYTHON, "-c", code], limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 0
    assert eval(out.read_text()) == ["kept", str(tmp_path.resolve()), 0, 0]


def test_a_command_killed_by_a_signal_reports_minus_the_signal():
    result = watchdog.run_watched([PYTHON, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"],
                                  limit_bytes=500 * MB, poll=0.05)
    assert result.killed is None and result.returncode == -signal.SIGTERM


def test_a_command_that_cannot_run_raises_the_os_error_and_leaves_nothing():
    with pytest.raises(FileNotFoundError):
        watchdog.run_watched(["/nonexistent/swarm-command"], limit_bytes=500 * MB, poll=0.05)


def test_killing_a_group_whose_members_have_all_exited_is_not_an_error():
    """macOS refuses to signal a group holding only zombies (EPERM; measured 2026-12-02), as a grandchild left
    unreaped after its parent died is. The kill is already done there, so it is not a failure."""
    zombie = subprocess.Popen(["/bin/sh", "-c", "exit 0"], start_new_session=True)
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and not subprocess.run(
            ["ps", "-o", "stat=", "-p", str(zombie.pid)], capture_output=True, text=True).stdout.startswith("Z"):
        time.sleep(0.02)
    try:
        watchdog._kill_group(zombie.pid)
    finally:
        zombie.wait()
    watchdog._kill_group(zombie.pid)  # and an empty group


def test_a_refused_kill_with_a_live_member_left_is_raised(monkeypatch):
    def refuse(pgid, sig):
        raise PermissionError(1, "Operation not permitted")

    live = subprocess.Popen(["/bin/sleep", "30"], start_new_session=True)
    try:
        monkeypatch.setattr(watchdog.os, "killpg", refuse)
        with pytest.raises(PermissionError):
            watchdog._kill_group(live.pid)  # a live member, so the refusal is real
    finally:
        live.kill()
        live.wait()


def test_a_run_is_killed_at_its_timeout_not_at_the_next_poll():
    result = watchdog.run_watched(grow(0, 20), limit_bytes=500 * MB, poll=5.0, timeout=0.5)
    assert result.killed == "time" and result.seconds < 2.5


def test_a_launcher_that_reports_no_pid_is_a_fault_and_nothing_runs(tmp_path, monkeypatch):
    broken = tmp_path / "broken_launcher.py"
    broken.write_text("raise SystemExit(0)\n")
    marker = tmp_path / "ran"
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    with pytest.raises(watchdog.Fault, match="no pid"):
        watchdog.run_watched([PYTHON, "-c", f"open({str(marker)!r}, 'w')"], limit_bytes=500 * MB, poll=0.05)
    assert not marker.exists()


def test_a_launcher_whose_first_line_is_not_a_pid_is_a_fault(tmp_path, monkeypatch):
    broken = tmp_path / "broken_launcher.py"
    broken.write_text("import os, sys\nos.write(int(sys.argv[1]), b'end 0 1 0.0\\n')\n")
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    with pytest.raises(watchdog.Fault, match="no pid"):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)


def test_a_silent_launcher_is_a_fault_after_the_startup_wait_and_is_killed(tmp_path, monkeypatch):
    broken = tmp_path / "silent_launcher.py"
    broken.write_text("import time\ntime.sleep(20)\n")
    made = []
    real = subprocess.Popen

    def capture(*args, **kwargs):
        made.append(real(*args, **kwargs))
        return made[-1]

    monkeypatch.setattr(watchdog.subprocess, "Popen", capture)
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    monkeypatch.setattr(watchdog, "STARTUP", 0.5)
    started = time.monotonic()
    with pytest.raises(watchdog.Fault, match="no pid"):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
    assert time.monotonic() - started < 5 and gone(made[0].pid)


# --- the kill never reaches this process's own group or init (found 2026-12-02: a mutant that read "end 0 ..." as pid
# 0 sent SIGKILL to group 0, the caller's own, and killed the test run and its parent) ----------------------------
# These tests replace os.killpg with a recorder, so even a broken guard sends nothing.

@pytest.mark.parametrize("which", ["zero", "init", "negative", "own"])
def test_the_kill_refuses_group_0_init_a_negative_group_and_its_own(which, monkeypatch):
    sent = []
    monkeypatch.setattr(watchdog.os, "killpg", lambda group, sig: sent.append(group))
    target = {"zero": 0, "init": 1, "negative": -5, "own": os.getpgid(0)}[which]
    with pytest.raises(watchdog.Fault, match="refused to kill"):
        watchdog._kill_group(target)
    assert sent == []


@pytest.mark.parametrize("line", ["pid 0", "pid 1", "pid -3", "pid OWN", "pid x", "pid 12 13", "pid", "end 0 1 0.0"])
def test_a_launcher_reporting_a_pid_it_could_not_have_is_a_fault_and_nothing_is_killed_by_it(line, tmp_path,
                                                                                            monkeypatch):
    line = line.replace("OWN", str(os.getpgid(0)))
    broken = tmp_path / "lying_launcher.py"
    broken.write_text(f"import os, sys\nos.write(int(sys.argv[1]), {(line + chr(10)).encode()!r})\n")
    sent = []
    monkeypatch.setattr(watchdog.os, "killpg", lambda group, sig: sent.append(group))  # records; kills nothing
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    with pytest.raises(watchdog.Fault):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
    assert all(group > 1 and group != os.getpgid(0) for group in sent)


def test_a_pid_that_is_not_the_launchers_own_child_is_a_fault_and_that_process_lives(tmp_path, monkeypatch):
    stranger = subprocess.Popen(["/bin/sleep", "30"], start_new_session=True)  # a group leader, but not the launcher's
    try:
        broken = tmp_path / "lying_launcher.py"
        broken.write_text(f"import os, sys\nos.write(int(sys.argv[1]), b'pid {stranger.pid}\\n')\n")
        monkeypatch.setattr(watchdog, "LAUNCHER", broken)
        with pytest.raises(watchdog.Fault, match="not the launcher's"):
            watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
        assert stranger.poll() is None
    finally:
        stranger.kill()
        stranger.wait()


def launcher_saying(tmp_path, line):
    """The real launcher, except that it reports `line` (bytes) just before the command's real end."""
    text = watchdog.LAUNCHER.read_text()
    old = '    os.write(report, f"end {status} {usage.ru_maxrss * UNIT} {cpu}\\n".encode())'
    assert text.count(old) == 1
    path = tmp_path / "launcher_saying.py"
    path.write_text(text.replace(old, f"    os.write(report, {line!r})\n{old}"))
    return path


@pytest.mark.parametrize("line", [b"end 0 1\n", b"end 0 1 0.0 9\n", b"end x 1 0.0\n", b"end 0 -1 0.0\n",
                                  b"end 0 1 nan\n", b"end 0 1 inf\n", b"end 0 1 -1.0\n", b"end 0 1 1e400\n",
                                  b"end 99999999999999999999999 1 0.0\n", b"end 0 " + b"9" * 40 + b" 0.0\n",
                                  b"end \xff 1 0.0\n", b"end\n", b"error x\n", b"error\n", b"pid 5\n", b"\n",
                                  b"and 0 1 0.0\n", b"end 9999999999 1 0.0\n", b"error 2 3\n", b"error 0\n",
                                  b"error 2\nend x 1 0.0\n", b"end +5 1 0.0\n"])  # an end after an error too
def test_a_malformed_end_is_a_fault_never_a_result(line, tmp_path, monkeypatch):
    monkeypatch.setattr(watchdog, "LAUNCHER", launcher_saying(tmp_path, line))
    with pytest.raises(watchdog.Fault):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)


def test_the_real_launchers_end_is_read_through_the_same_door(tmp_path, monkeypatch):
    # control for the test above: the substitution itself changes nothing when it writes the real line
    real = b'end 0 4096 0.25\n'
    monkeypatch.setattr(watchdog, "LAUNCHER", launcher_saying(tmp_path, real))
    result = watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
    assert (result.returncode, result.child_peak_bytes, result.child_cpu_seconds) == (0, 4096, 0.25)


def kills_only_own_children(monkeypatch):
    """Record every kill; send only those aimed at a group led by a child of this test, as the launcher is."""
    sent, real = [], os.killpg

    def killpg(group, sig):
        sent.append(group)
        parent = subprocess.run(["ps", "-o", "ppid=", "-p", str(group)], capture_output=True, text=True).stdout
        if group > 1 and parent.strip() == str(os.getpid()):
            real(group, sig)

    monkeypatch.setattr(watchdog.os, "killpg", killpg)
    return sent


@pytest.mark.parametrize("first", [b"\xff\xfe\n", b"pid \xd9\xa3\n", b"x" * 300_000],
                         ids=["not-utf8", "arabic-indic-digit", "300k-no-newline"])  # short: test_swarm_test_ids.py
def test_a_first_line_that_is_not_a_short_ascii_pid_is_a_fault(first, tmp_path, monkeypatch):
    broken = tmp_path / "noisy_launcher.py"
    broken.write_text(f"import os, sys, time\nos.write(int(sys.argv[1]), {first!r})\ntime.sleep(20)\n")
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    sent = kills_only_own_children(monkeypatch)
    started = time.monotonic()
    with pytest.raises(watchdog.Fault, match="no pid"):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
    assert time.monotonic() - started < 5 and all(group > 1 and group != os.getpgid(0) for group in sent)


def test_a_pid_of_the_launchers_child_that_leads_no_group_of_its_own_is_a_fault(tmp_path, monkeypatch):
    broken = tmp_path / "groupless_launcher.py"
    broken.write_text("import os, sys, time\npid = os.fork()\nif pid == 0:\n    time.sleep(20)\n    os._exit(0)\n"
                      "os.write(int(sys.argv[1]), f'pid {pid}\\n'.encode())\ntime.sleep(20)\n")
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    started = time.monotonic()
    with pytest.raises(watchdog.Fault, match="not the launcher's own child leading a group"):
        watchdog.run_watched([PYTHON, "-c", "pass"], limit_bytes=500 * MB, poll=0.05)
    assert time.monotonic() - started < 5


def test_a_first_line_that_names_the_real_pid_under_another_word_is_a_fault_and_nothing_runs(tmp_path, monkeypatch):
    text = watchdog.LAUNCHER.read_text()
    old = 'os.write(report, f"pid {pid}\\n".encode())'
    assert text.count(old) == 1
    misspelt = tmp_path / "misspelt_launcher.py"
    misspelt.write_text(text.replace(old, 'os.write(report, f"pud {pid}\\n".encode())'))
    monkeypatch.setattr(watchdog, "LAUNCHER", misspelt)
    marker = tmp_path / "ran"
    with pytest.raises(watchdog.Fault, match="no pid"):
        watchdog.run_watched([PYTHON, "-c", f"open({str(marker)!r}, 'w')"], limit_bytes=500 * MB, poll=0.05)
    time.sleep(0.3)
    assert not marker.exists()


# --- Rio Grande's read of c99580b0 (90592bbd) --------------------------------------------------------------------

@pytest.mark.parametrize("script, default", [
    ("yes | head -n 1 >/dev/null; echo ${PIPESTATUS[0]} > {mark}", "141"),  # yes dies of SIGPIPE: 128 + 13
    # head dies of SIGXFSZ: 128 + 25
    ("ulimit -f 1; head -c 100000 /dev/zero > {out} 2>/dev/null; echo $? > {mark}", "153"),
], ids=["SIGPIPE", "SIGXFSZ"])
def test_the_command_starts_with_python_s_ignored_signals_back_at_their_defaults(script, default, tmp_path):
    # Python ignores SIGPIPE and SIGXFSZ at startup and exec keeps an ignored signal ignored; Popen's restore_signals
    # used to reset them. Ignored, `yes` exits 1 on "Broken pipe" and `head` 1 on "File too large".
    mark = tmp_path / "status"
    command = ["/bin/bash", "-c", script.replace("{mark}", str(mark)).replace("{out}", str(tmp_path / "big"))]
    result = watchdog.run_watched(command, limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 0 and mark.read_text().strip() == default


def test_the_command_line_returns_125_when_the_watchdog_faults(tmp_path, monkeypatch, capsys):
    broken = tmp_path / "broken_launcher.py"
    broken.write_text("raise SystemExit(0)\n")
    monkeypatch.setattr(watchdog, "LAUNCHER", broken)
    assert watchdog.main(["--", PYTHON, "-c", "pass"]) == 125
    assert "swarm.watchdog: fault:" in capsys.readouterr().err


def test_the_command_sees_the_locale_variable_it_was_given_not_the_launchers_coerced_one(tmp_path, monkeypatch):
    # The launcher runs with -I, which ignores PYTHONCOERCECLOCALE, so in a C locale its Python sets LC_CTYPE for
    # itself, and exec would hand that on.
    for name in ("LC_ALL", "LANG"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LC_CTYPE", "C")
    monkeypatch.setenv("PYTHONCOERCECLOCALE", "0")
    out = tmp_path / "lc"
    code = f"import os; open({str(out)!r}, 'w').write(os.environ.get('LC_CTYPE', '(unset)'))"
    result = watchdog.run_watched([PYTHON, "-c", code], limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 0 and out.read_text() == "C"


def test_a_command_given_no_locale_variable_gets_none(tmp_path, monkeypatch):
    for name in ("LC_ALL", "LANG", "LC_CTYPE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PYTHONCOERCECLOCALE", "0")
    out = tmp_path / "lc"
    code = f"import os; open({str(out)!r}, 'w').write(os.environ.get('LC_CTYPE', '(unset)'))"
    result = watchdog.run_watched([PYTHON, "-c", code], limit_bytes=500 * MB, poll=0.05)
    assert result.returncode == 0 and out.read_text() == "(unset)"


# The spec's memory rule, "the Mac runs N of 100 or less", has one home: here, beside the watchdog that bounds the
# Mac's runs. The bench and the independence grid each held a copy of it (flag, cap and check) until 2026-12-10.

@pytest.mark.parametrize("agents", [1, 100])
def test_the_mac_runs_up_to_100_agents(monkeypatch, agents):
    monkeypatch.setattr(watchdog, "ON_MAC", True)
    assert watchdog.check_mac_agents(agents, "agents") is None


def test_more_than_100_agents_on_the_mac_is_refused_naming_the_field_and_the_pi(monkeypatch):
    monkeypatch.setattr(watchdog, "ON_MAC", True)
    with pytest.raises(ports.PortError, match=r"^swarm\.agents: the Mac runs N of 100 or less \(spec, memory\); "
                                              r"run N=101 on the Pi$"):
        watchdog.check_mac_agents(101, "swarm.agents")


def test_off_the_mac_any_n_passes_the_mac_rule(monkeypatch):
    monkeypatch.setattr(watchdog, "ON_MAC", False)
    assert watchdog.check_mac_agents(10_000, "agents") is None


def test_the_mac_rule_has_one_home():
    """No other module in swarm/ says it is on the Mac or holds the cap. The launcher keeps its own platform test on
    purpose: it imports only os, sys and _signal so its peak stays small (launch.py's docstring)."""
    from swarm import bench, independence
    for module in (bench, independence):
        assert not hasattr(module, "ON_MAC") and not hasattr(module, "MAX_AGENTS_ON_MAC"), module.__name__
    package = ROOT / "swarm"
    saying = sorted(str(path.relative_to(package)) for path in package.rglob("*.py")
                    if 'sys.platform == "darwin"' in path.read_text(encoding="utf-8")
                    or "MAX_AGENTS_ON_MAC" in path.read_text(encoding="utf-8"))
    assert saying == ["launch.py", "watchdog.py"]
