import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Book


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = session_local()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def seeded_db(db_session):
    books = [
        ("Ruhi Book 1: Reflections on the Life of the Spirit", "ruhi", 2),
        ("Ruhi Book 2: Arising to Serve", "ruhi", 2),
        ("Ruhi Book 3: Teaching Children's Classes, Grade 1", "ruhi", 1),
        ("Ruhi Book 5: Releasing the Powers of Junior Youth", "ruhi", 2),
        ("JYSEP Book 2: Wellspring of Joy", "jysep", 2),
        ("The Hidden Words", "bahai_literature", 2),
        ("Paris Talks", "bahai_literature", 2),
    ]
    for title, category, copies in books:
        db_session.add(
            Book(title=title, category=category, total_copies=copies, available_copies=copies)
        )
    db_session.commit()
    return db_session
