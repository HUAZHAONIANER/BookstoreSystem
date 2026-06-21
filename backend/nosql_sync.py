"""
NoSQL 数据同步管理器 v2 - 修复 Decimal + 批次 Redis 写入
"""
import json, logging, threading, time
from datetime import datetime
from decimal import Decimal
import mysql.connector

logger = logging.getLogger(__name__)

MYSQL_CFG = dict(host="localhost", user="root", password="aptx4869", database="bookstore_management")

class NoSQLSyncManager:
    def __init__(self):
        self._r = None; self._mdb = None; self._mongo = None
        self._lock = threading.Lock()
        self.stats = {"redis_keys": 0, "mongo_docs": 0, "last_sync": None, "errors": []}

    def connect(self):
        ok = True
        try:
            import redis
            self._r = redis.Redis(host="127.0.0.1", port=6379, db=0, protocol=2, decode_responses=True, socket_connect_timeout=5, socket_timeout=30)
            self._r.ping()
            logger.info("NoSQL Redis connected")
        except Exception as e:
            logger.warning("NoSQL Redis fail: %s", e)
            self._r = None; ok = False
        try:
            from pymongo import MongoClient
            self._mdb = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)
            self._mdb.admin.command("ping")
            self._mongo = self._mdb["bookstore_nosql"]
            logger.info("NoSQL MongoDB connected")
        except Exception as e:
            logger.warning("NoSQL MongoDB fail: %s", e)
            self._mdb = None; self._mongo = None; ok = False
        return ok

    @property
    def ready(self):
        return self._r is not None and self._mongo is not None

    def _convert_val(self, v):
        if isinstance(v, Decimal): return float(v)
        if isinstance(v, datetime): return v.isoformat()
        if isinstance(v, bytes): return v.decode("utf-8", errors="replace")
        return v

    def _row_to_doc(self, row):
        return {k: self._convert_val(v) for k, v in row.items()}

    def sync_all(self):
        with self._lock:
            conn = mysql.connector.connect(**MYSQL_CFG)
            cursor = conn.cursor(dictionary=True, buffered=True)
            self.stats["errors"] = []
            total_redis = 0; total_mongo = 0

            def sync_table(table, redis_prefix, mongo_coll, redis_ttl=None, key_field=None):
                nonlocal total_redis, total_mongo
                try:
                    cursor.execute(f"SELECT * FROM `{table}`")
                    rows = cursor.fetchall()
                    if not rows: return

                    # MongoDB
                    if self._mongo is not None:
                        coll = self._mongo[mongo_coll]
                        coll.delete_many({})
                        docs = [self._row_to_doc(r) for r in rows]
                        if key_field:
                            for d in docs:
                                if key_field in d:
                                    d["_id"] = str(d[key_field])
                        if docs:
                            coll.insert_many(docs)
                            total_mongo += len(docs)

                    # Redis - 逐条写入（避免 pipeline 的 MiniRedis 兼容问题）
                    if self._r is not None:
                        ids = []
                        for row in rows:
                            k = row.get(key_field, "") if key_field else ""
                            val = json.dumps(self._row_to_doc(row), ensure_ascii=False)
                            if key_field and k:
                                self._r.setex(f"{redis_prefix}:{k}", redis_ttl or 3600, val)
                                ids.append(str(k))
                            elif not key_field:
                                self._r.set(f"{redis_prefix}:{len(ids)}", val)
                                ids.append(str(len(ids)))
                        total_redis += len(rows)
                        if ids and key_field:
                            self._r.delete(f"{redis_prefix}:all")
                            self._r.sadd(f"{redis_prefix}:all", *ids)
                        self._r.set(f"{redis_prefix}:count", str(len(rows)))

                except Exception as e:
                    self.stats["errors"].append(f"{table}: {e}")
                    logger.error("Sync %s fail: %s", table, e)

            # Sync all tables
            sync_table("books", "nosql:book", "books", redis_ttl=7200, key_field="isbn")
            sync_table("book_categories", "nosql:category", "book_categories", key_field="category_id")
            sync_table("publishers", "nosql:publisher", "publishers", key_field="publisher_id")
            sync_table("suppliers", "nosql:supplier", "suppliers", key_field="supplier_id")
            sync_table("warehouses", "nosql:warehouse", "warehouses", key_field="warehouse_id")
            sync_table("members", "nosql:member", "members", key_field="member_id")
            sync_table("users", "nosql:user", "users", key_field="user_id")
            sync_table("system_logs", "nosql:syslog", "system_logs", key_field="log_id")
            sync_table("data_clean_rules", "nosql:clean_rule", "data_clean_rules", key_field="rule_id")
            sync_table("db_version", "nosql:db_version", "db_version")

            cursor.close(); conn.close()
            self.stats["redis_keys"] = total_redis
            self.stats["mongo_docs"] = total_mongo
            self.stats["last_sync"] = datetime.utcnow().isoformat()
            logger.info("Sync done: Redis=%d Mongo=%d Err=%d", total_redis, total_mongo, len(self.stats["errors"]))
            return True

    def get_book(self, isbn):
        if self._r:
            v = self._r.get(f"nosql:book:{isbn}")
            if v: return json.loads(v)
        if self._mongo:
            d = self._mongo.books.find_one({"_id": str(isbn)})
            if d: d.pop("_id", None); return d
        return None

    def get_books(self, page=1, per_page=20):
        start = (page-1)*per_page
        if self._r:
            ids = list(self._r.smembers("nosql:book:all"))
            if ids:
                pids = list(ids)[start:start+per_page]
                results = [json.loads(self._r.get(f"nosql:book:{i}")) for i in pids if self._r.get(f"nosql:book:{i}")]
                if results:
                    return {"data": results, "total": len(ids)}
        if self._mongo:
            total = self._mongo.books.count_documents({})
            docs = list(self._mongo.books.find().skip(start).limit(per_page))
            for d in docs: d.pop("_id", None)
            if docs:
                return {"data": docs, "total": total}
        return {"data": [], "total": 0}

    def get_categories(self):
        return self._get_ref_list("nosql:category", self._mongo.book_categories if self._mongo else None)
    def get_publishers(self):
        return self._get_ref_list("nosql:publisher", self._mongo.publishers if self._mongo else None)
    def get_suppliers(self):
        return self._get_ref_list("nosql:supplier", self._mongo.suppliers if self._mongo else None)
    def get_warehouses(self):
        return self._get_ref_list("nosql:warehouse", self._mongo.warehouses if self._mongo else None)

    def _get_ref_list(self, prefix, mongo_coll):
        if self._r:
            ids = list(self._r.smembers(f"{prefix}:all"))
            if ids:
                return [json.loads(self._r.get(f"{prefix}:{i}")) for i in ids if self._r.get(f"{prefix}:{i}")]
        if mongo_coll is not None:
            docs = list(mongo_coll.find({}, {"_id": 0}))
            if docs:
                return docs
        return []

    def get_stats(self):
        return self.stats

nosql_sync = NoSQLSyncManager()



