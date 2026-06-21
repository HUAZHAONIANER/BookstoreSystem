"""Generate inventory with explicit warehouse_id for each entry"""
import mysql.connector, random

conn = mysql.connector.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset='utf8mb4', autocommit=False)
cur = conn.cursor(dictionary=True)
random.seed(42)

cur.execute("SELECT warehouse_id FROM warehouses")
wids = [r['warehouse_id'] for r in cur.fetchall()]
print(f"Warehouses: {wids}")

cur.execute("SELECT isbn FROM books")
all_isbns = [r['isbn'] for r in cur.fetchall()]
print(f"Books: {len(all_isbns)}")

cur.execute("SELECT store_id FROM stores WHERE status='active'  LIMIT 1000")
store_ids = [r['store_id'] for r in cur.fetchall()]

cur.execute("SELECT COUNT(*) as c FROM inventory")
print(f"Current inventory: {cur.fetchone()['c']}")

# Each book goes to 3-5 warehouses (max possible)
rows = []
total = 0
for idx, isbn in enumerate(all_isbns):
    nw = random.randint(3, min(5, len(wids)))
    selected_wids = random.sample(wids, nw)
    for wid in selected_wids:
        sid = random.choice(store_ids) if store_ids else 1
        qty = random.randint(1, 500)
        lt = random.randint(5, 30)
        rows.append((wid, sid, isbn, qty, lt))
    if len(rows) >= 5000:
        cur.executemany(
            "INSERT IGNORE INTO inventory (warehouse_id, store_id, isbn, quantity, low_stock_threshold) VALUES (%s,%s,%s,%s,%s)",
            rows)
        conn.commit()
        total += len(rows)
        if (idx+1) % 10000 == 0:
            print(f"   {total} rows (book {idx+1}/{len(all_isbns)})")
        rows = []

if rows:
    cur.executemany(
        "INSERT IGNORE INTO inventory (warehouse_id, store_id, isbn, quantity, low_stock_threshold) VALUES (%s,%s,%s,%s,%s)",
        rows)
    conn.commit()
    total += len(rows)

cur.execute("SELECT COUNT(*) as c FROM inventory")
print(f"Total inventory: {cur.fetchone()['c']} rows")
conn.close()
