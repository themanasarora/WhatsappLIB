"""Seed the catalog with a starter set of community library books.

Usage: python scripts/seed_books.py
Safe to re-run: skips titles that already exist.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Book

STARTER_CATALOG = [
    # (title, author, category, book_code, total_copies)
    ("Ruhi Book 1: Reflections on the Life of the Spirit", None, "ruhi", "R1", 3),
    ("Ruhi Book 2: Arising to Serve", None, "ruhi", "R2", 3),
    ("Ruhi Book 3: Teaching Children's Classes, Grade 1", None, "ruhi", "R3", 3),
    ("Ruhi Book 4: The Twin Manifestations", None, "ruhi", "R4", 2),
    ("Ruhi Book 5: Releasing the Powers of Junior Youth", None, "ruhi", "R5", 3),
    ("Ruhi Book 6: Teaching the Cause", None, "ruhi", "R6", 2),
    ("Ruhi Book 7: Walking Together on a Path of Service", None, "ruhi", "R7", 2),
    ("Ruhi Book 8: The Covenant of Baha'u'llah", None, "ruhi", "R8", 2),
    ("JYSEP Book 1: Breezes of Confirmation", None, "jysep", "JY1", 2),
    ("JYSEP Book 2: Wellspring of Joy", None, "jysep", "JY2", 2),
    ("JYSEP Book 3: Power of the Holy Spirit", None, "jysep", "JY3", 2),
    ("The Hidden Words", "Baha'u'llah", "bahai_literature", "HW", 3),
    ("Kitab-i-Iqan", "Baha'u'llah", "bahai_literature", "KI", 2),
    ("Paris Talks", "'Abdu'l-Baha", "bahai_literature", "PT", 2),
    ("Gleanings from the Writings of Baha'u'llah", "Baha'u'llah", "bahai_literature", "GL", 2),
    ("Some Answered Questions", "'Abdu'l-Baha", "bahai_literature", "SAQ", 2),
    ("Prayers and Meditations", "Baha'u'llah", "devotional", "PM", 2),
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        added = 0
        for title, author, category, code, copies in STARTER_CATALOG:
            existing = db.scalar(select(Book).where(Book.title == title))
            if existing:
                continue
            db.add(
                Book(
                    title=title,
                    author=author,
                    category=category,
                    book_code=code,
                    total_copies=copies,
                    available_copies=copies,
                )
            )
            added += 1
        db.commit()
        total = db.query(Book).count()
        print(f"Seeded {added} new book(s). Catalog now has {total} book(s).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
