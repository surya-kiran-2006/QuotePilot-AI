import os,json
from uuid import uuid4
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from database.seed_data import initialize
from agent.workflow import build_agent
from agent.negotiation import history,record,revise
from agent.quote_export import public_quote,pdf
load_dotenv(Path(__file__).resolve().parent/'.env')
st.set_page_config(page_title='QuotePilot AI | Negotiation',layout='wide')
st.title('QuotePilot AI — Negotiation workspace')
st.caption('Demo sales operations • Stock is not reserved • Taxes excluded')
path=initialize()
if 'neg_session' not in st.session_state: st.session_state.neg_session=str(uuid4())
with st.sidebar:
    provider=st.selectbox('RFQ provider',['Google Gemini','Offline / JSON'])
    if st.button('New conversation'): st.session_state.neg_session=str(uuid4()); st.rerun()
    st.caption('Follow-up: Make it ₹415 per unit / Accept offer / Revalidate')
session=st.session_state.neg_session
rows=history(path,session)
chat,review=st.tabs(['Negotiation','Human review queue'])
with chat:
    for row in rows:
        with st.chat_message('user'): st.write(row['buyer'])
        with st.chat_message('assistant'):
            st.write(row['status']); st.write(row.get('message') or row.get('result',{}).get('reason',''))
            if 'total_before_tax_paise' in row.get('result',{}): st.write(f"Total before tax: INR {row['result']['total_before_tax_paise']/100:,.2f}")
    full=st.checkbox('Submit a new full RFQ',value=not any('rfq' in r for r in rows))
    text=st.chat_input('Enter RFQ or revised offer')
    if text:
        try:
            if full:
                llm=None
                if provider=='Google Gemini' and not text.lstrip().startswith('{'):
                    from langchain_google_genai import ChatGoogleGenerativeAI
                    llm=ChatGoogleGenerativeAI(model=os.getenv('GEMINI_MODEL','gemini-2.5-flash'),max_retries=0)
                state=build_agent(llm,path).invoke({'text':text})
            else:
                previous=next((r for r in reversed(rows) if 'rfq' in r),None)
                state=revise(previous,text,path) if previous else dict(status='CLARIFICATION',message='Submit a full RFQ first.')
        except Exception: state=dict(status='ERROR',message='Processing unavailable. No quote issued. Try JSON or offline mode.')
        record(path,session,text,state); st.rerun()
    if rows:
        r=rows[-1].get('result',{})
        try:
            public=public_quote(r)
        except ValueError: public=None
        if public:
            st.subheader('Current offer'); st.dataframe([{k:i[k] for k in ('sku','quantity','unit_paise','amount_paise')} for i in r['items']],hide_index=True)
            st.caption('Amounts in paise. Offer expires '+r['expires_at'])
            st.download_button('Download quotation PDF',pdf(r),'quotation.pdf','application/pdf')
            st.download_button('Download quotation JSON',json.dumps(public,indent=2),'quotation.json','application/json')
with review:
    st.caption('Requests from this conversation only. No automatic override is permitted.')
    for row in rows:
        if row['status']=='HUMAN_REVIEW': st.warning(row.get('result',{}).get('reason','Review required')); st.write(row['buyer'])
