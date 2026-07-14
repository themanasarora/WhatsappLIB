from app.models import Book
from app.services import library_service


def _get_book_id(db, title: str) -> int:
    return db.query(Book).filter(Book.title == title).one().id


def test_borrow_book_success(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "The Hidden Words")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")

    result = library_service.borrow_book(db, book_id, user)

    assert result.status == "success"
    assert result.data["remaining_copies"] == 1


def test_borrow_book_no_copies(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "Ruhi Book 3: Teaching Children's Classes, Grade 1")  # 1 copy
    user_a = library_service.get_or_create_user(db, "+15551111111", "Manas")
    user_b = library_service.get_or_create_user(db, "+15552222222", "Priya")

    first = library_service.borrow_book(db, book_id, user_a)
    second = library_service.borrow_book(db, book_id, user_b)

    assert first.status == "success"
    assert second.status == "no_copies"


def test_borrow_book_already_borrowed_by_same_user(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "The Hidden Words")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")

    library_service.borrow_book(db, book_id, user)
    result = library_service.borrow_book(db, book_id, user)

    assert result.status == "already_borrowed"


def test_return_book_success(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "The Hidden Words")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")
    library_service.borrow_book(db, book_id, user)

    result = library_service.return_book(db, book_id, user)

    assert result.status == "success"
    assert result.data["remaining_copies"] == 2


def test_return_book_not_borrowed(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "The Hidden Words")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")

    result = library_service.return_book(db, book_id, user)

    assert result.status == "not_borrowed"


def test_current_holder(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "Paris Talks")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")
    library_service.borrow_book(db, book_id, user)

    result = library_service.current_holder(db, book_id)

    assert result.status == "success"
    assert result.data["holder"].phone_number == "+15551111111"


def test_current_holder_when_unborrowed(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "Paris Talks")

    result = library_service.current_holder(db, book_id)

    assert result.status == "not_borrowed"


def test_history_records_borrow_and_return(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "Paris Talks")
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")
    library_service.borrow_book(db, book_id, user)
    library_service.return_book(db, book_id, user)

    result = library_service.history(db, book_id)

    assert result.status == "success"
    assert len(result.data["transactions"]) == 2


def test_list_available_excludes_zero_copy_books(seeded_db):
    db = seeded_db
    book_id = _get_book_id(db, "Ruhi Book 3: Teaching Children's Classes, Grade 1")  # 1 copy
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")
    library_service.borrow_book(db, book_id, user)

    result = library_service.list_available(db)

    titles = [b.title for b in result.data["books"]]
    assert "Ruhi Book 3: Teaching Children's Classes, Grade 1" not in titles


def test_borrow_book_unknown_book_id(seeded_db):
    db = seeded_db
    user = library_service.get_or_create_user(db, "+15551111111", "Manas")

    result = library_service.borrow_book(db, 99999, user)

    assert result.status == "book_not_found"
