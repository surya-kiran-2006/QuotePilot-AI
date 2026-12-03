"""Session-scoped negotiation; all offers are recalculated by the commercial engine."""
import json, re, sqlite3
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4
from agent.parser import RFQ
from engines.commercial import quote


def history(path, session):
    with closing(sqlite3.connect(path)) as c:
        c.execute('CREATE TABLE IF NOT EXISTS negotiation_log (id INTEGER PRIMARY KEY, session TEXT, created TEXT, buyer TEXT, state TEXT)')
        return [dict(buyer=b, **json.loads(s)) for b,s in c.execute('SELECT buyer,state FROM negotiation_log WHERE session=? ORDER BY id',(session,))]


def record(path, session, buyer, state):
    history(path,session)
    with sqlite3.connect(path) as c:
        c.execute('INSERT INTO negotiation_log(session,created,buyer,state) VALUES(?,?,?,?)',(session,datetime.now(timezone.utc).isoformat(),buyer,json.dumps(state)))
    return state


def revise(previous, text, path):
    """Restricted explicit commands avoid ambiguous or invented concessions."""
    rfq=RFQ.model_validate(previous['rfq']).model_dump()
    old=previous.get('result',{})
    def stop(message):
        return dict(status='CLARIFICATION',message=message,rfq=rfq)
    t=text.strip()
    if len(t)>12000:
        return stop("Message too long.")
    if t.lower() in ('accept offer','revalidate'):
        if old.get('status') not in ('APPROVED','COUNTER_OFFER'):
            return stop('No active offer. Submit a revised price or a new RFQ.')
        if datetime.fromisoformat(old['expires_at'])<=datetime.now(timezone.utc) and t.lower()=='accept offer':
            return stop('Offer expired. Use revalidate before accepting.')
        for item,line in zip(rfq['items'],old['items']):
            item['target_unit_paise']=line['unit_paise']
    else:
        match=re.fullmatch(r'(?:make it |offer |can you do |could you do |can you offer |could you offer |how about |what about |reduce (?:the price )?to |my budget is )?(?:₹|Rs\.?\s*|INR\s*)?(\d+(?:\.\d{1,2})?)(?: per unit)?[? .]*',t,re.I)
        if not match or len(rfq['items'])!=1:
            return stop('For one SKU, enter Make it ₹415 per unit. For multiple SKUs or changed terms, submit a new full RFQ.')
        rfq['items'][0]['target_unit_paise']=int(Decimal(match[1])*100)
    try:
        rfq=RFQ.model_validate(rfq).model_dump()
        result=quote(**rfq,path=path)
        if t.lower() not in ('accept offer','revalidate') and result['status']=='COUNTER_OFFER' and old.get('status') in ('APPROVED','COUNTER_OFFER') and datetime.fromisoformat(old['expires_at'])>datetime.now(timezone.utc):
            from copy import deepcopy
            candidate=deepcopy(rfq)
            for item,line in zip(candidate['items'],old['items']):
                item['target_unit_paise']=line['unit_paise']
            prior=quote(**candidate,path=path)
            if prior['status']=='APPROVED' and all(prior[k]==old[k] for k in ('items','destination','freight_paise','payment_milestones','total_before_tax_paise')):
                prior['status']='COUNTER_OFFER'; prior['approved']=False
                result=prior
        if t.lower()=='accept offer' and result['status']=='APPROVED':
            keys=('items','destination','freight_paise','payment_milestones','total_before_tax_paise')
            if any(old[k]!=result[k] for k in keys):
                result['status']='COUNTER_OFFER'; result['approved']=False
        return dict(status=result['status'],rfq=rfq,result=result,trace=['Revalidated RFQ','Commercial policy enforced'])
    except Exception:
        return dict(status='ERROR',message='Unable to revalidate. No quote issued.',rfq=rfq)
