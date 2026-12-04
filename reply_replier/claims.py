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
- These are shape checks, not understanding. The check reports what matched and where; it never claims to
  know what the sentence meant.
"""

import re

from .outcomes import NO_MATCH, NOT_READ, describe

PAST_ACTIONS = r"\b(?:we(?:'ve| have| had)?|i(?:'ve| have)?)\s+(refunded|sent|credited|shipped|fixed|resolved|processed|reimbursed)\b"
COMMITMENTS = r"\b(?:we(?:'ll| will)|going to|would like to)\s+(refund|credit|replace|discount|compensate)\b"
EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
PHONE = r"(?<!\d)(?:\+?\d{1,2}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\d)"
ORDER_ID = r"\b(?:order|invoice|reference|ticket)\s+#?\w{4,}\b"
DATE = r"\b(?:\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2})\b"
PROPER_NAME = r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b"


def check(reply, given, authority, max_chars):
    """given: {"author_name": str|None, "business_name": str, "recorded_actions": [str], "identifiers": [str]}
    authority: list of commitments the business is allowed to make. max_chars must be stated."""
    if reply is None:
        return NOT_READ, describe(NOT_READ, "a reply to check", "there was none; nothing is claimed")
    if not isinstance(max_chars, int) or max_chars <= 0:
        return NO_MATCH, describe(NO_MATCH, "a stated length limit", "none was given; that is not unlimited")

    text = str(reply)
    refusals = []

    for phrase in re.findall(PAST_ACTIONS, text, re.IGNORECASE):
        if phrase.lower() not in [str(a).lower() for a in given.get("recorded_actions", [])]:
            refusals.append("ASSERTED-PAST: " + repr(phrase) + " — the record shows no such action")

    for promise in re.findall(COMMITMENTS, text, re.IGNORECASE):
        if promise.lower() not in [str(a).lower() for a in authority]:
            refusals.append("UNAUTHORISED: " + repr(promise) + " — authority list is "
                            + (", ".join(sorted(str(a).lower() for a in authority)) or "empty"))

    allowed_names = {str(n).lower() for n in ([given.get("author_name")] + [given.get("business_name")]) if n}
    for token in re.findall(PROPER_NAME, text):
        if token.lower() not in allowed_names:
            refusals.append("INVENTED-NAME: " + repr(token) + " — not in the input (shape check, not understanding)")

    for kind, pattern in (("email", EMAIL), ("phone", PHONE), ("order id", ORDER_ID), ("date", DATE)):
        for hit in re.findall(pattern, text):
            if str(hit).lower() not in [str(i).lower() for i in given.get("identifiers", [])]:
                refusals.append("INVENTED-" + kind.upper().replace(" ", "-") + ": " + repr(hit)
                                + " — not in the input")

    if len(text) > max_chars:
        refusals.append("OVER-LIMIT: " + str(len(text)) + " characters against a stated limit of "
                        + str(max_chars))

    if refusals:
        return NO_MATCH, ("REFUSED " + str(len(refusals)) + "\n" + "\n".join(refusals))

    if not re.findall(PAST_ACTIONS, text, re.IGNORECASE) and not re.findall(COMMITMENTS, text, re.IGNORECASE):
        return 0, "CHECKED - no asserted past actions, no commitments, no identifiers outside the input"
    return 0, "CHECKED - every asserted action and commitment is present in the record or the authority list"
