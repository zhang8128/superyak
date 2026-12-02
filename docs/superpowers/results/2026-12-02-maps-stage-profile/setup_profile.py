"""Split drive.setup's time at 450 and 1350 agents (dev seed 9300, noise 1e-3, one thread) with cProfile."""
import cProfile, pstats, sys, io
from swarm.maps import drive
with drive.one_thread():
    for agents in [int(a) for a in sys.argv[1:]]:
        pr = cProfile.Profile(); pr.enable(); drive.setup(9300, agents, 1e-3); pr.disable()
        out = io.StringIO(); pstats.Stats(pr, stream=out).sort_stats("tottime").print_stats(8)
        lines = [l for l in out.getvalue().splitlines() if l.strip()]
        start = next(i for i, l in enumerate(lines) if "ncalls" in l)
        print(f"agents {agents}: " + lines[next(i for i, l in enumerate(lines) if "function calls" in l)].strip())
        for l in lines[start:start + 9]:
            print("   " + l[:150])
