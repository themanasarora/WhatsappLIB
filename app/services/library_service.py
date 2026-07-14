from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Book,
    BorrowRecord,
    BorrowStatus,
    Transaction,
    TransactionAction,
    User,
)


@dataclass
class ServiceResult:
    status: str
    data: dict = field(default_factory=dict)


def get_or_create_user(db: Session, phone_number: str, display_name: str | None) -> User:
    user = db.scalar(select(User).where(User.phone_number == phone_number))
    if user:
        if display_name and user.display_name != display_name:
            user.display_name = display_name
            db.commit()
        return user
    user = User(phone_number=phone_number, display_name=display_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_catalog(db: Session) -> list[tuple[int, str]]:
    rows = db.execute(select(Book.id, Book.title)).all()
    return [(row.id, row.title) for row in rows]


def get_book(db: Session, book_id: int) -> Book | None:
    return db.get(Book, book_id)


def _active_borrow(db: Session, book_id: int, user_id: int) -> BorrowRecord | None:
    return db.scalar(
        select(BorrowRecord).where(
            BorrowRecord.book_id == book_id,
            BorrowRecord.user_id == user_id,
            BorrowRecord.status == BorrowStatus.ACTIVE,
        )
    )


def _any_active_borrow(db: Session, book_id: int) -> BorrowRecord | None:
    return db.scalar(
        select(BorrowRecord).where(
            BorrowRecord.book_id == book_id,
            BorrowRecord.status == BorrowStatus.ACTIVE,
        )
    )


def borrow_book(db: Session, book_id: int, user: User) -> ServiceResult:
    book = get_book(db, book_id)
    if book is None:
        return ServiceResult(status="book_not_found")

    if _active_borrow(db, book_id, user.id):
        return ServiceResult(status="already_borrowed", data={"book": book})

    if book.available_copies <= 0:
        return ServiceResult(status="no_copies", data={"book": book})

    book.available_copies -= 1
    record = BorrowRecord(book_id=book.id, user_id=user.id, status=BorrowStatus.ACTIVE)
    db.add(record)
    db.add(
        Transaction(
            book_id=book.id,
            user_id=user.id,
            action=TransactionAction.BORROW,
            remaining_copies_snapshot=book.available_copies,
        )
    )
    db.commit()
    db.refresh(book)
    db.refresh(record)

    return ServiceResult(
        status="success",
        data={"book": book, "record": record, "remaining_copies": book.available_copies},
    )


def return_book(db: Session, book_id: int, user: User) -> ServiceResult:
    book = get_book(db, book_id)
    if book is None:
        return ServiceResult(status="book_not_found")

    record = _active_borrow(db, book_id, user.id)
    if record is None:
        return ServiceResult(status="not_borrowed", data={"book": book})

    record.status = BorrowStatus.RETURNED
    record.returned_at = datetime.utcnow()
    book.available_copies = min(book.available_copies + 1, book.total_copies)
    db.add(
        Transaction(
            book_id=book.id,
            user_id=user.id,
            action=TransactionAction.RETURN,
            remaining_copies_snapshot=book.available_copies,
        )
    )
    db.commit()
    db.refresh(book)

    return ServiceResult(
        status="success",
        data={"book": book, "remaining_copies": book.available_copies},
    )


def check_availability(db: Session, book_id: int) -> ServiceResult:
    book = get_book(db, book_id)
    if book is None:
        return ServiceResult(status="book_not_found")
    return ServiceResult(status="success", data={"book": book})


def list_available(db: Session) -> ServiceResult:
    books = db.scalars(
        select(Book).where(Book.available_copies > 0).order_by(Book.category, Book.title)
    ).all()
    return ServiceResult(status="success", data={"books": list(books)})


def current_holder(db: Session, book_id: int) -> ServiceResult:
    book = get_book(db, book_id)
    if book is None:
        return ServiceResult(status="book_not_found")

    record = _any_active_borrow(db, book_id)
    if record is None:
        return ServiceResult(status="not_borrowed", data={"book": book})

    return ServiceResult(
        status="success", data={"book": book, "record": record, "holder": record.user}
    )


def history(db: Session, book_id: int, limit: int = 10) -> ServiceResult:
    book = get_book(db, book_id)
    if book is None:
        return ServiceResult(status="book_not_found")

    transactions = db.scalars(
        select(Transaction)
        .where(Transaction.book_id == book_id)
        .order_by(Transaction.timestamp.desc())
        .limit(limit)
    ).all()
    return ServiceResult(status="success", data={"book": book, "transactions": list(transactions)})


def add_book(
    db: Session,
    title: str,
    author: str | None = None,
    category: str = "other",
    book_code: str | None = None,
    shelf: str | None = None,
    total_copies: int = 1,
) -> Book:
    book = Book(
        title=title,
        author=author,
        category=category,
        book_code=book_code,
        shelf=shelf,
        total_copies=total_copies,
        available_copies=total_copies,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book
