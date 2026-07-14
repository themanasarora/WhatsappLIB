import logging
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)

_HEADER = ["Timestamp", "Phone Number", "User Name", "Action", "Book", "Category", "Remaining Copies"]

_worksheet = None
_init_attempted = False


def _get_worksheet():
    global _worksheet, _init_attempted
    if _worksheet is not None or _init_attempted:
        return _worksheet
    _init_attempted = True

    if not settings.sheets_configured:
        logger.info("Google Sheets sync disabled (no credentials configured); skipping.")
        return None

    try:
        import gspread

        gc = gspread.service_account(filename=settings.google_sheets_credentials_path)
        sheet = gc.open_by_key(settings.google_sheets_spreadsheet_id)
        worksheet = sheet.sheet1
        if worksheet.row_count == 0 or not worksheet.row_values(1):
            worksheet.append_row(_HEADER)
        _worksheet = worksheet
    except Exception:
        logger.exception("Failed to initialize Google Sheets client; sync disabled for this run.")
        _worksheet = None

    return _worksheet


def append_transaction(
    phone_number: str,
    user_name: str,
    action: str,
    book_title: str,
    category: str,
    remaining_copies: int,
) -> None:
    worksheet = _get_worksheet()
    if worksheet is None:
        return

    row = [
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        phone_number,
        user_name,
        action,
        book_title,
        category,
        remaining_copies,
    ]
    try:
        worksheet.append_row(row)
    except Exception:
        logger.exception("Failed to append transaction row to Google Sheets; continuing without sync.")
