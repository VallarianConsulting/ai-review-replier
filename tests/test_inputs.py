from reply_replier.inputs import review_shape, voice_shape
from reply_replier.outcomes import NO_MATCH, NOT_READ

REVIEW = {"review_id": "r-1", "star_rating": 2, "text": "Cold coffee, rude staff.",
          "business_name": "Harbor Coffee", "timestamp": "2026-02-11T09:00:00Z"}
VOICE = {"business_name": "Harbor Coffee", "tone": "warm-professional",
         "voice_examples": ["Thanks for visiting.", "We appreciate the feedback."],
         "do_rules": ["acknowledge the specific point"], "dont_rules": ["name staff"],
         "escalation_triggers": ["lawyer"]}


def test_control_a_complete_record_and_voice_pass():
    code, obj, line = review_shape(REVIEW)
    assert code == 0 and "SHAPE OK" in line
    code2, obj2, line2 = voice_shape(VOICE)
    assert code2 == 0 and "SHAPE OK" in line2


def test_a_missing_field_is_not_read_and_names_the_field_not_a_default():
    broken = dict(REVIEW)
    del broken["star_rating"]
    code, obj, line = review_shape(broken)
    assert code == NOT_READ and "missing: star_rating" in line
    assert "3" not in line  # there is no invented middle rating


def test_a_rating_outside_the_contract_is_refused_with_the_value_named():
    code, obj, line = review_shape(dict(REVIEW, star_rating=7))
    assert code == NO_MATCH and "the value is 7" in line


def test_an_empty_review_text_is_not_read_not_an_empty_reply():
    code, obj, line = review_shape(dict(REVIEW, text="   "))
    assert code == NOT_READ and "no reply is claimed" in line


def test_one_voice_example_is_refused_because_a_style_needs_more_than_one():
    code, obj, line = voice_shape(dict(VOICE, voice_examples=["Thanks for visiting."]))
    assert code == NO_MATCH and "at least two voice examples" in line


def test_missing_voice_rules_are_not_read_not_empty_rules():
    code, obj, line = voice_shape(dict(VOICE, do_rules=[]))
    assert code == NOT_READ and "missing: do_rules" in line
    assert code != voice_shape(VOICE)[0]
