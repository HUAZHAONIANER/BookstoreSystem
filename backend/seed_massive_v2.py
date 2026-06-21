# -*- coding: utf-8 -*-
"""Massive seed data for bookstore system - reads names from DB"""
import mysql.connector, random, csv
from datetime import datetime, timedelta
from collections import defaultdict

DB_CONFIG = dict(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset='utf8mb4', autocommit=False, allow_local_infile=True)
BATCH_SIZE = 500
random.seed(42)

SURNAMES = list("王李张刘陈杨赵黄周吴徐孙胡朱高林何郭马罗郑梁宋谢唐韩曹许邓萧冯曾程蔡彭潘袁于董余苏叶吕魏蒋田杜丁沈姜方万卢")
GIVENS = list("明华强伟芳敏静丽涛军勇杰峰平辉玲建国志强文博晓东海燕雪梅永刚秀英昊天宇轩子涵雨泽")
STREETS = ["中山路","人民路","解放路","建设路","文化路","长江路","黄河路","和平街","长安街","南京路","光明路","朝阳路","复兴路","幸福路","团结路"]
SPREFIX = ["书香阁","新华书店","博库书城","文轩书城","万卷书屋","求知书店","翰林书苑","墨香书坊","典籍阁","阅微书店","三味书屋","钟书阁","西西弗","方所","诚品"]

def daterand(s, e):
    d = (e - s).days
    return s + timedelta(days=random.randint(0, max(d, 1)), hours=random.randint(0, 23), minutes=random.randint(0, 59))

def bulk_insert(cur, table, cols, rows):
    if not rows: return 0
    ph = ",".join(["%s"] * len(cols))
    cs = ",".join(cols)
    sql = f"INSERT IGNORE INTO {table} ({cs}) VALUES ({ph})"
    t = 0
    for i in range(0, len(rows), BATCH_SIZE):
        chunk = rows[i:i+BATCH_SIZE]
        cur.executemany(sql, chunk)
        t += len(chunk)
    return t

print("Connecting...")
conn = mysql.connector.connect(**DB_CONFIG)
cur = conn.cursor(dictionary=True)
cur.execute("SELECT area_id, area_name, area_code FROM areas")
areas = {r["area_id"]:r for r in cur.fetchall()}
print(f"Areas: {len(areas)}")

cur.execute("SELECT province_id, province_name, province_code, area_id FROM provinces")
provinces = {r["province_id"]:r for r in cur.fetchall()}
prov_list = list(provinces.values())
print(f"Provinces: {len(provinces)}")

cur.execute("SELECT city_id, city_name, city_code, province_id FROM cities")
cities = {r["city_id"]:r for r in cur.fetchall()}
print(f"Cities: {len(cities)}")

cur.execute("SELECT store_id, store_name, store_code, city_id, max_capacity, status FROM stores")
stores = {r["store_id"]:r for r in cur.fetchall()}
store_list = list(stores.values())
print(f"Stores: {len(stores)}")

cur.execute("SELECT isbn, book_name, author, price FROM books")
books = {r["isbn"]:r for r in cur.fetchall()}
book_isbns = list(books.keys())
print(f"Books: {len(books)}")

cur.execute("SELECT supplier_id FROM suppliers")
sids = [r["supplier_id"] for r in cur.fetchall()]
cur.execute("SELECT warehouse_id FROM warehouses")
wids = [r["warehouse_id"] for r in cur.fetchall()]
cur.execute("SELECT publisher_id, publisher_name FROM publishers")
pub_map = {r["publisher_id"]:r["publisher_name"] for r in cur.fetchall()}
cur.execute("SELECT category_id, category_name FROM book_categories")
cat_map = {r["category_id"]:r["category_name"] for r in cur.fetchall()}

