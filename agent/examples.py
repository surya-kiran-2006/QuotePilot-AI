BASE = 'I need 500 units of SKU-101 delivered to Bengaluru at ₹420 per unit, with 30% advance and the balance payable within 30 days.'
DEMO_RFQS = {
    'Split shipment': BASE,
    'Unsafe target': BASE.replace('₹420','₹300'),
    'Payment escalation': BASE.replace('30%','10%').replace('30 days','90 days'),
    'Insufficient stock': BASE.replace('500 units','700 units'),
    'Multiple products (JSON)': '{"items":[{"sku":"SKU-102","quantity":100},{"sku":"SKU-103","quantity":100}],"destination":"Bengaluru","advance_bps":3000,"credit_days":30}'
}
