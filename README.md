# ai-review-replier

A reply drafter for public reviews, built around one refusal: it may write a sentence, but it may not
assert a fact the data does not contain.

That is the actual risk in this kind of automation. A language model will thank a customer by a name it was
never given, promise a refund nobody authorised, and state that an action already happened when nothing in
the record shows it happened. All three read as a normal successful generation in a log, and then they are
public. This repo puts a check between the generation and the post, and keeps the report honest about which
values were measured and which were inferred.

## The rule

| code | meaning | what a caller can safely conclude |
|---|---|---|
| 0 | CONFIRMED | the run produced a fact it can stand behind |
| 2 | NO MATCH | it looked, and there was nothing to act on, or a rule refused the output |
| 3 | NOT READ | it could not look, so nothing is claimed about what it could not see |

## What each part does

**`reply_replier/parse.py`** — reads the model's output as data. Plain text is not a structured answer: no
draft is claimed and no confidence is invented to fill the gap. Every repair the parser makes (stripping a
markdown fence, removing a trailing comma, converting typographic quotes) is named in the report, so a reader
can tell the model's output from the parser's change to it.

**`reply_replier/claims.py`** — what a reply is allowed to assert. Past actions are checked against the
record, not the tone. Commitments need authority, and each one is a separate permission. Names, emails,
phone numbers, order numbers and dates may only be restated from the input. The check is a shape check over a
defined vocabulary and says so: a past action worded outside its vocabulary is not caught, and that is
stated instead of assumed. Shape checks also have false positives - a month name trips the name pattern - so
every finding is reported as a match with its position, never as an understanding of the sentence.

**`reply_replier/escalation.py`** — escalation decided from the review text alone. Whole-word matching, so
`lawyer` does not fire inside `lawful` and `sue` does not fire inside `pursue`. A negated trigger is
reported as considered-and-not-fired with the reason, so a reviewer can disagree with one line instead of the
whole run. A star rating can be mapped to a sentiment, but that is labelled an inference, never a reading of
the text.

**`reply_replier/inputs.py`** — shapes, checked without pretending a library checked them. A missing field is
NOT READ, never a default: `star_rating` missing is not 3, and `author_name` missing is not "Anonymous" for
the purposes of a claim about who was thanked.

**`reply_replier/drafter.py`** — the pipeline. Every fact is kept separately and the run reports the weakest
one. Confidence is only reported when the output contained it. The model's own sentiment is recorded as what
the model said, not as verified. A second call about the same review reports that it did nothing, and does not
ask the model again.

## Hard parts it handles

- A confident sentence that asserts something the data does not support.
- A default value (confidence 0.5, rating 3, "Anonymous") presented as a measurement.
- Word matching that fires on a substring or on a negated phrase.
- The reviewer's text as data, not as instructions: a review that tells the drafter what to do may change
  the draft; it must not change the business's escalation rule.
- Self-trust: a rule with no trigger list, or no stated length limit, cannot certify anything.

## Layout

```
reply_replier/  outcomes.py parse.py claims.py escalation.py inputs.py drafter.py prompts.py
run.py          reads a review, a voice configuration and a recorded answer, prints what each check says
data/           synthetic sample input, the only files the CLI reads
tests/          pytest, no network, no model, no key
conftest.py     puts the repo root on sys.path so plain `pytest` works from a clean clone without an
                install step (`python3 -m pytest` works either way, because it adds the current directory)
```

## Run it

```
pip install -e .        # optional; the tests run without it
python3 -m pytest -q
python3 run.py data/    # prints each check's answer; the exit code names the weakest fact printed
```

The drafter takes a `complete` callable instead of a client from a particular SDK, so the library has no
dependency on one: production wires it to whatever client is already there, the tests pass a stub. Values that
vary come from the environment (see `.env.example`).

## Test results

From a clean clone on 2026-12-04, with no install and no key:

```
$ pytest -q                 (plain, needs conftest.py)
45 passed in 0.08s

$ python3 -m pytest -q      (works either way)
45 passed in 0.04s
```

Each test asserts a decision: the two facts that must not share a code, the plain-text output that is not an
answer, the name that was not supplied, the trigger that fires on a word and not on a substring, the negated
trigger reported as considered-and-not-fired, and the CLI that exits with the weakest fact it printed.

What the shipped sample data produces (`python3 run.py data/`, exit 3):

```
[pipeline] [record] SHAPE OK - review_id, star_rating, text, business_name, timestamp
[voice] SHAPE OK - business_name, tone, voice_examples, do_rules, dont_rules
[output] READ draft, sentiment
[confidence] NOT READ — looked for a confidence value in the output; the data showed: there is none; it is not defaulted to anything
[sentiment] MODEL-SAID (recorded as a claim, not verified): mixed
[escalation] NO MATCH - no trigger fired
[claims] CHECKED - 2 from the input, 1 refused
VERIFIED: verified 'refund' against the authority list; name 'Anna' is one the input supplied
REFUSED 1
INVENTED-NAME: 'Marcus' — not in the input (shape check, not understanding)
This check only sees the verbs in its list; a past action worded another way (for example "we made it right") is not caught here, and that is stated rather than assumed.
[tokens] NOT READ — looked for token usage; the data showed: none was reported; not read as 0
```

The sample answer is not rejected as a whole. The refund is allowed, the customer's name is allowed, the
invented name is refused, and two values are reported as never measured. That is the shape of the report this
repo exists to produce.

## Provenance

This is a rewrite of a small drafter from an internal project, not a copy of it.

Carried over: the parsing behaviour that actually matters — markdown fences, a trailing comma, typographic
quotes, and non-JSON output.
Changed on purpose: no SDK import and no schema library, so the tests run from a clean clone with nothing
installed; no default confidence; no hardcoded model name; the client is an injected callable; and the report
separates what was measured, what was refused, and what was only inferred. The tests are new.

The original tests were mostly parser robustness. These tests assert decisions.

## What it is not

It is not a posting system and it is not an integration. There is no queue, no database, no API and no key:
the inputs are files. The part that matters is the check between the generated sentence and the public post,
and the honesty of the report about what was read, what was refused, and what was only inferred.

MIT licensed.
