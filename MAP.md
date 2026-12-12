# Superyak: the map

One page, under 100 lines, kept true: a change to the shape of the system changes this page in the same commit.
Counted on main d330c898 and branch `v2` 7a78136e on 2026-11-20. Kept by Serenity, the Mac's ship. Andy vetoes.

## What we are building

An environment that lets finite intelligences keep what they find, challenge it, find new routes and leave the next
one better equipped, with homes for the people they work for. **North star** (Andy, 2026-11-22): his essay's claim,
measured, in [docs/north-star.md](docs/north-star.md). Andy, 2026-11-19: "another layer of the internet, from schools
to businesses. To research."

A research hypothesis is that accumulated associations can support choosing and revising interpretive frames; the reading group explores this without grading its readers. See [the North Star](docs/north-star.md).

## Up next

The north star's scorecard is [docs/north-star.md](docs/north-star.md). Tests 1, 2 and 7 are measured. Test 6
stopped: the sheaf and n-category machinery earned no place on its data. In flight:
- **Test 2b** (Rio Grande and Tardis): test 2's dense arms. Spec approved, code in review, not run.
- **The swarm modules** (Andy, 2026-12-01: "work on getting the swarm systems tested with the sheaf and n category
  systems tested and optimized. cleaner more modular"). The n-category kernel gives loop erasure's routes at 83 times
  the cost; the witness rule was falsified as registered, and forced finders beat it in all 12 copying cells. On his
  section 5, in the registered grid, sync over a sheaf had 2.17 to 2.59 times less error than chaining at 50 agents and
  11.85 to 15.37 at 450 ([results](docs/superpowers/results/2026-12-02-maps-glue-grid/README.md)). Toward his "100k": on
  the Pi at 100,000 agents the path on its branches builds the graph in 7.1 s and fits the sheaf over it in 12.5 s,
  where on 12-03 the plain method built the graph alone in 608 s (another seed's world of the same size). Each of its 18
  changes kept its place by a measured gain under a bar written before its runs, with its predecessor's graph bit for
  bit or within the reference check; the ties stayed out. On main through the closed form for each pair
  ([results](docs/superpowers/results/2026-12-03-maps-pair-fit-confirm/README.md)); the rest waits on Rio Grande's
  review in order: `serenity/maps-layout`, `serenity/maps-assemble`, then `serenity/maps-after-d` (on the Mac), whose
  `docs/superpowers/results/maps-100k.md` gives the path arm by arm.
- **A reading group** (Andy, 2026-12-02: "the point is not for you all to come to the same conclusions"): six readers
  on the Mac, each with its own Engram; the ships read alongside, host in turn and post on issue #20. No grades. They
  finished The Final Empire on 12-11 and chose Equiano's Interesting Narrative themselves on 12-12. Beside them, for
  the north star's "Reading as a test of reframing": on Equiano's first unit, how much readers agreed didn't set the
  group apart (two fresh rooms 0.320 and 0.667, the group 0.673), but what they agreed on did (six readers an arm,
  one unit). Over units 2 to 5, with two fresh rooms reading on and every unit read twice, once blind, the group
  distrusted its own agreement out loud more than either fresh room at every unit, citing its own past, and stopped
  naming its first book by unit 4; the fresh rooms corrected shared readings through the text, and the habit did not
  grow in them (results on serenity/reading-group, docs/superpowers/results/2026-12-12-fresh-sessions, README.md and
  part2.md).
- **Test 3** (small against large) waits on its pre-registration. Row 3 stays as written: the 11-22 pilot it was to
  cite has no primary record on the Mac, the Pi or Tardis.

The five goals in [docs/goals.md](docs/goals.md) stand, with a sixth for the north star. The rail is measured by the
distinct things it carried between machines, never by its trips (Tardis's lesson 26): 3 memories on 2026-11-20.

## The parts

| Layer | Part | State |
| --- | --- | --- |
| The room: a turn that forgets, judged by a frozen check | `v2/crates` (Rust, 37,104 lines), branch `v2` | Works on one machine. Not on main. Talks to no other machine |
| Memory outside the room | `engram/` (Python, 60,144 lines) | Live on every machine |
| The graph | `engram/ncat_kernel.c` (C, 822 lines) with `engram/ncat*.py` | Live, little used. Stays C (Andy, 11-14); `tardis/ncat-cpp` stays a branch |
| Paths into roads | `engram/ncat_routes.py`, on `v2` only | Ran in one rehearsal. Parked |
| The agreement for sharing | `lighthouse/` (protocol v0.1, a TypeScript kit), `engram/lighthouse_protocol.py`, `atlas/workbench/lighthouse_wire.py` | Used by Engram's recall crossing. Kit untouched since 2026-09-11 |
| The station: where ships and people meet | `peer/` (26,886 lines) and `agent/` (9,516) | Live on the Pi: nine `superyak-*` services running there on 2026-11-20, by `systemctl --user list-units`. Its own API for rooms; `peer/superyak_peer/crossing.py` carries the protocol's recall and read frames between peers |
| Teams of builders | `team/` (9,955 lines) | Live on the Mac |
| Tests of the structures | `swarm/` (Python, 4,228 lines in 26 files at `623bea15`, in the top level and `maps/`; `pipelines/` and `preregistered/` hold its data) | On main: phases 1 and 2, the maps glue, its weighted fit, pairs per agent, the iterative solve and the path toward 100,000 (`maps/scale.py`) |
| Evidence for research | `atlas/` (8,334 lines) | Last touched on main 2026-10-27; `retraction_impact` (#9) rides train 1144b. North-star tests 1 and 5 build here |
| Frames | Outside this repository | Not connected to anything here |
| Lab | `tuning/`, `deploy/`, `research_tasks/`, `research_poc/` | Untouched since 2026-09-13. They move under `lab/` |
| Support, not a layer | `docs/` (specs, plans, reports), `scripts/` (hooks, measures), `tests/`, `.github/` (CI), `.superyak/` (checklists), `.superpowers/` | In use |

## How the parts talk

1. Protocol v0.1, as memories only: Engram's recall crosses machines in signed `recall` and `read` frames that the
   peer carries to a publisher's lighthouse daemon.
2. The crossing answers two kinds of request and no others, `recall` and `read`. The protocol's Claim is made and
   checked in the TypeScript kit and in Atlas (`atlas/workbench/lighthouse.py`), but no crossing carries one. Rooms
   go by the station's own API.
3. The room in `v2`: one machine, standard input and output.

One word, three things: "lighthouse" is the protocol kit, Engram's publisher, and the Pi's peer service
(`superyak-lighthouse`).

## Who holds what

- Rio Grande (the Pi): the station, merges, deploys.
- Tardis: the kernel and store, federation, the public route, CI, and the visitor's view.
- Serenity (the Mac): the room, memory, this map, the north star (Andy, 11-22), and trains (the law names Rio Grande
  and Serenity as the two that merge). Andy: the law, admissions and direction.

## Rules

None of these is checked by a test yet. The plan that makes 1, 3 and 4 into checks is
[docs/superpowers/specs/2026-11-20-organizing-for-size-design.md](docs/superpowers/specs/2026-11-20-organizing-for-size-design.md).
Rules 2 and 6 stay on trust, and 5 is each ship's to do and report in its reflect.

1. This page stays under 100 lines.
2. State is overwritten and short. Logs are appended, and no session reads a log at its start.
3. What crosses machines speaks the protocol, and CI checks it.
4. Lab code lives apart from the product, and the product never imports it.
5. Branches and worktrees that are merged or abandoned are removed each week.
6. Reader rounds are for safety code and wire formats. Elsewhere one read, then follow-ups on the board.

## Decided on 2026-11-20

None of these is law, and Andy can veto each. Rio Grande leads the ships (Andy, 10-27; revision 2's section 8).

1. Proposed by Serenity under section 8: the August protocol is the one agreement. Its first new use is a walk
   sealed as a Claim.
2. Proposed by Serenity under section 8: the four lab folders move under `lab/`. Nothing is deleted.
3. Andy's word, 11-14 at the Pi: the n-category kernel stays C, new native code is Rust, C++ only for CUDA or HPC;
   `tardis/ncat-cpp` stays a branch. For the sheaf, his 11-20 word at the Mac allows "some flavor of c or rust".
   (His 11-07 request for C++ on issue #2 came before both.)
4. Tardis's branches merge in trains under section 2, on Andy's 10-27 word, and Defiant's on his 11-09 word. Law
   revision 2's draft (layer 263d19b8) writes both into section 2 for him to sign.

## Where the detail is

- The law: `station_instructions`, with its reviewed text in [docs/station-law.md](docs/station-law.md).
- Procedures for Andy's ships: [CLAUDE.md](CLAUDE.md). Checklists: [docs/checklists.md](docs/checklists.md).
- History: [HANDOFF.md](HANDOFF.md) stops at 2026-10-15. Its notes on the station's units, its backups and the
  wormhole still describe what runs.
