"""The CLI's exit code must name the weakest fact it printed, including a fact it prints on its own.

Fixtures are written to a temp directory; no network, no model, no key.
"""
import json
import os

import run
from reply_replier.outcomes import CONFIRMED, NO_MATCH, NOT_READ

GOOD_ANSWER = '{"draft": "Thanks for the note — that is fair.", "sentiment": "negative", "confidence": 0.8, "tokens": 140}'


def write_json(tmp_path, name, value):
    with open(os.path.join(str(tmp_path), name), "w", encoding="utf-8") as fh:
        json.dump(value, fh)


def write_text(tmp_path, name, value):
    with open(os.path.join(str(tmp_path), name), "w", encoding="utf-8") as fh:
        fh.write(value)


def base(tmp_path, monkeypatch):
    monkeypatch.setenv("REPLIER_MAX_CHARS", "500")
    monkeypatch.setenv("REPLIER_AUTHORITY", "refund")
    write_json(tmp_path, "review.json", {"review_id": "r-2", "star_rating": 2,
                                    "text": "A lawyer is on the line about the order.",
                                    "business_name": "Harbor Coffee",
                                    "timestamp": "2026-02-11T09:00:00Z"})
    write_json(tmp_path, "voice.json", {"business_name": "Harbor Coffee", "tone": "warm-professional",
                                   "voice_examples": ["Thanks for visiting.", "We appreciate the feedback."],
                                   "do_rules": ["acknowledge the point"], "dont_rules": ["name staff"],
                                   "escalation_triggers": ["lawyer"]})
    write_text(tmp_path, "answer.txt", GOOD_ANSWER)


def test_control_every_fact_is_present_and_the_exit_is_zero(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == CONFIRMED and "NOT READ" not in out and "REFUSED" not in out
    assert "FIRED 'lawyer'" in out  # every part here produced a fact


def test_a_refused_claim_exits_two(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    write_json(tmp_path, "review.json", {"review_id": "r-3", "star_rating": 4,
                                    "text": "Friendly staff, quick service.",
                                    "business_name": "Harbor Coffee",
                                    "timestamp": "2026-02-11T09:00:00Z"})
    write_text(tmp_path, "answer.txt", '{"draft": "We will credit your next visit.", "sentiment": "positive", "confidence": 0.9, "tokens": 110}')
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NO_MATCH and "UNAUTHORISED" in out


def test_the_fact_the_cli_prints_itself_is_counted_like_any_other(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    os.remove(os.path.join(str(tmp_path), "answer.txt"))
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NOT_READ and "[answer] NOT READ" in out
    assert "[pipeline]" not in out  # it does not run a pipeline on an answer it could not read


def test_an_unmeasurable_field_exits_three_even_when_other_facts_are_clean(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    write_text(tmp_path, "answer.txt", '{"draft": "Thanks.", "sentiment": "positive"}')  # no confidence
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NOT_READ and "not defaulted" in out


def test_an_unstated_limit_is_not_unlimited(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    monkeypatch.delenv("REPLIER_MAX_CHARS", raising=False)
    code = run.main(["run.py", str(tmp_path)])
    assert code == NO_MATCH and "not unlimited" in capsys.readouterr().out


def test_no_arguments_is_not_read_not_zero(tmp_path, monkeypatch):
    assert run.main(["run.py"]) == NOT_READ
