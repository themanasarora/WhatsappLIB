import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class BookCategory(str, enum.Enum):
    RUHI = "ruhi"
    JYSEP = "jysep"
    CHILDRENS = "childrens"
    BAHAI_LITERATURE = "bahai_literature"
    DEVOTIONAL = "devotional"
    EDUCATIONAL = "educational"
    REFERENCE = "reference"
    OTHER = "other"


class BorrowStatus(str, enum.Enum):
    ACTIVE = "active"
    RETURNED = "returned"


class TransactionAction(str, enum.Enum):
    BORROW = "borrow"
    RETURN = "return"


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[BookCategory] = mapped_column(
        Enum(BookCategory), nullable=False, default=BookCategory.OTHER
    )
    book_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    shelf: Mapped[str | None] = mapped_column(String(50), nullable=True)
    total_copies: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    available_copies: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    borrow_records: Mapped[list["BorrowRecord"]] = relationship(back_populates="book")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="book")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    borrow_records: Mapped[list["BorrowRecord"]] = relationship(back_populates="user")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="user")


class BorrowRecord(Base):
    __tablename__ = "borrow_records"
    # "One active borrow per (book, user)" is enforced in library_service before
    # insert, not via a DB constraint, since a user may legitimately have multiple
    # *returned* records for the same book over time.

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    borrowed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    returned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[BorrowStatus] = mapped_column(
        Enum(BorrowStatus), nullable=False, default=BorrowStatus.ACTIVE
    )

    book: Mapped["Book"] = relationship(back_populates="borrow_records")
    user: Mapped["User"] = relationship(back_populates="borrow_records")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    action: Mapped[TransactionAction] = mapped_column(Enum(TransactionAction), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    remaining_copies_snapshot: Mapped[int] = mapped_column(Integer, nullable=False)

    book: Mapped["Book"] = relationship(back_populates="transactions")
    user: Mapped["User"] = relationship(back_populates="transactions")


class PendingClarification(Base):
    """Stores an unresolved 'did you mean...' prompt per phone number so the
    next inbound message from that number can be interpreted as a selection.
    """

    __tablename__ = "pending_clarifications"

    phone_number: Mapped[str] = mapped_column(String(32), primary_key=True)
    intent: Mapped[str] = mapped_column(String(32), nullable=False)
    candidate_book_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    raw_message: Mapped[str] = mapped_column(String(1000), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
