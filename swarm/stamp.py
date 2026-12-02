"""What code a run ran: the commit of a folder (by default the swarm package) and whether it has uncommitted changes.
A grid records it beside its rows, so a rows file names the checkout it came from (swarm.independence and
swarm.maps.drive).
"""
from __future__ import annotations

import subprocess
from pathlib import Path


def code(here: Path | None = None) -> dict:
    """The commit a folder (the swarm package) is at, and whether it has uncommitted changes; "unknown" outside git."""
    here = here or Path(__file__).resolve().parent  # the swarm package
    try:
        head = subprocess.run(["git", "-C", str(here), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=30)
        status = subprocess.run(["git", "-C", str(here), "status", "--porcelain", "--", "."], capture_output=True,
                                text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return {"commit": "unknown", "dirty": True}
    if head.returncode != 0 or status.returncode != 0:
        return {"commit": "unknown", "dirty": True}
    return {"commit": head.stdout.strip(), "dirty": bool(status.stdout.strip())}
