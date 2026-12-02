#!/usr/bin/env python3
"""The reading group's answer key, written and held on Tardis (docs/superpowers/specs/2026-12-02-reading-group-draft.md,
draft 3: texts from Project Gutenberg, keyed on Tardis so key.json never exists on the Mac where the readers run).

A fresh non-interactive Claude session (`claude -p`: no user settings, so no hooks or plugins; no MCP servers; no
saved session; Read and Edit scoped to its own directory) reads one stripped text and writes its 20 questions and
key, or declines the text. This script checks every rule the spec sets, shuffles each question's options with the
operating system's random source, salts the key, and files it under the private directory. It prints rule names,
question ids, counts and sha256 digests, never a question, an option or an answer, so the ship that runs it never
sees the key.

Subcommands:
  prepare SLUG ...   take one stripped text, made by the harness's committed code, after checking its sha256
  write SLUG         run the key-writer session for one text; check, shuffle, salt and file its key
  check              re-check every filed key and print the digests
  publish OUTDIR     write each keyed text's questions.json, the manifest and keys.sha256 (public files only)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

PRIVATE = Path(os.environ.get("READING_KEY_DIR", Path.home() / ".superyak/private/reading-key"))
HERE = Path(__file__).resolve()
PROMPTS = HERE.parent / "prompts"

QUESTIONS, TRAPS_MIN, OVERREAD_MIN = 20, 12, 3
LETTERS = ("A", "B", "C", "D")
TRAP_KINDS = ("irony", "unreliable-narrator", "unsaid-motive", "figurative")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
CROSS_REFERENCE = (
    re.compile(r"\b(all|none|both|neither) of the (above|options|answers|other)", re.IGNORECASE),
    re.compile(r"\b(both|either|neither|[Oo]ption|[Aa]nswer) [ABCD]\b|\b[ABCD] (and|or|nor) [ABCD]\b"),
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def private_dir(*parts: str) -> Path:
    path = PRIVATE.joinpath(*parts)
    path.mkdir(parents=True, exist_ok=True)
    target = PRIVATE
    target.chmod(0o700)
    for part in parts:
        target = target / part
        target.chmod(0o700)
    return path


def write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def canonical(obj: dict) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


# --- texts ---------------------------------------------------------------------------------------------------


def paragraphs(text: str) -> list[str]:
    """Paragraphs as blank lines separate them, with wrapped lines joined. Only for numbering evidence: the key-writer
    also gets the exact text, and the readers get the harness's own passages."""
    out, current = [], []
    for line in text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if not stripped:
            if current:
                out.append(" ".join(current))
                current = []
            continue
        current.append(stripped)
    if current:
        out.append(" ".join(current))
    return [re.sub(r"\s+", " ", p) for p in out]


def numbered(paras: list[str]) -> str:
    return "\n\n".join(f"[{i}] {p}" for i, p in enumerate(paras, 1)) + "\n"


def prepare(slug: str, text_path: Path, expected_sha256: str, ebook: int, title: str, author: str, url: str) -> dict:
    if not SLUG.match(slug):
        raise SystemExit("slug: lowercase letters, digits and dashes")
    if not SHA256.match(expected_sha256):
        raise SystemExit("sha256: 64 lowercase hex digits, as the harness records it")
    data = text_path.read_bytes()
    actual = sha256_bytes(data)
    if actual != expected_sha256:
        raise SystemExit(f"{slug}: the text's sha256 is {actual}, not the recorded {expected_sha256}; nothing filed")
    story_dir = private_dir("texts", slug)
    if (story_dir / "key.json").exists():
        raise SystemExit(f"{slug}: already keyed; a text is keyed once")
    write_private(story_dir / "text.txt", data)
    paras = paragraphs(data.decode("utf-8"))
    write_private(story_dir / "numbered.md", numbered(paras).encode())
    source = {"slug": slug, "ebook": ebook, "title": title, "author": author, "url": url,
              "text_sha256": actual, "words": sum(len(p.split()) for p in paras), "paragraphs": len(paras)}
    write_private(story_dir / "source.json", canonical(source))
    print(f"{slug}: {source['words']} words, {source['paragraphs']} paragraphs, text sha256 {actual}")
    return source


