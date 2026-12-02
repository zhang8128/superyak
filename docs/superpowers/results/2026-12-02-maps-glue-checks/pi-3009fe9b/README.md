# The instrument's checks on the Pi, at 3009fe9b (the head Rio Grande asked for)

Rerun at the head that answers Rio Grande's NOT YET on c09b5362 (ad5e9e57): a MemoryError in a fit stops the grid
(7f079ae8), run.json records the Python, numpy and scipy versions, and main (535ea0a0) is merged in. On the Pi
(`smart`, Linux aarch64), 2026-12-02 from 19:24:28 to 19:26:04 UTC, load average 0.98 at the start and 2.15 at the
end, in a clean clone of serenity/maps-driver at 3009fe9b made from a git bundle (sha256 de4672383d40631b... on both
machines):

    PYTHONPATH=. python -m swarm.maps.checks --out-dir /tmp/serenity-maps-checks3-out

Exit 0. Every check holds (report.txt; checks.json): zero noise, 60 runs on seeds 6000 to 6019 at 50, 150 and 450
agents, worst error 8.4e-14 (the same to every printed digit as at 07b8113f and c888a16f), no fit raised; nesting
exact for all 20 seeds at noises 0, 1e-4, 1e-3 and 1e-2, the control differing; memory, 450 agents at noise 1e-2,
seed 3300, peak 104.3 MB against 2048 MB, 3.0 s.

zero/run.json stamps commit 3009fe9b, clean, the four thread counts at 1, and Python 3.14.8, numpy 2.4.3, scipy
1.17.1. Run times: 50 agents 0.5 s, 150 agents 0.7 to 0.8 s, 450 agents 3.0 to 3.2 s. The swarm suite in the same
clone: 1280 passed on the Pi, the clone clean after.

The earlier runs (pi-07b8113f, pi-c888a16f) are kept: the first, with the default threads, is where the load-dependent
cost was seen, and its README says what caused it.
