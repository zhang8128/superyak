"""Development, after the registered grid: does A4 lose to the chain because its tree offsets don't compose with
sheaf rotations and log scales? Each fit's error on seeds 9200-9204 (neither reserved nor spent), the registered grid's
agent counts and noises, evaluated agents as in the driver (swarm.maps.drive.setup).

    PYTHONPATH=. python docs/superpowers/results/2026-12-02-maps-offsets-dev/compose.py > rows.jsonl
"""
import json
import sys

from swarm.maps import drive, fits
from swarm.maps import stages as st

SEEDS, AGENTS, NOISES = range(9200, 9205), (50, 150, 450), (1e-4, 1e-3, 1e-2)


def errors(seed, agents, noise):
    world, g, evaluated = drive.setup(seed, agents, noise)
    out = {name: fits.error(world, g, *fits.frames(g, name), evaluated) for name in ("chain", "sync", "A4", "A3")}
    z = st.rotations_sheaf(g) * st.scales_log(g)
    out["A4r"] = fits.error(world, g, z, st.offsets_tree_refit(g, z), evaluated)
    return {"seed": seed, "agents": agents, "noise": noise, "errors": out}


if __name__ == "__main__":
    for seed in SEEDS:
        for agents in AGENTS:
            for noise in NOISES:
                print(json.dumps(errors(seed, agents, noise)), flush=True)
    sys.exit(0)
