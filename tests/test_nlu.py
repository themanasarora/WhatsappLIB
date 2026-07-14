import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from app.schemas import IntentKind
from app.services.nlu import match_book, parse_intent

CATALOG = [
    (1, "Ruhi Book 1: Reflections on the Life of the Spirit"),
    (2, "Ruhi Book 2: Arising to Serve"),
    (3, "Ruhi Book 3: Teaching Children's Classes, Grade 1"),
    (4, "Ruhi Book 4: The Twin Manifestations"),
    (5, "Ruhi Book 5: Releasing the Powers of Junior Youth"),
    (6, "JYSEP Book 2: Wellspring of Joy"),
    (7, "The Hidden Words"),
    (8, "Paris Talks"),
]


@pytest.mark.parametrize(
    "message,expected_kind,expected_book_substring",
    [
        ("I took Hidden Words", IntentKind.BORROW, "Hidden Words"),
        ("Need Ruhi Book 3", IntentKind.BORROW, "Ruhi Book 3"),
        ("Borrow Ruhi Book 2", IntentKind.BORROW, "Ruhi Book 2"),
        ("Need Paris Talks", IntentKind.BORROW, "Paris Talks"),
        ("Returning Paris Talks", IntentKind.RETURN, "Paris Talks"),
        ("Returned Hidden Words", IntentKind.RETURN, "Hidden Words"),
        ("Return Paris Talks", IntentKind.RETURN, "Paris Talks"),
        ("I gave back Ruhi Book 5", IntentKind.RETURN, "Ruhi Book 5"),
        ("Gave back Book 2", IntentKind.RETURN, "Book 2"),
        ("Is Ruhi Book 5 available?", IntentKind.AVAILABILITY_SPECIFIC, "Ruhi Book 5"),
        ("Is Ruhi Book 4 available?", IntentKind.AVAILABILITY_SPECIFIC, "Ruhi Book 4"),
        ("Do you have Hidden Words?", IntentKind.AVAILABILITY_SPECIFIC, "Hidden Words"),
        ("Do we have Ruhi Book 3?", IntentKind.AVAILABILITY_SPECIFIC, "Ruhi Book 3"),
        ("Who has JY Book 2?", IntentKind.CURRENT_HOLDER, "JY Book 2"),
        ("Who has Hidden Words?", IntentKind.CURRENT_HOLDER, "Hidden Words"),
        ("History Hidden Words", IntentKind.HISTORY, "Hidden Words"),
        ("Show available books", IntentKind.AVAILABILITY_LIST, ""),
        ("Available books", IntentKind.AVAILABILITY_LIST, ""),
        ("Show all available books", IntentKind.AVAILABILITY_LIST, ""),
    ],
)
def test_parse_intent_examples(message, expected_kind, expected_book_substring):
    intent = parse_intent(message)
    assert intent.kind == expected_kind
    if expected_book_substring:
        assert expected_book_substring.lower() in intent.book_query.lower()


def test_parse_intent_unknown_for_gibberish():
    intent = parse_intent("blah blah nonsense xyz")
    assert intent.kind == IntentKind.UNKNOWN


def test_match_book_high_confidence_exact_title():
    result = match_book("Hidden Words", CATALOG)
    assert result.status == "matched"
    assert result.match.book_id == 7


def test_match_book_alias_jy():
    result = match_book("JY Book 2", CATALOG)
    assert result.status == "matched"
    assert result.match.book_id == 6


def test_match_book_typo_still_matches():
    result = match_book("Hiden Words", CATALOG)
    assert result.status == "matched"
    assert result.match.book_id == 7


def test_match_book_not_found():
    result = match_book("Completely Unrelated Nonexistent Title Zzz", CATALOG)
    assert result.status == "not_found"


def test_match_book_empty_query():
    result = match_book("", CATALOG)
    assert result.status == "not_found"
