"""The memory watchdog: run a command, poll its resident memory, and kill it above a limit (spec, memory).

macOS enforces no address-space limit (setrlimit(RLIMIT_AS) raises ValueError there), so a run on the Mac goes inside
this watchdog, 2 GB by default:

    python -m swarm.watchdog [--limit-mb 2048] [--timeout SECONDS] -- COMMAND ...

The command starts in a session of its own. Each poll sums the resident memory of every process in its group (ps gives
it on macOS and Linux alike), so a grandchild's memory counts. When the run ends, however it ends, the whole group is
killed, so nothing it started outlives it.

Two peaks come back. `peak_bytes` is the group's, polled, so a run shorter than a poll or two reads low.
`child_peak_bytes` is the command's exact peak, from wait4's ru_maxrss when it is reaped; it doesn't count a
grandchild the command never waited for. Benchmarks of a single-process run quote the exact one.

The command starts through a small launcher (swarm/launch.py), not straight from this process: on Linux a child
started straight from a process reported that process's peak as its own (316 MB for a child that does nothing, under
a 300 MB parent, against 13.3 MB through the launcher; docs/superpowers/results/2026-12-02-child-peak-floor). The
floor left is the launcher's size: on Linux a command under about 13 MB reads as about 13 MB. The command never runs
until this process holds its pid, and if the launcher dies or goes silent, the command's group is killed and the run
raises Fault, never a clean exit.

Known limits: a run can grow past the limit for up to one poll (plus a ps call) before the kill; a process that left
the group (setsid) is not seen; and SIGKILL waits for a process stuck in an uninterruptible read. A SIGKILL to the
watchdog itself leaves the command running with no limit. "Goes silent" is caught at startup and after a kill; a
launcher stopped mid-run (SIGSTOP) with no timeout is waited for.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import select
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from swarm.ports import PortError, show, whole

MB = 1024 * 1024
DEFAULT_LIMIT = 2048 * MB
MAX_LIMIT = 2**50
MIN_POLL, MAX_POLL = 0.01, 10.0
MAX_TIMEOUT = 1e6
MAX_ARGUMENT = 100_000
LAUNCHER = Path(__file__).resolve().parent / "launch.py"
STARTUP = 30.0  # seconds for the launcher to report the command's pid
SETTLE = 30.0  # seconds for the launcher to report the command's end once its group is killed
FAULT_EXIT = 125  # the command line's exit when the watchdog itself fails, as timeout(1) does
MAX_LINE = 256  # the launcher's report lines are short; a longer one is not a report
# The spec's memory rule, in one place: the Mac runs N of 100 or less, and larger N run on the Pi. The launcher keeps
# its own platform test, since it imports nothing of ours.
ON_MAC = sys.platform == "darwin"
MAX_AGENTS_ON_MAC = 100


def check_mac_agents(agents: int, field: str) -> None:
    """Refuse, naming `field`, a run of more than MAX_AGENTS_ON_MAC agents on the Mac; anywhere else, pass."""
    if ON_MAC and agents > MAX_AGENTS_ON_MAC:
        raise PortError(f"{field}: the Mac runs N of {MAX_AGENTS_ON_MAC} or less (spec, memory); run N={agents} on "
                        "the Pi")


class Fault(RuntimeError):
    """The watchdog itself failed: its launcher died, went silent or reported something it could not have. The
    command's group was killed, or the command never ran."""


@dataclass(frozen=True)
class Watched:
    returncode: int
    peak_bytes: int
    killed: str | None  # None, "memory" or "time"
    seconds: float
    child_peak_bytes: int  # exact, from wait4
    child_cpu_seconds: float  # exact, from wait4: user plus system time, not time spent waiting


RU_MAXRSS_UNIT = 1 if ON_MAC else 1024  # ru_maxrss counts bytes on macOS, kilobytes on Linux


class _Report:
    """The launcher's report pipe, read a line at a time with a timeout."""

    def __init__(self, fd: int) -> None:
        self.fd, self.buffer = fd, b""

    def line(self, timeout: float) -> str | None:
        """The next line; "" at end-of-file (the launcher is gone); None if none came within `timeout` seconds. A
        timeout of 0 still looks once, so an end already sent is read as an end."""
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buffer:
            if len(self.buffer) > MAX_LINE:
                return self.buffer.decode("ascii", "replace")  # too long to be a report: it fails every parse
            if not select.select([self.fd], [], [], max(0.0, deadline - time.monotonic()))[0]:
                return None
            chunk = os.read(self.fd, 4096)
            if not chunk:
                return ""
            self.buffer += chunk
        line, self.buffer = self.buffer.split(b"\n", 1)
        return line.decode("ascii", "replace")  # a byte that isn't ASCII fails every parse below


