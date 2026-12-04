"""What a reply is allowed to assert. A drafter is a machine that writes sentences; nothing in a language
model stops it from promising a refund nobody authorised or thanking a customer by a name it was never given.

The parts that are not obvious:
- Asserted past actions are checked against the record, not against the tone. "We have refunded you" is a
  claim about something that happened. If the input contains no such record, the reply is refused and the
  phrase is named - this is the most common way a drafted reply becomes a public promise the business has to
  walk back.
- Commitments need authority. A refund, a credit, a replacement, a discount: each is a separate permission.
  A brand voice that says "be warm" does not grant any of them.
- Identifiers may only be restated from the input. A name, an email, a phone number, an order number, or a
  date that was not in the data is invented, and an invented name in a public reply is a privacy problem
  before it is a style problem.
- These are shape checks over a defined vocabulary, not understanding. The check reports what matched, where,
  and whether it was in the input. A word outside the vocabulary is not seen, and the module says so rather
  than claiming it read the sentence.
"""

import re

from .outcomes import NO_MATCH, NOT_READ, describe

PAST_ACTION_VERBS = ("refunded", "sent", "credited", "shipped", "fixed", "resolved", "processed",
                     "reimbursed", "replaced", "reissued")
COMMITMENT_VERBS = ("refund", "credit", "replace", "discount", "compensate")
PAST_ACTIONS = r"\b(?:we(?:'ve| have| had)?|i(?:'ve| have)?)\s+(" + "|".join(PAST_ACTION_VERBS) + r")\b"
COMMITMENTS = r"\b(?:we(?:'ll| will)|going to|would like to)\s+(" + "|".join(COMMITMENT_VERBS) + r")\b"
EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
PHONE = r"(?<!\d)(?:\+?\d{1,2}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\d)"
ORDER_ID = r"\b(?:order|invoice|reference|ticket)\s+#?[\w-]{4,}\b"
DATE = r"\b(?:\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2})\b"
PROPER_NAME = r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b"
OUTSIDE_VOCABULARY = ("This check only sees the verbs in its list; a past action worded another way "
                      "(for example \"we made it right\") is not caught here, and that is stated rather than assumed.")


def check(reply, given, authority, max_chars):
    """given: {"author_name": str|None, "business_name": str, "recorded_actions": [str], "identifiers": [str]}
    authority: list of commitments the business is allowed to make. max_chars must be stated."""
    if reply is None:
        return NOT_READ, describe(NOT_READ, "a reply to check", "there was none; nothing is claimed")
    if not isinstance(max_chars, int) or max_chars <= 0:
        return NO_MATCH, describe(NO_MATCH, "a stated length limit", "none was given; that is not unlimited")

    text = str(reply)
    refusals, verified = [], []

    record = {str(a).lower() for a in given.get("recorded_actions", [])}
    allowed = {str(a).lower() for a in authority}
    allowed_names = {w.lower() for src in (given.get("author_name"), given.get("business_name")) if src
                     for w in str(src).split()}
    known_identifiers = {str(i).lower() for i in given.get("identifiers", [])}

    for phrase in re.findall(PAST_ACTIONS, text, re.IGNORECASE):
        if phrase.lower() in record:
            verified.append("verified " + repr(phrase) + " against the record")
        else:
            refusals.append("ASSERTED-PAST: " + repr(phrase) + " — the record shows no such action")

    for promise in re.findall(COMMITMENTS, text, re.IGNORECASE):
        if promise.lower() in allowed:
            verified.append("verified " + repr(promise) + " against the authority list")
        else:
            refusals.append("UNAUTHORISED: " + repr(promise) + " — authority list is "
                            + (", ".join(sorted(allowed)) or "empty"))

    for token in re.findall(PROPER_NAME, text):
        if token.lower() in allowed_names:
            verified.append("name " + repr(token) + " is one the input supplied")
        else:
            refusals.append("INVENTED-NAME: " + repr(token) + " — not in the input (shape check, not understanding)")

    for kind, pattern in (("email", EMAIL), ("phone", PHONE), ("order id", ORDER_ID), ("date", DATE)):
        for hit in re.findall(pattern, text):
            if str(hit).lower() in known_identifiers:
                verified.append(kind + " " + repr(hit) + " is from the input")
            else:
                refusals.append("INVENTED-" + kind.upper().replace(" ", "-") + ": " + repr(hit)
                                + " — not in the input")

    if len(text) > max_chars:
        refusals.append("OVER-LIMIT: " + str(len(text)) + " characters against a stated limit of " + str(max_chars))

    report = ["CHECKED - " + str(len(verified)) + " from the input, " + str(len(refusals)) + " refused"]
    if verified:
        report.append("VERIFIED: " + "; ".join(verified))
    if refusals:
        report.append("REFUSED " + str(len(refusals)))
        report.extend(refusals)
    if not verified and not refusals:
        report.append("nothing asserted beyond what the input contains")
    report.append(OUTSIDE_VOCABULARY)
    return (NO_MATCH if refusals else 0), "\n".join(report)
