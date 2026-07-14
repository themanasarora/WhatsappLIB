"""Credential-free test harness: drive the conversation engine directly.

Usage:
    python scripts/simulate_message.py "+15551234567" "I took Hidden Words"
    python scripts/simulate_message.py "+15551234567" "I took Hidden Words" --name Manas
"""

import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, init_db
from app.logging_config import configure_logging
from app.services import conversation


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate an inbound WhatsApp message.")
    parser.add_argument("phone", help="Sender phone number, e.g. +15551234567")
    parser.add_argument("message", help="Message text, e.g. 'I took Hidden Words'")
    parser.add_argument("--name", default=None, help="Sender display name")
    args = parser.parse_args()

    configure_logging()
    init_db()

    db = SessionLocal()
    try:
        reply = conversation.handle_message(db, args.phone, args.name, args.message)
        print(reply)
    finally:
        db.close()


if __name__ == "__main__":
    main()