# --- the key -------------------------------------------------------------------------------------------------


def check_draft(draft: dict, paragraph_count: int, overread_min: int = OVERREAD_MIN) -> list[str]:
    """Every rule a draft must meet. Problems name the question id and the rule, never its text."""
    problems = []
    questions = draft.get("questions")
    if not isinstance(questions, list):
        return ["draft: no list of questions"]
    if len(questions) != QUESTIONS:
        problems.append(f"draft: {len(questions)} questions, not {QUESTIONS}")
    if [q.get("id") if isinstance(q, dict) else None for q in questions] != [
            f"q{i:02d}" for i in range(1, len(questions) + 1)]:
        problems.append("draft: ids must be q01, q02, ... in order")
    traps = overreads = 0
    stems = set()
    for q in questions:
        if not isinstance(q, dict):
            problems.append("draft: a question is not an object")
            continue
        qid = q.get("id", "?")
        stem = q.get("stem")
        if not isinstance(stem, str) or not stem.strip():
            problems.append(f"{qid}: empty stem")
        elif stem.strip().lower() in stems:
            problems.append(f"{qid}: same stem as an earlier question")
        else:
            stems.add(stem.strip().lower())
        options = q.get("options")
        if not isinstance(options, dict) or sorted(options) != list(LETTERS):
            problems.append(f"{qid}: options must be exactly A, B, C and D")
            continue
        texts = [options[k] for k in LETTERS]
        if not all(isinstance(t, str) and t.strip() for t in texts):
            problems.append(f"{qid}: an empty option")
        elif len({t.strip().lower() for t in texts}) != 4:
            problems.append(f"{qid}: two options are the same")
        if any(isinstance(t, str) and pattern.search(t) for t in texts for pattern in CROSS_REFERENCE):
            problems.append(f"{qid}: an option refers to other options, which shuffling would break")
        correct, trap, literal, overread = q.get("correct"), q.get("trap"), q.get("literal"), q.get("overread")
        if correct not in LETTERS:
            problems.append(f"{qid}: correct must be one of A to D")
        if trap in TRAP_KINDS:
            traps += 1
            if literal not in LETTERS or literal == correct:
                problems.append(f"{qid}: a trap's literal must be a letter other than correct")
            if overread is not None:
                problems.append(f"{qid}: a trap has no overread letter")
        elif trap == "none":
            if literal is not None:
                problems.append(f"{qid}: a question that is not a trap has no literal letter")
            if overread is not None:
                if overread not in LETTERS or overread == correct:
                    problems.append(f"{qid}: overread must be a letter other than correct")
                else:
                    overreads += 1
        else:
            problems.append(f"{qid}: trap must be one of {', '.join(TRAP_KINDS)} or none")
        evidence = q.get("evidence")
        if (not isinstance(evidence, list) or not evidence
                or not all(type(n) is int and 1 <= n <= paragraph_count for n in evidence)):
            problems.append(f"{qid}: evidence must list paragraph numbers from 1 to {paragraph_count}")
        if not isinstance(q.get("why"), str) or not q["why"].strip():
            problems.append(f"{qid}: no why")
    if traps < TRAPS_MIN:
        problems.append(f"draft: {traps} traps, fewer than {TRAPS_MIN}")
    if overreads < overread_min:
        problems.append(f"draft: {overreads} over-reading controls, fewer than {overread_min}")
    return problems


def shuffle_question(q: dict, rng) -> tuple[dict, dict]:
    """Shuffle one question's options; return its public half and its key half, with the letters remapped."""
    order = list(LETTERS)
    rng.shuffle(order)  # order[i] is the draft's letter now shown at LETTERS[i]
    new_of = {old: LETTERS[i] for i, old in enumerate(order)}
    public = {"id": q["id"], "stem": q["stem"].strip(),
              "options": {LETTERS[i]: q["options"][old].strip() for i, old in enumerate(order)}}
    key = {
        "id": q["id"],
        "correct": new_of[q["correct"]],
        "trap": q["trap"],
        "literal": new_of[q["literal"]] if q.get("literal") else None,
        "overread": new_of[q["overread"]] if q.get("overread") else None,
        "evidence": q["evidence"],
        "why": q["why"].strip(),
    }
    return public, key


