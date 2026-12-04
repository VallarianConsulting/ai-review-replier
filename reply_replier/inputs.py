"""Shapes, checked without pretending a library checked them for us.

The parts that are not obvious:
- A missing field is NOT READ, not a default. `star_rating` missing is not 3; `author_name` missing is not
  "Anonymous" for the purposes of a claim about who was thanked. The run reports which field it could not
  read and makes no claim that depends on it.
- A value outside the contract is refused with the value named, so a bad record is a fact about the record
  and not a silent rounding.
- An empty review text is not an empty reply. There is nothing to respond to, and saying so is the answer.
"""

from .outcomes import NO_MATCH, NOT_READ, describe

REVIEW_FIELDS = ("review_id", "star_rating", "text", "business_name", "timestamp")
VOICE_FIELDS = ("business_name", "tone", "voice_examples", "do_rules", "dont_rules")


def review_shape(raw):
    if raw is None:
        return NOT_READ, None, describe(NOT_READ, "a review record", "it could not be read")
    missing = [f for f in REVIEW_FIELDS if not raw.get(f)]
    if missing:
        return NOT_READ, None, describe(NOT_READ, "every field a reply can depend on",
                                       "missing: " + ", ".join(missing))
    rating = raw.get("star_rating")
    if not isinstance(rating, int) or not (1 <= rating <= 5):
        return NO_MATCH, None, describe(NO_MATCH, "a rating between 1 and 5", "the value is " + repr(rating))
    if not str(raw.get("text")).strip():
        return NOT_READ, None, describe(NOT_READ, "review text to respond to",
                                       "the record has none; no reply is claimed")
    return 0, raw, "SHAPE OK - " + ", ".join(REVIEW_FIELDS)


def voice_shape(raw):
    if raw is None:
        return NOT_READ, None, describe(NOT_READ, "the brand voice configuration", "it could not be read")
    missing = [f for f in VOICE_FIELDS if not raw.get(f)]
    if missing:
        return NOT_READ, None, describe(NOT_READ, "the parts of the voice a reply must follow",
                                       "missing: " + ", ".join(missing))
    examples = raw.get("voice_examples")
    if not isinstance(examples, list) or len(examples) < 2:
        return NO_MATCH, None, describe(NO_MATCH, "at least two voice examples",
                                       "the configuration has " + str(len(examples) if isinstance(examples, list) else 0))
    return 0, raw, "SHAPE OK - " + ", ".join(VOICE_FIELDS)
