import os, json, sqlite3
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from contextlib import closing
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from database.seed_data import initialize
from agent.workflow import build_agent
from agent.negotiation import history, record, revise
from agent.quote_export import public_quote, pdf
from agent.examples import DEMO_RFQS

st.set_page_config(page_title='QuotePilot AI',page_icon='✦',layout='wide')
load_dotenv(Path(__file__).resolve().parent/'.env')
for key in ('GOOGLE_API_KEY','GEMINI_MODEL'):
    if not os.getenv(key):
        try:
            if key in st.secrets: os.environ[key]=str(st.secrets[key])
        except Exception:
            pass
st.markdown('''<style>
.stApp {background-color:#08080c;background-image:radial-gradient(ellipse at 65% 0%,#24123e 0%,transparent 65%);background-repeat:no-repeat;background-size:100% 720px;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:8px 10px;border-radius:8px;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#281a40;}
[data-testid="stSidebar"] {background:#100d17;border-right:1px solid #2b213b;}
.block-container {max-width:1320px;padding-top:3rem;}
[data-testid="stMetric"] {background:linear-gradient(145deg,#1d152b,#100e17);border:1px solid #34264a;border-radius:16px;padding:20px;}
[data-testid="stMetricValue"] {color:#f5f3ff;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#35284a!important;border-radius:16px!important;}
.stButton button[kind="primary"], .stDownloadButton button {background:linear-gradient(110deg,#6d28d9,#9333ea);color:white;border:1px solid #a78bfa;border-radius:9px;}
.stButton button:hover,.stDownloadButton button:hover {box-shadow:0 0 18px #7c3aed66;color:white;}
[data-testid="stChatMessage"] {background:#151120;border:1px solid #2b213b;border-radius:14px;margin-bottom:2px;}
.hero {padding:34px 30px;border:1px solid #483260;border-radius:20px;background:radial-gradient(ellipse at 75% 0%,#6330a855,transparent 70%),linear-gradient(120deg,#171020,#0d0b13);margin-bottom:24px;}
.hero h1 {font-size:clamp(2rem,4vw,3.2rem);line-height:1.12;letter-spacing:-.045em;margin:10px 0;color:#f5f3ff;}
.hero p {color:#c4b5d7;max-width:650px;margin:8px 0;}
.eyebrow {font-size:11px;letter-spacing:.18em;color:#c4a5ff;font-weight:700;}
</style>''',unsafe_allow_html=True)
try:
    path=initialize()
except Exception:
    st.error('Inventory database unavailable. No quote can be issued.')
    st.stop()
if 'neg_session' not in st.session_state: st.session_state.neg_session=str(uuid4())
if 'sessions' not in st.session_state: st.session_state.sessions=[st.session_state.neg_session]
with st.sidebar:
    st.markdown('## ✦ QuotePilot AI')
    st.caption('COMMERCIAL INTELLIGENCE')
    page=st.radio('Workspace',['Overview','RFQ & negotiation','Inventory','Quote history','Human review','Commercial policy'],label_visibility='collapsed')
    st.divider()
    provider=st.selectbox('RFQ provider',['Google Gemini','Offline / JSON'])
    if st.button('New conversation',width='stretch'):
        st.session_state.neg_session=str(uuid4()); st.session_state.sessions.append(st.session_state.neg_session); st.rerun()
    selected=st.selectbox('Conversation',st.session_state.sessions,index=st.session_state.sessions.index(st.session_state.neg_session),format_func=lambda x:x[:8])
    if selected!=st.session_state.neg_session: st.session_state.neg_session=selected; st.rerun()
    st.caption('Demo data · INR · Stock not reserved')
session=st.session_state.neg_session
rows=history(path,session)
allrows=[r for s in st.session_state.sessions for r in history(path,s)]
def money(n): return f'₹{n/100:,.2f}'
def local(t): return datetime.fromisoformat(t).astimezone(timezone(timedelta(hours=5,minutes=30))).strftime('%d %b %Y, %I:%M %p IST')
def query(sql):
    with closing(sqlite3.connect(path)) as c: return pd.read_sql_query(sql,c)
