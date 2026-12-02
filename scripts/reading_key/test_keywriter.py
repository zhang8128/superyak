"""Tests for the reading group's key-writer. Run: python -m pytest scripts/reading_key -q"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
import secrets
import string
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("keywriter", HERE / "keywriter.py")
kw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kw)

SECRET = "ZZ-SECRET-ZZ"


def question(i: int, trap: str = "none", literal=None, overread=None, correct="A") -> dict:
    return {
        "id": f"q{i:02d}",
        "stem": f"What does the text show in part {i}? {SECRET}",
        "options": {k: f"Option {k.lower()} for question {i} {SECRET}" for k in kw.LETTERS},
        "correct": correct,
        "trap": trap,
        "literal": literal,
        "overread": overread,
        "evidence": [i],
        "why": f"Because of what happens. {SECRET}",
    }


def good_draft() -> dict:
    questions = []
    for i in range(1, 21):
        if i <= 12:
            questions.append(question(i, kw.TRAP_KINDS[i % 4], literal="C", correct="B"))
        elif i <= 15:
            questions.append(question(i, overread="D"))
        else:
            questions.append(question(i))
    return {"questions": questions}


def test_a_good_draft_passes():
    assert kw.check_draft(good_draft(), paragraph_count=40) == []


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda d: d["questions"].pop(), "19 questions"),
        (lambda d: d["questions"][0].update(id="q1"), "ids must be"),
        (lambda d: d["questions"].__setitem__(0, "q01"), "not an object"),
        (lambda d: d["questions"][0].update(literal="B"), "q01: a trap's literal"),
        (lambda d: d["questions"][0].update(literal=None), "q01: a trap's literal"),
        (lambda d: d["questions"][0].update(overread="D"), "q01: a trap has no overread"),
        (lambda d: d["questions"][15].update(literal="B"), "q16: a question that is not a trap"),
        (lambda d: d["questions"][12].update(overread="A"), "q13: overread must be"),
        (lambda d: d["questions"][12].update(overread="E"), "q13: overread must be"),
        (lambda d: d["questions"][0].update(trap="sarcasm"), "q01: trap must be"),
        (lambda d: d["questions"][0].update(correct="E"), "q01: correct must be"),
        (lambda d: d["questions"][0]["options"].pop("D"), "q01: options must be exactly"),
        (lambda d: d["questions"][0]["options"].update(E="extra"), "q01: options must be exactly"),
        (lambda d: d["questions"][0]["options"].update(D=d["questions"][0]["options"]["A"]), "q01: two options"),
        (lambda d: d["questions"][0]["options"].update(D=" "), "q01: an empty option"),
        (lambda d: d["questions"][0]["options"].update(D="All of the above"), "refers to other options"),
        (lambda d: d["questions"][0]["options"].update(D="Both A and C"), "refers to other options"),
        (lambda d: d["questions"][0]["options"].update(D="Neither B nor C"), "refers to other options"),
        (lambda d: d["questions"][0]["options"].update(D="The same as option B"), "refers to other options"),
        (lambda d: d["questions"][0].update(evidence=[41]), "q01: evidence"),
        (lambda d: d["questions"][0].update(evidence=[0]), "q01: evidence"),
        (lambda d: d["questions"][0].update(evidence=[True]), "q01: evidence"),
        (lambda d: d["questions"][0].update(evidence=[]), "q01: evidence"),
        (lambda d: d["questions"][0].update(why=""), "q01: no why"),
        (lambda d: d["questions"][0].update(stem=" "), "q01: empty stem"),
        (lambda d: d["questions"][1].update(stem=d["questions"][0]["stem"]), "q02: same stem"),
        (lambda d: d["questions"][0].update(trap="none", literal=None), "11 traps"),
        (lambda d: d["questions"][12].update(overread=None), "2 over-reading controls"),
        (lambda d: d.pop("questions"), "no list of questions"),
    ],
)
def test_each_rule_is_checked(mutate, expected):
    draft = good_draft()
    mutate(draft)
    problems = kw.check_draft(draft, paragraph_count=40)
    assert any(expected in p for p in problems), problems
    for problem in problems:
        assert SECRET not in problem


def test_the_overread_minimum_can_be_set():
    draft = good_draft()
    for q in draft["questions"][12:15]:
        q["overread"] = None
    assert kw.check_draft(draft, paragraph_count=40, overread_min=0) == []
    assert kw.check_draft(draft, paragraph_count=40) != []


def test_ordinary_options_are_not_cross_references():
    draft = good_draft()
    draft["questions"][0]["options"]["D"] = "He wanted a and b to differ, as a rule of thumb"
    draft["questions"][1]["options"]["D"] = "She chose neither path, and both of them knew it"
    assert kw.check_draft(draft, paragraph_count=40) == []


def test_shuffle_keeps_each_letter_on_its_option():
    draft = good_draft()
    positions = set()
    for seed in range(40):
        rng = random.Random(seed)
        for q in draft["questions"]:
            public, key = kw.shuffle_question(q, rng)
            assert sorted(public["options"]) == list(kw.LETTERS)
            assert sorted(public["options"].values()) == sorted(q["options"].values())
            assert public["options"][key["correct"]] == q["options"][q["correct"]]
            for field in ("literal", "overread"):
                if q[field]:
                    assert public["options"][key[field]] == q["options"][q[field]]
                else:
                    assert key[field] is None
            positions.add(key["correct"])
    assert positions == set(kw.LETTERS)


def test_public_half_holds_no_key_fields():
    questions, key = kw.build_key(good_draft(), "slug", "f" * 64, secrets.SystemRandom())
    for q in questions["questions"]:
        assert set(q) == {"id", "stem", "options"}
    text = json.dumps(questions)
    for field in ("correct", "trap", "literal", "overread", "evidence", "why", "salt"):
        assert f'"{field}"' not in text
    assert len(key["salt"]) == 64 and all(c in string.hexdigits for c in key["salt"])
    assert key["text_sha256"] == questions["text_sha256"] == "f" * 64


def test_two_keys_from_one_draft_have_different_digests():
    a = kw.canonical(kw.build_key(good_draft(), "s", "0" * 64, secrets.SystemRandom())[1])
    b = kw.canonical(kw.build_key(good_draft(), "s", "0" * 64, secrets.SystemRandom())[1])
    assert kw.sha256_bytes(a) != kw.sha256_bytes(b)


def test_paragraphs_join_wrapped_lines():
    text = "  It was a\r\ndark night.\r\n\r\n\r\n“Yes,” he said.\n"
    assert kw.paragraphs(text) == ["It was a dark night.", "“Yes,” he said."]
    assert kw.numbered(["a", "b"]) == "[1] a\n\n[2] b\n"


def test_prompts_fill_every_placeholder():
    write = (kw.PROMPTS / "write.md").read_text().format(
        title="T", author="A", paragraphs=40, questions=20, traps_min=12, overread_min=3, kinds="k")
    fix = (kw.PROMPTS / "fix.md").read_text().format(problems="- p", overread_min=3)
    for text in (write, fix):
        assert not re.search(r"\{[a-z_]+\}", text)
    assert "q20" in write and '{"questions": [' in write and '{"reason": "..."}' in write


def test_scoped_rules_are_absolute():
    assert kw.scoped(("Read", "Edit"), Path("/x/y")) == ["Read(//x/y/**)", "Edit(//x/y/**)"]


# --- the private directory, end to end with a stand-in session ----------------------------------------------


@pytest.fixture
def private(tmp_path, monkeypatch):
    monkeypatch.setattr(kw, "PRIVATE", tmp_path / "private")
    text = "\n\n".join(f"Paragraph {i} " + " ".join(["word"] * 80) for i in range(40)) + "\n"
    source = tmp_path / "stripped.txt"
    source.write_text(text)
    return tmp_path, source, hashlib.sha256(text.encode()).hexdigest()


def prepare(source: Path, digest: str):
    return kw.prepare("a-text", source, digest, 1080, "T", "A", "https://example/1080")


def test_prepare_refuses_a_text_whose_sha256_differs(private):
    _, source, digest = private
    with pytest.raises(SystemExit, match="nothing filed"):
        prepare(source, "0" * 64)
    assert not (kw.PRIVATE / "texts" / "a-text").exists()


def test_prepare_files_the_exact_bytes_privately(private):
    _, source, digest = private
    info = prepare(source, digest)
    text_dir = kw.PRIVATE / "texts" / "a-text"
    assert (text_dir / "text.txt").read_bytes() == source.read_bytes()
    assert info["paragraphs"] == 40 and info["text_sha256"] == digest
    for path in (text_dir / "text.txt", text_dir / "numbered.md", text_dir / "source.json"):
        assert path.stat().st_mode & 0o777 == 0o600
    for path in (kw.PRIVATE, kw.PRIVATE / "texts", text_dir):
        assert path.stat().st_mode & 0o777 == 0o700


def stand_in(drafts: list):
    """A stand-in for claude_session that writes each given draft in turn and records the prompts."""
    prompts = []

    def session(cwd, prompt, log, model, effort):
        prompts.append(prompt)
        draft = drafts[len(prompts) - 1]
        name, body = draft if isinstance(draft, tuple) else ("draft.json", draft)
        if body is not None:
            (cwd / name).write_text(body if isinstance(body, str) else json.dumps(body))
        return 0

    return session, prompts


def test_write_files_a_key_and_prints_no_text(private, monkeypatch, capsys):
    _, source, digest = private
    prepare(source, digest)
    session, prompts = stand_in([good_draft()])
    monkeypatch.setattr(kw, "claude_session", session)
    kw.run_write("a-text", "m", "high", attempts=3, overread_min=3)
    out = capsys.readouterr().out
    assert SECRET not in out and "12 traps" in out and "key.json sha256" in out
    text_dir = kw.PRIVATE / "texts" / "a-text"
    assert (text_dir / "key.json").stat().st_mode & 0o777 == 0o600
    key = json.loads((text_dir / "key.json").read_text())
    assert key["text_sha256"] == digest and len(key["questions"]) == 20
    assert len(prompts) == 1 and '"T" by\nA' in prompts[0]
    with pytest.raises(SystemExit, match="keyed once"):
        kw.run_write("a-text", "m", "high", attempts=3, overread_min=3)
    with pytest.raises(SystemExit, match="keyed once"):
        prepare(source, digest)


def test_write_sends_problems_back_then_accepts_the_fix(private, monkeypatch, capsys):
    _, source, digest = private
    prepare(source, digest)
    bad = good_draft()
    bad["questions"][0]["literal"] = "B"
    session, prompts = stand_in([bad, good_draft()])
    monkeypatch.setattr(kw, "claude_session", session)
    kw.run_write("a-text", "m", "high", attempts=3, overread_min=3)
    assert len(prompts) == 2 and "q01: a trap's literal" in prompts[1]
    assert SECRET not in capsys.readouterr().out
    assert (kw.PRIVATE / "texts" / "a-text" / "key.json").exists()


def test_write_gives_up_after_its_attempts(private, monkeypatch):
    _, source, digest = private
    prepare(source, digest)
    session, prompts = stand_in(["{not json", None, None])
    monkeypatch.setattr(kw, "claude_session", session)
    with pytest.raises(SystemExit, match="no draft met the rules in 3 attempts"):
        kw.run_write("a-text", "m", "high", attempts=3, overread_min=3)
    assert not (kw.PRIVATE / "texts" / "a-text" / "key.json").exists()


def test_a_declined_text_is_recorded_without_a_key(private, monkeypatch, tmp_path):
    _, source, digest = private
    prepare(source, digest)
    session, _ = stand_in([("decline.json", {"reason": "too plain"})])
    monkeypatch.setattr(kw, "claude_session", session)
    kw.run_write("a-text", "m", "high", attempts=3, overread_min=3)
    text_dir = kw.PRIVATE / "texts" / "a-text"
    assert not (text_dir / "key.json").exists()
    assert json.loads((text_dir / "declined.json").read_text())["reason"] == "too plain"
    kw.publish(tmp_path / "public", ["a-text"])
    manifest = json.loads((tmp_path / "public" / "manifest.json").read_text())
    assert manifest["texts"][0]["declined"] == "too plain"


def test_write_refuses_a_changed_text(private, monkeypatch):
    _, source, digest = private
    prepare(source, digest)
    (kw.PRIVATE / "texts" / "a-text" / "text.txt").write_text("changed")
    with pytest.raises(SystemExit, match="changed since prepare"):
        kw.run_write("a-text", "m", "high", attempts=1, overread_min=3)


def test_check_and_publish(private, monkeypatch, tmp_path, capsys):
    _, source, digest = private
    prepare(source, digest)
    session, _ = stand_in([good_draft()])
    monkeypatch.setattr(kw, "claude_session", session)
    kw.run_write("a-text", "m", "high", attempts=1, overread_min=3)
    kw.check_all()
    out = tmp_path / "public"
    kw.publish(out, ["a-text"])
    assert SECRET not in capsys.readouterr().out
    assert sorted(p.name for p in out.rglob("*")) == ["a-text", "keys.sha256", "manifest.json", "questions.json"]
    text_dir = kw.PRIVATE / "texts" / "a-text"
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["texts"][0]["key_sha256"] == kw.sha256_file(text_dir / "key.json")
    assert (out / "keys.sha256").read_text().split()[0] == kw.sha256_file(text_dir / "key.json")
    public = (out / "a-text" / "questions.json").read_text()
    assert '"correct"' not in public and '"why"' not in public and '"salt"' not in public
    (text_dir / "text.txt").write_text("changed")
    with pytest.raises(SystemExit, match="changed since its key"):
        kw.check_all()
