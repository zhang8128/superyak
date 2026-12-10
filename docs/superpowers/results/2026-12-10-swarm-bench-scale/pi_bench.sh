#!/usr/bin/env bash
# The swarm spec's rule 3 at the scales it names (docs/superpowers/specs/2026-12-01-swarm-modules-design.md, "Every
# module has a benchmark: time and peak memory as N grows"; "N of 1,000 and 10,000 run on the Pi only"): swarm.bench
# at N 10, 100 and 1,000, then 10,000 in a call of its own, so a stage the bench's 2 GB watchdog kills at 10,000
# can't take the smaller rows with it (the bench writes its rows only at its end). Exploratory: it decides nothing.
#
# Run on the Pi from a clean clone of main's swarm code (24165cab there; bb5383ac changes only four docs over it):
#
#   git clone -q --no-checkout ~/superyak ~/swarm-bench-24165cab && git -C ~/swarm-bench-24165cab checkout -q 24165cab
#   bash pi_bench.sh [clone]   # from anywhere; it works in that clone (default ~/swarm-bench-24165cab)
#
# Each call goes through scripts/heavy.sh (one heavy job at a time), at nice 10, under timeout 3600 s, with one
# BLAS thread. Rows: <clone>-<N list>.jsonl; this script's output and the Pi's load before each call
# go to stdout.
set -u
clone="${1:-$HOME/swarm-bench-24165cab}"
py=/home/andy/superyak/engram/.venv/bin/python
cd "$clone" || exit 1
echo "head $(git rev-parse HEAD) dirty $(git status --porcelain | wc -l)"
echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
for n in 10,100,1000 10000; do
  tag=${n//,/-}
  echo "N=$n load $(cut -d' ' -f1-3 /proc/loadavg) at $(date -u +%H:%M:%SZ)"
  SUPERYAK_SHIP=serenity scripts/heavy.sh -- nice -n 10 timeout 3600 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
    OPENBLAS_NUM_THREADS=1 "$py" -m swarm.bench --agents "$n" --out "$clone-$tag.jsonl"
  echo "exit $? for N=$n at $(date -u +%H:%M:%SZ)"
done
echo "done $(date -u +%Y-%m-%dT%H:%M:%SZ)"
