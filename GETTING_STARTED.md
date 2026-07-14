# Getting Started

A step-by-step guide to running and testing the WhatsApp Library Assistant on
your machine, and what you'll eventually need from Meta/Google to go live.

---

## 1. What you need right now (to build & test): nothing

You can install, run, and fully test this project **with zero API keys**.
The WhatsApp and Google Sheets integrations both automatically fall back to
safe local behavior when unconfigured:

- No WhatsApp credentials → replies print to your terminal instead of being sent.
- No Google Sheets credentials → transactions are skipped for Sheets but still saved to the database.

Real API keys are only needed in **Step 6**, when you're ready to go live with
real WhatsApp users. Skip straight to Step 2 to get testing today.

---

## 2. One-time setup

Open a terminal in the project folder (`WhatsappLib`) and run:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python scripts\seed_books.py
```

What each step does:
| Command | Purpose |
|---|---|
| `python -m venv .venv` | Creates an isolated Python environment |
| `.venv\Scripts\activate` | Activates it (run this every time you open a new terminal) |
| `pip install -r requirements.txt` | Installs FastAPI, SQLAlchemy, RapidFuzz, etc. |
| `copy .env.example .env` | Creates your local config file (safe to leave blank for now) |
| `alembic upgrade head` | Creates the SQLite database and tables |
| `python scripts\seed_books.py` | Loads a starter catalog (Ruhi books, JYSEP, Hidden Words, Paris Talks, etc.) |

You only need to repeat this whole block if you delete the `.venv` or `data/` folder.

---

## 3. Test it without any WhatsApp account

This is the main way to develop and test — it talks directly to the same
conversation engine that WhatsApp messages will hit, no server required:

```powershell
.venv\Scripts\activate
python scripts\simulate_message.py "+15551234567" "I took Hidden Words" --name Manas
python scripts\simulate_message.py "+15551234567" "Is Ruhi Book 5 available?"
python scripts\simulate_message.py "+15551234567" "Who has Hidden Words?"
python scripts\simulate_message.py "+15551234567" "Returning Hidden Words"
python scripts\simulate_message.py "+15551234567" "Show available books"
```

- First argument: phone number (fake numbers are fine for testing)
- Second argument: the message text, in quotes
- `--name` (optional): sets the display name shown in confirmations

Try your own phrasings — "Need Ruhi Book 3", "Gave back Paris Talks", "Do you
have Kitab-i-Iqan?" — to see how the assistant responds.

---

## 4. Run the automated test suite

```powershell
.venv\Scripts\activate
pytest
```

This runs 38 tests covering the natural-language parsing, borrow/return
logic, and the webhook layer. All should pass (`38 passed`).

---

## 5. Run the actual web server (still no API keys needed)

```powershell
.venv\Scripts\activate
uvicorn app.main:app --reload
```

Then in another terminal:

```powershell
curl http://127.0.0.1:8000/health
```

This runs the real FastAPI server that WhatsApp will eventually talk to. You
can send it fake WhatsApp-style requests with `curl`, but `simulate_message.py`
(Step 3) is easier for everyday testing.

---

## 6. Going live: what you need to get, and from where

Only needed once you're ready for real people to message a real WhatsApp number.

### A. WhatsApp Cloud API (required to actually send/receive WhatsApp messages)

Get these from **Meta for Developers** (business.facebook.com / developers.facebook.com):

1. Create a Meta Developer account and a new App → add the **WhatsApp** product.
2. From the WhatsApp → API Setup page, copy:
   - **Temporary access token** (or generate a permanent one via a System User — recommended for production)
   - **Phone number ID**
3. Choose your own random secret string for **`WHATSAPP_VERIFY_TOKEN`** — you invent this yourself, it's just a shared password Meta uses to confirm the webhook is really yours.
4. Put all three into your `.env` file:
   ```
   WHATSAPP_ACCESS_TOKEN=<paste from Meta>
   WHATSAPP_PHONE_NUMBER_ID=<paste from Meta>
   WHATSAPP_VERIFY_TOKEN=<a secret string you make up>
   ```
5. Deploy the app somewhere with a public HTTPS URL (see Step 7), then in the
   Meta App dashboard set the webhook URL to `https://<your-domain>/webhook`
   and the verify token to the same string you put in `.env`.

Note: Meta requires a **Facebook Business verification** and eventually a
real business phone number before you can message people outside a small
test list — the temporary test number only works with numbers you manually
add as testers in the Meta dashboard. Budget time for this.

