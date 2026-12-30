# Saffron Courtyard — AI Restaurant Agent

A student-project demo built with **Streamlit** (chat UI), **PydanticAI** in the project stack, and optional **Google Gemini or Groq** for knowledge-base answers. OpenAI is not required. Order, reservation and complaint workflows use deterministic validation and local CSV storage. The fictional restaurant knowledge base is in `knowledge_base/`.

## Features
- Knowledge-base answers for menu, prices, opening hours, delivery areas, tables and policies.
- Delivery order flow: name → email → menu codes/quantities → address → total and explicit confirmation → unique Order ID.
- Reservation flow: name → email → date → time → party size → smallest fitting free table; each booking occupies 90 minutes and same-table overlaps are rejected.
- Complaint flow: validate Order ID, enforce 24-hour window, record complaint and issue Complaint ID.
- Chat history during the current Streamlit session.
- CSV persistence in `data/`.

## Requirements
Python 3.10+ recommended.

## Setup
```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Saffron-Courtyard-AI-Agent
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`. OpenAI credits are not needed.

**Option A — Google Gemini (recommended):**
1. Get an API key from [Google AI Studio](https://aistudio.google.com/app/apikey).
2. In `.env`, set `AI_PROVIDER=gemini` and add your key to `GEMINI_API_KEY`.

**Option B — Groq:**
1. Get an API key from [Groq Console](https://console.groq.com/keys).
2. In `.env`, set `AI_PROVIDER=groq` and add your key to `GROQ_API_KEY`.

Only configure the provider you plan to use. Without a working key, the deterministic knowledge-base responses still work. Do not commit `.env` or share your API key.

Run:
```bash
streamlit run app.py
```
Open the local URL shown in the terminal (usually http://localhost:8501).

## Architecture
```mermaid
flowchart TD
    U[Customer] --> UI[Streamlit chat UI]
    UI --> R[Conversation router]
    R -->|Knowledge question| KB[Approved restaurant knowledge base]
    KB --> AI[PydanticAI optional answer generation]
    R --> O[Order workflow + validation]
    R --> B[Reservation workflow + 90-min overlap check]
    R --> C[Complaint workflow + Order ID check]
    O --> OC[(orders.csv)]
    B --> RC[(reservations.csv)]
    C --> CC[(complaints.csv)]
```

## Data files
The app creates these CSV files on first run:
- `data/orders.csv`
- `data/reservations.csv`
- `data/complaints.csv`

Only use made-up customer data for screenshots and demonstrations. CSV files are local demo storage, not production-grade secure databases.

## Demo walkthrough (2–3 minutes)
1. Ask “What are your opening hours?” and “Do you deliver to PECHS?”
2. Start an order. Use fictional details, e.g. Demo Customer, demo@example.com, `M3 x 2, R1 x 5`, `House 1, PECHS, Karachi`. Confirm the displayed total and show the Order ID.
3. Book a table with a future date within 30 days, a time inside the allowed window and a party size. Show Reservation ID and table number.
4. Register a complaint using the Order ID from step 2 and a short fictional complaint.
5. Show CSV files in `data/` to demonstrate records were saved.

## Test cases
See `tests/test_cases.md` for the manual acceptance test matrix.

## Known limitations / honest demo notes
- The project is a teaching prototype. It does not include production authentication, admin roles, secure customer-data isolation, email sending, payment processing, or live restaurant integrations.
- Reservation availability is checked against local CSV records. Run a double-booking test with the same date/time and party size to confirm the conflict is rejected or another fitting table is selected.
- The demo app does not implement order/reservation cancellation or customer status lookup.
- The Gemini/Groq LLM is optional and is instructed to use only the provided knowledge base; deterministic fallback responses are available. OpenAI is not used. Always verify responses during the demo.
