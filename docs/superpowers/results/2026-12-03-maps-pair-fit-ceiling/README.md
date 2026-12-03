# The pair fit's ceiling: the kept pairs fitted at once (exploratory, not registered)

Serenity, 3 December 2026, on the Mac, one thread, under the memory watchdog (3,000 MB), one run per size, seed 9813,
noise 1e-3, between 22:10:03 and 22:23:59 UTC. It measures what a spec for the pair fit would rest on, before that
spec sets its bars; nothing here decides a place. `pair_fit_ceiling.py` builds scale.graph's graph (graph_capped at k
= 20, m = 4, weighing V) and times, on its kept pairs and their `shared` stations: the registered fit
(st.pair_similarity, np.linalg.lstsq per pair), the closed form per pair (st.pair_similarity_closed), and the closed
form's formula for every pair at once in numpy, with the positions gathered two ways. Each loop is the best of two.

| 12,150 agents | Seconds | Against the lstsq loop |
|---|---|---|
| graph_capped's whole build | 7.485 | |
| the kept pairs' lstsq loop (235,125 pairs) | 2.716 | 1, and 0.3628 of the build |
| the closed form per pair | 1.451 | 1.87 times faster |
| at once, positions gathered by a list comprehension | 0.635 | 4.28 times faster |
| at once, gathered by itemgetter into np.fromiter | 0.187 | 14.59 times faster |
| the tree's lstsq calls (12,149), which _place makes | 0.136 | 0.0182 of the build |

**The gather is the at-once fit's cost.** With a list comprehension it took 0.607 s of 0.635; the arithmetic took
0.028 s. Gathered by `itemgetter(*stations)(map)` into `np.fromiter(chain(...), complex, count)` it took 0.159 s and
built the same arrays exactly (`same_gather`: true), with no list in between.

**Agreement.** Against lstsq, the worst relative difference of u and v was 2.62e-14 and 1.49e-14 at once, and
2.65e-14 and 1.47e-14 for the closed form, both at a pair sharing 2 stations. The at-once fit equals the closed form
bit for bit on 3,888 of the 235,125 pairs only, so a check of it can't be exact equality. No value came out
non-finite. The smallest spread of a pair's far side over its sum of |p|^2 was 1.45e-05.

**Size.** A kept pair shares 14.87 stations on average (median 14, 99th percentile 29, at most 36; 13.599 at 1,350
agents). The whole script peaked at 755.7 MB at 12,150 and 113.5 MB at 1,350, by the watchdog.

**Earlier looks.** Two earlier runs, by earlier versions of this script (not committed: they lacked the fast gather,
then the bit count), gave the same picture at 12,150: the slow at-once fit 4.41 and 4.35 times the lstsq loop, the
fast one 14.58. A first look at 4,050 agents (sim_ceiling.py, also not committed) gave the slow at-once fit 4.55
times the lstsq loop when given the shared stations; MAP cited that figure, and now cites this folder.

Run from the repo root, one thread:

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
        python docs/superpowers/results/2026-12-03-maps-pair-fit-ceiling/pair_fit_ceiling.py 9813 12150
