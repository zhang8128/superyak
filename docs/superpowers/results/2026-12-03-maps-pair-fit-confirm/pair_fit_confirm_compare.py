"""The pass condition for one run of the pair fit's confirm (README.md), from the three arms' dumps in a directory
(L.npz, C.npz, B.npz, written by pair_fit_confirm_build.py). Prints one JSON row.

    PYTHONPATH=. python pair_fit_confirm_compare.py <directory>

The condition is the spec's decision 6, as the development run's `compare` applies it: the same structure exactly
(the hash of agents, anchor and shared, and the same (a, b) in pairs and in tree, in the same order), and each u and v
within |x - x_ref| <= 1e-12 max(1, |x_ref|) of the reference's. The reference is L. B is also compared with C.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

TOLERANCE = 1e-12


def load(directory: Path, arm: str) -> dict:
    with np.load(directory / f"{arm}.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def worst(x: np.ndarray, ref: np.ndarray) -> float:
    return float(np.max(np.abs(x - ref) / np.maximum(1.0, np.abs(ref)))) if ref.size else 0.0


def compare(g: dict, ref: dict) -> tuple[bool, float | None]:
    """(the same structure exactly, the worst u or v difference by close's scale), None when the structure differs."""
    if str(g["structure"]) != str(ref["structure"]):
        return False, None
    if not (np.array_equal(g["pairs_ab"], ref["pairs_ab"]) and np.array_equal(g["tree_ab"], ref["tree_ab"])):
        return False, None
    return True, max(worst(g["pairs_uv"], ref["pairs_uv"]), worst(g["tree_uv"], ref["tree_uv"]))


def main(directory: Path) -> dict:
    arms = {arm: load(directory, arm) for arm in ("L", "C", "B")}
    row: dict = {"kind": "compare"}
    for arm, ref in (("C", "L"), ("B", "L"), ("B", "C")):
        same, gap = compare(arms[arm], arms[ref])
        key = f"{arm}_vs_{ref}"
        row.update({f"{key}_same_structure": same, f"{key}_worst": gap,
                    f"{key}_passes": same and gap is not None and gap <= TOLERANCE})
    return row


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]))), flush=True)
