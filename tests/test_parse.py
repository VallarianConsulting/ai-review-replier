from reply_replier.parse import parse_output
from reply_replier.outcomes import NOT_READ


def test_control_valid_output_lists_the_fields_it_actually_found():
    code, fields, line = parse_output('{"draft": "Thanks for the note.", "sentiment": "positive", "confidence": 0.9}')
    assert code == 0 and fields["confidence"] == 0.9 and "confidence" in line


def test_plain_text_is_not_read_as_a_structured_answer():
    code, fields, line = parse_output("Thanks for the feedback, we appreciate it.")
    assert code == NOT_READ and fields is None
    assert "no confidence is invented" in line


def test_a_missing_field_stays_missing_instead_of_becoming_a_default():
    code, fields, line = parse_output('{"draft": "Thanks.", "sentiment": null}')
    assert code == 0 and "sentiment" not in fields
    assert line == "READ draft"


def test_a_repair_is_named_so_a_reader_can_tell_the_model_output_from_the_parser():
    code, fields, line = parse_output('{"draft": "Thanks.", "confidence": 0.7,}')
    assert code == 0 and "removed a trailing comma" in line

    code2, fields2, line2 = parse_output("{\u201cdraft\u201d: \u201cThanks.\u201d}")
    assert code2 == 0 and "replaced typographic quotes" in line2

    code3, fields3, line3 = parse_output("```json\n{\"draft\": \"Thanks.\"}\n```")
    assert code3 == 0 and "parser" not in line3  # stripping a fence is not a repair to the content


def test_empty_output_is_not_read_not_an_empty_answer():
    code, fields, line = parse_output("   ")
    assert code == NOT_READ and "no draft is claimed" in line


def test_a_non_object_answer_is_not_read_as_a_record():
    code, fields, line = parse_output('["a", "b"]')
    assert code == NOT_READ and "list" in line
