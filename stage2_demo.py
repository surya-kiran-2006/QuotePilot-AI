import streamlit as st
from decimal import Decimal, InvalidOperation
from database.seed_data import initialize
from engines.commercial import quote
st.set_page_config(page_title='QuotePilot | Commercial Engine',layout='wide')
st.title('QuotePilot AI — Commercial Engine')
st.caption('Stage 2 • Synthetic data • Internal sales workspace')
path=initialize()
with st.form('rfq'):
    sku=st.selectbox('SKU',['SKU-101','SKU-102','SKU-103'])
    qty=st.number_input('Quantity',min_value=1,value=500,step=1)
    dest=st.selectbox('Delivery destination',['Bengaluru','Chennai','Hyderabad'])
    target=st.text_input('Target unit price (INR; blank for tier price)','420')
    advance=st.number_input('Advance (%)',min_value=0,max_value=100,value=30)
    days=st.number_input('Credit days',min_value=0,value=30)
    submitted=st.form_submit_button('Calculate quote')
if submitted:
    try:
        d=Decimal(target)*100 if target.strip() else None
        if d is not None and (not d.is_finite() or d!=d.to_integral_value()): raise ValueError()
        r=quote([dict(sku=sku,quantity=qty,target_unit_paise=int(d) if d is not None else None)],dest,advance*100,days,path)
    except (ValueError,InvalidOperation,OverflowError):
        st.error('Enter a valid price with at most two decimal places.'); st.stop()
    if r['status']=='HUMAN_REVIEW': st.error(r['reason'])
    else:
        if r['approved']:
            st.success("Approved")
        else:
            st.warning("Safe counter-offer — buyer acceptance required")
        a,b,c=st.columns(3)
        a.metric('Total before tax',f"INR {r['total_before_tax_paise']/100:,.2f}")
        b.metric('Margin',f"{r['internal']['margin_bps']/100:.2f}%")
        c.metric('Freight',f"INR {r['freight_paise']/100:,.2f}")
        st.dataframe(r['items'][0]['shipments'])
    st.json(r)
