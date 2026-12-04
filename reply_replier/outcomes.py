"""The rule this repo runs on: a fact and the inability to measure it are not the same answer.

  CONFIRMED = 0  the run produced a fact it can stand behind
  NO_MATCH  = 2  it looked, and there was nothing to act on, or a rule refused the output
  NOT_READ  = 3  it could not look, so nothing is claimed about what it could not see

For a reply drafter this matters more than in most places, because the failure mode is a confident sentence.
A draft that came from non-JSON output, a confidence that was defaulted to 0.5, a sentiment inferred from a
star rating, a refund promised that nobody authorised - each of those reads as a normal success in a log and
gets posted publicly. Every answer here says what it looked for and what it actually saw, and names whether a
value was measured or inferred.
"""

CONFIRMED, NO_MATCH, NOT_READ = 0, 2, 3

CODE_NAME = {CONFIRMED: "CONFIRMED", NO_MATCH: "NO MATCH", NOT_READ: "NOT READ"}


def describe(code, looked_for, showed):
    name = CODE_NAME.get(code, "UNKNOWN CODE")
    return name + " — looked for " + str(looked_for) + "; the data showed: " + str(showed)


def worst(states):
    """The weakest fact the run produced. A run that could not look cannot be reported as clean."""
    if NOT_READ in states:
        return NOT_READ
    if NO_MATCH in states:
        return NO_MATCH
    return CONFIRMED