def decision(r):
    status=r.get('status','ERROR'); result=r.get('result',{})
    if status=='APPROVED': st.success('Quotation approved · '+money(result['total_before_tax_paise']))
    elif status=='COUNTER_OFFER': st.warning('Requested terms cannot be approved. Safe alternative: '+money(result['total_before_tax_paise']))
    elif status=='HUMAN_REVIEW': st.warning('Manager review required · '+result.get('reason','Review required'))
    else: st.info(r.get('message','Please clarify your request.'))
def offer(r):
    try: public=public_quote(r)
    except (ValueError,KeyError): return
    st.markdown('### Current commercial offer')
    a,b,c=st.columns(3); a.metric('Total before tax',money(r['total_before_tax_paise'])); b.metric('Freight',money(r['freight_paise'])); c.metric('Status',r['status'].replace('_',' ').title())
    st.dataframe([{'SKU':i['sku'],'Product':i['name'],'Units':i['quantity'],'Unit price':money(i['unit_paise']),'Volume discount':f"{i['discount_bps']/100:g}%",'Amount':money(i['amount_paise'])} for i in r['items']],hide_index=True,width='stretch')
    st.markdown('#### Shipment plan')
    st.dataframe([{'SKU':i['sku'],'Warehouse':s['warehouse'],'Units':s['quantity'],'Pallets':s['pallets'],'Freight':money(s['freight_paise'])} for i in r['items'] for s in i['shipments']],hide_index=True,width='stretch')
    st.markdown('#### Payment milestones')
    for m in r['payment_milestones']: st.write(m['event']+' · '+money(m['amount_paise']))
    st.caption('Expires '+local(r['expires_at'])+' · '+r['notice'])
    a,b=st.columns(2); a.download_button('Download PDF',pdf(r),'quotation.pdf','application/pdf',width='stretch'); b.download_button('Download JSON',json.dumps(public,indent=2),'quotation.json','application/json',width='stretch')
if page=='Overview':
    st.markdown('<div class="hero"><div class="eyebrow">✦ AI-POWERED WHOLESALE OPERATIONS</div><h1>From RFQ to revenue.<br>Quote with confidence.</h1><p>Intelligent negotiation, inventory-aware fulfilment and policy-controlled pricing in one workspace.</p></div>',unsafe_allow_html=True)
    cols=st.columns(4)
    for col,label,val in zip(cols,['Processed turns','Approved turns','Counter-offers','Review requests'],[len(allrows),sum(r['status']=='APPROVED' for r in allrows),sum(r['status']=='COUNTER_OFFER' for r in allrows),sum(r['status']=='HUMAN_REVIEW' for r in allrows)]): col.metric(label,val)
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            st.subheader('Warehouse capacity'); st.bar_chart(query('SELECT warehouse, SUM(available) AS units FROM inventory GROUP BY warehouse'),x='warehouse',y='units',color='#a78bfa',height=280)
    with b:
        with st.container(border=True):
            st.subheader('Decision distribution')
            counts=pd.Series([r['status'] for r in allrows],dtype=str).value_counts().rename_axis('Decision').reset_index(name='Turns')
            if not counts.empty:
                st.bar_chart(counts,x='Decision',y='Turns',color='#8b5cf6',height=280)
            else:
                st.info('Process an RFQ to populate analytics.')
    st.subheader('Recent activity')
    for r in allrows[-5:][::-1]: decision(r)
    st.caption('Analytics count negotiation turns, not unique orders. Visible conversations are limited to this browser session.')
