from dataclasses import dataclass, field
from enum import Enum


class IntentKind(str, Enum):
    BORROW = "borrow"
    RETURN = "return"
    AVAILABILITY_SPECIFIC = "availability_specific"
    AVAILABILITY_LIST = "availability_list"
    CURRENT_HOLDER = "current_holder"
    HISTORY = "history"
    UNKNOWN = "unknown"


@dataclass
class Intent:
    kind: IntentKind
    book_query: str = ""
    raw: str = ""


@dataclass
class BookMatch:
    book_id: int
    title: str
    score: float


@dataclass
class MatchResult:
    """Outcome of resolving a free-text book query against the catalog."""

    status: str  # "matched" | "ambiguous" | "not_found"
    match: BookMatch | None = None
    candidates: list[BookMatch] = field(default_factory=list)
