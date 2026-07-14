import time

from sqlalchemy.orm import Session

from app.logging_config import log_interaction
from app.models import PendingClarification
from app.schemas import IntentKind
from app.services import library_service, nlu, response_builder, sheets_sync


def handle_message(db: Session, phone_number: str, display_name: str | None, raw_text: str) -> str:
    start = time.perf_counter()

    pending = db.get(PendingClarification, phone_number)
    if pending is not None:
        selection = _resolve_pending_selection(pending, raw_text)
        if selection is not None:
            db.delete(pending)
            db.commit()
            reply = _dispatch(db, IntentKind(pending.intent), selection, phone_number, display_name)
            _log(start, phone_number, raw_text, pending.intent, selection, reply)
            return reply
        # New, unrelated message: drop the stale clarification and parse fresh.
        db.delete(pending)
        db.commit()

    intent = nlu.parse_intent(raw_text)

    if intent.kind == IntentKind.UNKNOWN:
        reply = response_builder.unknown_intent()
        _log(start, phone_number, raw_text, intent.kind.value, None, reply)
        return reply

    if intent.kind == IntentKind.AVAILABILITY_LIST:
        result = library_service.list_available(db)
        reply = response_builder.availability_list(result.data["books"])
        _log(start, phone_number, raw_text, intent.kind.value, None, reply)
        return reply

    catalog = library_service.get_catalog(db)
    match = nlu.match_book(intent.book_query, catalog)

    if match.status == "not_found":
        closest = match.candidates[0] if match.candidates else None
        reply = response_builder.book_not_found(intent.book_query, closest)
        _log(start, phone_number, raw_text, intent.kind.value, None, reply)
        return reply

    if match.status == "ambiguous":
        db.add(
            PendingClarification(
                phone_number=phone_number,
                intent=intent.kind.value,
                candidate_book_ids=[c.book_id for c in match.candidates],
                raw_message=raw_text,
            )
        )
        db.commit()
        reply = response_builder.disambiguate(match.candidates)
        _log(start, phone_number, raw_text, intent.kind.value, None, reply)
        return reply

    book_id = match.match.book_id
    reply = _dispatch(db, intent.kind, book_id, phone_number, display_name)
    _log(start, phone_number, raw_text, intent.kind.value, book_id, reply)
    return reply


def _resolve_pending_selection(pending: PendingClarification, raw_text: str) -> int | None:
    text = raw_text.strip()
    if not text.isdigit():
        return None
    index = int(text) - 1
    candidates = pending.candidate_book_ids
    if 0 <= index < len(candidates):
        return candidates[index]
    return None


def _dispatch(
    db: Session, kind: IntentKind, book_id: int, phone_number: str, display_name: str | None
) -> str:
    if kind == IntentKind.BORROW:
        user = library_service.get_or_create_user(db, phone_number, display_name)
        result = library_service.borrow_book(db, book_id, user)
        if result.status == "success":
            book = result.data["book"]
            sheets_sync.append_transaction(
                phone_number,
                user.display_name or phone_number,
                "borrow",
                book.title,
                book.category.value,
                result.data["remaining_copies"],
            )
            return response_builder.borrow_confirmation(book, user, result.data["remaining_copies"])
        if result.status == "already_borrowed":
            return response_builder.already_borrowed(result.data["book"])
        if result.status == "no_copies":
            return response_builder.no_copies_available(result.data["book"])
        return response_builder.book_not_found("that book")

    if kind == IntentKind.RETURN:
        user = library_service.get_or_create_user(db, phone_number, display_name)
        result = library_service.return_book(db, book_id, user)
        if result.status == "success":
            book = result.data["book"]
            sheets_sync.append_transaction(
                phone_number,
                user.display_name or phone_number,
                "return",
                book.title,
                book.category.value,
                result.data["remaining_copies"],
            )
            return response_builder.return_confirmation(book, result.data["remaining_copies"])
        if result.status == "not_borrowed":
            return response_builder.not_borrowed_by_you(result.data["book"])
        return response_builder.book_not_found("that book")

    if kind == IntentKind.AVAILABILITY_SPECIFIC:
        result = library_service.check_availability(db, book_id)
        return response_builder.availability_specific(result.data["book"])

    if kind == IntentKind.CURRENT_HOLDER:
        result = library_service.current_holder(db, book_id)
        if result.status == "not_borrowed":
            return response_builder.current_holder(result.data["book"], None, None)
        return response_builder.current_holder(
            result.data["book"], result.data["holder"], result.data["record"]
        )

    if kind == IntentKind.HISTORY:
        result = library_service.history(db, book_id)
        return response_builder.history(result.data["book"], result.data["transactions"])

    return response_builder.unknown_intent()


def _log(
    start: float,
    phone_number: str,
    raw_text: str,
    intent: str,
    book_id: int | None,
    reply: str,
) -> None:
    log_interaction(
        phone_number=phone_number,
        raw_message=raw_text,
        parsed_intent=intent,
        matched_book_id=book_id,
        reply=reply,
        processing_time_ms=round((time.perf_counter() - start) * 1000, 2),
    )