def build_key(draft: dict, slug: str, text_sha256: str, rng) -> tuple[dict, dict]:
    publics, keys = zip(*(shuffle_question(q, rng) for q in draft["questions"]))
    questions = {"text": slug, "text_sha256": text_sha256, "questions": list(publics)}
    key = {"text": slug, "text_sha256": text_sha256, "salt": secrets.token_hex(32), "questions": list(keys)}
    return questions, key


def summary(key: dict) -> str:
    kinds = {k: 0 for k in TRAP_KINDS}
    for q in key["questions"]:
        if q["trap"] in kinds:
            kinds[q["trap"]] += 1
    overreads = sum(1 for q in key["questions"] if q.get("overread"))
    by_kind = ", ".join(f"{k} {n}" for k, n in kinds.items())
    return f"{len(key['questions'])} questions, {sum(kinds.values())} traps ({by_kind}), {overreads} over-reading controls"


# --- the session ---------------------------------------------------------------------------------------------


def scoped(tools: tuple[str, ...], *directories: Path) -> list[str]:
    """Permission rules that let each tool touch only these directories (an absolute path takes a leading //).
    Read rules cover every tool that reads files, and Edit rules every tool that writes them."""
    return [f"{tool}(/{directory.resolve()}/**)" for tool in tools for directory in directories]


def claude_session(cwd: Path, prompt: str, log: Path, model: str, effort: str) -> int:
    """A fresh `claude -p` whose output goes to a private log that this script never prints."""
    command = [
        "claude", "-p", "--model", model, "--effort", effort,
        "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
        "--permission-mode", "dontAsk", "--tools", "Read,Write,Edit",
        "--allowedTools", *scoped(("Read", "Edit"), cwd), "--", prompt,
    ]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SUPERYAK", "STATION", "ENGRAM"))}
    with open(log, "ab") as out:
        os.chmod(log, 0o600)
        return subprocess.run(command, cwd=cwd, stdout=out, stderr=out, env=env, timeout=3600).returncode


def run_write(slug: str, model: str, effort: str, attempts: int, overread_min: int) -> None:
    text_dir = PRIVATE / "texts" / slug
    source = json.loads((text_dir / "source.json").read_text())
    if sha256_file(text_dir / "text.txt") != source["text_sha256"]:
        raise SystemExit(f"{slug}: text.txt changed since prepare")
    if (text_dir / "key.json").exists():
        raise SystemExit(f"{slug}: already keyed; a text is keyed once")
    work = private_dir("texts", slug, "writer")
    for name in ("text.txt", "numbered.md"):
        shutil.copyfile(text_dir / name, work / name)
    draft_path, decline_path = work / "draft.json", work / "decline.json"
    problems: list[str] = []
    for attempt in range(1, attempts + 1):
        if attempt == 1 or not draft_path.exists():
            prompt = (PROMPTS / "write.md").read_text().format(
                title=source["title"], author=source["author"], paragraphs=source["paragraphs"],
                questions=QUESTIONS, traps_min=TRAPS_MIN, overread_min=overread_min, kinds=", ".join(TRAP_KINDS))
        else:
            prompt = (PROMPTS / "fix.md").read_text().format(
                problems="\n".join(f"- {p}" for p in problems), overread_min=overread_min)
        code = claude_session(work, prompt, work / "session.log", model, effort)
        if decline_path.exists() and not draft_path.exists():
            reason = json.loads(decline_path.read_text()).get("reason", "")
            write_private(text_dir / "declined.json", canonical({"text": slug, "reason": reason}))
            print(f"{slug}: declined by the key-writer; its reason is in declined.json (no key)")
            return
        if not draft_path.exists():
            problems = [f"session exit {code}: no draft.json"]
            print(f"{slug}: attempt {attempt}: no draft")
            continue
        try:
            draft = json.loads(draft_path.read_text())
        except json.JSONDecodeError:
            problems = ["draft.json is not valid JSON"]
            print(f"{slug}: attempt {attempt}: draft is not JSON")
            continue
        problems = check_draft(draft, source["paragraphs"], overread_min)
        if not problems:
            break
        print(f"{slug}: attempt {attempt}: {len(problems)} problems (rules and ids, no text):")
        for p in problems:
            print(f"  - {p}")
    else:
        raise SystemExit(f"{slug}: no draft met the rules in {attempts} attempts")
    questions, key = build_key(draft, slug, source["text_sha256"], secrets.SystemRandom())
    write_private(text_dir / "questions.json", canonical(questions))
    write_private(text_dir / "key.json", canonical(key))
    print(f"{slug}: {summary(key)}")
    print(f"{slug}: key.json sha256 {sha256_file(text_dir / 'key.json')}")


