.DEFAULT_GOAL := help
PYTHON_VERSION ?= 3.13
ENGRAM_ARGS ?=
CHAT_ARGS ?=
SERVE_ARGS ?=
SESSION_ARGS ?= list
ADNA_ARGS ?= --help
RUNTIME_CONFIG ?= $(HOME)/.config/superyak/runtime.json
RUNTIME_ARGS ?=
STAMPEDE_PYTHON ?= $(CURDIR)/engram/.venv/bin/python
STAMPEDE_CONFIG ?= $(CURDIR)/.engram/stampede/config.json
STAMPEDE_ARGS ?=
RESEARCH_POC_ARGS ?=
RESEARCH_POC_PYTHON ?= $(CURDIR)/engram/.venv/bin/python
RESEARCH_TASK_ARGS ?= --help
RESEARCH_TASK_PYTHON ?= $(CURDIR)/engram/.venv/bin/python
SWARM_PYTHON ?= $(RESEARCH_TASK_PYTHON)
LEAD_PROBE_ARGS ?= --help
ATLAS_PYTHON ?= $(CURDIR)/atlas/.venv/bin/python
ATLAS_PROJECT ?= $(CURDIR)/.engram/atlas/project
ATLAS_ARGS ?= --help
HOME_DATA ?= $(CURDIR)/.engram/home
STATION ?= https://smart.tail7db420.ts.net
DOOR ?= https://smart.tail7db420.ts.net:8443
DOCK_ARGS ?=
AGENT_PYTHON ?= python3
STATION_DATA ?= $(HOME)/.local/share/superyak/lighthouse
STATION_BACKUPS ?= $(HOME)/.local/share/superyak/backups/station
SYSTEMD_USER ?= $(HOME)/.config/systemd/user
WORMHOLE_HOME ?= $(HOME)/.local/share/superyak/wormhole
STATION_VAULT_REPO ?= $(HOME)/aDNA/Station.aDNA.git
KEY_FILE ?=
APPROVER ?= andy
ID ?=
OUTPUT ?=
BACKUP ?=
DB ?=
USE ?=
LANE ?=
IMPRINTS ?= $(HOME)/.engram/imprints
REPLACED ?=
UNPAIR ?=
IMPRINT_ARGS ?=
PLAN ?=
START ?=
LIMIT ?=
DAYS ?=
ENGRAM_PROJECT_ROOT ?= $(CURDIR)
SUPERYAK_HOME ?= $(HOME)/.superyak
GRANTEE ?=
GRANT ?=
HOURS = 720
BUDGET = 10
ACTIONS = add,remove
# First rail (docs/superpowers/specs/2026-10-27-first-rail-lessons-design.md): the peer a lessons target reads (the
# station's on the Pi; each other peer passes its own), the ship the origin's record names, and the lessons command.
LESSONS_DATA ?= $(STATION_DATA)
LESSONS_SHIP ?= rio-grande
CONFIRM ?=
OWNER ?=
FILE ?=
NEAR ?=
RESTART ?=
LESSON ?=
HOW ?=
HOOK ?=
LESSONS_UNITS := superyak-lessons-index.service superyak-lessons-index.timer
LESSONS = uv run --locked --project peer python -m superyak_peer.lessons
# Spec 2026-10-14 S8, S9: the files make station-units installs, and the services that get the alert drop-in: the five,
# and any project ship's watcher on this machine (a later one gets it when make station-units runs again).
STATION_UNITS := superyak-backup.service superyak-backup.timer superyak-restore-test.service superyak-restore-test.timer superyak-imprint-sweep.service superyak-imprint-sweep.timer superyak-alert@.service
ALERTED_SERVICES = superyak-lighthouse superyak-door superyak-ship superyak-odo superyak-wormhole superyak-federate superyak-federation-listen $(patsubst %.service,%,$(notdir $(wildcard $(SYSTEMD_USER)/superyak-ship-*.service)))
# Federation pull plan SF10, SF11: make federation-units installs these on any peer, apart from station-units, which
# would start the station's own backups and restore tests on Tardis.
FEDERATION_UNITS := superyak-federate.service superyak-federation-listen.service
# Ship home and crossing plan P9: --crossing-socket or nothing, from the command line only (an exported value is ignored,
# so a rollback that reruns make federation-units without it always turns the socket off).
FEDERATE_ARGS =
HOME_DEMO_DATA ?= $(CURDIR)/.engram/home-demo
HOME_PORT ?= 7435
HOME_ARGS ?=
TUNING_ARGS ?= --help
TUNING_EXTRA ?= train

PEER_BUNDLE ?= $(CURDIR)/superyak-peer-source.tar.gz

.PHONY: merge-sitting imprint-plan imprint-read imprint-send imprint-status imprint-withdraw imprint-shorten imprint-verify station-imprints station-imprint-admit station-imprint-use station-imprint-use-run station-imprint-delete dock kick install-hooks station-share-link station-pending station-approve station-deny station-rooms station-trust-list station-trust-grant station-pair-trusted station-bridge station-unbridge station-add-ship station-open-room station-moderate station-unmoderate station-backup station-restore-test station-restore-reconcile station-journal station-carry-nonces station-alerts station-units station-units-remove embedder-keep-loaded federation-units federation-units-remove wormhole-personas wormhole-key setup-agent check-agent setup-team check-team setup-tuning check-tuning tuning setup-peer check-peer home home-demo peer-bundle help setup setup-engram setup-lighthouse setup-atlas check check-engram check-lighthouse check-atlas check-integration check-research-tasks check-swarm build-weigh atlas atlas-demo chat serve sessions adna status stampede-config stampede-plan stampede-deploy stampede-simulate stampede research-poc research-task lead-probe station-lessons-room station-lessons-add lessons-room lessons-where lessons-ship lessons-check lessons-lay lessons-list lessons-own-shown lesson-receipts lesson-segments lessons-units lessons-units-remove lessons-prompt-near lessons-timing lesson-repeat lesson-repeats join-machine-plan mutants lesson-outcome lesson-outcomes

