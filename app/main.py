from fastapi import FastAPI

from app.logging_config import configure_logging
from app.routers import webhook

configure_logging()

# Schema is owned by Alembic (see README/Dockerfile: `alembic upgrade head`
# runs before the server starts). The app does not auto-create tables, since
# a raw create_all here would race with Alembic's own tracking of the schema.
app = FastAPI(title="WhatsApp Community Library Assistant")
app.include_router(webhook.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
