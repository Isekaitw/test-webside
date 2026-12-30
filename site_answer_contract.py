"""Shared validation for answer modes exported to the practice website."""

LETTERS = "ABCDE"


def build_site_answer_fields(question):
    """Return (single_choice_answers, accepted_patterns, exclusion_reason)."""
    flags = question.get("flags", [])
    if "SOFT:multi_select_unverified" in flags:
        return [], [], "multi_select_unverified"

    patterns = question.get("accepted_patterns")
    if patterns is None:
        patterns = question.get("accepted_answers") or (
            [question["answer"]] if question.get("answer") else []
        )
    patterns = list(dict.fromkeys(patterns or []))

    if patterns == ["ALL"]:
        return [], patterns, "all_answers_accepted"
    if not patterns:
        return [], [], "no_usable_answer_or_options"

    option_count = len(question.get("options") or [])
    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern:
            return [], patterns, "invalid_accepted_pattern"
        if any(letter not in LETTERS for letter in pattern):
            return [], patterns, "invalid_accepted_pattern"
        if len(set(pattern)) != len(pattern) or pattern != "".join(sorted(pattern)):
            return [], patterns, "invalid_accepted_pattern"
        if len(pattern) > option_count:
            return [], patterns, "answer_not_in_options"
        if any(LETTERS.index(letter) >= option_count for letter in pattern):
            return [], patterns, "answer_not_in_options"

    single_answers = [pattern for pattern in patterns if len(pattern) == 1]
    return single_answers, patterns, None


def special_credit_category(patterns):
    """Return the browse-only category for official multi-credit or all-credit questions."""
    if patterns == ["ALL"]:
        return "all_answers_accepted"
    if len(patterns or []) > 1:
        return "multiple_accepted_answers"
    return None