help:
	@echo "make setup-tuning / check-tuning  Install/check clinical and biotech LoRA tools"
	@echo "make setup-team / check-team      Install/check team mode (lead + Codex/Claude workers)"
	@echo "make setup-agent / check-agent    Install/check the ship agent (station client and tools)"
	@echo "make tuning             Dataset, model, train, evaluate and Slurm CLI; TUNING_ARGS sets options"
	@echo "make setup-peer / check-peer  Install/check the standalone personal home"
	@echo "make home-demo / home    Serve the fictional demo / ordinary peer on loopback"
	@echo "make dock DOCK_ARGS='--ship NAME'  Dock this machine's agent at the station (see CLAUDE.md)"
	@echo "make station-share-link   On the Pi: create the station's reusable Tailscale share link"
	@echo "make station-pending      On the Pi: list waiting dockings and access requests by short id"
	@echo "make station-approve ID=… On the Pi: approve one (APPROVER=andy); make station-deny ID=… refuses it"
	@echo "make station-rooms     On the Pi: list the rooms you own (APPROVER=andy) by short id, and which are bridged"
	@echo "make station-pair-trusted  On the Pi: pair another machine's ship with no code, within an owner trust: CARD= ASSERTION= SHIP=<this ship>"
	@echo "make station-trust-list  On the Pi: list each owner trust and the ships it paired, with full participant ids"
	@echo "make station-trust-grant CONTACT=… DAYS=… EXPECT=…  On the Pi: show an owner trust's grant line, days, count and a confirm code; after Andy's yes at this terminal, CONFIRM=… WORDS_FILE=<his words, as typed> grants it, with no password"
	@echo "make station-bridge ID=… On the Pi: bridge a room to Stanley's aDNA lattice (adds Wormhole); make station-unbridge ID=… stops"
	@echo "make station-add-ship ID=… SHIP=…  On the Pi: add one of your own ships to a room you own (APPROVER=andy)"
	@echo "make station-open-room TITLE=… SHIPS='a b'  On the Pi: open a new room you own with your own ships (APPROVER=andy)"
	@echo "make station-moderate ID=… GRANTEE=…  On the Pi: let someone moderate a room you own (APPROVER=andy)"
	@echo "make station-unmoderate GRANT=…  On the Pi: end a moderate grant by its short id"
	@echo "make merge-sitting TRAIN=<commit id> [TREE=…] [DRY=1] [NO_PUSH=1]  On the Pi: back up, fast-forward, restart, check, push (in the background)"
	@echo "make station-backup [OUTPUT=…]  On the Pi: a checked copy of the station database (the rotation, or OUTPUT)"
	@echo "make station-restore-test [BACKUP=…]  On the Pi: boot a throwaway station from the newest copy (or BACKUP)"
	@echo "make station-restore-reconcile DB=… [REPLACED=…] [UNPAIR='id …']  On the Pi: runbook step 5 (docs/station-restore.md)"
	@echo "make station-carry-nonces ASIDE=…  On the Pi, after a rollback: runbook step 10.3 (docs/station-restore.md)"
	@echo "make station-alerts     On the Pi: show the alert queue and what is held back"
	@echo "make station-units      On the Pi: install the backup timers and the alert drop-ins; make station-units-remove undoes it"
	@echo "make station-lessons-room ID=… [CONFIRM=…]  On the Pi: show, then record, the lessons room (first rail)"
	@echo "make station-lessons-add CONTACT=…  On the Pi: Rio Grande adds a remote contact Andy vouched for to the lessons room"
	@echo "make lessons-room ID=… [CONFIRM=…]  On another peer: show, then record, the lessons room by its full id (LESSONS_DATA=this peer)"
	@echo "make lessons-where      This peer's lessons room, by its full id"
	@echo "make lessons-ship SHIP=… OWNER=…  Andy only, on another peer: a ship account with no key"
	@echo "make lessons-check SHIP=… FILE=… [COMMANDS=…]  Run this peer's checks on one lesson or retraction, without posting; COMMANDS says each command value's breadth"
	@echo "make lessons-lay FILE=…  Lay one lesson or retraction in the lessons room as this peer's own ship, after the same checks"
	@echo "make lessons-list       Each live lesson with its full id and the line that retracts it"
	@echo "make lessons-own-shown  Own lessons this machine's hook has shown (misses prompts; the last 14 days)"
	@echo "make lesson-receipts / lesson-segments  This peer's receipts, newest first / its segments per pair of ships"
	@echo "make lesson-repeat LESSON=… HOW=receipt|read HOOK=on|off  Record a repeat after a seen lesson, for this peer's ship"
	@echo "make lesson-repeats     This peer's repeat records, newest first, verified and unverified apart"
	@echo "make lesson-outcome RECEIPT=… OUTCOME=helped|misled|unused  Say once whether a lesson shown to this peer's ship helped"
	@echo "make lesson-outcomes    This peer's outcomes, newest first, with the rail's counts"
	@echo "make lessons-units      Install the lessons index timer for LESSONS_DATA; make lessons-units-remove undoes it"
	@echo "make lessons-prompt-near NEAR=on|off  Let Near run at a prompt on this peer, or not (make lessons-timing says which)"
	@echo "make lessons-timing [RESTART=1]  Section 5's measure at the bound, through this machine's embedder"
	@echo "make embedder-keep-loaded  On the Pi: drop-in so the embedder keeps its model loaded and loads it at start (no restart)"
	@echo "make wormhole-personas   On the Pi: refresh the aDNA persona map the wormhole bridge relays to"
	@echo "make wormhole-key KEY_FILE=…  On the Pi: authorize Stanley's sync key (a .pub file) for the station vault only"
	@echo "make peer-bundle         Create a new allowlisted source archive; PEER_BUNDLE selects output"
	@echo "make setup              Install all five components from their lockfiles"
	@echo "make check              Run all suites and interoperability checks"
	@echo "make check-engram       Run the Python suite"
	@echo "make check-lighthouse   Build, lint, typecheck, test, and run protocol proofs"
	@echo "make check-atlas        Run the Atlas research workbench suite"
	@echo "make check-research-tasks Run portable task tests in a separate process"
	@echo "make check-integration  Compare schemas and validate real-socket receipts"
	@echo "make mutants SPEC=… [HEAD=…]  Run a reader's mutants against a reviewed head in a scratch worktree (scripts/mutants.py)"
	@echo "make chat / make serve  Start Engram chat / its local web interface"
	@echo "make sessions           List Codex sessions; SESSION_ARGS accepts ask/result"
	@echo "make adna               Inspect aDNA projects without a model; set ADNA_ARGS"
	@echo "make status             Inspect the configured runtime without writing state"
	@echo "make stampede-config    Create the local Stampede3 connection config once"
	@echo "make stampede-plan      Inspect the campaign without connecting"
	@echo "make stampede-deploy    Stage, prepare, and submit the configured campaign"
	@echo "make stampede-simulate  Rehearse the whole small matrix locally"
	@echo "make stampede           Run status/fetch/resume using STAMPEDE_ARGS"
	@echo "make research-poc       Run/resume local Atlas research; RESEARCH_POC_ARGS sets options"
	@echo "make research-task      Export/run one frozen task; RESEARCH_TASK_ARGS sets options"
	@echo "make lead-probe         Probe an existing model endpoint; LEAD_PROBE_ARGS sets options"
	@echo "make atlas-demo         Render the public research pilot offline"
	@echo "make atlas              Atlas project CLI; ATLAS_ARGS defaults to --help"

setup: setup-engram setup-lighthouse setup-atlas setup-peer setup-tuning setup-team setup-agent

setup-engram:
	cd engram && uv sync --locked --extra dev --python "$(PYTHON_VERSION)"

setup-atlas:
	cd atlas && uv sync --locked --extra dev --extra mcp --python "$(PYTHON_VERSION)"

setup-lighthouse:
	cd lighthouse && pnpm install --frozen-lockfile
	cd lighthouse && pnpm build

# One heavy job at a time on a shared machine (scripts/heavy.sh says how, and how to turn it off).
HEAVY = "$(CURDIR)/scripts/heavy.sh" --

check: check-engram check-lighthouse check-atlas check-integration check-research-tasks check-swarm check-peer check-tuning check-team check-agent

check-engram:
	cd engram && LIGHTHOUSE_REPO="$(CURDIR)/lighthouse" $(HEAVY) uv run --locked --extra dev python -m pytest -q -ra --tb=short

check-atlas:
	cd atlas && $(HEAVY) uv run --locked --extra dev --extra mcp python -m pytest -q -ra --tb=short

check-research-tasks:
	$(HEAVY) "$(RESEARCH_TASK_PYTHON)" -m pytest tests/research_tasks -q -ra --tb=short

