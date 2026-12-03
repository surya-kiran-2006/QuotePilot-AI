from datetime import datetime, timedelta, timezone
from contextlib import closing
from uuid import uuid4
import sqlite3
from database.seed_data import DB


def ceildiv(a,b):
    return -(-a//b)


def quote(items, destination, advance_bps=3000, credit_days=30, path=DB):
    """All money is integer paise; targets are per unit, excluding freight/tax."""
    def blocked(reason):
        return {'status':'HUMAN_REVIEW','reason':reason,'approved':False}
    if not isinstance(items,list) or not items or len(items)>100:
        return blocked('Provide 1–100 item lines')
    if not isinstance(destination,str) or not destination.strip():
        return blocked('Missing destination')
    if type(advance_bps) is not int or type(credit_days) is not int:
        return blocked('Invalid payment terms')
    with closing(sqlite3.connect(path)) as c:
        c.row_factory=sqlite3.Row
        c.execute('BEGIN')
        p=dict(c.execute('SELECT key,value FROM policy').fetchall())
        m=p['minimum_margin_bps']; rate=p['annual_credit_cost_bps']
        if not (0<=m<10000 and 0<=rate<=10000 and 0<=p['minimum_advance_bps']<=10000 and p['maximum_credit_days']>=0 and p['quote_validity_hours']>0):
            return blocked('Invalid commercial policy')
        if not p['minimum_advance_bps']<=advance_bps<=10000 or not 0<=credit_days<=p['maximum_credit_days']:
            return blocked('Payment terms outside policy')
        dest=c.execute('SELECT DISTINCT destination FROM freight WHERE lower(destination)=lower(?)',(destination.strip(),)).fetchone()
        if not dest: return blocked('Unsupported delivery zone')
        destination=dest[0]
        lines=[]; seen=set(); freight=cost=0
        for item in items:
            if not isinstance(item,dict): return blocked('Invalid item')
            sku=item.get('sku'); qty=item.get('quantity'); target=item.get('target_unit_paise')
            if not isinstance(sku,str) or type(qty) is not int or not 0<qty<=1000000 or (target is not None and (type(target) is not int or not 0<target<=1000000000)):
                return blocked('Invalid SKU, quantity or target')
            sku=sku.strip().upper()
            if sku in seen: return blocked('Combine duplicate SKU lines')
            seen.add(sku)
            product=c.execute('SELECT * FROM products WHERE sku=?',(sku,)).fetchone()
            if not product: return blocked('Unknown SKU: '+sku)
            stock=c.execute('SELECT i.warehouse,i.available,f.pallet_paise FROM inventory i JOIN freight f ON f.origin=i.warehouse WHERE i.sku=? AND f.destination=? AND i.available>0 ORDER BY f.pallet_paise,i.warehouse',(sku,destination)).fetchall()
            if sum(r['available'] for r in stock)<qty: return blocked('Insufficient routable stock: '+sku)
            # Prefer a single feasible warehouse; otherwise allocate cheapest routes first.
            single=[r for r in stock if r['available']>=qty]
            remaining=qty; shipments=[]; line_freight=0
            for r in (single[:1] if single else stock):
                n=min(remaining,r['available']); pallets=ceildiv(n,product['units_per_pallet']); charge=pallets*r['pallet_paise']
                shipments.append(dict(warehouse=r['warehouse'],quantity=n,pallets=pallets,freight_paise=charge))
                line_freight+=charge; remaining-=n
                if not remaining: break
            tier=c.execute('SELECT discount_bps FROM pricing_tiers WHERE min_qty<=? ORDER BY min_qty DESC LIMIT 1',(qty,)).fetchone()
            if not tier: return blocked('Missing pricing tier')
            unit=ceildiv(product['list_paise']*(10000-tier[0]),10000)
            if unit<=0: return blocked('Invalid tier price')
            offered=min(unit,target) if target is not None else unit
            lines.append(dict(sku=sku,name=product['name'],quantity=qty,list_unit_paise=product['list_paise'],discount_bps=tier[0],tier_unit_paise=unit,unit_paise=offered,shipments=shipments))
            freight+=line_freight; cost+=qty*product['cost_paise']
        # Credit financing is charged on deferred pre-tax invoice revenue.
        def totals():
            revenue=sum(l['quantity']*l['unit_paise'] for l in lines)+freight
            advance=revenue*advance_bps//10000
            finance=ceildiv((revenue-advance)*rate*credit_days,10000*365)
            profit=revenue-cost-freight-finance
            return revenue,advance,finance,profit
        def safe():
            revenue,_,_,profit=totals()
            return revenue>0 and profit*10000>=revenue*m
        status='APPROVED'
        if not safe():
            # Counter at published tier prices only; never authorize an unsafe target.
            for l in lines: l['unit_paise']=l['tier_unit_paise']
            if not safe(): return blocked('Even published tier prices fail minimum margin')
            status='COUNTER_OFFER'
        revenue,advance,finance,profit=totals()
        for l in lines: l['amount_paise']=l['quantity']*l['unit_paise']
        now=datetime.now(timezone.utc)
        return dict(status=status,approved=status=='APPROVED',quote_id=str(uuid4()),destination=destination,items=lines,freight_paise=freight,subtotal_paise=revenue-freight,total_before_tax_paise=revenue,payment_milestones=[dict(event='Order confirmation',amount_paise=advance),dict(event=f'{credit_days} days after delivery',amount_paise=revenue-advance)],issued_at=now.isoformat(),expires_at=(now+timedelta(hours=p['quote_validity_hours'])).isoformat(),internal=dict(procurement_paise=cost,finance_paise=finance,profit_paise=profit,margin_bps=profit*10000//revenue),notice='Indicative quote; stock not reserved; taxes excluded; counter-offer requires buyer acceptance.')
