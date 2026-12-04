from reply_replier.claims import check
from reply_replier.outcomes import NO_MATCH, NOT_READ

GIVEN = {"author_name": "Robin", "business_name": "Harbor Coffee",
         "recorded_actions": ["refunded"], "identifiers": ["2026-02-11", "order rc-4412"]}
AUTHORITY = ["refund"]
LIMIT = 500


def test_an_asserted_past_action_is_checked_against_the_record():
    code, out = check("Thanks Robin — we have refunded you for the order.", GIVEN, AUTHORITY, LIMIT)
    assert code == 0 and "verified 'refunded' against the record" in out


def test_an_action_that_the_record_does_not_show_is_refused_and_named():
    code, out = check("Thanks Robin — we have replaced the item.", GIVEN, AUTHORITY, LIMIT)
    assert code == NO_MATCH and "ASSERTED-PAST" in out and "replaced" in out


def test_a_commitment_needs_authority_not_a_kind_tone():
    code, out = check("We will credit your next visit.", GIVEN, AUTHORITY, LIMIT)
    assert code == NO_MATCH and "UNAUTHORISED" in out and "credit" in out
    assert "authority list is refund" in out


def test_control_an_authorised_commitment_is_allowed():
    code, out = check("We will refund the difference.", GIVEN, AUTHORITY, LIMIT)
    assert code == 0 and "CHECKED" in out


def test_a_name_that_was_not_supplied_is_invented():
    code, out = check("Thanks Robin, and thank you to Marcus at the counter.", GIVEN, AUTHORITY, LIMIT)
    assert code == NO_MATCH and "INVENTED-NAME" in out and "Marcus" in out
    assert "shape check" in out  # it reports the match, not an understanding of the sentence


def test_control_a_supplied_name_is_not_invented():
    code, out = check("Thanks Robin — Harbor Coffee appreciates the note.", GIVEN, AUTHORITY, LIMIT)
    assert code == 0 and "INVENTED-NAME" not in out


def test_identifiers_are_only_restated_from_the_input():
    code, out = check("We sent an email to robin@example.com on March 4 about order rc-4412.",
                      GIVEN, AUTHORITY, LIMIT)
    assert code == NO_MATCH and "INVENTED-EMAIL" in out and "robin@example.com" in out
    assert "INVENTED-DATE" in out and "March 4" in out
    assert "order rc-4412" in out and "is from the input" in out  # it was in the input, so it is not invented


def test_over_limit_is_refused_with_the_count_and_the_stated_limit():
    code, out = check("x" * 520, GIVEN, AUTHORITY, LIMIT)
    assert code == NO_MATCH and "OVER-LIMIT" in out and "520" in out and "500" in out


def test_an_unstated_limit_is_not_unlimited():
    code, out = check("A short reply.", GIVEN, AUTHORITY, None)
    assert code == NO_MATCH and "not unlimited" in out


def test_no_reply_is_not_read_not_a_clean_check():
    code, out = check(None, GIVEN, AUTHORITY, LIMIT)
    assert code == NOT_READ and "nothing is claimed" in out
    assert code != check("A short reply.", GIVEN, AUTHORITY, LIMIT)[0]
