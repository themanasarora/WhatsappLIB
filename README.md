# WhatsApp Community Library Assistant

A WhatsApp-based assistant that replaces a physical library register for a
community library (Ruhi Institute books, JYSEP, Children's Class materials,
Baha'i literature, devotional/educational resources, etc.). Members text
natural-language messages ("I took Hidden Words", "Who has Ruhi Book 3?") and
the assistant identifies them by phone number, updates inventory, and logs
every transaction — mirroring it to Google Sheets as a shared digital register.

This build covers **Phase 1 (Foundation)** and **Phase 2 (Intelligent
Assistant)**: webhook + DB + borrow/return + Sheets sync, plus rule-based NLU,
fuzzy title matching, availability/holder/history queries, and disambiguation.
Admin commands, reporting, and analytics (Phase 3) are not yet implemented.

## Requirements

- Python 3.12
- No WhatsApp/Google credentials required to develop and test locally — see
  "Local testing without credentials" below.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env        # edit as needed; safe to leave blank for local dev
alembic upgrade head          # create the SQLite schema
python scripts/seed_books.py  # seed a starter catalog
```

## Local testing without credentials

The WhatsApp client and Google Sheets sync both degrade to safe no-ops when
their env vars are unset (see `app/services/whatsapp_client.py` and
`app/services/sheets_sync.py`), so the whole conversational flow can be
exercised without a Meta developer account or a Google service account:

```bash
python scripts/simulate_message.py "+15551234567" "I took Hidden Words" --name Manas
python scripts/simulate_message.py "+15551234567" "Is Ruhi Book 5 available?"
python scripts/simulate_message.py "+15551234567" "Who has Hidden Words?"
python scripts/simulate_message.py "+15551234567" "Returning Hidden Words"
```

Run the test suite:

```bash
pytest
```

Run the FastAPI server:

```bash
uvicorn app.main:app --reload
```

## Going live

1. Set `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, and
   `WHATSAPP_VERIFY_TOKEN` (Meta WhatsApp Cloud API) in `.env`, and point your
   Meta app's webhook at `https://<your-host>/webhook`.
2. Set `GOOGLE_SHEETS_CREDENTIALS_PATH` (service account JSON with edit access
   to the target sheet) and `GOOGLE_SHEETS_SPREADSHEET_ID` to enable Sheets
   sync.
3. Deploy with Docker (`docker build -t library-assistant . && docker run ...`)
   to Railway/Render, mounting a persistent volume for the `data/` directory.

## Architecture

```
app/
  main.py              FastAPI app + startup DB init
  config.py            env-var settings
  database.py           SQLAlchemy engine/session
  models.py              Book, User, BorrowRecord, Transaction, PendingClarification
  services/
    nlu.py                intent parsing + RapidFuzz book matching
    library_service.py     core business logic (borrow/return/availability/...)
    conversation.py        orchestrates one inbound message end to end
    response_builder.py    formats WhatsApp reply text
    whatsapp_client.py      Meta Cloud API client (Console fallback for local dev)
    sheets_sync.py          Google Sheets sync (no-op fallback for local dev)
  routers/webhook.py     Meta webhook verification + inbound message handling
scripts/
  seed_books.py           seed starter catalog
  simulate_message.py     credential-free CLI test harness
```

The business logic in `library_service.py` is deliberately independent of
WhatsApp — it can be reused behind a REST API, web dashboard, or other
messaging channel later without change.
