"""Canonical subject normalization shared by the site exporter and tests."""

SUBJECT_ALIASES = {
    "法學知識與英文(包括中華民國憲法,法學緒論,英文)": "law_knowledge_english",
    "法學知識與英文(包括中華民國憲法,原住民族行政及法規,英文)": "law_knowledge_english_indigenous",
}


def subject_id_for(value):
    normalized = (value or "").replace("（", "(").replace("）", ")")
    normalized = normalized.replace("，", ",").replace("、", ",").replace(" ", "")
    return SUBJECT_ALIASES.get(normalized, "unmapped")


def question_taxonomy_defaults(accepted_answers):
    accepted = accepted_answers or []
    scoring_status = (
        "scored"
        if len(accepted) == 1 and accepted[0] != "ALL"
        else "special_credit_browse_only"
    )
    return {
        "topic_ids": [],
        "topic_status": "unclassified",
        "difficulty": "unknown",
        "scoring_status": scoring_status,
    }