def _digits(text: str, most: int) -> bool:
    """ASCII digits only, at most `most` of them (int() would also take other scripts' digits, signs and spaces).
    Report lines are already decoded as ASCII, so isascii() matters only to a caller that passes other text."""
    return text.isascii() and text.isdigit() and len(text) <= most


def _command_pid(line: str | None, launcher_pid: int) -> int:
    """The command's pid from the launcher's first line, once it is shown to be the launcher's own child and the
    leader of a group of its own: the only group this watchdog ever kills for a run. Its process is waiting for the
    go, so both hold until the go is sent."""
    fields = (line or "").split(" ")
    # 0 and 1 would also fail the checks below (getpgid(0) is this process's own group; init's parent is 0); refused
    # here so neither ever reaches getpgid.
    if len(fields) != 2 or fields[0] != "pid" or not _digits(fields[1], 10) or int(fields[1]) <= 1:
        raise Fault(f"the launcher reported no pid within {STARTUP:.0f} s; nothing ran")
    pid = int(fields[1])
    try:
        leads = os.getpgid(pid) == pid
    except OSError:
        leads = False
    parent = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    if not leads or parent != str(launcher_pid):
        raise Fault(f"the launcher reported pid {pid}, which is not the launcher's own child leading a group of its "
                    "own; nothing ran")
    return pid


def _end(line: str | None) -> tuple[int, int, float]:
    """(return code, exact peak bytes, CPU seconds) from the launcher's last line."""
    fields = (line or "").split(" ")
    if len(fields) != 4 or fields[0] != "end" or not _digits(fields[1], 10) or not _digits(fields[2], 18):
        raise Fault("the launcher died or went silent before reporting the command's end; its group was killed")
    try:
        code, cpu = os.waitstatus_to_exitcode(int(fields[1])), float(fields[3])
    except (ValueError, OverflowError):
        code, cpu = None, None
    if code is None or not 0 <= cpu < MAX_TIMEOUT:  # also refuses nan and inf
        raise Fault(f"the launcher reported an end it could not have: {show(line)}; its group was killed")
    return code, int(fields[2]), cpu


def _reap_launcher(launcher: subprocess.Popen) -> None:
    """Kill and reap the launcher (it has reported, or it has failed); Popen learns its code, so it never waits on the
    pid again (by then it may be another child of this process)."""
    _kill_group(launcher.pid)
    launcher.returncode = os.waitstatus_to_exitcode(os.wait4(launcher.pid, 0)[1])


def group_rss(pgid: int) -> int:
    """The resident bytes of every process whose group is `pgid`."""
    listing = subprocess.run(["ps", "-A", "-o", "pgid=,rss="], capture_output=True, text=True, check=True).stdout
    total = 0
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0] == str(pgid):
            total += int(fields[1]) * 1024
    return total


