"""The pipeline: read the record, read what was printed, then check what the sentence claims.

The drafter takes a `complete` callable rather than a client object from a particular SDK, so the library has
no dependency on one. Production wires it to whatever client is already there; the tests pass a stub. The
parts that are not obvious:

- Every fact is kept separately and the run reports the weakest one. A reply that passes the shape check,
  came from plain prose, and promised a refund nobody authorised is three facts, not one green row.
- Confidence is only reported when the output contained it. There is no default confidence.
- The model's own sentiment is recorded as what the model said, not as a verified reading. If it did not
  say one, the only honest statement is the mapping from the rating, and that is labelled as an inference.
- Escalation is decided from the review text alone. The drafted reply cannot change it.
- A second call about the same review reports that it did nothing.
"""

from . import claims, escalation, inputs, parse
from .outcomes import NOT_READ, describe, worst


def draft(review, voice, complete, authority, max_chars, seen=None):
    facts = []

    for stage, call in (("record", lambda: inputs.review_shape(review)),
                        ("voice", lambda: inputs.voice_shape(voice))):
        code, obj, line = call()
        facts.append((stage, code, line))
        if code != 0:
            return worst([c for _, c, _ in facts]), _report(facts)

    if seen is not None and review.get("review_id") in seen:
        facts.append(("duplicate", 0, "NO ACTION - review " + str(review.get("review_id"))
                      + " was already drafted (" + str(seen[review.get("review_id")])
                      + "); a second draft would be a second reply, so nothing was claimed and nothing was asked"))
        return worst([c for _, c, _ in facts]), _report(facts)

    try:
        raw = complete()
    except Exception as exc:
        facts.append(("output", NOT_READ, describe(NOT_READ, "an answer from the model",
                                                   "the call could not be answered (" + exc.__class__.__name__
                                                   + "); nothing is claimed about what it would have said")))
        return worst([c for _, c, _ in facts]), _report(facts)

    code, fields, line = parse.parse_output(raw)
    facts.append(("output", code, line))
    if code != 0:
        return worst([c for _, c, _ in facts]), _report(facts)

    conf = fields.get("confidence")
    if isinstance(conf, (int, float)) and 0.0 <= float(conf) <= 1.0:
        facts.append(("confidence", 0, "MEASURED from the output: " + str(conf)))
    else:
        facts.append(("confidence", NOT_READ, describe(NOT_READ, "a confidence value in the output",
                       "there is none; it is not defaulted to anything")))

    sent = fields.get("sentiment")
    if sent:
        facts.append(("sentiment", 0, "MODEL-SAID (recorded as a claim, not verified): " + str(sent)))
    else:
        facts.append(("sentiment", 0, "not stated by the output; " + escalation.from_rating(review["star_rating"])[1]))

    code, line = escalation.match(review["text"], voice.get("escalation_triggers", []))
    facts.append(("escalation", code, line))
    code, line = claims.check(fields.get("draft"), {
        "author_name": review.get("author_name"),
        "business_name": review.get("business_name"),
        "recorded_actions": review.get("recorded_actions", []),
        "identifiers": [review.get("review_id")] + [review.get("timestamp")] + list(review.get("identifiers", [])),
    }, authority, max_chars)
    facts.append(("claims", code, line))

    tokens = fields.get("tokens")
    if isinstance(tokens, int):
        facts.append(("tokens", 0, "reported: " + str(tokens)))
    else:
        facts.append(("tokens", NOT_READ, describe(NOT_READ, "token usage", "none was reported; not read as 0")))

    if seen is not None:
        seen[review["review_id"]] = "this run"

    return worst([c for _, c, _ in facts]), _report(facts)


def _report(facts):
    return "\n".join("[" + name + "] " + line for name, _code, line in facts)