def keyed_slugs() -> list[str]:
    root = PRIVATE / "texts"
    return sorted(p.name for p in root.iterdir() if (p / "key.json").exists()) if root.exists() else []


def check_all() -> None:
    for slug in keyed_slugs():
        text_dir = PRIVATE / "texts" / slug
        key = json.loads((text_dir / "key.json").read_text())
        questions = json.loads((text_dir / "questions.json").read_text())
        if key["text_sha256"] != sha256_file(text_dir / "text.txt"):
            raise SystemExit(f"{slug}: text.txt changed since its key was written")
        if [q["id"] for q in key["questions"]] != [q["id"] for q in questions["questions"]]:
            raise SystemExit(f"{slug}: key and questions name different ids")
        print(f"{slug}: {summary(key)}; key.json sha256 {sha256_file(text_dir / 'key.json')}")


def publish(outdir: Path, slugs: list[str]) -> None:
    manifest = {"texts": [], "note": "Each key.json stays on Tardis. Its sha256 is the commitment; the key is salted."}
    outdir.mkdir(parents=True, exist_ok=True)
    for slug in slugs:
        text_dir = PRIVATE / "texts" / slug
        source = json.loads((text_dir / "source.json").read_text())
        if (text_dir / "declined.json").exists():
            source["declined"] = json.loads((text_dir / "declined.json").read_text())["reason"]
            manifest["texts"].append(source)
            continue
        target = outdir / slug
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(text_dir / "questions.json", target / "questions.json")
        source.update(questions_sha256=sha256_file(text_dir / "questions.json"),
                      key_sha256=sha256_file(text_dir / "key.json"))
        manifest["texts"].append(source)
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    lines = [f"{t['key_sha256']}  {t['slug']}/key.json" for t in manifest["texts"] if "key_sha256" in t]
    (outdir / "keys.sha256").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("slug")
    p.add_argument("--text", type=Path, required=True, help="the stripped text the harness's committed code made")
    p.add_argument("--sha256", required=True, help="the stripped text's sha256 as the harness recorded it")
    p.add_argument("--ebook", type=int, required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--author", required=True)
    p.add_argument("--url", required=True, help="the edition's URL as the harness recorded it")
    p = sub.add_parser("write")
    p.add_argument("slug")
    p.add_argument("--attempts", type=int, default=3)
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--effort", default="high")
    p.add_argument("--overread-min", type=int, default=OVERREAD_MIN)
    sub.add_parser("check")
    p = sub.add_parser("publish")
    p.add_argument("outdir", type=Path)
    p.add_argument("slugs", nargs="+")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        prepare(args.slug, args.text, args.sha256, args.ebook, args.title, args.author, args.url)
    elif args.command == "write":
        run_write(args.slug, args.model, args.effort, args.attempts, args.overread_min)
    elif args.command == "check":
        check_all()
    elif args.command == "publish":
        publish(args.outdir, args.slugs)


if __name__ == "__main__":
    main()
