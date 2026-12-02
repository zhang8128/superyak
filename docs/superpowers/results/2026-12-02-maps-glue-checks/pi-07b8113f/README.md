# The instrument's checks on the Pi, at 07b8113f

The pre-registration's checks before the grid (2026-12-02-maps-glue-preregistration.md, "Checks of the instrument,
before the grid runs"), run on the Pi (`smart`, Linux aarch64, Python 3.14.8) on 2026-12-02 from 18:51:56 to
18:54:44 UTC, in a clean clone of serenity/maps-driver at 07b8113f made from a git bundle (sha256 548c6ea27ead4dfd...
on both machines):

    PYTHONPATH=. python -m swarm.maps.checks --out-dir /tmp/serenity-maps-checks-out

Exit 0. Every check holds (report.txt; checks.json):

- **Zero noise:** 60 runs, the registered seeds 6000 to 6019 at 50, 150 and 450 agents, noise 0. The worst error of
  any fit is 8.4e-14 (A4) against the bound 1e-9; per fit: chain 4.4e-14, sync 2.0e-14, A1 1.2e-14, A2 3.0e-14,
  A4 8.4e-14. No fit raised. zero/run.json stamps commit 07b8113f and clean code; zero/rows.jsonl and
  zero/costs.jsonl hold each run.
- **Nesting:** the 50-agent world's stations and maps are exactly equal in the 150- and 450-agent worlds, for all 20
  seeds at noises 0, 1e-4, 1e-3 and 1e-2. The control (the next seed's 150-agent world) differs.
- **Memory:** 450 agents, noise 1e-2, development seed 3300: exit 0, not killed, peak 104.4 MB against 2048 MB,
  3.8 s.

Sparse against dense and the development reproduction were recorded before (e108aa14; test_maps_fits.py) and are not
rerun here. The swarm suite in the same clone: 1272 passed on the Pi.

**A cost seen, cause not checked:** 450-agent runs at noise 0 took 3.4 to 25.8 s depending on the seed (6001: 25.8 s
wall, 65.9 s CPU; 6002 and 6005 about 12 s; the rest 3.4 to 7.4 s). CPU time tracks wall time, so it is work in the
run, not waiting on the Pi's other load (load average 3.88 just after). Which stage takes the time is not measured.
The grid's time is therefore not the 5 minutes estimated from noise 1e-2 at seed 3300 alone: up to about 15 minutes
if its 450-agent runs vary like these (my estimate, not measured).
