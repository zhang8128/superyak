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

**A cost seen, and its cause (corrected the same evening):** 450-agent runs at noise 0 took 3.4 to 25.8 s depending
on the seed (6001: 25.8 s wall, 65.9 s CPU; 6002 and 6005 about 12 s; the rest 3.4 to 7.4 s). This README first said
that CPU time tracking wall time showed the time was work in the run, not waiting on the Pi's other load. That was
wrong: OpenBLAS's threads spin while they wait, so they spend CPU time when they are only contending. Measured after
(on the Pi's 4 cores, load average 3.25, with other jobs at 85.7% and 46.8% CPU): seed 6001 at 450 agents, noise 0,
took 27.7, 21.5 and 19.5 s with the default threads and 3.8 and 3.9 s with OPENBLAS_NUM_THREADS=1; on the Mac every
stage of seeds 6000, 6001 and 6002 takes the same time (about 0.6 s in all). On the Pi the slow stage was the sheaf
rotations (a dense eigh): 3.5 and 4.0 s alone, against 0.05 s on the Mac, and the fits that call it took up to 14.4
s. So the seed was not the cause; the load at the time was.

The thread count also moves the errors' last digits (seed 6001, sync: 1.4360e-15 with the default threads, 1.4418e-15
with one), so from the next commit each run's child gets one maths thread and the stamp records it. These checks ran
with the default threads. Their verdicts stand: the worst zero-noise error, 8.4e-14, is four orders under the bound,
where the thread count moves digits near 1e-16 (my judgement, from that one comparison).