# ===== STEP 1: Import all books from CSV =====
print("\n[1/7] Importing books from CSV...")
brows = []
seen = set(books.keys())
pub_n2id = {v:k for k,v in pub_map.items()}
cat_n2id = {v:k for k,v in cat_map.items()}
csv.field_size_limit(1000000)
with open("books_data.csv","r",encoding="utf-8") as f:
    rd = csv.DictReader(f)
    for row in rd:
        isbn = row["isbn"].strip()
        if isbn in seen: continue
        seen.add(isbn)
        pn = row["publisher_name"].strip()
        cn = row["category_name"].strip()
        if pn not in pub_n2id:
            cur.execute("INSERT INTO publishers (publisher_name) VALUES (%s)",(pn,))
            pid = cur.lastrowid; pub_n2id[pn]=pid; pub_map[pid]=pn
        else: pid = pub_n2id[pn]
        if cn not in cat_n2id:
            cur.execute("INSERT INTO book_categories (category_name) VALUES (%s)",(cn,))
            cid = cur.lastrowid; cat_n2id[cn]=cid; cat_map[cid]=cn
        else: cid = cat_n2id[cn]
        try: price = float(row["price"])
        except: price = round(random.uniform(10,200),2)
        try: stock = int(row.get("current_stock",0))
        except: stock = random.randint(100,5000)
        brows.append((isbn, row["book_name"].strip()[:200], row["author"].strip()[:100], pid, cid, price, stock, stock))
        if len(brows) >= 1000:
            cur.executemany(
                "INSERT IGNORE INTO books (isbn,book_name,author,publisher_id,category_id,price,total_stock,current_stock) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                brows)
            conn.commit(); brows=[]
if brows:
    cur.executemany(
        "INSERT IGNORE INTO books (isbn,book_name,author,publisher_id,category_id,price,total_stock,current_stock) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        brows)
    conn.commit()
conn.commit()

cur.execute("SELECT isbn, book_name, author, price FROM books")
books = {r["isbn"]:r for r in cur.fetchall()}
book_isbns = list(books.keys())
print(f"   Books: {len(books)}")

# ===== STEP 2: Expand cities =====
print("\n[2/7] Expanding cities...")
ecity = set((c["province_id"],c["city_name"]) for c in cities.values())
suffixes = [chr(0x57CE)+chr(0x533A), chr(0x65B0)+chr(0x533A), chr(0x4E2D)+chr(0x5FC3)+chr(0x533A),
            chr(0x7ECF)+chr(0x6D4E)+chr(0x533A), chr(0x9AD8)+chr(0x65B0)+chr(0x533A),
            chr(0x5F00)+chr(0x53D1)+chr(0x533A), chr(0x6EE8)+chr(0x6D77)+chr(0x533A),
            chr(0x6EE8)+chr(0x6C5F)+chr(0x533A), chr(0x79D1)+chr(0x6280)+chr(0x57CE),
            chr(0x751F)+chr(0x6001)+chr(0x57CE)]
crow = []
for pid, p in provinces.items():
    pn = p["province_name"]
    nc = random.randint(5, 9)
    for i in range(nc):
        cn = pn + suffixes[i % len(suffixes)]
        if (pid, cn) not in ecity:
            crow.append((cn, f"CT{10000+len(crow):05d}", pid))
            ecity.add((pid, cn))
if crow:
    bulk_insert(cur, "cities", ["city_name","city_code","province_id"], crow)
conn.commit()

cur.execute("SELECT city_id, city_name, city_code, province_id FROM cities")
cities = {r["city_id"]:r for r in cur.fetchall()}
city_list = list(cities.values())
print(f"   Cities: {len(cities)}")

# ===== STEP 3: Expand stores =====
print("\n[3/7] Expanding stores...")
estore = set(s["store_name"] for s in stores.values())
srows = []
for cid, city in cities.items():
    nc = random.randint(5, 20)
    for _ in range(nc):
        pf = random.choice(SPREFIX)
        st = random.choice(STREETS)
        n = random.randint(1, 500)
        sn = f"{pf}{st}{n}" + chr(0x53F7) + chr(0x5E97)
        if sn in estore:
            sn = f"{pf}{st}{n}" + chr(0x53F7) + chr(0x5E97) + f"({random.randint(100,999)})"
        estore.add(sn)
        addr = f"{st}{random.randint(1,500)}" + chr(0x53F7)
        ph = f"1{random.randint(30,99):02d}{random.randint(10000000,99999999)}"
        cap = random.randint(5000, 100000)
        sts = "active" if random.random() < 0.92 else "inactive"
        scode = f"ST{len(stores)+len(srows)+1:05d}"
        srows.append((sn, scode, cid, addr, ph, cap, sts))
if srows:
    bulk_insert(cur, "stores", ["store_name","store_code","city_id","address","phone","max_capacity","status"], srows)
conn.commit()

cur.execute("SELECT store_id, store_name, store_code, city_id, max_capacity, status FROM stores")
stores = {r["store_id"]:r for r in cur.fetchall()}
store_list = list(stores.values())
astores = [s for s in store_list if s["status"] == "active"]
print(f"   Stores: {len(stores)}, active: {len(astores)}")

# Build mappings for region distribution
csto = defaultdict(list)
for s in store_list: csto[s["city_id"]].append(s["store_id"])
pcty = defaultdict(list)
for c in city_list: pcty[c["province_id"]].append(c["city_id"])
aprv = defaultdict(list)
for p in prov_list: aprv[p["area_id"]].append(p["province_id"])

# ===== STEP 4: Expand members =====
print("\n[4/7] Expanding members (50K)...")
mrows = []
levels = ["bronze","silver","gold"]; lw = [0.65, 0.28, 0.07]
for i in range(50000):
    name = random.choice(SURNAMES) + random.choice(GIVENS)
    if random.random() < 0.3: name += random.choice(GIVENS)
    ph = f"1{random.randint(30,99):02d}{random.randint(10000000,99999999)}"
    em = f"m{100000+i}@books.com" if random.random() < 0.7 else None
    lv = random.choices(levels, weights=lw)[0]
    sp = round(random.uniform(0,5000),2) if lv=="bronze" else round(random.uniform(1000,10000),2) if lv=="silver" else round(random.uniform(5000,50000),2)
    rd = daterand(datetime(2022,1,1), datetime(2026,6,1))
    mrows.append((name, ph, em, lv, sp, int(sp), rd.strftime("%Y-%m-%d")))
    if len(mrows) >= BATCH_SIZE:
        bulk_insert(cur, "members", ["member_name","phone","email","membership_level","total_spent","points","registration_date"], mrows)
        conn.commit(); mrows = []
if mrows:
    bulk_insert(cur, "members", ["member_name","phone","email","membership_level","total_spent","points","registration_date"], mrows)
    conn.commit()
cur.execute("SELECT COUNT(*) as c FROM members")
print(f"   Members: {cur.fetchone()['c']}")

cur.execute("SELECT member_id FROM members")
all_mids = [r["member_id"] for r in cur.fetchall()]

cur.execute("SELECT store_id, isbn, quantity FROM inventory WHERE quantity > 0")
ilookup = defaultdict(dict)
for r in cur.fetchall(): ilookup[r["store_id"]][r["isbn"]] = r["quantity"]
print(f"   Inventory lookup: {sum(len(v) for v in ilookup.values())} entries")
book_price = {isbn:float(b["price"]) for isbn,b in books.items()}

# ===== STEP 5: Sales orders (200K) =====
print("\n[5/7] Generating sales orders (200K)...")
pay_m = ["cash","credit_card","mobile_pay"]; pw = [0.15, 0.25, 0.60]
sales_rows = []; dt_rows = []; ts = 0; td = 0; sic = 10000000

for bi in range(400):
    for _ in range(500):
        sic += 1; sid = f"S{sic:012d}"
        store = random.choice(astores); stid = store["store_id"]
        mid = random.choice(all_mids) if random.random() < 0.7 else None
        pm = random.choices(pay_m, weights=pw)[0]
        sdate = daterand(datetime(2023,1,1), datetime(2026,6,20))
        ni = random.choices([1,2,3,4,5,6,7,8], weights=[40,25,15,10,5,3,1,1])[0]
        si = ilookup.get(stid, {})
        avail = [k for k,v in si.items() if v > 0]
        if len(avail) < ni: avail = book_isbns[:1000]
        items = random.sample(avail, min(ni, len(avail)))
        total = 0.0
        for isbn in items:
            qty = random.randint(1, 3)
            pr = book_price.get(isbn, round(random.uniform(20,150),2))
            sub = round(pr * qty, 2); total += sub
            dt_rows.append((sid, isbn, qty, pr, sub))
        total = round(total, 2)
        operator = random.choice(["cashier_001","cashier_002","cashier_003","system","admin"])
        sales_rows.append((sid, mid, total, pm, sdate.strftime("%Y-%m-%d %H:%M:%S"), operator, stid, ""))
    bulk_insert(cur, "sales_orders", ["sales_id","member_id","total_amount","payment_method","sales_date","operator_id","store_id","notes"], sales_rows)
    bulk_insert(cur, "sales_details", ["sales_id","isbn","quantity","unit_price","subtotal"], dt_rows)
    conn.commit()
    ts += len(sales_rows); td += len(dt_rows)
    sales_rows = []; dt_rows = []
    if (bi+1) % 50 == 0: print(f"   Sales: {ts} orders, {td} details")
print(f"   Sales Orders: {ts}, Sales Details: {td}")

# ===== STEP 6: Purchase orders (20K) =====
print("\n[6/7] Generating purchase orders (20K)...")
ps_rows = []; pd_rows = []; tps = 0; tpd = 0; pic = 50000000
for bi in range(40):
    for _ in range(500):
        pic += 1; pid = f"P{pic:012d}"
        store = random.choice(astores); stid = store["store_id"]
        spid = random.choice(sids)
        odate = daterand(datetime(2023,1,1), datetime(2026,6,1))
        sts = random.choices(["pending","delivered","cancelled"], weights=[10,85,5])[0]
        ddate = odate + timedelta(days=random.randint(1,14)) if sts == "delivered" else None
        ni = random.randint(3, 15)
        sis = random.sample(book_isbns[:50000], min(ni, 50000))
        total = 0.0
        for isbn in sis:
            qty = random.randint(10, 200)
            pr = round(book_price.get(isbn, 50) * random.uniform(0.5, 0.7), 2)
            sub = round(pr * qty, 2); total += sub
            pd_rows.append((pid, isbn, qty, pr, sub))
        total = round(total, 2)
        notes_str = chr(0x91C7)+chr(0x8D2D)+"-"+store["store_name"]
        ps_rows.append((pid, spid, total, odate.strftime("%Y-%m-%d %H:%M:%S"),
                        ddate.strftime("%Y-%m-%d %H:%M:%S") if ddate else None,
                        sts, notes_str, "system", stid))
    bulk_insert(cur, "purchase_orders", ["purchase_id","supplier_id","total_amount","order_date","delivery_date","status","notes","operator_id","store_id"], ps_rows)
    bulk_insert(cur, "purchase_details", ["purchase_id","isbn","quantity","unit_price","subtotal"], pd_rows)
    conn.commit()
    tps += len(ps_rows); tpd += len(pd_rows)
    ps_rows = []; pd_rows = []
    if (bi+1) % 10 == 0: print(f"   Purchase: {tps} orders, {tpd} details")
print(f"   Purchase Orders: {tps}, Purchase Details: {tpd}")

# ===== STEP 7: Inventory logs + System logs + National resource =====
print("\n[7/7] Generating inventory logs & system logs & national resources...")
lrows = []
# sale-based logs
cur.execute("SELECT sales_id, isbn, quantity FROM sales_details ORDER BY RAND() LIMIT 100000")
for r in cur.fetchall():
    wid = random.choice(wids); qty = r["quantity"]
    oq = random.randint(qty, qty+50); nq = oq - qty
    lrows.append((r["isbn"], wid, "sale", -qty, oq, nq, r["sales_id"], chr(0x9500)+chr(0x552E)+chr(0x51FA)+chr(0x5E93), "system"))
    if len(lrows) >= BATCH_SIZE:
        bulk_insert(cur, "inventory_logs", ["isbn","warehouse_id","change_type","change_quantity","old_quantity","new_quantity","related_order","notes","operator_id"], lrows); lrows=[]
# purchase-based logs
cur.execute("SELECT purchase_id, isbn, quantity FROM purchase_details ORDER BY RAND() LIMIT 50000")
for r in cur.fetchall():
    wid = random.choice(wids); qty = r["quantity"]
    oq = random.randint(0, 50); nq = oq + qty
    lrows.append((r["isbn"], wid, "purchase", qty, oq, nq, r["purchase_id"], chr(0x8FDB)+chr(0x8D27)+chr(0x5165)+chr(0x5E93), "system"))
    if len(lrows) >= BATCH_SIZE:
        bulk_insert(cur, "inventory_logs", ["isbn","warehouse_id","change_type","change_quantity","old_quantity","new_quantity","related_order","notes","operator_id"], lrows); lrows=[]
# adjustment + transfer
for _ in range(30000):
    isbn = random.choice(book_isbns); wid = random.choice(wids)
    delta = random.randint(-20, 20) or 1
    oq = random.randint(max(0, -delta), 200); nq = max(0, oq + delta)
    ct = "adjustment" if delta >= 0 or random.random() < 0.7 else "transfer"
    notes = chr(0x5E93)+chr(0x5B58)+chr(0x8C03)+chr(0x6574) if ct == "adjustment" else chr(0x8C03)+chr(0x62E8)+chr(0x51FA)+chr(0x5E93)
    lrows.append((isbn, wid, ct, delta, oq, nq, None, notes, "system"))
    if len(lrows) >= BATCH_SIZE:
        bulk_insert(cur, "inventory_logs", ["isbn","warehouse_id","change_type","change_quantity","old_quantity","new_quantity","related_order","notes","operator_id"], lrows); lrows=[]
if lrows:
    bulk_insert(cur, "inventory_logs", ["isbn","warehouse_id","change_type","change_quantity","old_quantity","new_quantity","related_order","notes","operator_id"], lrows)
conn.commit()

cur.execute("SELECT COUNT(*) as c FROM inventory_logs")
print(f"   Inventory logs: {cur.fetchone()['c']}")

# System logs
slrows = []
mods = ["auth","inventory","sales","purchase","system","books","members","report"]
ops_d = {
    "auth":["login","logout","password_change","token_refresh"],
    "inventory":["stock_check","low_stock_alert","adjustment","recount"],
    "sales":["create_order","complete_order","refund","cancel_order"],
    "purchase":["create_order","receive_delivery","cancel_order"],
    "system":["startup","shutdown","backup","cleanup","config_change"],
    "books":["add_book","update_book","delete_book","import_books"],
    "members":["register","update_profile","upgrade_level","add_points"],
    "report":["generate_daily","generate_monthly","generate_annual","export_data"]}
for _ in range(50000):
    mod = random.choice(mods); op = random.choice(ops_d[mod])
    lv = random.choices(["info","warning","error"], weights=[80,15,5])[0]
    ip = f"192.168.{random.randint(1,255)}.{random.randint(1,255)}"
    ts_ = daterand(datetime(2023,1,1), datetime(2026,6,20))
    detail = f"{mod}_{op} completed at {ts_.strftime('%H:%M:%S')}"
    slrows.append((lv, mod, op, f"user_{random.randint(1,1000)}", detail, ip, ts_.strftime("%Y-%m-%d %H:%M:%S")))
    if len(slrows) >= BATCH_SIZE:
        bulk_insert(cur, "system_logs", ["log_level","module","operation","operator_id","details","ip_address","created_at"], slrows); slrows=[]
if slrows:
    bulk_insert(cur, "system_logs", ["log_level","module","operation","operator_id","details","ip_address","created_at"], slrows)
conn.commit()

cur.execute("SELECT COUNT(*) as c FROM system_logs")
print(f"   System logs: {cur.fetchone()['c']}")

# National book resources
print("   Expanding national book resources...")
nrows = []
uc = 20000000
samples = random.sample(book_isbns, min(15000, len(book_isbns)))
for isbn in samples:
    uc += 1
    bk = books.get(isbn, {})
    bname = bk.get("book_name","")
    author = bk.get("author","")
    # Get publisher and category names
    cur.execute("SELECT p.publisher_name, c.category_name FROM books b LEFT JOIN publishers p ON b.publisher_id=p.publisher_id LEFT JOIN book_categories c ON b.category_id=c.category_id WHERE b.isbn=%s", (isbn,))
    info = cur.fetchone()
    pn = info["publisher_name"] if info and info.get("publisher_name") else ""
    cn = info["category_name"] if info and info.get("category_name") else ""
    sc = random.randint(5, len(astores))
    nrows.append((isbn, bname, author, pn or "", cn or "", f"UNI{uc:010d}", None, f"National resource - {bname}", sc, random.choice([1,1,1,0])))
    if len(nrows) >= BATCH_SIZE:
        bulk_insert(cur, "national_book_resource", ["isbn","book_name","author","publisher_name","category_name","unified_code","cover_image","description","store_count","is_verified"], nrows)
        conn.commit(); nrows=[]
if nrows:
    bulk_insert(cur, "national_book_resource", ["isbn","book_name","author","publisher_name","category_name","unified_code","cover_image","description","store_count","is_verified"], nrows)
    conn.commit()

cur.execute("SELECT COUNT(*) as c FROM national_book_resource")
print(f"   National book resources: {cur.fetchone()['c']}")

# Final summary
print("\n" + "="*60)
print("GENERATION COMPLETE")
print("="*60)
for t in ["areas","provinces","cities","stores","books","users","members","inventory",
           "sales_orders","sales_details","purchase_orders","purchase_details",
           "inventory_logs","system_logs","national_book_resource","publishers","book_categories","suppliers","warehouses"]:
    cur.execute(f"SELECT COUNT(*) as c FROM `{t}`")
    print(f"  {t}: {cur.fetchone()['c']}")

conn.close()