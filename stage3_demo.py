
import os
import json
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from database.seed_data import initialize
from agent.workflow import build_agent

load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(
    page_title="QuotePilot AI",
    page_icon="📦",
    layout="wide"
)

st.title("QuotePilot AI — RFQ Agent")
st.caption("Intelligent B2B Quotation and Negotiation Agent")

with st.sidebar:
    st.header("AI Configuration")

    provider = st.selectbox(
        "AI Provider",
        ["Google Gemini", "OpenAI", "Offline Mode"]
    )

    st.divider()
    st.subheader("Commercial Guardrails")
    st.write("Minimum margin: 15%")
    st.write("Minimum advance: 30%")
    st.write("Maximum credit: 30 days")
    st.write("Quote validity: 48 hours")

llm = None

try:
    if provider == "Google Gemini":
        if not os.getenv("GOOGLE_API_KEY"):
            st.warning("Gemini API key missing.")
            st.stop()

        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=0,
            max_retries=0
        )

        st.info("Google Gemini selected")

    elif provider == "OpenAI":
        if not os.getenv("OPENAI_API_KEY"):
            st.warning("OpenAI API key missing.")
            st.stop()

        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0,
            timeout=30,
            max_retries=0
        )

        st.info("OpenAI selected")

    else:
        st.info("Offline mode — fixed sentence format or JSON")

except Exception:
    st.error("Unable to initialize AI provider.")
    st.stop()

sample = (
    "I need 500 units of SKU-101 delivered to Bengaluru "
    "at ₹420 per unit, with 30% advance and the balance "
    "payable within 30 days."
)

text = st.text_area(
    "Buyer RFQ",
    value=sample,
    height=150
)

if st.button("Process RFQ", type="primary"):
    st.session_state.pop("stage3_result", None)

    with st.spinner("Analyzing RFQ and calculating quotation..."):
        try:
            agent = build_agent(llm, initialize())
            result = agent.invoke({"text": text})
            st.session_state["stage3_result"] = result
        except Exception:
            st.error("Agent execution failed. No quote issued.")

s = st.session_state.get("stage3_result")

if s:
    status = s["status"]

    st.divider()
    st.subheader("Agent Decision")

    if status == "APPROVED":
        st.success("Quotation approved")
    elif status == "COUNTER_OFFER":
        st.warning("Safe counter-offer generated")
    elif status == "HUMAN_REVIEW":
        st.error("Human review required")
    elif status == "CLARIFICATION":
        st.warning("Additional information required")
    else:
        st.error("Agent execution error")

    if s.get("message"):
        st.write(s["message"])

    with st.expander("Agent execution trace", expanded=True):
        for step in s.get("trace", []):
            st.write("• " + step)

    if s.get("rfq"):
        with st.expander("Extracted RFQ"):
            st.json(s["rfq"])

    if s.get("result"):
        r = s["result"]

        if r.get("reason"):
            st.error(r["reason"])

        if "total_before_tax_paise" in r:
            a, b, c = st.columns(3)

            a.metric(
                "Quotation Total",
                f"₹{r['total_before_tax_paise']/100:,.2f}"
            )

            b.metric(
                "Freight Charges",
                f"₹{r['freight_paise']/100:,.2f}"
            )

            c.metric(
                "Internal Margin",
                f"{r['internal']['margin_bps']/100:.2f}%"
            )

            st.subheader("Warehouse Allocation")

            for item in r["items"]:
                st.write(item["sku"])
                st.dataframe(
                    item["shipments"],
                    use_container_width=True,
                    hide_index=True
                )

            public = {
                k: v for k, v in r.items()
                if k != "internal"
            }

            st.download_button(
                "Download Quotation JSON",
                json.dumps(public, indent=2),
                "quotation.json",
                "application/json"
            )

        with st.expander("Complete Agent Output"):
            st.json(r)