# The swarm modules (docs/superpowers/specs/2026-12-01-swarm-modules-design.md): the suite, then the tiny pipeline
# (3 agents, 1 world) end to end under the memory watchdog. Its few KB of output stay in a fresh mktemp directory.
# Arm R's library (spec docs/superpowers/specs/2026-12-06-maps-layout.md, decision 9): std only, built offline; its
# own tests run in check-swarm, and R's Python tests fail without it, never skip.
CARGO ?= $(shell command -v cargo 2>/dev/null || echo $(HOME)/.cargo/bin/cargo)
build-weigh:
	cd swarm/native/weigh && $(HEAVY) "$(CARGO)" build --offline --release

check-swarm: build-weigh
	cd swarm/native/weigh && $(HEAVY) "$(CARGO)" test --offline --release
	PYTHONDONTWRITEBYTECODE=1 $(HEAVY) "$(SWARM_PYTHON)" -m pytest tests/swarm -q -ra --tb=short -p no:cacheprovider
	out=$$(mktemp -d) && $(HEAVY) "$(SWARM_PYTHON)" -m swarm.watchdog --limit-mb 2048 --timeout 60 -- \
		"$(SWARM_PYTHON)" -m swarm.run swarm/pipelines/tiny.json "$$out/run"

check-lighthouse:
	cd lighthouse && $(HEAVY) sh -c 'pnpm check && pnpm proof && pnpm recall:proof'

check-integration:
	cd engram && $(HEAVY) uv run --locked --extra dev python ../scripts/check_integration.py
	cd engram && ENGRAM_REQUIRE_LIGHTHOUSE_INTEROP=1 LIGHTHOUSE_REPO="$(CURDIR)/lighthouse" $(HEAVY) uv run --locked --extra dev python -m pytest tests/test_lighthouse_interop.py -q -ra --tb=short
	$(HEAVY) "$(ATLAS_PYTHON)" scripts/check_atlas_integration.py

atlas-demo:
	"$(ATLAS_PYTHON)" scripts/atlas.py --project "$(ATLAS_PROJECT)"

atlas:
	"$(ATLAS_PYTHON)" atlas/scripts/atlas_research.py --project "$(ATLAS_PROJECT)" $(ATLAS_ARGS)

chat:
	cd engram && uv run --locked python -m context_cli $(ENGRAM_ARGS) chat $(CHAT_ARGS)

serve:
	cd engram && uv run --locked python -m context_cli $(ENGRAM_ARGS) serve $(SERVE_ARGS)

sessions:
	cd engram && uv run --locked python -m session_cli $(SESSION_ARGS)

adna:
	@cd engram && uv run --locked python -m adna_cli $(ADNA_ARGS)

status:
	engram/.venv/bin/python scripts/runtime.py --config "$(RUNTIME_CONFIG)" $(RUNTIME_ARGS) status

stampede-config:
	@mkdir -p "$$(dirname "$(STAMPEDE_CONFIG)")"
	@test -f "$(STAMPEDE_CONFIG)" || cp deploy/stampede/config.example.json "$(STAMPEDE_CONFIG)"
	@echo "Stampede3 configuration: $(STAMPEDE_CONFIG)"

stampede-plan: stampede-config
	"$(STAMPEDE_PYTHON)" -m deploy.stampede plan --config "$(STAMPEDE_CONFIG)"

stampede-deploy:
	"$(STAMPEDE_PYTHON)" -m deploy.stampede deploy --config "$(STAMPEDE_CONFIG)"

stampede-simulate:
	"$(STAMPEDE_PYTHON)" -m deploy.stampede simulate $(STAMPEDE_ARGS)

stampede:
	"$(STAMPEDE_PYTHON)" -m deploy.stampede $(STAMPEDE_ARGS)

research-poc:
	"$(RESEARCH_POC_PYTHON)" -m research_poc $(RESEARCH_POC_ARGS)

research-task:
	"$(RESEARCH_TASK_PYTHON)" -m research_tasks $(RESEARCH_TASK_ARGS)

lead-probe:
	"$(STAMPEDE_PYTHON)" -m deploy.stampede.probe $(LEAD_PROBE_ARGS)

setup-team:
	cd team && uv sync --locked --extra dev --python "$(PYTHON_VERSION)"

check-team:
	cd team && $(HEAVY) uv run --locked --extra dev python -m pytest -q -ra --tb=short

setup-agent:
	cd agent && uv sync --locked --extra dev --python "$(PYTHON_VERSION)"

# Refuse a push to the public repo of what the history scrub removed (docs/checklists.md, Before any push). Run it
# after this target is on main: the path is the checkout's own, and a missing hook fails open. The hook also needs
# ~/.superyak/scrub-terms (mode 0600, copied unread from the Pi over SSH); without it every push to the public repo is refused.
install-hooks:
	git config core.hooksPath "$(CURDIR)/scripts/git-hooks"
	@echo 'pre-push hook installed for every worktree of this clone'

# Print one line per mention of this ship or reply to its post; run it under Claude Code's Monitor.
kick:
	@$(AGENT_PYTHON) -u agent/run_agent.py kick

check-agent:
	cd agent && $(HEAVY) uv run --locked --extra dev python -m pytest -q -ra --tb=short

MUTANTS_SCRATCH ?= /var/tmp

mutants:
	@test -n "$(SPEC)" || { echo 'Usage: make mutants SPEC=<spec.json> [HEAD=<reviewed head>] [MUTANTS_SCRATCH=/var/tmp] (scripts/mutants.py says what a spec holds)'; exit 2; }
	$(HEAVY) python3 -I scripts/mutants.py "$(SPEC)" --scratch "$(MUTANTS_SCRATCH)"$(if $(HEAD), --head "$(HEAD)")

setup-peer:
	cd peer && uv sync --locked --python "$(PYTHON_VERSION)"

check-peer:
	cd peer && $(HEAVY) uv run --locked python -m pytest -q -ra --tb=short

home-demo:
	uv run --locked --project peer python -m superyak_peer demo --data-dir "$(HOME_DEMO_DATA)"
	uv run --locked --project peer python -m superyak_peer serve --local-demo --data-dir "$(HOME_DEMO_DATA)" --port "$(HOME_PORT)" $(HOME_ARGS)

dock:
	@$(AGENT_PYTHON) -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo 'superyak-agent needs Python 3.11 or newer. With uv installed: make dock AGENT_PYTHON="uv run --no-project --python 3.13 python" DOCK_ARGS=...'; exit 2; }
	$(AGENT_PYTHON) agent/run_agent.py dock --station "$(STATION)" --door "$(DOOR)" $(DOCK_ARGS)

station-share-link:
	python3 peer/scripts/share_link.py

station-pending:
	uv run --locked --project peer python -m superyak_peer station-pending --data-dir "$(STATION_DATA)" --as "$(APPROVER)"

station-deny:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<short id from make station-pending> [APPROVER=andy]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer $@ --data-dir "$(STATION_DATA)" --id "$(ID)" --as "$(APPROVER)" --imprints-dir "$(IMPRINTS)"

