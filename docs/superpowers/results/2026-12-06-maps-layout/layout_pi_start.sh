#!/usr/bin/env bash
# The layout measurement's Pi run (README.md): the Pi's /proc/loadavg once a minute beside layout_all.py pi, run
# through the heavy-work lock in the Pi's copy of the commit; the logs sit outside the copy, so it stays clean.
set -u
cd ~/swarm-check-layout-d1b21f98 || exit 1
R=docs/superpowers/results/2026-12-06-maps-layout
(while sleep 60; do echo "$(date -u +%T) $(cat /proc/loadavg)"; done) > ~/layout-d1b21f98-load.log 2>&1 &
logger=$!
date -u +"start %F %T"
SUPERYAK_SHIP=serenity scripts/heavy.sh -- env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 \
  /home/andy/superyak/engram/.venv/bin/python -W error $R/layout_all.py pi
echo "runner exit $?"
kill "$logger"
date -u +"done %F %T"
