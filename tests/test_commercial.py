import pytest
from database.seed_data import initialize
from engines.commercial import quote

@pytest.fixture
def db(tmp_path): return initialize(tmp_path/'test.db')

def run(db,qty=500,target=42000,**kw):
    return quote([dict(sku='SKU-101',quantity=qty,target_unit_paise=target)],'Bengaluru',path=db,**kw)

def test_split(db):
    r=run(db); assert r['status']=='APPROVED'; assert r['freight_paise']==600000
    assert [s['quantity'] for s in r['items'][0]['shipments']]==[300,200]
    assert r['internal']['margin_bps']>=1500
    assert sum(p['amount_paise'] for p in r['payment_milestones'])==r['total_before_tax_paise']

def test_counter(db):
    r=run(db,target=30000); assert r['status']=='COUNTER_OFFER' and not r['approved']; assert r['internal']['margin_bps']>=1500

@pytest.mark.parametrize('qty,target',[(651,42000),(-1,42000),(500,-1),(True,42000)])
def test_invalid(db,qty,target): assert run(db,qty,target)['status']=='HUMAN_REVIEW'

def test_credit(db): assert run(db,credit_days=90)['status']=='HUMAN_REVIEW'

def test_duplicate(db):
    item=dict(sku='SKU-101',quantity=400)
    assert quote([item,item],'Bengaluru',path=db)['status']=='HUMAN_REVIEW'

def test_unsafe_tier(db):
    import sqlite3
    with sqlite3.connect(db) as c: c.execute("UPDATE products SET cost_paise=49000 WHERE sku='SKU-101'")
    assert run(db)['status']=='HUMAN_REVIEW'
