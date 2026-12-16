"""Classification rules tests (Task 2)."""
import logging

import pytest

from app.classifier import classify
from app.models import Category, Priority


@pytest.mark.parametrize("text,category", [
    ("I forgot my password and the 2FA code fails", Category.ACCOUNT_ACCESS),
    ("App crashes with an error on start", Category.TECHNICAL_ISSUE),
    ("Please refund the double payment on my invoice", Category.BILLING_QUESTION),
    ("Feature idea: would be nice to have dark mode", Category.FEATURE_REQUEST),
    ("Bug: steps to reproduce: click save. Expected ok, actual blank", Category.BUG_REPORT),
    ("Thanks for the friendly chat yesterday", Category.OTHER),
])
def test_detects_each_category(text, category):
    assert classify("Ticket", text).category is category


@pytest.mark.parametrize("text,priority", [
    ("I can't access the admin panel", Priority.URGENT),
    ("Critical: data lost", Priority.URGENT),
    ("Production down for all users", Priority.URGENT),
    ("Possible security hole in login", Priority.URGENT),
    ("This is important and blocking release", Priority.HIGH),
    ("Please fix asap", Priority.HIGH),
    ("Minor cosmetic misalignment", Priority.LOW),
    ("Just a suggestion for the menu", Priority.LOW),
    ("The report looks odd", Priority.MEDIUM),
])
def test_priority_rules(text, priority):
    assert classify("Ticket", text).priority is priority


def test_urgent_wins_over_low_keywords():
    assert classify("minor", "critical outage").priority is Priority.URGENT


def test_no_keywords_gives_other_with_low_confidence():
    r = classify("Hello", "Just wanted to say hi to the team")
    assert r.category is Category.OTHER and r.confidence == 0.3 and r.keywords == []
    assert "defaulted to 'other'" in r.reasoning


def test_confidence_grows_with_more_agreeing_keywords():
    weak = classify("Help", "invoice")
    strong = classify("Help", "invoice refund payment billing")
    assert 0 <= weak.confidence < strong.confidence <= 1


def test_mixed_signals_lower_confidence():
    pure = classify("x", "refund payment invoice")
    mixed = classify("x", "refund payment invoice crash error timeout")
    assert mixed.confidence < pure.confidence


def test_reasoning_and_keywords_explain_decision():
    r = classify("Login broken", "I can't access my account, password rejected. ASAP")
    assert r.category is Category.ACCOUNT_ACCESS and r.priority is Priority.URGENT
    assert {"can't access", "password", "login"} <= set(r.keywords)
    assert "account_access" in r.reasoning and "urgent" in r.reasoning


def test_matches_whole_words_and_curly_apostrophes():
    assert classify("x", "We debugged the dashboard").category is Category.OTHER
    assert classify("x", "I can’t access anything").priority is Priority.URGENT


def test_case_insensitive():
    assert classify("PASSWORD RESET", "LOGIN FAILS EVERY TIME").category is Category.ACCOUNT_ACCESS


def test_every_decision_is_logged(caplog):
    with caplog.at_level(logging.INFO, logger="support.classifier"):
        classify("Refund", "Please refund my payment")
    assert any("category=billing_question" in m for m in caplog.messages)
