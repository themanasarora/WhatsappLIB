"""Rule-based intent classification + RapidFuzz book title matching.

No LLM dependency. Designed so an LLM-based parser could later be swapped in
behind the same `parse_intent` / `match_book` signatures if needed.
"""

import re

from rapidfuzz import fuzz, process

from app.schemas import BookMatch, Intent, IntentKind, MatchResult

# Common shorthand -> canonical-ish phrase expansions, applied before fuzzy
# matching so aliases like "JY 2" or "Ruhi 3" match "JYSEP Book 2" / "Ruhi Book 3".
_ALIASES = [
    (re.compile(r"\bjy\b", re.IGNORECASE), "jysep"),
    (re.compile(r"\bkitabi?\s*iqan\b", re.IGNORECASE), "kitab-i-iqan"),
]

_LOW_CONFIDENCE_SCORE = 60
_MAX_CANDIDATES = 3

# (intent, [detection phrases], [phrases stripped out to isolate the book title])
_HISTORY_TRIGGERS = ["history"]
_HOLDER_TRIGGERS = ["who has", "who took", "who borrowed", "who is holding"]
_LIST_TRIGGERS = [
    r"\bshow\b.*\bavailable\b",
    r"\bavailable\s+books\b",
    r"^\s*(all\s+)?available\s*$",
    r"\blist\s+(all\s+)?books\b",
    r"\bwhat\s+books\b",
    r"\bwhich\s+books\s+are\s+available\b",
]
_AVAILABILITY_SPECIFIC_TRIGGERS = [
    r"\bdo\s+(you|we)\s+have\b",
    r"\bin\s+stock\b",
    r"\b(is|are)\b.*\bavailable\b",
]
_RETURN_TRIGGERS = [
    "gave back",
    "give back",
    "brought back",
    "bring back",
    "returning",
    "returned",
    "return",
]
_BORROW_TRIGGERS = [
    "took",
    "take",
    "taking",
    "borrow",
    "borrowed",
    "borrowing",
    "need",
    "needed",
    "want",
    "wanted",
]

# Stopword phrases removed (longest first) to isolate the book title from a message,
# per intent.
_EXTRACTION_STOPWORDS = {
    IntentKind.HISTORY: ["history"],
    IntentKind.CURRENT_HOLDER: ["who has", "who took", "who borrowed", "who is holding"],
    IntentKind.AVAILABILITY_SPECIFIC: [
        "do you have",
        "do we have",
        "in stock",
        "available",
        "is",
        "are",
    ],
    IntentKind.RETURN: [
        "gave back",
        "give back",
        "brought back",
        "bring back",
        "returning",
        "returned",
        "return",
    ],
    IntentKind.BORROW: [
        "took",
        "take",
        "taking",
        "borrow",
        "borrowed",
        "borrowing",
        "need",
        "needed",
        "want",
        "wanted",
    ],
}

_LEADING_FILLERS = re.compile(r"^(i'?m|i|to|a|the)\s+", re.IGNORECASE)


def _contains_any(text: str, phrases: list[str]) -> bool:
    for phrase in phrases:
        if re.search(rf"\b{re.escape(phrase)}\b", text, re.IGNORECASE):
            return True
    return False


