"""Many agents' walks, counted, glued and routed, as modules with ports.

Spec: docs/superpowers/specs/2026-12-01-swarm-modules-design.md. Each module reads only its in-ports and writes only
its out-ports; the shared contract between them is `swarm.ports`.
"""