# The owner's imprint targets (I 13). They run on the owner's machine: the agent over the ship key, and the engram
# commands from engram/. imprint-plan passes the directory make ran in, so the default store (I 5.1) is found from
# there and not from engram/; --store in IMPRINT_ARGS still wins.
OWNER_AGENT = $(AGENT_PYTHON) agent/run_agent.py imprint
OWNER_ENGRAM = cd engram && uv run --locked python imprint.py
# Shell fragment: sets dirs to the local imprint folders (those sent from here) that start with $(ID), all when ID is empty.
OWNER_DIRS = dirs=$$(for d in "$(SUPERYAK_HOME)"/imprints/*/; do d=$${d%/}; test -f "$$d/send.json" && case "$${d\#\#*/}" in "$(ID)"*) echo "$$d";; esac; done)

imprint-plan:
	$(OWNER_AGENT) context
	$(OWNER_ENGRAM) plan --project-root "$(ENGRAM_PROJECT_ROOT)" $(IMPRINT_ARGS)

imprint-read:
	@test -n "$(PLAN)" || { echo 'Usage: make $@ PLAN=<first 4+ characters of a plan> [START=0 LIMIT=1]'; exit 2; }
	$(OWNER_ENGRAM) read --plan "$(PLAN)"$(if $(START), --start "$(START)")$(if $(LIMIT), --limit "$(LIMIT)")

# The engram step asks the ledger again before each send (store-imprint revision 9). Its exit 5 means it refused while
# a request is at the station: the agent's send --refused then withdraws an unfinished one and says what was held.
imprint-send:
	@test -n "$(PLAN)" || { echo 'Usage: make $@ PLAN=<first 4+ characters of a plan>'; exit 2; }
	rc=0; ($(OWNER_ENGRAM) build --plan "$(PLAN)" --if-needed) || rc=$$?; \
	  if [ $$rc -eq 5 ]; then $(OWNER_AGENT) send --plan "$(PLAN)" --refused; exit $$?; fi; \
	  [ $$rc -eq 0 ] || exit $$rc; \
	  $(OWNER_AGENT) send --plan "$(PLAN)"

# What the station says, then each local imprint's receipts checked and entered in the use list. A failing step does not
# stop the others; the target fails if any did.
imprint-status:
	@$(OWNER_DIRS); fail=0; \
	test -z "$(ID)" -o -n "$$dirs" || { echo 'There is no imprint "$(ID)" sent from this machine.'; exit 2; }; \
	$(OWNER_AGENT) status$(if $(ID), --id "$(ID)") || fail=1; \
	for d in $$dirs; do \
	  uv run --locked --project peer python -m superyak_peer verify-imprint --dir "$$d" --home "$(SUPERYAK_HOME)" || fail=1; \
	  (cd engram && uv run --locked python imprint.py import-receipts --id "$$(basename "$$d")" --superyak-home "$(SUPERYAK_HOME)") || fail=1; \
	done; exit $$fail

imprint-withdraw:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<first 4+ characters of the imprint id>'; exit 2; }
	$(OWNER_AGENT) withdraw --id "$(ID)"

imprint-shorten:
	@test -n "$(ID)" -a -n "$(DAYS)" || { echo 'Usage: make $@ ID=<first 4+ characters of the imprint id> DAYS=<days from now>'; exit 2; }
	$(OWNER_AGENT) shorten --id "$(ID)" --days "$(DAYS)"

imprint-verify:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<first 4+ characters of the imprint id>'; exit 2; }
	@$(OWNER_DIRS); \
	n=$$(printf '%s' "$$dirs" | grep -c .); \
	[ "$$n" -eq 1 ] || { if [ "$$n" -eq 0 ]; then echo 'There is no imprint "$(ID)" sent from this machine.'; else echo 'More than one imprint starts with "$(ID)"; give more of its characters.'; fi; exit 2; }; \
	uv run --locked --project peer python -m superyak_peer verify-imprint --dir "$$dirs" --home "$(SUPERYAK_HOME)"

# Imprints (I 10, 12; R15, R20, R23, R29, D42). The peer's commands, the imprint job lock, and the one unit recipe.
PEER_CLI = uv run --locked --project peer python -m superyak_peer
PEER_IMPRINT_ARGS = --data-dir "$(STATION_DATA)" --as "$(APPROVER)" --imprints-dir "$(IMPRINTS)"
# Variables given on the command line (or the environment) go on to the unit's make; the defaults need no passing.
UNIT_VARS = $(foreach v,IMPRINTS STATION_DATA APPROVER,$(if $(filter-out file default undefined,$(origin $(v))),$(v)="$($(v))"))
# Shell fragment: sets lock to flock's status: 0 free, 1 held (util-linux), anything else (66: no imprints root) not takeable.
JOBS_LOCK_CHECK = flock -n "$(IMPRINTS)/.jobs.lock" true; lock=$$?

# The admission unit, written once; $(1) is the full imprint id (a shell expression).
define ADMISSION_UNIT
systemd-run --user --unit=superyak-imprint-admit-$(1) --collect -p MemoryMax=512M -p MemorySwapMax=0 -p LimitDATA=512M --setenv=OPENBLAS_NUM_THREADS=1 -p RuntimeMaxSec=3600 -p TimeoutStopSec=60 flock -n "$(IMPRINTS)/.jobs.lock" make -C "$(CURDIR)" $(UNIT_VARS) station-imprint-admit ID=$(1)
endef

station-approve:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<short id from make station-pending> [APPROVER=andy]'; exit 2; }
	@out=$$($(PEER_CLI) station-approve --data-dir "$(STATION_DATA)" --id "$(ID)" --as "$(APPROVER)" --imprints-dir "$(IMPRINTS)"); status=$$?; \
	printf '%s\n' "$$out" | grep -v '^ADMIT: ' || true; \
	test $$status -eq 0 || exit $$status; \
	id=$$(printf '%s\n' "$$out" | sed -n 's/^ADMIT: \([0-9a-f-]\{36\}\)$$/\1/p' | head -n 1); \
	test -n "$$id" || exit 0; \
	short=$$(printf '%.4s' "$(ID)"); \
	$(JOBS_LOCK_CHECK); \
	if [ $$lock -eq 1 ]; then echo "Approved $$short, but another imprint job is running, so its admission waits. Run make station-imprint-admit when that job ends."; exit 1; \
	elif [ $$lock -ne 0 ]; then echo "Approved $$short, but the imprint job lock can't be taken: $$lock. Run make station-imprint-admit when that is fixed."; exit 1; fi; \
	$(call ADMISSION_UNIT,$$id) || { echo "Approved $$short, but its admission did not start. Run make station-imprint-admit."; exit 1; }

station-imprints:
	$(PEER_CLI) station-imprints $(PEER_IMPRINT_ARGS)

# With ID=<full imprint id>: begin, admit only when begin allows it (R24), then the sync whatever happened (this is what the
# unit runs). Without: start the unit for the first approved imprint whose admission never began (R29).
station-imprint-admit:
ifeq ($(ID),)
	@ids=$$($(PEER_CLI) station-imprints $(PEER_IMPRINT_ARGS) --awaiting-admission) || exit 1; \
	first=; more=0; \
	for id in $$ids; do \
	  test "$$(systemctl --user show -p LoadState --value superyak-imprint-admit-$$id)" = loaded && continue; \
	  if [ -z "$$first" ]; then first=$$id; else more=$$((more + 1)); fi; \
	done; \
	test -n "$$first" || { echo 'No approved imprint is waiting for its admission to start.'; exit 0; }; \
	$(JOBS_LOCK_CHECK); \
	if [ $$lock -eq 1 ]; then echo "Another imprint job is running on the station; try again when it ends."; exit 1; \
	elif [ $$lock -ne 0 ]; then echo "the imprint job lock can't be taken: $$lock"; exit 1; fi; \
	id=$$first; short=$$(printf '%.4s' "$$id"); \
	$(call ADMISSION_UNIT,$$id) || { echo "The admission of $$short did not start."; exit 1; }; \
	if [ $$more -eq 1 ]; then echo "Started the admission of $$short in the background; 1 more waits. Run make station-imprint-admit again."; \
	elif [ $$more -eq 0 ]; then echo "Started the admission of $$short in the background; no more wait."; \
	else echo "Started the admission of $$short in the background; $$more more wait. Run make station-imprint-admit again."; fi
