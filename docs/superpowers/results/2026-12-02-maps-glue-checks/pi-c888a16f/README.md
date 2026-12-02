# The instrument's checks on the Pi, at c888a16f (one maths thread per run)

The same checks as pi-07b8113f, rerun after each run's child was given one maths thread (drive.THREADS, recorded in
the stamp), so they run as the grid will. On the Pi (`smart`, Linux aarch64, Python 3.14.8), 2026-12-02 from 19:15:48
to 19:17:25 UTC, load average 1.14 at the start and 1.91 at the end, in a clean clone of serenity/maps-driver at
c888a16f made from a git bundle (sha256 fb0d9a0b5e88411a... on both machines):

    PYTHONPATH=. python -m swarm.maps.checks --out-dir /tmp/serenity-maps-checks2-out

Exit 0. Every check holds (report.txt; checks.json):

- **Zero noise:** 60 runs, seeds 6000 to 6019 at 50, 150 and 450 agents, noise 0. Worst error 8.4e-14 (A4) against
  1e-9, the same to every printed digit as at 07b8113f; per fit: chain 4.4e-14, sync 2.0e-14, A1 1.2e-14, A2 3.0e-14,
  A4 8.4e-14. No fit raised. zero/run.json stamps c888a16f, clean, and the four thread counts at 1.
- **Nesting:** exact for all 20 seeds at noises 0, 1e-4, 1e-3 and 1e-2, at 150 and 450 agents; the control differs.
- **Memory:** 450 agents, noise 1e-2, seed 3300, one thread: exit 0, peak 104.9 MB against 2048 MB, 3.0 s.

**Times, with one thread:** 50 agents 0.5 to 0.6 s a run, 150 agents 0.7 to 0.8 s, 450 agents 3.0 to 3.2 s, with no
seed standing out (at 07b8113f, with the default threads on a busier Pi, 450-agent runs took 3.4 to 25.8 s; see that
README). At these times the registered grid, 20 seeds by 3 agent counts by 3 noises, is about 5 minutes of runs (an
estimate from these 60 at noise 0, not measured at the registered noises).
