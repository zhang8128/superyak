"""The memory watchdog: run a command, poll its resident memory, and kill it above a limit (spec, memory).

macOS enforces no address-space limit (setrlimit(RLIMIT_AS) raises ValueError there), so a run on the Mac goes inside
this watchdog, 2 GB by default:

    python -m swarm.watchdog [--limit-mb 2048] [--timeout SECONDS] -- COMMAND ...

The command starts in a session of its own. Each poll sums the resident memory of every process in its group (ps gives
it on macOS and Linux alike), so a grandchild's memory counts. When the run ends, however it ends, the whole group is
killed, so nothing it started outlives it.

Two peaks come back. `peak_bytes` is the group's, polled, so a run shorter than a poll or two reads low.
`child_peak_bytes` is the direct child's exact peak, from wait4's ru_maxrss when the child is reaped; it doesn't
count a grandchild the child never waited for. Benchmarks of a single-process run quote the exact one.

Known limits: a run can grow past the limit for up to one poll (plus a ps call) before the kill; a process that left
the group (setsid) is not seen; and SIGKILL waits for a process stuck in an uninterruptible read.
"""
from __future__ import annotations

import argparse
import contextlib
import os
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


@dataclass(frozen=True)
class Watched:
    returncode: int
    peak_bytes: int
    killed: str | None  # None, "memory" or "time"
    seconds: float
    child_peak_bytes: int  # exact, from wait4
    child_cpu_seconds: float  # exact, from wait4: user plus system time, not time spent waiting


RU_MAXRSS_UNIT = 1 if sys.platform == "darwin" else 1024  # ru_maxrss counts bytes on macOS, kilobytes on Linux


def _reap(pid: int, flags: int) -> tuple[int, int, float] | None:
    """(return code, peak resident bytes, CPU seconds) once `pid` has ended and is reaped; None while it runs."""
    reaped, status, usage = os.wait4(pid, flags)
    if reaped == 0:
        return None
    return os.waitstatus_to_exitcode(status), usage.ru_maxrss * RU_MAXRSS_UNIT, usage.ru_utime + usage.ru_stime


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
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass  # the group is already empty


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
    child = subprocess.Popen(argv, start_new_session=True, stdout=sink, stderr=sink)
    peak, killed, ended = 0, None, None
    try:
        while (ended := _reap(child.pid, os.WNOHANG)) is None:
            resident = group_rss(child.pid)
            peak = max(peak, resident)
            if resident > limit_bytes:
                killed = "memory"
                break
            if timeout is not None and time.monotonic() - started > timeout:
                killed = "time"
                break
            time.sleep(poll)
    finally:
        _kill_group(child.pid)  # always: whatever the run started dies with it
        if ended is None:
            ended = _reap(child.pid, 0)
            assert ended is not None  # a blocking wait4 returns only once the child is reaped
        # reaped here, so Popen must not wait on the pid again: by then it may be another child of this process
        child.returncode = ended[0]
    return Watched(ended[0], peak, killed, time.monotonic() - started, ended[1], ended[2])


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
