"""Reading what a model printed as data.

The parts that are not obvious:
- Plain text is not a structured answer. If the output is not JSON, the run does not invent fields: no
  draft is claimed, no sentiment is claimed, and no confidence is invented to fill the gap. That is the
  whole honest-output rule - the old behaviour returned `confidence: 0.5` for a paragraph of prose, which
  reads like a measured value in any dashboard.
- Every repair the parser makes is named. Stripping a markdown fence, removing a trailing comma, or
  converting typographic quotes is a change to what was received; if the run does not say which one it did,
  a reader cannot tell the model's output from the parser's.
- A repair that is needed is not a pass. The answer reports the repair, and the run only claims the fields
  the data actually contained.
"""

import json
import re

from .outcomes import NOT_READ, describe

CURLY = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"}


def strip_fences(text):
    lines = [l for l in text.split("\n") if not l.strip().startswith("```")]
    return "\n".join(lines).strip()


def repair_json(text):
    """Return (parsed, what_was_repaired) or (None, None). The repair is named, never silent."""
    try:
        return json.loads(text), None
    except json.JSONDecodeError:
        pass

    no_trailing = re.sub(r",\s*([}\]])", r"\1", text)
    if no_trailing != text:
        try:
            return json.loads(no_trailing), "removed a trailing comma"
        except json.JSONDecodeError:
            pass

    straight = text
    for a, b in CURLY.items():
        straight = straight.replace(a, b)
    if straight != text:
        try:
            return json.loads(straight), "replaced typographic quotes"
        except json.JSONDecodeError:
            pass

    return None, None


def parse_output(text):
    """Returns (code, fields, line). Fields is None when the output could not be read as data."""
    if text is None or not str(text).strip():
        return NOT_READ, None, describe(NOT_READ, "model output", "it was empty; no draft is claimed")

    cleaned = strip_fences(str(text))
    if not cleaned:
        return NOT_READ, None, describe(NOT_READ, "content inside the fence", "the fence was empty")

    obj, repaired = repair_json(cleaned)
    if obj is None:
        return (NOT_READ, None, describe(NOT_READ, "a JSON object", "the output was plain text: "
                                        + cleaned[:120] + " — no fields are claimed and no confidence is invented"))
    if not isinstance(obj, dict):
        return NOT_READ, None, describe(NOT_READ, "a JSON object", "the output was a " + type(obj).__name__)

    fields = {k: v for k, v in obj.items() if v is not None}
    line = "READ " + (", ".join(sorted(fields)) or "no fields")
    if repaired:
        line += " (parser " + repaired + "; named so a reader can tell the model's output from the repair)"
    return 0, fields, line