def _matches_any_pattern(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def _strip_phrase(text: str, phrase: str) -> str:
    return re.sub(rf"\b{re.escape(phrase)}\b", " ", text, flags=re.IGNORECASE)


def _clean(text: str) -> str:
    text = re.sub(r"[?.!]+\s*$", "", text.strip())
    text = re.sub(r"\s{2,}", " ", text).strip()
    while True:
        new_text = _LEADING_FILLERS.sub("", text)
        new_text = re.sub(r"\s{2,}", " ", new_text).strip()
        if new_text == text:
            break
        text = new_text
    return text


def _extract_book_query(raw: str, kind: IntentKind) -> str:
    stopwords = sorted(_EXTRACTION_STOPWORDS.get(kind, []), key=len, reverse=True)
    text = raw
    for phrase in stopwords:
        text = _strip_phrase(text, phrase)
    return _clean(text)


def parse_intent(raw_message: str) -> Intent:
    text = raw_message.strip()
    if not text:
        return Intent(kind=IntentKind.UNKNOWN, raw=raw_message)

    if _contains_any(text, _HISTORY_TRIGGERS):
        kind = IntentKind.HISTORY
    elif _contains_any(text, _HOLDER_TRIGGERS):
        kind = IntentKind.CURRENT_HOLDER
    elif _matches_any_pattern(text, _LIST_TRIGGERS):
        kind = IntentKind.AVAILABILITY_LIST
    elif _matches_any_pattern(text, _AVAILABILITY_SPECIFIC_TRIGGERS):
        kind = IntentKind.AVAILABILITY_SPECIFIC
    elif _contains_any(text, _RETURN_TRIGGERS):
        kind = IntentKind.RETURN
    elif _contains_any(text, _BORROW_TRIGGERS):
        kind = IntentKind.BORROW
    else:
        return Intent(kind=IntentKind.UNKNOWN, raw=raw_message)

    if kind == IntentKind.AVAILABILITY_LIST:
        return Intent(kind=kind, book_query="", raw=raw_message)

    book_query = _extract_book_query(text, kind)
    return Intent(kind=kind, book_query=book_query, raw=raw_message)


def _apply_aliases(query: str) -> str:
    for pattern, replacement in _ALIASES:
        query = pattern.sub(replacement, query)
    return query


def _digit_tokens(text: str) -> set[str]:
    return set(re.findall(r"\d+", text))


def match_book(query: str, catalog: list[tuple[int, str]]) -> MatchResult:
    """Fuzzy-match a free-text query against `catalog` ([(book_id, title), ...])."""
    if not query.strip() or not catalog:
        return MatchResult(status="not_found")

    expanded_query = _apply_aliases(query)

    # Many titles differ only by a book number ("Ruhi Book 2" vs "Ruhi Book 3"),
    # which generic fuzzy scoring underweights. If the query names a number,
    # narrow the candidate pool to titles containing that same number first.
    working_catalog = catalog
    query_digits = _digit_tokens(expanded_query)
    if query_digits:
        filtered = [(bid, title) for bid, title in catalog if _digit_tokens(title) & query_digits]
        if filtered:
            working_catalog = filtered

    titles = [title for _, title in working_catalog]
    limit = min(_MAX_CANDIDATES, len(titles))
    results = process.extract(expanded_query, titles, scorer=fuzz.WRatio, limit=limit)
    if not results:
        return MatchResult(status="not_found")

    # A digit that uniquely narrowed the catalog to one title (e.g. "Ruhi 3" ->
    # the only title containing "3") is a strong enough signal to trust outright,
    # even if the surrounding text scores low on generic fuzzy similarity.
    if len(working_catalog) == 1 and working_catalog is not catalog:
        book_id, title = working_catalog[0]
        return MatchResult(status="matched", match=BookMatch(book_id=book_id, title=title, score=results[0][1]))

    # WRatio alone can tie same-shaped titles ("Ruhi Book 2" vs "JYSEP Book 2");
    # token_sort_ratio is more sensitive to which words actually match, so use
    # it to break near-ties before deciding matched vs. ambiguous.
    scored: list[tuple[BookMatch, float]] = []
    for title, score, idx in results:
        book_id = working_catalog[idx][0]
        tiebreak = fuzz.token_sort_ratio(expanded_query, title)
        scored.append((BookMatch(book_id=book_id, title=title, score=score), tiebreak))
    scored.sort(key=lambda pair: (pair[0].score, pair[1]), reverse=True)

    ranked = [bm for bm, _ in scored]
    top, top_tiebreak = scored[0]
    if top.score < _LOW_CONFIDENCE_SCORE:
        return MatchResult(status="not_found", candidates=ranked[:1])

    if len(scored) > 1:
        second, second_tiebreak = scored[1]
        close_call = (
            second.score >= _LOW_CONFIDENCE_SCORE
            and (top.score - second.score) < 10
            and abs(top_tiebreak - second_tiebreak) < 5
        )
        if close_call:
            return MatchResult(status="ambiguous", candidates=ranked[:_MAX_CANDIDATES])

    return MatchResult(status="matched", match=top)
