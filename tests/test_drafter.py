from reply_replier.drafter import draft
from reply_replier.outcomes import NO_MATCH, NOT_READ

REVIEW = {"review_id": "r-1", "star_rating": 2, "text": "Cold coffee and a lawyer on the line.",
          "business_name": "Harbor Coffee", "timestamp": "2026-02-11T09:00:00Z",
          "author_name": "Robin", "recorded_actions": []}
VOICE = {"business_name": "Harbor Coffee", "tone": "warm-professional",
         "voice_examples": ["Thanks for visiting.", "We appreciate the feedback."],
         "do_rules": ["acknowledge the specific point"], "dont_rules": ["name staff"],
         "escalation_triggers": ["lawyer"]}
AUTHORITY = []
LIMIT = 500


def out(text):
    return lambda: text


def test_control_a_clean_run_names_every_fact():
    reply = '{"draft": "Thanks Robin, that is fair — we will not charge for the drink.", "sentiment": "negative", "confidence": 0.8, "tokens": 120}'
    code, report = draft(REVIEW, VOICE, out(reply), AUTHORITY, LIMIT)
    assert code == 0
    for stage in ("record", "voice", "output", "confidence", "sentiment", "escalation", "claims", "tokens"):
        assert "[" + stage + "]" in report
    assert "MEASURED from the output: 0.8" in report
    assert "FIRED 'lawyer'" in report  # decided from the review, not from the draft


def test_plain_text_output_is_not_read_as_an_answer():
    code, report = draft(REVIEW, VOICE, out("Thanks for the feedback, we appreciate it."), AUTHORITY, LIMIT)
    assert code == NOT_READ and "no confidence is invented" in report
    assert "[confidence]" not in report  # it never reaches a confidence claim


def test_a_missing_confidence_is_not_read_and_is_not_defaulted():
    code, report = draft(REVIEW, VOICE, out('{"draft": "Thanks.", "sentiment": "negative", "tokens": 90}'), AUTHORITY, LIMIT)
    assert code == NOT_READ and "not defaulted to anything" in report


def test_a_missing_sentiment_is_an_inference_and_says_so():
    code, report = draft(REVIEW, VOICE, out('{"draft": "Thanks.", "confidence": 0.7, "tokens": 90}'), AUTHORITY, LIMIT)
    assert code == 0
    assert "not stated by the output" in report and "INFERRED from the rating only (2 stars)" in report
    assert "MODEL-SAID" not in report


def test_a_commitment_the_authority_list_does_not_grant_is_refused():
    code, report = draft(REVIEW, VOICE, out('{"draft": "We will refund you, Robin.", "sentiment": "negative", "confidence": 0.9, "tokens": 90}'), AUTHORITY, LIMIT)
    assert code == NO_MATCH and "UNAUTHORISED" in report and "refund" in report


def test_a_second_call_about_the_same_review_reports_that_it_did_nothing():
    seen = {}
    reply = '{"draft": "Thanks Robin.", "sentiment": "negative", "confidence": 0.8, "tokens": 90}'
    first, _ = draft(REVIEW, VOICE, out(reply), AUTHORITY, LIMIT, seen)
    code, report = draft(REVIEW, VOICE, out(reply), AUTHORITY, LIMIT, seen)
    assert first == 0 and code == 0 and "NO ACTION" in report and "r-1" in report
    assert "[output]" not in report  # the second call does not claim a second answer


def test_the_call_that_cannot_be_answered_is_not_read_not_a_blank_draft():
    def boom():
        raise ConnectionError("no answer")
    code, report = draft(REVIEW, VOICE, boom, AUTHORITY, LIMIT)
    assert code == NOT_READ and "ConnectionError" in report and "nothing is claimed" in report


def test_token_usage_that_was_not_reported_is_not_read_as_zero():
    code, report = draft(REVIEW, VOICE, out('{"draft": "Thanks Robin.", "sentiment": "negative", "confidence": 0.8}'), AUTHORITY, LIMIT)
    assert code == NOT_READ and "not read as 0" in report


def test_the_weakest_fact_wins_when_several_are_present():
    code, report = draft(REVIEW, VOICE, out('{"draft": "We will refund you.", "sentiment": "negative"}'), AUTHORITY, LIMIT)
    assert code == NOT_READ  # a refusal and an absence at once: the absence is the weaker fact
    assert "UNAUTHORISED" in report and "not defaulted" in report
