from reply_replier.escalation import from_rating, match
from reply_replier.outcomes import NO_MATCH, NOT_READ

TRIGGERS = ["lawyer", "sue"]


def test_a_real_trigger_fires_and_names_where_it_fired():
    code, out = match("We are going to sue.", TRIGGERS)
    assert code == 0 and "FIRED 'sue'" in out and "position" in out


def test_a_substring_inside_a_word_is_not_a_trigger():
    code, out = match("That was a lawful order.", TRIGGERS)
    assert code == NO_MATCH and "FIRED" not in out

    code2, out2 = match("We will pursue the matter internally.", TRIGGERS)
    assert code2 == NO_MATCH and "FIRED" not in out2


def test_a_negated_trigger_is_reported_as_considered_and_not_fired():
    code, out = match("I am not a lawyer, and there is no lawsuit.", TRIGGERS)
    assert code == NO_MATCH and "considered 'lawyer'" in out and "not fired, negated" in out


def test_the_draft_does_not_decide_escalation_the_review_text_does():
    review = "The staff were friendly, no issue at all."
    draft = "Thank you — a lawyer could not have said it better."
    code, out = match(review, TRIGGERS)
    assert code == NO_MATCH and "FIRED" not in out
    code2, out2 = match(draft, TRIGGERS)
    assert code2 == 0 and "FIRED 'lawyer'" in out2  # the same words, different source: the decision is per text


def test_a_rule_that_cannot_be_evaluated_cannot_certify_anything():
    code, out = match("A neutral review.", [])
    assert code == NOT_READ and "cannot certify" in out


def test_unreadable_text_is_not_read_not_no_match():
    code, out = match(None, TRIGGERS)
    assert code == NOT_READ and "nothing is claimed" in out
    assert code != match("nothing matches here", TRIGGERS)[0]


def test_a_rating_mapping_is_named_as_an_inference():
    code, out = from_rating(1)
    assert code == 0 and "INFERRED" in out and "not a reading of the text" in out


def test_a_rating_outside_the_contract_is_refused_with_the_value_named():
    code, out = from_rating(0)
    assert code == NO_MATCH and "the value is 0" in out
