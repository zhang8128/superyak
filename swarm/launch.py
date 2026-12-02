"""The watchdog's launcher: start the command in a session of its own and report its pid and its end on a pipe.

    python -I -S launch.py REPORT_FD GO_FD LC_CTYPE -- COMMAND ...

LC_CTYPE is the watchdog's own LC_CTYPE as "=VALUE", or "-" when it has none.

Why it exists: on Linux, a child started straight from a process reported that process's peak as its own (316 MB for a
child that does nothing, under a 300 MB parent; docs/superpowers/results/2026-12-02-child-peak-floor). The command
starts from this small process instead, so its peak is its own. The floor left is this launcher's size, about 13 MB on
the Pi: a command under that reads as about 13 MB there. Every Python command is above it.

The order makes sure nobody ever runs a command whose pid the watchdog doesn't hold:
1. The command's process starts a session of its own, tells this launcher it has, and waits for one byte on GO_FD.
2. This launcher writes "pid N" to REPORT_FD.
3. The watchdog, holding the pid, writes the byte; only then does the command exec. If this launcher or the watchdog
   dies first, the command reads end-of-file instead and exits without running.
4. This launcher waits for the command and writes "end STATUS PEAK_BYTES CPU_SECONDS" (wait4's), then exits with the
   command's code (128 plus the signal for a signal). A command that cannot run writes "error ERRNO" and exits 127.

It imports only os, sys and the builtin _signal, and runs with -I -S, so its own size stays small and nothing in the
environment changes it. The command gets the environment, directory, stdin, stdout and stderr this launcher got, and
none of its pipes. Two things Python does at this launcher's start are undone before the exec, as Popen's
restore_signals did for a command started straight from the watchdog: the signals Python ignores (SIGPIPE, SIGXFSZ)
go back to their defaults, and LC_CTYPE goes back to the watchdog's (in a C locale Python sets it for itself, and -I
ignores PYTHONCOERCECLOCALE).
"""
import os
import sys

import _signal  # builtin: the signal module would import enum and more

UNIT = 1 if sys.platform == "darwin" else 1024  # ru_maxrss counts bytes on macOS, kilobytes on Linux
IGNORED_AT_START = ("SIGPIPE", "SIGXFZ", "SIGXFSZ")  # what Python ignores at startup (SIGXFZ where it exists)


def _as_given(lc_ctype):
    """Undo what this Python did at its start, so the command starts as one started straight from the watchdog."""
    for name in IGNORED_AT_START:
        if hasattr(_signal, name):
            _signal.signal(getattr(_signal, name), _signal.SIG_DFL)
    if lc_ctype == "-":
        os.environ.pop("LC_CTYPE", None)
    else:
        os.environ["LC_CTYPE"] = lc_ctype[1:]


def main(argv):
    report, go, lc_ctype = int(argv[0]), int(argv[1]), argv[2]
    command = argv[4:]
    os.set_inheritable(report, False)  # pass_fds made it inheritable; the command must not hold it (go is closed below)
    ready_r, ready_w = os.pipe()  # os.pipe's ends are not inherited across exec
    pid = os.fork()
    if pid == 0:
        try:
            os.close(ready_r)
            os.setsid()
            os.write(ready_w, b"r")
            os.close(ready_w)
            if os.read(go, 1) != b"g":
                os._exit(125)  # the watchdog never said go: it or this launcher died
            os.close(go)
            _as_given(lc_ctype)
            try:
                os.execvp(command[0], command)
            except OSError as error:
                os.write(report, f"error {error.errno}\n".encode())
            os._exit(127)
        finally:
            os._exit(127)
    os.close(ready_w)
    os.close(go)
    os.read(ready_r, 1)  # the command's session exists (or it died, and the group is empty)
    os.close(ready_r)
    os.write(report, f"pid {pid}\n".encode())
    _, status, usage = os.wait4(pid, 0)
    cpu = usage.ru_utime + usage.ru_stime  # str of a float round-trips, as repr does
    os.write(report, f"end {status} {usage.ru_maxrss * UNIT} {cpu}\n".encode())
    code = os.waitstatus_to_exitcode(status)
    os._exit(code if code >= 0 else 128 - code)


if __name__ == "__main__":
    main(sys.argv[1:])
