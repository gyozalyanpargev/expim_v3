import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / 'expim.db'


@contextmanager
def connect(path=DB):
    c = sqlite3.connect(str(path))
    try:
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        with c:  # commit или rollback
            yield c
    finally:
        c.close()


def seed_spec(c):
    c.executemany('INSERT INTO products VALUES(?,?)', [('A', 'Товар А'), ('B', 'Товар Б')])
    c.executemany(
        'INSERT INTO receipts(day,product,qty,cost) VALUES(?,?,?,?)',
        [('2026-12-01', 'A', 1, 800), ('2026-12-03', 'A', 3, 1000), ('2026-12-04', 'B', 5, 600)],
    )
    c.executemany(
        'INSERT INTO sales(day,market,product,qty,price,commission,logistics,ads) VALUES(?,?,?,?,?,?,?,?)',
        [
            ('2026-12-05', 'Ozon', 'A', 2, 1500, 300, 100, 150),
            ('2026-12-06', 'WB', 'A', 1, 1500, 150, 50, 100),
            ('2026-12-07', 'Ozon', 'B', 2, 1200, 240, 120, 80),
        ],
    )


def setup(path=DB):
    with connect(path) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS marketplace_ids(market TEXT,external_id TEXT,product_id TEXT REFERENCES products(id),PRIMARY KEY(market,external_id));
        CREATE TABLE IF NOT EXISTS receipts(id INTEGER PRIMARY KEY,day TEXT,product TEXT REFERENCES products(id),qty INTEGER CHECK(qty>0),cost INTEGER CHECK(cost>=0));
        CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,day TEXT,market TEXT,product TEXT REFERENCES products(id),qty INTEGER CHECK(qty>0),price INTEGER CHECK(price>=0),commission INTEGER DEFAULT 0,logistics INTEGER DEFAULT 0,ads INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS ix_receipts ON receipts(product,day);
        CREATE INDEX IF NOT EXISTS ix_sales ON sales(product,day);
        """)
        if not c.execute('SELECT 1 FROM products LIMIT 1').fetchone():
            seed_spec(c)


def reset_spec(c):
    with c:
        c.execute('DELETE FROM sales')
        c.execute('DELETE FROM receipts')
        c.execute('DELETE FROM marketplace_ids')
        c.execute('DELETE FROM products')
        seed_spec(c)


def report(c, start='', end='9999'):
    events = [(r['day'], 0, r['id'], dict(r)) for r in c.execute('SELECT * FROM receipts')] + [
        (r['day'], 1, r['id'], dict(r)) for r in c.execute('SELECT * FROM sales')
    ]
    events.sort(key=lambda x: x[:3])
    lots = {}
    sales = []
    for day, kind, ident, r in events:
        p = r['product']
        lots.setdefault(p, [])
        if kind == 0:
            lots[p].append([r['id'], r['qty'], r['cost']])
            continue
        needed = r['qty']
        cogs = 0
        breakdown = []
        if sum(l[1] for l in lots[p]) < needed:
            raise ValueError('Недостаточные остатки: ' + p + ' ' + day)
        for lot in lots[p]:
            n = min(needed, lot[1])
            lot[1] -= n
            needed -= n
            cogs += n * lot[2]
            if n:
                breakdown.append({'receipt': lot[0], 'qty': n, 'cost': lot[2]})
            if not needed:
                break
        rev = r['qty'] * r['price']
        expenses = r['commission'] + r['logistics'] + r['ads']
        stock_after = sum(l[1] for l in lots[p])
        sales.append(
            {
                **r,
                'revenue': rev,
                'cogs': cogs,
                'expenses': expenses,
                'profit': rev - cogs - expenses,
                'fifo': breakdown,
                'stock_after': stock_after,
            }
        )
    selected = [s for s in sales if start <= s['day'] <= end]
    totals = {k: sum(s[k] for s in selected) for k in ('revenue', 'cogs', 'expenses', 'profit')}
    totals['margin'] = round(100 * totals['profit'] / totals['revenue'], 2) if totals['revenue'] else 0
    stocks = [{'product': p, 'qty': sum(l[1] for l in ll), 'value': sum(l[1] * l[2] for l in ll)} for p, ll in lots.items()]
    groups = {}
    for key in ('market', 'product'):
        g = {}
        for s in selected:
            a = g.setdefault(s[key], {'revenue': 0, 'cogs': 0, 'expenses': 0, 'profit': 0})
            for k in a:
                a[k] += s[k]
        groups[key] = g
    return {
        'totals': totals,
        'inventory': stocks,
        'sales': selected,
        'groups': groups,
        'receipts': [dict(x) for x in c.execute('SELECT * FROM receipts ORDER BY day,id')],
        'products': [dict(x) for x in c.execute('SELECT * FROM products')],
    }


def add(c, kind, values):
    table = 'receipts' if kind == 'receipt' else 'sales'
    cols = ('day', 'product', 'qty', 'cost') if kind == 'receipt' else (
        'day', 'market', 'product', 'qty', 'price', 'commission', 'logistics', 'ads'
    )
    vals = [values[k] for k in cols]
    with c:
        cur = c.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' for _ in cols)})", vals)
        try:
            report(c)
        except ValueError:
            c.execute(f'DELETE FROM {table} WHERE id=?', (cur.lastrowid,))
            raise
    return cur.lastrowid
