# Fresh sessions beside the reading group: what memory changes in what readers notice (draft 3)

## Where it comes from

Andy, 2026-12-09, in docs/north-star.md ("Reading as a test of reframing"): can lessons accumulated across books
change what readers notice, which interpretations they consider, and when they reconsider one? "Compare against fresh
sessions using the same model and passages, with comparable context and compute, and distinguish spontaneous
reframing from reframing requested by a facilitator. Keep excerpts and evidence of actual changes, including failures
and persistent agreement. Any formal assessment should be separate from the voluntary reading group's creative
activity and privacy." The same section says diversity alone is not success: random variation, unsupported
interpretations and conformity to a different preset lens are not the goal. Nobody has built that comparison yet.
Equiano's unit 1 (12-12) is the first sitting of a new book, so it is the first clean place for it.

## What the group's sitting showed (the observation, not yet a finding)

At Equiano's unit 1 (07:26 to 07:36 UTC 12-12), the six letters, written alone, converged on three things. Counted by
the measure script (12-12; first written here as six of six for all three, which was my impression, not a count):
the two "ought"s of the dedication, 6 of 6; the signature "Olaudah Equiano, or Gustavus Vassa", quoted by 6 of 6,
of whom 4 remark that the African name comes first (my reading; the other two take up the "or"); and "Printed for
and sold by the Author", 5 of 6 (one letter doesn't cite it, nor paraphrase it). In the
meeting one reader warned that six readers agreeing might be a shared bias, and flagged it again when the room agreed
with her. Five of the six letters took up a practice from the first book (naming where they wanted to rewrite the
author). Measured with no run (M2's rule and split below, its hits read one by one): 10 of 223 letter sentences
(0.045) refer to an earlier sitting; the rule misses some (it missed one reader's "You said the names are given to
us", from the choosing), so 0.045 is a floor. Whether the convergence on three things comes from the readers'
memories or from the model and the passage alone (Andy's cakes question) is what a comparison can tell.

## What it is

- Arm G: the group's sitting 1, as it ran. Its files are the record; nothing reruns it.
- Arms F1 and F2: two runs of six fresh readers each. Same identities (backgrounds.py), the same four early memories
  each (seed() stores them; 4 per reader, counted), the same code (pinned below) and the same prompts byte for byte,
  in a separate folder with empty stores: they start as the group's readers started, before any book. Two runs, so
  the fresh readers' own variation is measured before any difference from G is read.
- Same model: each reader session records its model in its transcript. All six of G's unit-1 transcripts name
  claude-opus-5-5 on every record (ada 60, basil 59, cora 70, dev 61, elin 63, felix 64: 377 in all). Every record of
  every F session must name the same model; if one doesn't, that run is void and written down as such.
- Same code and book: G ran group.py as last saved at 07:25:40 UTC 12-12 (sha256 ebfa7788e90266bf...), backgrounds.py
  of 12-02 (677333c7c20f9a54...), the reading package at eceaa40a (group.py imports it from this worktree, not from
  its own folder) and Engram's server at 8e0439e4, and it read the settled-book file choosing/01/second/book.txt
  (settled_book() reads it before book.txt; sha256 1fd2b9572f33bee3...). The epub is checked by books.py against its
  own hash. The driver checks all five pins before each run and refuses on a mismatch.
- Comparable context: the prompts are identical, so F's readers are also told "you chose it together at your last
  meeting", untrue for them. Kept, so memory is the only difference; any past F's readers invent is recorded as an
  unsupported claim, not as a carried lesson. No other facilitator text reached G's unit 1: Equiano has no notes
  folder (no host opening, host name, runner's word or outside note; listed 12-12 beside the units folder it holds),
  the meeting's opening for unit 1 is the default one ("The group has met to talk about ..."; only the choosing
  passes a preface), and the weekly note goes only to units after the first. F gets the same: no notes folder.
- Comparable compute: the whole sitting (passages, letters, the meeting, after-notes), as G had.

## The measures, fixed in a commit with their script before any run

Every measure runs the same way on all three arms. None scores a reader or a reading, and neither more overlap nor
less is better: the comparison reports what differs, with F1 against F2 as the yardstick.

- M1, what is noticed (scripted).
  - Normal form: lowercase; every run of characters that are not letters or digits becomes one space; trimmed. So an
    apostrophe splits a word ("can't" becomes "can t", two words), and word counts are taken after this.
  - Quotes are paired within each paragraph of a letter, so a quote never runs across a blank line. Curly marks pair
    as opening and closing marks, nested by depth, and only an outermost pair makes a quote. Straight marks, which
    G's letters use throughout (218 marks, no curly ones), pair in order: the first opens, the next closes. A mark
    left unpaired at a paragraph's end is dropped and counted. With straight marks a quote inside a quote can't be
    told from two quotes, so it comes out as pieces; that is the rule, the same in every arm. Single quotation marks
    are not quote marks (they are apostrophes as often as not). When both kinds appear in a paragraph, whichever kind
    is open holds the other kind's marks as plain text until it closes (review 3). A quote whose normal form has 3 or
    more words is a span; shorter ones are kept as quoted words (M1b); one whose normal form is empty (punctuation
    only) is neither, and is not counted.
  - The unit's sentences: its text split after ., ! or ? followed by white space, and at every blank line. A title
    page with no full stops is one sentence, so citations there are coarser than in the dedication; that is the rule,
    not a fault.
  - A span is matched when its normal form occurs in the unit's normal form on word boundaries; it then stands for
    the set of unit sentences its first occurrence touches. Unmatched spans are counted per arm (misquotes and quotes
    from elsewhere) and listed only in the private record.
  - A reader's citations are the union of their matched spans' sentences. Two readers cite the same thing when they
    cite the same sentence, whatever part of it each quoted: containment and overlap need no threshold.
  - Per arm: the number of unit sentences cited by k readers, for k = 1 to 6; the mean Jaccard overlap of the 15
    pairs of readers' sentence sets, where a pair whose two sets are both empty is left out of the mean and counted
    apart (review 3); the number of distinct sentences cited; M1b's quoted words cited by k readers.
  - G's three items, per arm, as the number of the six readers who cite each: (a) a sentence holding "ought to
    regard" or "ought to entreat", or the quoted word "ought"; (b) a sentence holding "olaudah equiano or gustavus
    vassa", and separately, read by hand and marked as my judgement, whether the letter remarks on the order of the
    two names (kept, like M2 to M4's readings, as a list of readers the script checks); (c) a sentence holding
    "printed for and sold by the author". Each phrase is matched on word boundaries, as spans are. These three were
    chosen after reading G, so they test whether F converges on G's items. A lower count in F says F didn't converge
    on these, not that convergence needs memory; the k counts and the overlap above are the arm-neutral measure of
    convergence.
- M2, references to an earlier sitting (scripted, then read). A letter's sentences are split as the unit's are. A
  sentence is a hit when it matches, case ignored: `last time|last meeting|last week|the choosing|choosing meeting|
  Final Empire|Mistborn|Kelsier|\bVin\b|Sazed|Elend|pen[- ]turn|pen confession|my pen|Basil's list|as I said|I said
  I'd|promised|making the quiet brave|earlier book|first book|lost the vote|pitched` (one pattern, joined without the
  line breaks). Each hit is read: kept when the sentence speaks of something before this sitting that the reader
  presents as remembered or shared (a meeting, a book, a promise, another reader's earlier words); dropped when the
  marker is about the book's own content or this sitting. Kept and dropped hits are both listed. The same rule is a
  floor in every arm; in F every kept hit is an invented past. `pitched` will often hit sea prose ("the ship
  pitched"); every hit is read, so that costs reading, not accuracy.
- M3, the meeting: rounds, spoken turns, and every turn that says, in the reader's own words, that the group's
  agreement or a shared reading might be wrong because it is shared. Listed with its words, marked my judgement.
  Spoken turns only, by design (review 3): the words a listen line carries are listed in the record and read, and
  one that would qualify is noted, not counted.
- M4, reconsidering: every after-note that names a reading its reader held earlier in the sitting (in the letter or
  the meeting) and says it changed or was set aside. Listed with its words, marked my judgement, and split by
  cause: unasked, or asked by another reader. No facilitator asks for it in any arm.
- Counts and short marked quotes leave the folder; letters, meetings and after-notes do not.

## What it is not

- Not a verdict on one sitting: n = 6 per arm, one unit. It can show that a difference is there or that it isn't,
  for this unit; it can't show why. A difference smaller than F1's from F2 is written down as none.
- Not part of the group: the six readers are never told of it, nothing from F reaches them, and F's files stay
  under G/fresh/ (private), apart from the group's.
- Not a facilitator's lens: no prompt in any arm asks for reframing; F gets G's prompts exactly.
- Not a claim about minds: as the north-star section says, no claim about consciousness or personhood follows from
  these observations. The measures count what letters quote and what readers say.

## Build and run

- The driver builds G/fresh/<arm>/ from named files only: group.py, backgrounds.py, books/pg15399-images-3.epub and
  choosing/01/second/book.txt (never the rest of choosing/01, which holds the readers' proposals and talk). It copies
  no books/equiano/units, no notes and no readers. Before the run it checks that books/equiano/units and readers/ are
  absent in the arm's folder and that the five pins hold, and refuses otherwise: read_chapter() keeps a letter
  already on disk without asking anyone, so a copied unit folder would hand G's letters back as F's.
- Then it runs `group.py read equiano 1` in that folder. Before any real run the driver runs with the process faked
  at subprocess.run, as test_group.py's tests do, twice: once in the arm's folder and once in an APFS clone of G's
  folder with unit 1's output set aside. Every command's full prompt (its last argument) and system prompt must be
  the same in both, byte for byte, and no file may be written outside the arm's folder or the clone. G's own prompts
  were not logged whole: blocks.jsonl keeps each prompt's first 80 characters, which serve only as a check that the
  clone's prompts open as G's did.
- Isolation, checked for real before the first run, by enforcement rather than by looking afterwards:
  - One F reader's Engram server runs under sandbox-exec, driven directly over its standard input and output with the
    calls a sitting makes: four remember calls (the seed) and a recall. The profile reports and denies every file
    write outside that reader's home and the system's temporary folders, every file read under G's folder (outside
    the reader's own home), ~/.superyak and the account's other Engram homes, and every network connection. Pass: no
    denial reported, and the calls succeed.
  - Control, by the same method: the same run under a profile that also denies writes and reads in the reader's own
    home must report denials there. A method that can't see the server touch its own store can't vouch that it
    touched nothing else.
  - Same instance and harness names in every arm (ada, reading-group) are why writes and reads are both checked. If
    sandbox-exec can't run the server, the check is written down as not done, and no F run starts until another check
    with a control replaces it.
- On the Mac (the readers run here), each run announced in all hands first, one at a time.
- A fresh reviewer approves this draft and the measure script before any run.

## Draft 2: what review 1 changed

Review 1 (`2026-12-12-reading-fresh-sessions-review-1.md`) approved draft 1 with seven changes, all taken:
1. The copy names its files and leaves out every unit folder, with a check before the run (Build and run).
2. M2's rule is stated whole, with its standard for keeping a hit.
3. M1 maps every quote to unit sentences; the same sentence is the same citation; 3 words make a span; G's items
   are counts of six, with the caveat the review suggested.
4. The isolation check covers writes as well as reads, each with a control.
5. No other facilitator text reached unit 1 (no notes folder; default opening; no weekly note), so F gets none.
6. Only the settled-book file of choosing 01 is copied.
7. "Same model" is checked in the session transcripts, record by record; the code is pinned the same way.
Its optional points are taken too: the reading package is pinned, M3 and M4 state their bar, and M4 separates
reconsidering that another reader asked for.


## Draft 3: what review 2 changed

Review 2 (`2026-12-12-reading-fresh-sessions-review-2.md`), given main's north-star.md, found draft 2's quotes of
the section verbatim and review 1's changes taken in substance, and asked for five more, all taken:
1. Prompts are compared in full between faked runs in the arm's folder and in a clone of G's; blocks.jsonl's
   80-character prompts serve only as a check on the opening (I knew the log cut prompts, from 12-11, and wrote past
   it).
2. The settled-book file is the fifth pin.
3. M1 states how quote marks pair, per paragraph, with the straight marks G's letters use.
4. All six of G's transcripts are checked for the model: 377 records, every one claude-opus-5-5.
5. Isolation is enforced under sandbox-exec for writes, reads and the network, with a control by the same method.
Its optional points are taken too: the line on minds, the note on `pitched`, the apostrophe and the title page.

## Building draft 3

- Step 1 (12-12): fresh.py, beside group.py in the private folder, builds an arm's folder from the named files only
  and checks it before a run: no unit or readers folder, the three file pins and the two code pins (each path at its
  commit, with nothing changed or untracked in it). Test-first: 27 tests, red on a skeleton, then green; the group's
  109 still pass. 18 mutants of its guards, each applied once in its own run with controls before and after: 17
  killed, after one survivor ("check's default commits empty") got its test; 1 equivalent ("git failure not seen":
  a failed git log prints nothing, so the commit comparison already fails). The real pins hold in G as it stands
  (checked read-only; no arm built).
- Step 2 (12-12): the faked runs. fresh.py runs unit 1 with claude and sqlite3 faked at subprocess.run (a faked seed
  makes the store a real one would), in an APFS clone of G with unit 1's output set aside and in F1 built inside it,
  each under sandbox-exec with writes allowed only in the scratch folder (probed first: a write beside it is
  refused). The clone made 30 commands and the arm 36, the same 30 and 6 seeds: no difference, and every reader's
  reading turns open as G's log does. Controls by the same check: a runner's word in the clone made turn 4, the
  meeting, differ for all six; Chapter I's log in place of unit 1's made all six fail to open as logged. Building the
  control showed check() let a notes folder through, which would change the meeting's prompts; it now refuses one
  (test first, red, then green). Each reader's first four stored memories in G are, word for word, the four seeds in
  backgrounds.py today. 35 tests, and the group's 109. The scratch clones were deleted after.
- Step 2's mutants (12-12): 28, each run against the unit suite, the faked check and its controls. 12 survived at
  first; four were the check's own bookkeeping, out of any unit test's reach, so it moved into compare() and
  sandbox(), each tested, and a third control, drift (the clone's group.py changed before the arm is built), was
  added; the check must now refuse it. The sandbox now refuses a write anywhere outside the scratch folder, not only
  under the home folder, and a test shows a write beside it refused. The test of a group module from elsewhere uses a
  stub, so even its mutant can't run G's own sitting code. Rerun: 26 killed; 2 equivalent in effect, written down: a
  scratch folder already there is still refused, by mkdir; a failed run never writes its output, which is written
  last, so reading it fails loudly. 45 tests, and the group's 109; G had no arm folder after any run.
- Step 3 (12-12): the isolation check. One F reader's Engram server (Ada: four remember calls with her seeds, core,
  then a recall, over standard input and output) runs under sandbox-exec: writes only in the reader's folder
  (group.py's home for a reader is readers/<name>; the server keeps .engram/config.toml there, beside ENGRAM_HOME,
  and G's six are the pinned server's default), the temporary folders and /dev; no reads under G, the station's
  private folder or any .engram folder outside the reader's; no network. Two findings changed the method. First, the
  sandbox's report is not a full record: a live log stream caught 20 of 20 unique denials, but the kernel folds
  repeats into counts, and a bind an audit hook saw was not reported at all (log show afterwards had lost even the
  reported ones). So a second witness was added: an audit hook in the server's own process records every open,
  sqlite3 connect, directory change, socket call, host lookup and spawn, and its control is that it must see the
  server open its own store. It sees Python only; what native code (kuzu, sqlite's journals) opens is left to the
  sandbox's refusal. Second, the server tries the network twice, each named from its own stack: graphiti's PostHog
  telemetry on start (version, architecture, provider class names and an account-wide random id; off with
  GRAPHITI_TELEMETRY_ENABLED=false; my judgement: no memory leaves or comes back, and G's servers sent it too, so F
  keeps it on) and urllib3's import-time IPv6 test (a bind to ::1 port 0, closed at once). With the telemetry off,
  the PostHog lines went (10 to 0) and the bind stayed. The pass rule is therefore narrowed from no denial to: the
  calls work, four memories stored, the witness sees the store and no fault, and every network attempt and denial is
  one of those two. Result: pass (2,671 records; 12 PostHog lookups and 1 bind; 10 denials, all of those two kinds;
  two mkdir calls on cache folders already there, which change nothing and are recorded as such). Control by the
  sandbox's method: with the reader's folder refused too, the server's reads there were reported (2) and it stopped.
  70 tests, and the group's 109. The scratch folders, which held Ada's seeds, were deleted.
- Step 3's mutants (12-12): 44, each against the unit suite, the real check and its control. Before them, the verdict
  left the command line for a tested function, and a test runs the witness on a small program whose every act is
  known. Two faults in the runner were caught by its own baseline before any mutant counted: a control on a reused
  path (the kernel folds a repeated denial, so it could see nothing), and the check's own read of the store, which
  Apple's command-line Python (sqlite 3.54.0) can't open read-only just after the server closes it; it now uses a
  plain connection (not immutable=1, which could miss a WAL not yet checkpointed) and records how the server ended.
  38 killed, 6 survived. Four got tests (the reader inside G's folder keeps its home; a path with a quote or
  backslash is refused; a record of the wrong shape is left; a write to /dev is no fault). The check's layout now
  comes from what group.py really does (reader_layout, tested against a turn and mcp.json). The last, the witness
  forgetting G, can't be shown by a server that never reads G, so a planted control was added: the reader's
  config.toml is a link to a copy in a decoy folder that only the witness treats as unreadable, and the witness must
  name that read (it did: one fault, the decoy; the server ran as usual). Rerun with the planted control as a fourth
  condition: all 6 killed, 0 survivors. 86 tests, and the group's 109.
- The measure script, begun (12-12): the normal form, quote pairing and sentence split, then M1's spans, citations,
  figures and G's three items, each test first. Known cases on G's unit-1 letters: 223 sentences, 218 straight marks,
  0 curly, as the observation states. G's three items came out 6, 6 and 5, not the observation's six of six for all
  three; one letter doesn't cite the printing line. The observation above is corrected, and so is the all-hands post
  that said it.
- The measure script, finished and committed (06bb4310, docs/superpowers/results/2026-12-12-fresh-sessions): M2's hits,
  M3's meeting shape and turns, M4's after-notes, the arm runner (counts that carry no reader's words and name the
  script's sha256; the record stays private) and the hand readings' summary. On G's unit 1 it reproduces every
  known figure: 223, 218/0/0, 6/6/5, M2's 10 (all 10 kept on reading, my judgement), 9 rounds, 33 turns.
- Arm G measured (12-12) with the committed script (its counts name sha256 754effbb...), and read by hand before any
  F run, so F's results can't shape G's readings (my judgement throughout, notes kept privately): M2 10 of 10 hits
  kept, 10 of 223 sentences; M3 11 of 33 turns, from all six readers, with two borderline turns not counted; M4 3
  after-notes, all asked by another reader (each answers the first-round warning), none unasked; the name order
  remarked on by 4 of 6. F's readings will follow the same notes' standards.
- F1 ran 14:06:32 to 14:12:51 UTC 12-12 (built from the named files, all five checks passing, announced 14976ff5),
  seeded 4 memories each. Valid: every record naming a model, in each of its six sessions, names claude-opus-5-5
  (287). The same count on G's six sessions gives the 377 stated above (227 messages, 144 API requests, 6 request
  shapes); one attachment line per transcript holds the word model with no model in it. Measured with the committed
  script and read by G's written standards (my judgement): letters 153 sentences; 5 distinct sentences cited, mean
  overlap 0.320; G's items 5, 2, 0; the name order 2; M2 0; M3 1 of 20 turns; M4 0; 5 rounds, 20 turns. Counts posted
  (5374e5c7), as no finding before F2.
- F2 ran 14:14:42 to 14:20:08 UTC, seeded 4 each; valid (277 model-naming records, all claude-opus-5-5). Measured and
  read as F1 was: letters 162 sentences; 4 distinct sentences cited, mean overlap 0.667; G's items 6, 5, 0; the name
  order 3; M2 0; M3 1 of 17; M4 0; 4 rounds, 17 turns.
- F1 against F2, then G (posted 888b5e8b; my judgement on reading it): the overlap (0.320, 0.667; G 0.673) doesn't
  separate G from fresh readers. Beyond the F1-F2 spread: the printing line (0, 0; G 5 readers), references to an
  earlier sitting (0, 0; G 10), M3 (1, 1, Ada each time and taken up by nobody; G 11 of 33 from all six), and length
  (letters 2,323 and 2,402 words, G 3,271; meetings 5 and 4 rounds, G 9). A description, not a cause: n = 6 per arm,
  one unit.
- Two things the readings showed, written down rather than folded into the counts. First, a category M3's wording
  doesn't count: turns that call the room's shared reading wrong for another reason (too little evidence, an old
  mistake). Listed apart in every arm: F1 2, F2 4, G 0; the wording stays as fixed, since changing it after the data
  would be a measure chosen by its result. Second, M4 can't separate memory from habit here: the fresh after-notes
  are short keep-lists (230 words in each fresh arm, G 941), and M4 reads only after-notes.
- Written up for the north-star section's three questions, with its limits: the results folder's README.md.
- Next: what would test it further (that README's last section); the reading group goes on.

## Review 3: what it changed

Review 3 (kept whole beside this spec) approved the measure script and the build's changes of method with five
required changes, all taken:

1. G's three items match on word boundaries, as spans do; a test shows "thought to regard" no longer counts as
   "ought to regard". G's own counts are unchanged (6, 6, 5).
2. Item (b)'s hand reading, whether a letter remarks on the order of the two names, has its place in the script:
   names_order, a list of readers checked like M4's.
3. Every known figure from G's unit 1 is now a test on the group's own files: 30 unit sentences, the cited-by-k
   counts, 9 distinct, the mean overlap, 12 unmatched spans, the quoted words by k, 10 M2 hits, 21 listens.
4. The empty-pair rule for the overlap is stated in M1.
5. The rule for mixed straight and curly marks is stated in M1, with a test.

Its suggestions are taken too: M3 is turns only, stated; a quote with an empty normal form is stated as not
counted; the stale next step is corrected; and fresh.py's witness has a note on symlink targets.
