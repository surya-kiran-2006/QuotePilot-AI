import sqlite3
from database.seed_data import initialize

def test_seed(tmp_path):
    p=tmp_path/'test.db'
    initialize(p); initialize(p)
    with sqlite3.connect(p) as c:
        assert c.execute('SELECT COUNT(*) FROM products').fetchone()[0]==3
        assert c.execute("SELECT SUM(available) FROM inventory WHERE sku='SKU-101'").fetchone()[0]==650
        assert c.execute('SELECT COUNT(*) FROM freight').fetchone()[0]==9
        assert c.execute("SELECT value FROM policy WHERE key='minimum_margin_bps'").fetchone()[0]==1500
