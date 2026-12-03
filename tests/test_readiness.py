import json, sqlite3
import pytest
from agent.parser import parse
from agent.examples import BASE, DEMO_RFQS
from agent.negotiation import revise
from agent.quote_export import public_quote
from database.seed_data import initialize
from engines.commercial import quote

@pytest.fixture
def db(tmp_path): return initialize(tmp_path/'test.db')

def run(db, text=BASE): return quote(**parse(text).model_dump(),path=db)

@pytest.mark.parametrize('qty,discount',[(99,0),(100,500),(249,500),(250,1000),(499,1000),(500,1500),(999,1500),(1000,2000)])
def test_tiers(db,qty,discount):
    r=quote([{'sku':'SKU-102','quantity':qty}],'Bengaluru',path=db)
    assert r['status']=='APPROVED' and r['items'][0]['discount_bps']==discount

@pytest.mark.parametrize('text',[BASE.replace('SKU-101','SKU-999'),BASE.replace('500 units','651 units'),BASE.replace('30%','10%'),BASE.replace('30 days','90 days')])
def test_block(db,text):
    r=run(db,text); assert r['status']=='HUMAN_REVIEW' and 'quote_id' not in r
    with pytest.raises(ValueError): public_quote(r)

@pytest.mark.parametrize('text',['{bad json','[]','{"items":[]}',BASE.replace('500 units','0 units'),BASE.replace('₹420','₹0')])
def test_bad_input(text):
    with pytest.raises(ValueError): parse(text)

def test_multiple(db):
    r=run(db,DEMO_RFQS['Multiple products (JSON)']); assert r['status']=='APPROVED' and len(r['items'])==2
    assert sum(i['amount_paise'] for i in r['items'])+r['freight_paise']==r['total_before_tax_paise']
    assert sum(m['amount_paise'] for m in r['payment_milestones'])==r['total_before_tax_paise']

def test_margin_boundary(db):
    for target in range(40000,42501,25):
        r=quote([{'sku':'SKU-101','quantity':500,'target_unit_paise':target}],'Bengaluru',path=db)
        assert r['status'] in ('APPROVED','COUNTER_OFFER')
        assert r['internal']['profit_paise']*10000>=1500*r['total_before_tax_paise']

def test_changed_stock(db):
    s=dict(rfq=parse(BASE).model_dump(),result=run(db))
    with sqlite3.connect(db) as c: c.execute('UPDATE inventory SET available=0')
    assert revise(s,'Accept offer',db)['status']=='HUMAN_REVIEW'

def test_natural(db):
    s=dict(rfq=parse(BASE).model_dump(),result=run(db))
    assert revise(s,'Could you offer ₹419 per unit?',db)['status']=='APPROVED'
    assert revise(s,'How about ₹300 per unit?',db)['status']=='COUNTER_OFFER'
