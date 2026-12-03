# Stage 5 — Premium workspace

Copy archive contents into existing project, preserving `.env`, `.venv` and database. Ensure hidden `.streamlit/config.toml` is copied. Run `python -m pip install -r requirements.txt`, `python -m pytest -q`, then `python -m streamlit run app.py`.

Overview, RFQ & negotiation, Inventory, Quote history, Human review and Commercial policy are functional views. Gemini configuration remains unchanged. History and analytics are scoped to conversations created in the current browser session; no authentication or stock reservation. Follow-up commands remain restricted. Counter-offers preserve a prior unexpired offer only when freshly recalculated and identical. PDF format unchanged. UI runtime not verified in build environment (Streamlit and LangGraph unavailable).
