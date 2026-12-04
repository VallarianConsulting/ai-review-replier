#!/usr/bin/env python3
"""Read a review, a voice configuration and a recorded answer, run the checks, print what each one says.

  0 CONFIRMED  every fact is present
  2 NO MATCH   a check looked and refused for a reason it can name
  3 NOT READ   a check could not look, so nothing is claimed about what it could not see

The exit code names the weakest fact printed, including a fact this CLI prints on its own authority. Every
fact goes into one list, the list is printed, and the exit is the weakest entry in it.

There is no network here: the model's answer is read from a file, so the same pipeline can be demonstrated
from a clean clone with no key and no install. In production the `complete` argument is the client call.
"""
import json
import os
import sys

from reply_replier import drafter
from reply_replier.outcomes import NOT_READ, describe, worst


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def load_text(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def settings_from_env(prefix="REPLIER_"):
    out = {}
    raw = os.environ.get(prefix + "MAX_CHARS")
    if raw:
        try:
            out["max_chars"] = int(raw)
        except ValueError:
            out["max_chars"] = None
    authority = os.environ.get(prefix + "AUTHORITY")
    out["authority"] = [a.strip() for a in authority.split(",")] if authority else None
    return out


def main(argv):
    if len(argv) < 2:
        print("usage: run.py <state-dir>  (review.json voice.json answer.txt)")
        return NOT_READ
    d = argv[1]

    facts = []
    review, voice = load_json(d + "/review.json"), load_json(d + "/voice.json")
    answer = load_text(d + "/answer.txt")
    cfg = settings_from_env()

    if review is None:
        facts.append(("review", NOT_READ, describe(NOT_READ, "the review record", "the file could not be read")))
    if voice is None:
        facts.append(("voice", NOT_READ, describe(NOT_READ, "the voice configuration", "the file could not be read")))
    if answer is None:
        facts.append(("answer", NOT_READ, describe(NOT_READ, "the recorded answer", "the file could not be read")))
    if cfg.get("authority") is None:
        facts.append(("authority", NOT_READ, describe(NOT_READ, "the list of commitments the business may make",
                       "none was stated; that is not 'anything goes'")))

    if review and voice and answer is not None and cfg.get("authority") is not None:
        code, report = drafter.draft(review, voice, lambda: answer, cfg["authority"],
                                     cfg.get("max_chars"))
        facts.append(("pipeline", code, report))

    for name, code, line in facts:
        print("[" + name + "] " + line)
    return worst([c for _, c, _ in facts])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