### B. Google Sheets sync (optional — only if you want the live shared spreadsheet)

Get these from **Google Cloud Console** (console.cloud.google.com):

1. Create a Google Cloud project (or reuse one).
2. Enable the **Google Sheets API**.
3. Create a **Service Account** → generate a **JSON key** and download it.
4. Create a Google Sheet, and **share it** (like sharing with a person) with
   the service account's email address (looks like
   `something@your-project.iam.gserviceaccount.com`) with Editor access.
5. Copy the Sheet's ID from its URL:
   `https://docs.google.com/spreadsheets/d/`**`THIS_PART`**`/edit`
6. Put these into `.env`:
   ```
   GOOGLE_SHEETS_CREDENTIALS_PATH=C:\path\to\your\service-account-key.json
   GOOGLE_SHEETS_SPREADSHEET_ID=<the ID from the URL>
   ```

If you skip this entirely, borrowing/returning still works — transactions
just won't appear in a spreadsheet, only in the local database.

---

## 7. Deploying so WhatsApp can reach it

WhatsApp needs a public HTTPS URL — it can't reach your laptop directly.
Once you have your `.env` filled in:

```powershell
docker build -t library-assistant .
docker run -p 8000:8000 --env-file .env -v ${PWD}/data:/app/data library-assistant
```

Then host that container on **Railway** or **Render** (both have simple
"deploy from a Dockerfile" flows) and use the URL they give you as your
webhook URL in the Meta dashboard.

---

## Quick reference: is a key required?

| Feature | Works without any key? | Key needed to go live |
|---|---|---|
| Borrow / return / availability / history logic | ✅ Yes | — |
| Testing via `simulate_message.py` | ✅ Yes | — |
| Receiving real WhatsApp messages | ❌ No | Meta WhatsApp Cloud API token + phone number ID |
| Sending real WhatsApp replies | ❌ No | Meta WhatsApp Cloud API token + phone number ID |
| Google Sheets shared register | ❌ No (DB-only fallback) | Google service account JSON + Sheet ID |

---

## 8. Running the whole thing for $0

For a community library's message volume, every piece of this can realistically
be free indefinitely, not just free-to-start. Here's the breakdown.

### WhatsApp Cloud API — free for this use case
Meta charges for **business-initiated** conversations (you messaging someone
first, e.g. reminders/broadcasts) beyond a monthly free allowance. But every
message in this bot's flow is **user-initiated** — a member texts the library
number first, and the bot replies within the same conversation window. That
category is free, with no message-count limit, for as long as Meta's Cloud
API program exists. You won't pay anything unless you later add proactive
features like due-date reminder broadcasts.

The one real hurdle isn't money, it's **business verification**: until your
Meta Business account is verified, you can only message a short list of
phone numbers you manually add as "testers" in the Meta dashboard. That's
fine for testing but blocks a real community rollout — verification is free,
just takes Meta a few days to review.

### Google Sheets sync — free
The Sheets API has no paid tier for this kind of usage. A Google Cloud
project, a service account, and API calls at this volume all cost nothing.

### Hosting — pick one, both are $0
WhatsApp needs a public HTTPS URL, which is the only piece that normally
costs money. Two genuinely free options:

**Option A — Render free web service (simplest)**
- Deploy the existing `Dockerfile` straight to Render's free tier.
- Downside: it sleeps after 15 minutes of no traffic, so the first message
  after a quiet period gets a slow (~30-60s) reply while it wakes up. For a
  low-traffic community library, that's usually a fine tradeoff for zero setup.

**Option B — Always-on, no cold starts (a bit more setup)**
- Run the Docker container on an **Oracle Cloud "Always Free" VM** (genuinely
  free forever, not a trial) or on a spare always-on PC/Raspberry Pi you
  already have.
- Expose it to the internet with **Cloudflare Tunnel** (free, gives you a
  stable HTTPS URL, no port-forwarding or router config needed).
- No sleeping, no cold starts, and no ongoing cost.

Either way, no domain purchase is required — Render and Cloudflare Tunnel
both give you a working HTTPS URL out of the box.

### Bottom line
WhatsApp messaging: free. Google Sheets: free. Hosting: free (Render, with an
occasional slow first reply) or free-and-always-on (Oracle Free Tier +
Cloudflare Tunnel). The only "cost" is the time to get Meta business
verification approved.