elif page=='RFQ & negotiation':
    st.title('RFQ & negotiation'); st.caption('Extract → Validate → Allocate → Price → Protect')
    a,b=st.columns([3,2])
    with a:
        with st.container(border=True):
            with st.container(height=480):
                if not rows: st.info('Start with a full RFQ using the example below.')
                for row in rows:
                    with st.chat_message('user'): st.text(row['buyer'])
                    with st.chat_message('assistant'): decision(row)
            full=st.checkbox('Submit a new full RFQ',value=not any('rfq' in r for r in rows))
            with st.expander('Demo RFQ examples'):
                for example in DEMO_RFQS.values(): st.code(example,language=None)
            st.caption('Sample: I need 500 units of SKU-101 delivered to Bengaluru at ₹420 per unit, with 30% advance and the balance payable within 30 days.')
            text=st.chat_input('Enter RFQ or revised offer')
            if text:
                with st.spinner('Validating commercial terms…'):
                    try:
                        if full:
                            llm=None
                            if provider=='Google Gemini' and not text.lstrip().startswith(('{','[')):
                                from langchain_google_genai import ChatGoogleGenerativeAI
                                llm=ChatGoogleGenerativeAI(model=os.getenv('GEMINI_MODEL','gemini-2.5-flash'),max_retries=0,timeout=30)
                            state=build_agent(llm,path).invoke({'text':text})
                        else:
                            previous=next((r for r in reversed(rows) if 'rfq' in r),None)
                            state=revise(previous,text,path) if previous else dict(status='CLARIFICATION',message='Submit a full RFQ first.')
                    except Exception: state=dict(status='ERROR',message='Processing unavailable. No quote issued. Try JSON or offline mode.')
                    try:
                        record(path,session,text,state)
                    except Exception:
                        st.error('Unable to save the decision. No quote issued.')
                        st.stop()
                st.rerun()
    with b:
        with st.container(border=True):
            st.subheader('Agent activity')
            for step in (rows[-1].get('trace',[]) if rows else []): st.write('✓ '+step)
            if rows and not rows[-1].get('trace'): st.caption('Latest request: '+rows[-1]['status'].replace('_',' ').title())
            if not rows: st.caption('Agent is waiting for an RFQ.')
            st.caption('Follow-up: Make it ₹419 per unit / Accept offer / Revalidate')
            if rows and rows[-1].get('rfq'):
                with st.expander('Extracted RFQ'): st.json(rows[-1]['rfq'])
    if rows: offer(rows[-1].get('result',{}))
elif page=='Inventory':
    st.title('Warehouse inventory'); st.caption('Live read of demonstration SQLite inventory')
    data=query('SELECT i.sku,p.name,i.warehouse,i.available FROM inventory i JOIN products p ON p.sku=i.sku')
    st.metric('Available units',int(data.available.sum())); st.bar_chart(data.pivot(index='sku',columns='warehouse',values='available'),color=['#7c3aed','#a78bfa','#d8b4fe'],height=300); st.dataframe(data,hide_index=True,width='stretch')
elif page=='Quote history':
    st.title('Quote history'); st.caption('Offers from conversations created in this browser session')
    for row in reversed(allrows):
        r=row.get('result',{})
        if 'quote_id' in r:
            with st.expander(r['quote_id'][:8]+' · '+r['status']+' · '+money(r['total_before_tax_paise'])):
                st.write('Issued '+local(r['issued_at'])); st.write('Expires '+local(r['expires_at'])); st.write('Destination: '+r['destination']); st.dataframe([{'SKU':i['sku'],'Units':i['quantity'],'Unit price':money(i['unit_paise']),'Amount':money(i['amount_paise'])} for i in r['items']],hide_index=True,width='stretch'); st.caption('Historical record — revalidate in negotiation before issuing a new quote.')
    if not any('quote_id' in r.get('result',{}) for r in allrows): st.info('No quotes yet.')
elif page=='Human review':
    st.title('Human review centre'); st.caption('Flagged requests · No automatic policy override')
    flagged=[r for r in allrows if r['status']=='HUMAN_REVIEW']; st.metric('Flagged turns',len(flagged))
    for r in reversed(flagged):
        with st.container(border=True): decision(r); st.text(r['buyer'])
    if not flagged: st.info('No flagged requests in this browser session.')
else:
    st.title('Commercial policy'); st.caption('Read-only demonstration guardrails')
    p=dict(query('SELECT key,value FROM policy').itertuples(index=False,name=None)); a,b,c,d=st.columns(4)
    a.metric('Minimum margin',f"{p['minimum_margin_bps']/100:g}%"); b.metric('Minimum advance',f"{p['minimum_advance_bps']/100:g}%"); c.metric('Maximum credit',f"{p['maximum_credit_days']} days"); d.metric('Quote validity',f"{p['quote_validity_hours']} hours")
    tiers=query('SELECT min_qty,discount_bps FROM pricing_tiers'); tiers['discount']=tiers.pop('discount_bps')/100; st.subheader('Volume pricing'); st.dataframe(tiers,hide_index=True,width='stretch')
    freight=query('SELECT origin,destination,pallet_paise FROM freight'); freight['INR per pallet']=freight.pop('pallet_paise')/100; st.subheader('Freight matrix'); st.dataframe(freight,hide_index=True,width='stretch')