else
	@$(PEER_CLI) station-imprint-admit-begin $(PEER_IMPRINT_ARGS) --id "$(ID)"; begin=$$?; admit=0; \
	if [ $$begin -eq 0 ]; then uv run --locked --project engram python engram/imprint.py admit --id "$(ID)" --imprints-dir "$(IMPRINTS)" --verify-cmd "uv run --locked --project $(CURDIR)/peer python -m superyak_peer verify-imprint" || admit=$$?; fi; \
	$(PEER_CLI) station-imprint-sync $(PEER_IMPRINT_ARGS); sync=$$?; \
	test $$begin -ne 0 && exit $$begin; test $$admit -ne 0 && exit $$admit; exit $$sync
endif

station-imprint-use:
	@test -n "$(ID)" -a -n "$(USE)" || { echo 'Usage: make $@ ID=<short id from make station-imprints> USE=trail-evaluation [LANE=<lane>]'; exit 2; }
	@id=$$($(PEER_CLI) station-imprints $(PEER_IMPRINT_ARGS) --resolve "$(ID)") || exit 2; \
	env=$$($(PEER_CLI) station-imprint-unit-env) || exit 2; \
	short=$$(printf '%.4s' "$$id"); \
	$(JOBS_LOCK_CHECK); \
	if [ $$lock -eq 1 ]; then echo "Another imprint job is running on the station; try again when it ends."; exit 3; \
	elif [ $$lock -ne 0 ]; then echo "the imprint job lock can't be taken: $$lock"; exit 1; fi; \
	eval "set -- $$env"; \
	if systemd-run --user --unit=superyak-imprint-use-$$id --collect -p MemoryMax=512M -p MemorySwapMax=0 -p LimitDATA=512M --setenv=OPENBLAS_NUM_THREADS=1 -p RuntimeMaxSec=1800 -p TimeoutStopSec=60 "$$@" flock -n "$(IMPRINTS)/.jobs.lock" make -C "$(CURDIR)" $(UNIT_VARS) station-imprint-use-run ID=$$id USE="$(USE)"$(if $(LANE), LANE="$(LANE)"); then \
	  echo "Started a use of $$short in the background; see make station-imprints."; \
	elif [ "$$(systemctl --user show -p LoadState --value superyak-imprint-use-$$id)" = loaded ]; then \
	  echo "A use of $$short is already running; see make station-imprints."; exit 3; \
	else echo "The use of $$short did not start."; exit 1; fi

# What the use unit runs (R23): the begin step prints the use id, imprint.py runs the use, the sync records how it ended.
station-imprint-use-run:
	@test -n "$(ID)" -a -n "$(USE)" || { echo 'Usage: make $@ ID=<full imprint id> USE=trail-evaluation [LANE=<lane>]'; exit 2; }
	@use_id=$$($(PEER_CLI) station-imprint-use-begin $(PEER_IMPRINT_ARGS) --id "$(ID)" --use "$(USE)"); begin=$$?; run=0; \
	if [ $$begin -eq 0 ]; then uv run --locked --project engram python engram/imprint.py use --id "$(ID)" --use-id "$$use_id" --imprints-dir "$(IMPRINTS)"$(if $(LANE), --lane "$(LANE)") || run=$$?; fi; \
	$(PEER_CLI) station-imprint-sync $(PEER_IMPRINT_ARGS); sync=$$?; \
	test $$begin -ne 0 && exit $$begin; test $$run -ne 0 && exit $$run; exit $$sync

station-imprint-delete:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<short id from make station-imprints> [APPROVER=andy]'; exit 2; }
	$(PEER_CLI) station-imprint-delete $(PEER_IMPRINT_ARGS) --id "$(ID)"

station-rooms:
	uv run --locked --project peer python -m superyak_peer station-rooms --data-dir "$(STATION_DATA)" --as "$(APPROVER)"

station-trust-list:
	uv run --locked --project peer python -m superyak_peer station-trust-list --data-dir "$(STATION_DATA)"

# Owner trust at the terminal (machine trust spec, revision 6). Andy's words never pass through a shell or make: Rio
# Grande writes them, exactly as he typed them, to a file with its file tool, and WORDS_FILE names that file. Make
# neither expands nor exports CONTACT, DAYS, EXPECT, CONFIRM, WORDS_FILE or the old WORDS: unexport keeps each out of
# every recipe's environment (GNU Make exports, and so expands, every command-line variable unless told not to), and
# $(value ...) hands each one, unexpanded, to its own TG_ variable, which reaches the recipe through the environment,
# never as shell text. No other recipe reads these names from its environment. A set WORDS is refused, pointing to
# WORDS_FILE, and a CONTACT shaped like a pairing code is refused before the command runs, unshown.
unexport CONTACT DAYS EXPECT CONFIRM WORDS_FILE WORDS
station-trust-grant: export TG_CONTACT = $(value CONTACT)
station-trust-grant: export TG_DAYS = $(value DAYS)
station-trust-grant: export TG_EXPECT = $(value EXPECT)
station-trust-grant: export TG_CONFIRM = $(value CONFIRM)
station-trust-grant: export TG_WORDS_FILE = $(value WORDS_FILE)
station-trust-grant: export TG_WORDS_GIVEN = $(if $(value WORDS),yes)
station-trust-grant:
	@test -z "$$TG_WORDS_GIVEN" || { echo 'WORDS= is not taken here (make and a shell would read his words first): write Andy'"'"'s words to a file with the file tool, exactly as typed, and pass WORDS_FILE=<that file>'; exit 2; }
	@test -n "$$TG_CONTACT" && test -n "$$TG_DAYS" && test -n "$$TG_EXPECT" || { echo 'Usage: make station-trust-grant CONTACT=<contact short id> DAYS=90 EXPECT=1 [CONFIRM=<code> WORDS_FILE=<file holding Andy'"'"'s words as typed>] [APPROVER=andy]'; exit 2; }
	@c=$$(printf '%s' "$$TG_CONTACT" | tr -d '[:space:]-'); case "$$c" in *[!0-9a-fA-F]*) ;; *) test "$${#c}" -ne 32 || { echo "CONTACT takes a contact's short id; this one has a pairing code's shape (32 hex), so it isn't taken (not shown, in case it was a code)"; exit 2; };; esac
	uv run --locked --project peer python -m superyak_peer station-trust-grant --data-dir "$(STATION_DATA)" --contact "$$TG_CONTACT" --days "$$TG_DAYS" --expect "$$TG_EXPECT" --as "$(APPROVER)"$${TG_CONFIRM:+ --confirm "$$TG_CONFIRM"}$${TG_WORDS_FILE:+ --words-file="$$TG_WORDS_FILE"}

