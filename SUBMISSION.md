# Ziro Agent Studio submission preparation

## Short technical note
QuotePilot AI automates wholesale RFQ processing using Gemini for structured extraction and LangGraph for orchestration. A deterministic commercial engine queries SQLite inventory, pricing slabs, freight rates and policy, calculates itemized costs and payment milestones, and enforces a 15% minimum margin. It supports split shipments, multi-turn price negotiation, safe counter-offers, and PDF/JSON exports. Tests cover discount boundaries, invalid input, insufficient stock, changed stock and unsafe terms. A safe-failure example is a buyer requesting 10% advance and 90-day credit: the agent flags HUMAN_REVIEW instead of issuing an approved quote. Stage 6 local sandbox tests: 42 passed, 4 skipped pending LangGraph installation. Live deployment verification is pending.

## 2–3 minute demo script
- 0:00–0:20: Introduce manual quotation delays and the dashboard.
- 0:20–0:55: Submit 500 SKU-101 at INR 420, Bengaluru, 30% advance, 30 days. Show INR 216,000, split shipment and payment milestones.
- 0:55–1:25: Negotiate INR 419, then INR 300. Show safe counter-offer and accept it.
- 1:25–1:50: Submit 10% advance and 90-day credit as a new RFQ. Show human review and no approved quote.
- 1:50–2:15: Show quote history, policy and PDF/JSON downloads (use approved quote before escalation or submit a fresh valid RFQ).
- 2:15–2:30: Explain Gemini extraction vs deterministic safety, and show actual test results.

## Submission checklist
- [ ] All tests run locally with dependencies installed
- [ ] Public GitHub repository (no keys or databases)
- [ ] Live Streamlit demo tested in a private browser window
- [ ] Unlisted demo video uploaded
- [ ] Technical note updated with actual final test results
- [ ] Submit actual repository, demo and video URLs on Ziro Agent Studio
