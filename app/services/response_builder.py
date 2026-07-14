from app.models import Book, Transaction, TransactionAction, User
from app.schemas import BookMatch


def borrow_confirmation(book: Book, borrower: User, remaining_copies: int) -> str:
    when = _now_str()
    name = borrower.display_name or borrower.phone_number
    return (
        "✅ Borrow recorded.\n\n"
        f"Book: {book.title}\n"
        f"Borrowed by: {name}\n"
        f"Time: {when}\n"
        f"Remaining Copies: {remaining_copies}"
    )


def return_confirmation(book: Book, remaining_copies: int) -> str:
    when = _now_str()
    return (
        "✅ Return recorded.\n\n"
        f"Book: {book.title}\n"
        f"Time: {when}\n"
        f"Remaining Copies: {remaining_copies}"
    )


def already_borrowed(book: Book) -> str:
    return f"You already have *{book.title}* borrowed. Send \"Returning {book.title}\" when you bring it back."


def no_copies_available(book: Book) -> str:
    return f"Sorry, *{book.title}* has no copies available right now. I'll let you know when one is free."


def not_borrowed_by_you(book: Book) -> str:
    return f"I don't have a record of you borrowing *{book.title}*, so I can't mark it as returned."


def availability_specific(book: Book) -> str:
    if book.available_copies > 0:
        return f"📗 *{book.title}* is available.\nCopies available: {book.available_copies}/{book.total_copies}"
    return f"📕 *{book.title}* is currently unavailable (0/{book.total_copies} copies free)."


def availability_list(books: list[Book]) -> str:
    if not books:
        return "No books are currently available."
    lines = ["📚 Available books:"]
    by_category: dict[str, list[Book]] = {}
    for book in books:
        by_category.setdefault(str(book.category.value), []).append(book)
    for category, items in sorted(by_category.items()):
        lines.append(f"\n*{category.replace('_', ' ').title()}*")
        for book in items:
            lines.append(f"- {book.title} ({book.available_copies}/{book.total_copies})")
    return "\n".join(lines)


def current_holder(book: Book, holder: User | None, record) -> str:
    if holder is None:
        return f"*{book.title}* is not currently borrowed by anyone."
    name = holder.display_name or holder.phone_number
    borrowed_on = record.borrowed_at.strftime("%d %B %Y")
    return f"Currently borrowed by:\n{name}\n\nBorrowed on:\n{borrowed_on}"


def history(book: Book, transactions: list[Transaction]) -> str:
    if not transactions:
        return f"No transaction history for *{book.title}* yet."
    lines = [f"📜 History for *{book.title}*:"]
    for tx in transactions:
        verb = "Borrowed" if tx.action == TransactionAction.BORROW else "Returned"
        who = tx.user.display_name or tx.user.phone_number
        when = tx.timestamp.strftime("%d %b %Y, %I:%M %p")
        lines.append(f"- {verb} by {who} on {when}")
    return "\n".join(lines)


def book_not_found(query: str, closest: BookMatch | None = None) -> str:
    if closest:
        return (
            f"I couldn't find a book matching \"{query}\". Did you mean *{closest.title}*? "
            "Try sending the exact title."
        )
    return f"I couldn't find a book matching \"{query}\". Try checking the spelling or ask \"Show available books\"."


def disambiguate(candidates: list[BookMatch]) -> str:
    lines = ["I found a few possible matches. Reply with a number:"]
    for i, candidate in enumerate(candidates, start=1):
        lines.append(f"{i}) {candidate.title}")
    return "\n".join(lines)


def unknown_intent() -> str:
    return (
        "I'm not sure what you'd like to do. You can say things like:\n"
        "- \"I took Hidden Words\"\n"
        "- \"Returning Paris Talks\"\n"
        "- \"Is Ruhi Book 5 available?\"\n"
        "- \"Who has JY Book 2?\"\n"
        "- \"Show available books\""
    )


def _now_str() -> str:
    from datetime import datetime

    return datetime.now().strftime("%I:%M %p")
