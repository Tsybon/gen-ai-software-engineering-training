"""Rule-based ticket classification (Task 2). Keyword matching, no external AI API."""
import logging
import re
from functools import lru_cache

from .models import Category, Classification, Priority

logger = logging.getLogger("support.classifier")

CATEGORY_KEYWORDS: dict[Category, tuple[str, ...]] = {
    Category.ACCOUNT_ACCESS: (
        "login", "log in", "sign in", "password", "2fa", "two-factor", "locked out",
        "account locked", "authentication", "can't access", "cannot access", "reset link",
    ),
    Category.TECHNICAL_ISSUE: (
        "error", "crash", "crashes", "crashed", "not working", "broken", "timeout",
        "fails", "failed", "failure", "slow", "exception", "not loading", "production down",
    ),
    Category.BILLING_QUESTION: (
        "payment", "invoice", "refund", "charged", "charge", "billing", "subscription",
        "credit card", "receipt", "price", "pricing",
    ),
    Category.FEATURE_REQUEST: (
        "feature", "enhancement", "suggestion", "would be nice", "add support",
        "it would be great", "improve", "wish", "feature request",
    ),
    Category.BUG_REPORT: (
        "bug", "steps to reproduce", "reproduce", "reproduction", "expected", "actual",
        "regression", "defect",
    ),
}

PRIORITY_KEYWORDS: dict[Priority, tuple[str, ...]] = {
    Priority.URGENT: ("can't access", "cannot access", "critical", "production down", "security"),
    Priority.HIGH: ("important", "blocking", "asap"),
    Priority.LOW: ("minor", "cosmetic", "suggestion"),
}

# Tie-break order: more specific categories win over generic ones.
CATEGORY_ORDER = [
    Category.BUG_REPORT, Category.ACCOUNT_ACCESS, Category.BILLING_QUESTION,
    Category.FEATURE_REQUEST, Category.TECHNICAL_ISSUE,
]
PRIORITY_ORDER = [Priority.URGENT, Priority.HIGH, Priority.LOW]
NO_MATCH_CONFIDENCE = 0.3


def _normalize(text: str) -> str:
    return text.lower().replace("’", "'")


@lru_cache(maxsize=None)
def _pattern(keyword: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(keyword)}(?!\w)")


def _find(text: str, keywords: tuple[str, ...]) -> list[str]:
    return [k for k in keywords if _pattern(k).search(text)]


def classify(subject: str, description: str) -> Classification:
    text = _normalize(f"{subject} {description}")

    hits = {c: _find(text, CATEGORY_KEYWORDS[c]) for c in CATEGORY_ORDER}
    total = sum(len(v) for v in hits.values())
    if total:
        category = max(CATEGORY_ORDER, key=lambda c: (len(hits[c]), -CATEGORY_ORDER.index(c)))
        top = len(hits[category])
        # share of matches that agree × strength of evidence (more matches → more sure)
        confidence = round(min(1.0, (top / total) * (0.5 + 0.2 * top)), 2)
        cat_reason = f"category '{category.value}' matched {top} of {total} category keyword(s)"
    else:
        category, confidence = Category.OTHER, NO_MATCH_CONFIDENCE
        cat_reason = "no category keywords found, defaulted to 'other'"

    priority = Priority.MEDIUM
    prio_hits: list[str] = []
    for p in PRIORITY_ORDER:
        prio_hits = _find(text, PRIORITY_KEYWORDS[p])
        if prio_hits:
            priority = p
            break
    prio_reason = (
        f"priority '{priority.value}' due to {', '.join(prio_hits)}"
        if prio_hits else "no priority keywords, defaulted to 'medium'"
    )

    keywords = sorted(set(hits.get(category, [])) | set(prio_hits))
    result = Classification(
        category=category,
        priority=priority,
        confidence=confidence,
        reasoning=f"{cat_reason}; {prio_reason}",
        keywords=keywords,
    )
    logger.info(
        "classified category=%s priority=%s confidence=%.2f keywords=%s",
        category.value, priority.value, confidence, keywords,
    )
    return result