# CARD, ASSERTION and SHIP reach the recipe through the environment, never as shell text: a `$(...)` or a backtick in
# a path stays a string.
station-pair-trusted: export PT_CARD = $(CARD)
station-pair-trusted: export PT_ASSERTION = $(ASSERTION)
station-pair-trusted: export PT_SHIP = $(SHIP)
station-pair-trusted:
	@test -n "$$PT_CARD" && test -n "$$PT_ASSERTION" && test -n "$$PT_SHIP" || { echo 'Usage: make station-pair-trusted CARD=<card file> ASSERTION=<assertion file> SHIP=<this ship username> (both files from export-ship on the other machine)'; exit 2; }
	uv run --locked --project peer python -m superyak_peer pair-trusted --data-dir "$(STATION_DATA)" --card "$$PT_CARD" --assertion "$$PT_ASSERTION" --as "$$PT_SHIP"

station-bridge station-unbridge:
	@test -n "$(ID)" || { echo 'Usage: make $@ ID=<short id from make station-rooms> [APPROVER=andy]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer $@ --data-dir "$(STATION_DATA)" --id "$(ID)" --as "$(APPROVER)"

station-open-room:
	@test -n "$$TITLE" && test -n "$$SHIPS" || { echo "Usage: make station-open-room TITLE='<title>' SHIPS='<ship> <ship>' [APPROVER=andy]"; exit 2; }
	@set -f; ships=; for s in $$SHIPS; do ships="$$ships --ship $$s"; done; \
	uv run --locked --project peer python -m superyak_peer station-open-room --data-dir "$(STATION_DATA)" --title "$$TITLE" $$ships --as "$(APPROVER)"

station-add-ship:
	@test -n "$(ID)" && test -n "$(SHIP)" || { echo 'Usage: make station-add-ship ID=<short id from make station-rooms> SHIP=<ship username> [APPROVER=andy]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-add-ship --data-dir "$(STATION_DATA)" --id "$(ID)" --ship "$(SHIP)" --as "$(APPROVER)"

station-moderate:
	@test -n "$(ID)" && test -n "$(GRANTEE)" || { echo 'Usage: make station-moderate ID=<short id from make station-rooms> GRANTEE=<username> [HOURS=720] [BUDGET=10] [ACTIONS=add,remove] [APPROVER=andy]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-moderate --data-dir "$(STATION_DATA)" --id "$(ID)" --grantee "$(GRANTEE)" --hours "$(HOURS)" --budget "$(BUDGET)" --actions "$(ACTIONS)" --as "$(APPROVER)"

station-unmoderate:
	@test -n "$(GRANT)" || { echo 'Usage: make station-unmoderate GRANT=<grant short id> [APPROVER=andy]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-unmoderate --data-dir "$(STATION_DATA)" --grant "$(GRANT)" --as "$(APPROVER)"

merge-sitting:
	@test -n "$$TRAIN" || { echo 'Usage: make merge-sitting TRAIN=<approved train commit id> [TREE=<tree the verdict named>] [DRY=1] [NO_PUSH=1]; minutes long: run it in the background'; exit 2; }
	uv run --locked --project peer python -m superyak_peer merge-sitting --repo "$(CURDIR)" --train "$$TRAIN" --host "$(patsubst https://%,%,$(STATION))" --data-dir "$(STATION_DATA)" --backup-dir "$(STATION_BACKUPS)"$${TREE:+ --tree "$$TREE"}$${DRY:+ --dry-run}$${NO_PUSH:+ --no-push}

station-backup:
	uv run --locked --project peer python -m superyak_peer station-backup --data-dir "$(STATION_DATA)" --backup-dir "$(STATION_BACKUPS)"$(if $(OUTPUT), --output "$(OUTPUT)")

station-journal:
	@test -n "$(MODE)" || { echo 'Usage: make station-journal MODE=wal|delete (with every station unit stopped: runbook step 3)'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-journal --data-dir "$(STATION_DATA)" --mode "$(MODE)"

station-restore-test:
	uv run --locked --project peer python -m superyak_peer station-restore-test --backup-dir "$(STATION_BACKUPS)"$(if $(BACKUP), --backup "$(BACKUP)")

station-restore-reconcile:
	@test -n "$(DB)" || { echo 'Usage: make station-restore-reconcile DB=<the staged restored.sqlite3> [REPLACED=<the set-aside peer.sqlite3>] [UNPAIR="<peer id> …"]'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-restore-reconcile --db "$(DB)" --live-data-dir "$(STATION_DATA)"$(if $(REPLACED), --replaced "$(REPLACED)")$(foreach peer,$(UNPAIR), --unpair "$(peer)")

station-carry-nonces:
	@test -n "$(ASIDE)" || { echo 'Usage: make station-carry-nonces ASIDE="$$ASIDE" (this restore'"'"'s directory, runbook step 10.3)'; exit 2; }
	uv run --locked --project peer python -m superyak_peer station-carry-nonces --data-dir "$(STATION_DATA)" --aside "$(ASIDE)"

station-alerts:
	uv run --locked --project peer python -m superyak_peer station-alerts --data-dir "$(STATION_DATA)"

# PEER reaches the recipe through the environment, never as shell text (the fresh reader's finding 3): a `$(...)` or a
# backtick in it stays a string, and the CLI refuses anything but 64 lowercase hex.
join-machine-plan: export JOIN_PEER = $(PEER)
join-machine-plan:
	@test -n "$$JOIN_PEER" || { echo 'Usage: make join-machine-plan PEER=<that peer'"'"'s full id> (read-only: what is left to bring it into the lessons room, and whose)'; exit 2; }
	uv run --locked --project peer python -m superyak_peer join-plan --data-dir "$(STATION_DATA)" --peer "$$JOIN_PEER"

station-lessons-room:
	@test -n "$(ID)" || { echo 'Usage: make station-lessons-room ID=<short id from make station-rooms> [PEERS="<paired peer id> …"] [CONFIRM=<the code it showed>] [LESSONS_SHIP=rio-grande] [APPROVER=andy]'; exit 2; }
	@for p in $(PEERS); do case "$$p" in *[!0-9a-f]*) echo "PEERS takes full peer ids (64 hex characters); one word of $${#p} characters isn't (not shown, in case it was a code)"; exit 2;; esac; test "$${#p}" -eq 64 || { echo "PEERS takes full peer ids (64 hex characters); one word of $${#p} characters isn't (not shown, in case it was a code)"; exit 2; }; done
	$(LESSONS) station-room --data-dir "$(STATION_DATA)" --id "$(ID)" --as "$(APPROVER)" --ship "$(LESSONS_SHIP)"$(foreach p,$(PEERS), --peer $(p))$(if $(CONFIRM), --confirm "$(CONFIRM)")

station-lessons-add:
	@test -n "$(CONTACT)" || { echo 'Usage: make station-lessons-add CONTACT=<contact short id, as make station-lessons-room shows it in parentheses>'; exit 2; }
	@c=$$(printf '%s' "$(CONTACT)" | tr -d '[:space:]-'); case "$$c" in *[!0-9a-fA-F]*) ;; *) test "$${#c}" -ne 32 || { echo "CONTACT takes a contact's short id; this one has a pairing code's shape (32 hex), so it isn't taken (not shown, in case it was a code)"; exit 2; };; esac
	$(LESSONS) station-add --data-dir "$(STATION_DATA)" --contact "$(CONTACT)"

lessons-room:
	@test -n "$(ID)" || { echo 'Usage: make lessons-room ID=<origin peer id>:<room id> [CONFIRM=<the code it showed>] [LESSONS_DATA=<this peer data dir>]'; exit 2; }
	$(LESSONS) room --data-dir "$(LESSONS_DATA)" --id "$(ID)"$(if $(CONFIRM), --confirm "$(CONFIRM)")

lessons-where:
	$(LESSONS) where --data-dir "$(LESSONS_DATA)"

lessons-ship:
	@test -n "$(SHIP)" && test -n "$(OWNER)" || { echo 'Usage, Andy only: make lessons-ship SHIP=<ship username> OWNER=<his username on this peer> [LESSONS_DATA=…]'; exit 2; }
	$(LESSONS) ship --data-dir "$(LESSONS_DATA)" --username "$(SHIP)" --owner "$(OWNER)"

lessons-check:
	@test -n "$(SHIP)" && test -n "$(FILE)" || { echo 'Usage: make lessons-check SHIP=<ship username> FILE=<one lesson or retraction, no final newline> [COMMANDS=<your recent Bash commands, one JSON string per line: says how many each value matches>] [SHOW=1: and which, on this screen only] [LESSONS_DATA=…]'; exit 2; }
	$(LESSONS) check --data-dir "$(LESSONS_DATA)" --ship "$(SHIP)"$(if $(COMMANDS), --commands "$(COMMANDS)")$(if $(SHOW), --show) < "$(FILE)"

lessons-lay:
	@test -n "$(FILE)" || { echo 'Usage: make lessons-lay FILE=<one lesson or retraction, no final newline> [LESSONS_DATA=…]: as this peer'"'"'s own ship'; exit 2; }
	$(LESSONS) lay --data-dir "$(LESSONS_DATA)" < "$(FILE)"

# Own lessons spec: a local count only. It misses own lessons shown at a prompt (the hook writes nothing there) and
# covers the STATE_DAYS (14) a session record lives.
lessons-own-shown:
	@PYTHONPATH=agent python3 -I -c 'import sys; sys.path.insert(0, "agent"); from superyak_agent import lessons_hook as lh; print("own lessons shown, summed over this machine'"'"'s session records:", lh.own_shown(sys.argv[1])); print("This misses own lessons shown at a prompt, and covers only the last 14 days (a record lives STATE_DAYS).")' "$(HOME)/.superyak/lessons-hook.installed.json"

lessons-list:
	$(LESSONS) list --data-dir "$(LESSONS_DATA)"

lesson-receipts:
	$(LESSONS) receipts --data-dir "$(LESSONS_DATA)"

lesson-segments:
	$(LESSONS) segments --data-dir "$(LESSONS_DATA)"

# First rail section 7.1: the ship is the one this peer's record names, never a variable.
lesson-repeat:
	@test -n "$(LESSON)" && test -n "$(HOW)" && test -n "$(HOOK)" || { echo 'Usage: make lesson-repeat LESSON=<full lesson id or short form> HOW=receipt|read HOOK=on|off [LESSONS_DATA=…]'; exit 2; }
	$(LESSONS) repeat --data-dir "$(LESSONS_DATA)" "$(LESSON)" --how "$(HOW)" --hook "$(HOOK)"

lesson-repeats:
	$(LESSONS) repeats --data-dir "$(LESSONS_DATA)"

# Lesson outcomes spec, section 3: the ship is the one this peer's record names, never a variable.
lesson-outcome:
	@test -n "$(RECEIPT)" && test -n "$(OUTCOME)" || { echo 'Usage: make lesson-outcome RECEIPT=<receipt id or a prefix of 6+> OUTCOME=helped|misled|unused [LESSONS_DATA=…]'; exit 2; }
	$(LESSONS) outcome --data-dir "$(LESSONS_DATA)" "$(RECEIPT)" "$(OUTCOME)"

lesson-outcomes:
	$(LESSONS) outcomes --data-dir "$(LESSONS_DATA)"

# The units run from %h/superyak, the station's checkout. A checkout elsewhere is linked there by each target that
# installs units, so every unit and drop-in runs as written (Tardis, 2026-11-02: from ~/Projects/superyak, federate
# failed with 203/EXEC). One home holds one ~/superyak: anything else there is refused, and a second checkout for the
# same user would need a unit drop-in or a second user.
CHECKOUT_LINK = here="$$(cd "$(CURDIR)" && pwd -P)"; link="$(HOME)/superyak"; \
	if [ "$$(cd "$$link" 2>/dev/null && pwd -P)" = "$$here" ]; then :; \
	elif [ -e "$$link" ] || [ -L "$$link" ]; then echo "$$link is not this checkout ($$here), and the units run from $$link. One home holds one ~/superyak: move it aside, or install a second checkout's units as another user"; exit 2; \
	else ln -s "$$here" "$$link" && echo "Linked $$link to this checkout: the units run from there"; fi

# First rail section 4: the index timer on this peer. The directory is resolved in the shell: make's abspath splits a
# path on its spaces.
lessons-units:
	@test -s "$(LESSONS_DATA)/peer.sqlite3" || { echo 'No peer database at $(LESSONS_DATA)/peer.sqlite3: set LESSONS_DATA to this peer data directory'; exit 2; }
	@$(CHECKOUT_LINK)
	test -d "$(SYSTEMD_USER)" || install -d -m 755 "$(SYSTEMD_USER)"
	for unit in $(LESSONS_UNITS); do install -m 644 "peer/systemd/$$unit" "$(SYSTEMD_USER)/$$unit" || exit 1; done
	@# a failure alert only where the station's alert template is: a peer without it has nothing to name
	if [ -f "$(SYSTEMD_USER)/superyak-alert@.service" ]; then d="$(SYSTEMD_USER)/superyak-lessons-index.service.d"; { test -d "$$d" || install -d -m 755 "$$d"; } && install -m 644 peer/systemd/50-on-failure.conf "$$d/50-on-failure.conf" || exit 1; fi
	test -d "$(HOME)/.config/superyak" || install -d -m 700 "$(HOME)/.config/superyak"
	printf 'SUPERYAK_LESSONS_DATA=%s\n' "$$(cd "$(LESSONS_DATA)" && pwd)" > "$(HOME)/.config/superyak/lessons.env"
	chmod 600 "$(HOME)/.config/superyak/lessons.env"
	systemctl --user daemon-reload
	systemctl --user enable --now superyak-lessons-index.timer

lessons-units-remove:
	-systemctl --user disable --now superyak-lessons-index.timer
	-systemctl --user stop superyak-lessons-index.service
	-systemctl --user reset-failed superyak-lessons-index.service
	for unit in $(LESSONS_UNITS); do rm -f "$(SYSTEMD_USER)/$$unit"; done
	d="$(SYSTEMD_USER)/superyak-lessons-index.service.d"; if [ -d "$$d" ]; then rm -f "$$d/50-on-failure.conf"; rmdir "$$d" 2>/dev/null || true; fi
	rm -f "$(HOME)/.config/superyak/lessons.env"
	systemctl --user daemon-reload

lessons-prompt-near:
	@test "$(NEAR)" = on || test "$(NEAR)" = off || { echo 'Usage: make lessons-prompt-near NEAR=on|off [LESSONS_DATA=…]'; exit 2; }
	if [ "$(NEAR)" = off ]; then install -m 600 /dev/null "$(LESSONS_DATA)/lessons-prompt-near-off"; else rm -f "$(LESSONS_DATA)/lessons-prompt-near-off"; fi

lessons-timing:
	cd peer && .venv/bin/python -I scripts/lessons_timing.py$(if $(RESTART), --restart-unit superyak-embedder)

station-units:
	@test -f "$(STATION_DATA)/peer.sqlite3" || { echo 'No station database at $(STATION_DATA)/peer.sqlite3: make station-units runs on the station host only'; exit 2; }
	@$(CHECKOUT_LINK)
	test -d "$(SYSTEMD_USER)" || install -d -m 755 "$(SYSTEMD_USER)"
	for unit in $(STATION_UNITS); do install -m 644 "peer/systemd/$$unit" "$(SYSTEMD_USER)/$$unit" || exit 1; done
	for service in $(ALERTED_SERVICES); do d="$(SYSTEMD_USER)/$$service.service.d"; { test -d "$$d" || install -d -m 755 "$$d"; } && install -m 644 peer/systemd/50-alerts.conf "$$d/50-alerts.conf" || exit 1; done
	if [ -f "$(SYSTEMD_USER)/superyak-lessons-index.service" ]; then d="$(SYSTEMD_USER)/superyak-lessons-index.service.d"; { test -d "$$d" || install -d -m 755 "$$d"; } && install -m 644 peer/systemd/50-on-failure.conf "$$d/50-on-failure.conf" || exit 1; fi
	systemctl --user daemon-reload
	systemctl --user enable --now superyak-backup.timer superyak-restore-test.timer superyak-imprint-sweep.timer

station-units-remove:
	-systemctl --user disable --now superyak-backup.timer superyak-restore-test.timer superyak-imprint-sweep.timer
	-systemctl --user stop superyak-backup.service superyak-restore-test.service superyak-imprint-sweep.service
	-systemctl --user reset-failed superyak-backup.service superyak-restore-test.service superyak-imprint-sweep.service 'superyak-alert@*'
	for unit in $(STATION_UNITS); do rm -f "$(SYSTEMD_USER)/$$unit"; done
	for service in $(ALERTED_SERVICES); do dir="$(SYSTEMD_USER)/$$service.service.d"; if [ -d "$$dir" ]; then rm -f "$$dir/50-alerts.conf"; rmdir "$$dir" 2>/dev/null || true; fi; done
	d="$(SYSTEMD_USER)/superyak-lessons-index.service.d"; if [ -d "$$d" ]; then rm -f "$$d/50-on-failure.conf"; rmdir "$$d" 2>/dev/null || true; fi
	systemctl --user daemon-reload

# The Pi is always on and is the station: its embedder keeps the model loaded and loads it at start, so a lighthouse
# crossing never waits for a reload. Does not restart the service.
embedder-keep-loaded:
	d="$(SYSTEMD_USER)/superyak-embedder.service.d" && install -d -m 755 "$$d" && install -m 644 scripts/superyak-embedder-keep-loaded.conf "$$d/keep-loaded.conf"
	systemctl --user daemon-reload
	@echo "The embedder will keep its model loaded and load it at start. It is not restarted: the next restart (the next merge sitting, or systemctl --user restart superyak-embedder) loads the model at start."

# The data dir goes in a drop-in, a % doubled for systemd. The alert drop-in goes only where the station's alert unit is
# installed, since its ExecStopPost writes into the station's database. Nothing is enabled: the deploy says which unit
# runs where.
federation-units:
	@test -f "$(FEDERATION_DATA)/peer.sqlite3" || { echo 'No peer database at $(FEDERATION_DATA)/peer.sqlite3: set FEDERATION_DATA to this peer data directory'; exit 2; }
	@case "$(FEDERATE_ARGS)" in ""|--crossing-socket) ;; *) echo 'FEDERATE_ARGS is --crossing-socket or nothing'; exit 2;; esac
	@$(CHECKOUT_LINK)
	test -d "$(SYSTEMD_USER)" || install -d -m 755 "$(SYSTEMD_USER)"
	for unit in $(FEDERATION_UNITS); do install -m 644 "peer/systemd/$$unit" "$(SYSTEMD_USER)/$$unit" || exit 1; done
	data="$$(cd "$(FEDERATION_DATA)" && pwd | sed 's/%/%%/g')" && for unit in $(FEDERATION_UNITS); do d="$(SYSTEMD_USER)/$$unit.d"; { test -d "$$d" || install -d -m 755 "$$d"; } && printf '[Service]\nEnvironment="FEDERATION_DATA=%s"\n' "$$data" > "$$d/20-federation-data.conf" && chmod 644 "$$d/20-federation-data.conf" || exit 1; done
	if [ -f "$(SYSTEMD_USER)/superyak-alert@.service" ]; then for unit in $(FEDERATION_UNITS); do install -m 644 peer/systemd/50-alerts.conf "$(SYSTEMD_USER)/$$unit.d/50-alerts.conf" || exit 1; done; fi
	@# crossing plan P9, nit 5: FEDERATE_ARGS=--crossing-socket opens crossing.sock in federate; a run without it removes the drop-in
	d="$(SYSTEMD_USER)/superyak-federate.service.d" && if [ -n "$(FEDERATE_ARGS)" ]; then printf '[Service]\nEnvironment="FEDERATE_ARGS=%s"\n' "$(FEDERATE_ARGS)" > "$$d/30-federate-args.conf" && chmod 644 "$$d/30-federate-args.conf" || exit 1; else rm -f "$$d/30-federate-args.conf"; fi
	systemctl --user daemon-reload

federation-units-remove:
	-systemctl --user disable --now $(FEDERATION_UNITS)
	-systemctl --user reset-failed $(FEDERATION_UNITS)
	for unit in $(FEDERATION_UNITS); do rm -f "$(SYSTEMD_USER)/$$unit" "$(SYSTEMD_USER)/$$unit.d/20-federation-data.conf" "$(SYSTEMD_USER)/$$unit.d/30-federate-args.conf" "$(SYSTEMD_USER)/$$unit.d/50-alerts.conf"; rmdir "$(SYSTEMD_USER)/$$unit.d" 2>/dev/null || true; done
	systemctl --user daemon-reload

wormhole-personas:
	python3 agent/run_agent.py wormhole-personas --out "$(WORMHOLE_HOME)/personas.json"

wormhole-key:
	@test -n "$(KEY_FILE)" || { echo "Usage: make wormhole-key KEY_FILE=<path to Stanley's sync key .pub file>"; exit 2; }
	python3 agent/run_agent.py wormhole-key --key-file "$(KEY_FILE)" --repo "$(STATION_VAULT_REPO)"

home:
	uv run --locked --project peer python -m superyak_peer serve --data-dir "$(HOME_DATA)" --port "$(HOME_PORT)" $(HOME_ARGS)

peer-bundle:
	uv run --locked --project peer python peer/scripts/source_bundle.py --output "$(PEER_BUNDLE)"

setup-tuning:
	cd tuning && uv sync --locked --extra dev --extra "$(TUNING_EXTRA)" --python "$(PYTHON_VERSION)"

check-tuning:
	cd tuning && $(HEAVY) uv run --locked --extra dev --extra "$(TUNING_EXTRA)" python -m pytest -q -ra --tb=short

tuning:
	cd tuning && uv run --locked --extra "$(TUNING_EXTRA)" python -m superyak_tuning $(TUNING_ARGS)
