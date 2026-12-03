import sqlite3
from pathlib import Path
DB = Path(__file__).resolve().parent / 'quotepilot.db'
def initialize(path=DB):
    with sqlite3.connect(path) as c:
        c.executescript('''
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY, name TEXT NOT NULL, cost_paise INTEGER CHECK(cost_paise>0), list_paise INTEGER CHECK(list_paise>0), units_per_pallet INTEGER CHECK(units_per_pallet>0));
        CREATE TABLE IF NOT EXISTS inventory(sku TEXT REFERENCES products(sku), warehouse TEXT, available INTEGER CHECK(available>=0), PRIMARY KEY(sku,warehouse));
        CREATE TABLE IF NOT EXISTS pricing_tiers(min_qty INTEGER PRIMARY KEY, discount_bps INTEGER CHECK(discount_bps BETWEEN 0 AND 10000));
        CREATE TABLE IF NOT EXISTS freight(origin TEXT, destination TEXT, pallet_paise INTEGER CHECK(pallet_paise>=0), PRIMARY KEY(origin,destination));
        CREATE TABLE IF NOT EXISTS policy(key TEXT PRIMARY KEY, value INTEGER NOT NULL);
        ''')
        c.executemany('INSERT OR IGNORE INTO products VALUES(?,?,?,?,?)', [('SKU-101','Industrial storage box',35000,50000,100),('SKU-102','Packaging carton',6000,10000,200),('SKU-103','Safety gloves pack',12000,20000,150)])
        c.executemany('INSERT OR IGNORE INTO inventory VALUES(?,?,?)', [(s,w,q) for s,qs in [('SKU-101',[300,250,100]),('SKU-102',[800,600,400]),('SKU-103',[200,350,150])] for w,q in zip(['Bengaluru','Chennai','Hyderabad'],qs)])
        c.executemany('INSERT OR IGNORE INTO pricing_tiers VALUES(?,?)',[(1,0),(100,500),(250,1000),(500,1500),(1000,2000)])
        cities=['Bengaluru','Chennai','Hyderabad']
        rates=[[800,1800,2000],[1800,800,2200],[2000,2200,800]]
        c.executemany('INSERT OR IGNORE INTO freight VALUES(?,?,?)',[(a,b,rates[i][j]*100) for i,a in enumerate(cities) for j,b in enumerate(cities)])
        c.executemany('INSERT OR IGNORE INTO policy VALUES(?,?)',[('minimum_margin_bps',1500),('minimum_advance_bps',3000),('maximum_credit_days',30),('annual_credit_cost_bps',1200),('quote_validity_hours',48)])
    return path
if __name__=='__main__':
    print('Database ready:',initialize())
