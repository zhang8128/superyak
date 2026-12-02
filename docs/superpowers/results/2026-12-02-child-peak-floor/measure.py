"""Measure what wait4's ru_maxrss reports for a small child of a large parent, three ways, and through a launcher.

Diagnosis for Rio Grande's item 2 (301b02f6): on Linux, does a child's exact peak floor at the parent's? Usage:
    python measure.py PARENT_MB
Prints one line per case: the child's ru_maxrss in MB, and for the launcher its own high-water mark (Linux only).
"""
import os
import subprocess
import sys

MB = 1 << 20
UNIT = 1 if sys.platform == "darwin" else 1024
PY = sys.executable
SMALL = [PY, "-I", "-S", "-c", "pass"]
FIFTY = [PY, "-I", "-S", "-c", "b = bytearray(50 << 20); b[::4096] = b'x' * len(b[::4096])"]

LAUNCHER = r'''
import os, sys
def hwm():
    try:
        for line in open("/proc/self/status"):
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) * 1024
    except OSError:
        return -1
    return -1
floor = hwm()
pid = os.posix_spawn(sys.argv[1], sys.argv[1:], os.environ)
_, status, usage = os.wait4(pid, 0)
unit = 1 if sys.platform == "darwin" else 1024
print(usage.ru_maxrss * unit, floor)
'''


def maxrss(usage):
    return usage.ru_maxrss * UNIT / MB


def popen(argv):
    child = subprocess.Popen(argv)
    _, _, usage = os.wait4(child.pid, 0)
    child.returncode = 0
    return maxrss(usage)


def spawn(argv):
    pid = os.posix_spawn(argv[0], argv, os.environ)
    _, _, usage = os.wait4(pid, 0)
    return maxrss(usage)


def fork_exec(argv):
    pid = os.fork()
    if pid == 0:
        try:
            os.execv(argv[0], argv)
        finally:
            os._exit(127)
    _, _, usage = os.wait4(pid, 0)
    return maxrss(usage)


def launched(argv):
    out = subprocess.run([PY, "-I", "-S", "-c", LAUNCHER, *argv], capture_output=True, text=True, check=True).stdout
    child, floor = map(int, out.split())
    return child / MB, floor / MB


def main():
    held = bytearray(int(sys.argv[1]) * MB)
    held[::4096] = b"x" * len(held[::4096])  # touch every page, so it is resident
    print(f"{sys.platform} python {sys.version.split()[0]}; parent holds {sys.argv[1]} MB")
    for name, argv in (("pass", SMALL), ("50 MB", FIFTY)):
        print(f"  child {name}: Popen {popen(argv):.1f}  posix_spawn {spawn(argv):.1f}  fork+exec {fork_exec(argv):.1f}"
              f"  launcher {launched(argv)[0]:.1f} (launcher's own high water {launched(argv)[1]:.1f}) MB")
    del held


main()
