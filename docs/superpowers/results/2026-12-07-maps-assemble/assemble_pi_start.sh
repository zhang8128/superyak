#!/usr/bin/env bash
# The assembly measurement's Pi run (README.md): the Pi's /proc/loadavg once a minute beside assemble_all.py pi, run
# through the heavy-work lock in the Pi's copy of the commit (this script's own), with the load log outside the copy.
set -u
cd "$(dirname "$0")/../../../.." || exit 1
head=$(git rev-parse --short=8 HEAD)
R=docs/superpowers/results/2026-12-07-maps-assemble
(while sleep 60; do echo "$(date -u +%T) $(cat /proc/loadavg)"; done) > ~/assemble-"$head"-load.log 2>&1 &
logger=$!
date -u +"start %F %T"
SUPERYAK_SHIP=serenity scripts/heavy.sh -- env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 \
  /home/andy/superyak/engram/.venv/bin/python -W error $R/assemble_all.py pi
echo "runner exit $?"
kill "$logger"
date -u +"done %F %T"
