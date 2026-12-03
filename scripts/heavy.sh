#!/usr/bin/env bash
# One heavy job at a time on a shared machine: a suite, a mutant loop, a timed run. `make check-*` goes through it.
#
#   scripts/heavy.sh [--no-wait] -- <command> [arguments]
#
# It takes one lock (flock), writes who holds it, for what and since when, runs the command and lets go when the command
# ends. If the lock is held, it says by whom and waits; with --no-wait it runs nothing and exits 75. A run of many timed
# rows takes the lock row by row, so another job can go between two rows. SUPERYAK_SHIP names the holder.
#
# It binds ships' own heavy work. SUPERYAK_HEAVY=off runs at once. A machine without flock (macOS), or where the lock
# can't be opened, runs the command unlocked: this orders work, it doesn't guard anything.
#
# The command doesn't inherit the lock, so a process it leaves behind can't keep it. The other side of that: kill only
# this script (not its process group) and the command runs on without the lock.
set -u

usage() {
  echo 'Usage: scripts/heavy.sh [--no-wait] -- <command> [arguments]' >&2
  exit 2
}

wait=1
if [ "${1:-}" = --no-wait ]; then
  wait=0
  shift
fi
[ "${1:-}" = -- ] || usage
shift
[ $# -gt 0 ] || usage

# SUPERYAK_HEAVY_HELD is the pid of the heavy.sh this one runs inside; it counts only while that one lives. Only a plain
# pid counts: kill -0 of 0 or -1 signals a group or every process, and succeeds with no holder at all.
inside=0
case ${SUPERYAK_HEAVY_HELD:-} in
  '' | 0* | *[!0-9]*) ;;
  *) kill -0 "$SUPERYAK_HEAVY_HELD" 2>/dev/null && inside=1 ;;
esac
if [ "${SUPERYAK_HEAVY:-}" = off ] || [ "$inside" = 1 ] || ! command -v flock >/dev/null 2>&1; then
  exec "$@"
fi

lock=${SUPERYAK_HEAVY_LOCK:-${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/superyak/heavy.lock}
mkdir -p "$(dirname "$lock")" 2>/dev/null
if ! { exec 9<>"$lock"; } 2>/dev/null; then  # the braces keep stderr: a bare exec's redirection lasts
  echo "heavy: can't open $lock, so this runs unlocked" >&2
  exec "$@"
fi

if ! flock -n 9; then
  echo "heavy: held by $(head -n 1 "$lock")" >&2
  [ "$wait" = 1 ] || exit 75
  flock 9
  echo "heavy: the lock is free, starting at $(date -u +%H:%M:%SZ)" >&2
fi

what=$(printf '%s ' "$@" | tr '\n' ' ' | cut -c1-160)
echo "${SUPERYAK_SHIP:-an unnamed ship} since $(date -u +%H:%M:%SZ), pid $$: $what" >"$lock"
SUPERYAK_HEAVY_HELD=$$ "$@" 9>&-