def _number(name: str, value: Any, low: float, high: float, *, open_low: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high or (
            open_low and value == low):
        raise PortError(f"{name} must be a number from {low} to {high}, got {show(value)}")
    return value


def _check_argv(argv: Any) -> list[str]:
    if not isinstance(argv, list) or not argv:
        raise PortError("argv must be a non-empty list of arguments")
    for argument in argv:
        if not isinstance(argument, str) or not 1 <= len(argument) <= MAX_ARGUMENT:
            raise PortError(f"argv: each argument must be text of 1 to {MAX_ARGUMENT} characters")
        try:
            argument.encode("utf-8")
        except UnicodeEncodeError:
            raise PortError("argv: an argument is not valid text") from None
    return argv


def _kill_group(pgid: int) -> None:
    if pgid <= 1 or pgid == os.getpgid(0):  # 0 means this process's own group; 1, init's
        raise Fault(f"refused to kill group {pgid}: only a run's own group is ever killed")
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass  # the group is already empty
    except PermissionError:
        # macOS refuses to signal a group holding only zombies (measured): nothing there is left to kill. Any live
        # member makes the refusal real.
        listing = subprocess.run(["ps", "-A", "-o", "pgid=,stat="], capture_output=True, text=True, check=True).stdout
        if any(fields[0] == str(pgid) and not fields[1].startswith("Z")
               for fields in (line.split() for line in listing.splitlines()) if len(fields) == 2):
            raise


def run_watched(argv: list[str], *, limit_bytes: int = DEFAULT_LIMIT, poll: float = 0.1,
                timeout: float | None = None, output: str | Path | None = None) -> Watched:
    """Run `argv` in a group of its own; kill the group above `limit_bytes` resident or past `timeout` seconds.

    With `output`, the command's stdout and stderr both go to that file instead of this process's own.
    """
    _check_argv(argv)
    whole("limit_bytes", limit_bytes, 1, MAX_LIMIT)
    _number("poll", poll, MIN_POLL, MAX_POLL)
    if timeout is not None:
        _number("timeout", timeout, 0, MAX_TIMEOUT, open_low=True)

    with contextlib.ExitStack() as files:
        sink = files.enter_context(open(output, "wb")) if output is not None else None
        return _watch(argv, limit_bytes, poll, timeout, sink)


def _watch(argv: list[str], limit_bytes: int, poll: float, timeout: float | None, sink: Any) -> Watched:
    started = time.monotonic()
    report_r, report_w = os.pipe()
    go_r, go_w = os.pipe()
    try:
        lc_ctype = "=" + os.environ["LC_CTYPE"] if "LC_CTYPE" in os.environ else "-"  # restored before the exec
        launcher = subprocess.Popen([sys.executable, "-I", "-S", str(LAUNCHER), str(report_w), str(go_r), lc_ctype,
                                     "--", *argv],
                                    start_new_session=True, stdout=sink, stderr=sink, pass_fds=(report_w, go_r))
    except BaseException:
        for fd in (report_r, report_w, go_r, go_w):
            os.close(fd)
        raise
    os.close(report_w)
    os.close(go_r)
    report = _Report(report_r)
    group, go, peak, killed, end, error = None, go_w, 0, None, None, None
    try:
        group = _command_pid(report.line(STARTUP), launcher.pid)  # the command's session and group, already made
        try:
            os.write(go, b"g")  # only now, with its pid held here, may the command run
        except OSError:
            raise Fault("the command's process ended before it was told to run; nothing ran") from None
        os.close(go)
        go = None
        while True:
            wait = poll if timeout is None else min(poll, max(0.0, started + timeout - time.monotonic()))
            line = report.line(wait)  # the kill for time comes at the timeout, not at the next poll
            if line is None:  # still running
                resident = group_rss(group)
                peak = max(peak, resident)
                if resident > limit_bytes:
                    killed = "memory"
                elif timeout is not None and time.monotonic() - started > timeout:
                    killed = "time"
                else:
                    continue
                _kill_group(group)
                line = report.line(SETTLE)
            if line and line.split(" ")[0] == "error":
                fields = line.split(" ")
                if len(fields) != 2 or not _digits(fields[1], 4) or int(fields[1]) == 0:
                    raise Fault(f"the launcher reported an error it could not have: {show(line)}; its group was killed")
                error = int(fields[1])
                continue
            end = _end(line)
            break
    finally:
        if go is not None:
            os.close(go)  # a command still waiting reads end-of-file and exits without running
        if group is not None:
            _kill_group(group)  # always: whatever the run started dies with it
        _reap_launcher(launcher)
        os.close(report_r)
    if error is not None:
        raise OSError(error, os.strerror(error), argv[0])  # e.g. FileNotFoundError, as starting it here would raise
    code, peak_bytes, cpu = end
    return Watched(code, peak, killed, time.monotonic() - started, peak_bytes, cpu)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m swarm.watchdog",
                                     description="Run a command; kill it above a resident-memory limit.")
    parser.add_argument("--limit-mb", type=int, default=DEFAULT_LIMIT // MB, help="the limit in MB (default 2048)")
    parser.add_argument("--timeout", type=float, default=None, help="seconds before the run is killed")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- then the command and its arguments")
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give the command to run after --")
    try:
        result = run_watched(command, limit_bytes=args.limit_mb * MB, timeout=args.timeout)
    except PortError as error:
        parser.error(str(error))
    except Fault as error:
        print(f"swarm.watchdog: fault: {error}", file=sys.stderr)
        return FAULT_EXIT
    except OSError as error:
        print(f"swarm.watchdog: cannot run {command[0]}: {error}", file=sys.stderr)
        return 127
    print(f"swarm.watchdog: resident memory: the command's exact peak {result.child_peak_bytes / MB:.0f} MB; "
          f"its group's polled peak {result.peak_bytes / MB:.0f} MB; {result.seconds:.1f} s", file=sys.stderr)
    if result.killed == "memory":
        print(f"swarm.watchdog: killed: resident memory over {args.limit_mb} MB", file=sys.stderr)
        return 137
    if result.killed == "time":
        print(f"swarm.watchdog: killed: past {args.timeout} s", file=sys.stderr)
        return 137
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
