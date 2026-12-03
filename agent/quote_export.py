from datetime import datetime, timezone
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from xml.sax.saxutils import escape

def public_quote(r):
    if r.get('status') not in ('APPROVED','COUNTER_OFFER') or datetime.fromisoformat(r['expires_at'])<=datetime.now(timezone.utc):
        raise ValueError('No valid offer to export')
    return {k:v for k,v in r.items() if k!='internal'}

def pdf(r):
    r=public_quote(r); out=BytesIO(); styles=getSampleStyleSheet(); story=[]
    def p(t,style='Normal'): story.append(Paragraph(escape(str(t)),styles[style])); story.append(Spacer(1,8))
    def money(n): return f'INR {n//100:,}.{n%100:02d}'
    def table(rows,widths):
        t=Table(rows,colWidths=widths,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('BOTTOMPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.whitesmoke,colors.white])])); story.append(t); story.append(Spacer(1,12))
    p('QuotePilot AI','Title'); p('Commercial quotation | '+r['status'],'Heading2'); p('Reference: '+r['quote_id']); p('Destination: '+r['destination']); p('Issued (UTC): '+r['issued_at']); p('Expires (UTC): '+r['expires_at'])
    table([['SKU','Quantity','Unit price','Amount']]+[[i['sku'],i['quantity'],money(i['unit_paise']),money(i['amount_paise'])] for i in r['items']],[100,70,135,145])
    p('Shipment allocation','Heading2')
    table([['SKU','Warehouse','Units','Pallets','Freight']]+[[i['sku'],s['warehouse'],s['quantity'],s['pallets'],money(s['freight_paise'])] for i in r['items'] for s in i['shipments']],[75,105,55,55,160])
    p('Product subtotal: '+money(r['subtotal_paise'])); p('Freight: '+money(r['freight_paise'])); p('Total before tax: '+money(r['total_before_tax_paise']),'Heading2'); p('Payment milestones','Heading2')
    for m in r['payment_milestones']: p(m['event']+': '+money(m['amount_paise']))
    p(r['notice']); SimpleDocTemplate(out).build(story); return out.getvalue()
