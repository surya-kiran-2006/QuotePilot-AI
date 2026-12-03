# QuotePilot AI

Inventory-aware B2B quotation and negotiation agent. Built with Python, Gemini, LangGraph, SQLite, Streamlit and ReportLab.

## 🚀 Live Demo

 🌐 **[Click here to view the Live Demo](https://quotepilot-ai-suryakiran-m.streamlit.app/)**

## Run locally
Use Python 3.12 or 3.13 in a fresh environment (other versions may work).

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m pytest -q
python -m streamlit run app.py
```
Set GOOGLE_API_KEY in .env for Gemini. Never commit credentials. Offline / JSON mode requires no key. Database tables and demo inventory initialize automatically.

## Architecture
```mermaid
flowchart TD
 A[Buyer RFQ] --> B[Gemini or validated JSON / offline parser]
 B --> C[Strict RFQ schema]
 C --> D[LangGraph commercial engine]
 E[(SQLite inventory pricing freight policy)] --> D
 D --> F{Margin and payment policy}
 F --> G[Approved quote]
 F --> H[Safe counter-offer]
 F --> I[Human review]
 G --> J[PDF and JSON]
 H --> J
 H --> K[Negotiation and revalidation]
 K --> D
```
The model extracts information; deterministic integer-paise calculations determine commercial decisions. Inventory is checked, not reserved. Margin includes financing cost. The demo prefers a feasible single warehouse, otherwise allocates by cheapest route; this is a heuristic, not a global freight optimizer. The quote is valid for 48 hours and excludes taxes. Counter-offers require acceptance and revalidation.

## Demo
Select RFQ & negotiation and submit a new full RFQ:

> I need 500 units of SKU-101 delivered to Bengaluru at ₹420 per unit, with 30% advance and the balance payable within 30 days.

Expected: approved INR 216,000, including INR 6,000 freight, split 300 Bengaluru / 200 Chennai. Uncheck full RFQ for follow-ups: `Could you offer ₹419 per unit?`, `How about ₹300 per unit?`, `Accept offer`. The safe prior price is retained when still valid. For escalation, submit a new full RFQ with 10% advance and 90 days credit. More examples are available in the app.

## Testing

Run `python -m pytest -q`.

Final local verification: **46 tests passed, 0 failed, 0 skipped.**

The test suite covers RFQ validation, inventory feasibility, split shipments, tiered pricing, freight calculation, commercial margin protection, payment policy enforcement, multi-turn negotiation, quotation expiry and safe failure handling.

## Deployment
Push source to a public GitHub repository after checking `git status` for secrets and databases. In Streamlit Community Cloud choose the repository and `app.py` as entrypoint. Add `GOOGLE_API_KEY` in app secrets, and optionally `GEMINI_MODEL`. Use demo data only. Cloud local SQLite storage may reset on redeployment. Do not expose real buyer records. Browser session history is not authenticated durable account history.

## Limitations
Three demo SKUs and delivery zones, fixed freight matrix, no tax calculation or stock reservation, no authenticated manager override, restricted natural-language follow-up patterns for single SKU price changes. Changed payment terms and multi-SKU revisions require a full RFQ. Human review is a flag, not an approval portal. This is a hackathon prototype, not a production ERP integration.
