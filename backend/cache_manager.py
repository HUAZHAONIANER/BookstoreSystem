"""
MySQL 数据 → Redis 缓存管理器
将 MySQL 中的热数据转存至 Redis，实现缓存加速
"""
import json
import redis
import threading
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Redis 键前缀
PREFIX = "bps:cache:"

class RedisCacheManager:
    """MySQL 到 Redis 数据转存管理器"""

    def __init__(self):
        self._redis = None
        self._lock = threading.Lock()
        self.stats = {"hits": 0, "misses": 0, "last_sync": None}

    def connect(self):
        """连接 Redis"""
        try:
            self._redis = redis.Redis(
                host="127.0.0.1", port=6379, db=0,
                protocol=2, decode_responses=True,
                socket_connect_timeout=3
            )
            self._redis.ping()
            logger.info("CacheManager Redis 连接成功")
            return True
        except Exception as e:
            logger.warning("CacheManager Redis 连接失败: %s", e)
            self._redis = None
            return False

    @property
    def available(self):
        return self._redis is not None

    # ===== 核心方法 =====

    def cache_get(self, key):
        """从 Redis 获取缓存，自动记录命中/未命中"""
        if not self.available:
            self.stats["misses"] += 1
            return None
        val = self._redis.get(PREFIX + key)
        if val is not None:
            self.stats["hits"] += 1
            try:
                return json.loads(val)
            except:
                return val
        self.stats["misses"] += 1
        return None

    def cache_set(self, key, value, ttl=1800):
        """写入 Redis 缓存"""
        if not self.available:
            return False
        data = json.dumps(value, ensure_ascii=False, default=str)
        return self._redis.setex(PREFIX + key, ttl, data)

    def cache_delete(self, key):
        """删除缓存"""
        if self.available:
            self._redis.delete(PREFIX + key)

    def cache_delete_pattern(self, pattern):
        """按模式删除缓存"""
        if not self.available:
            return
        keys = self._redis.keys(PREFIX + pattern)
        if keys:
            self._redis.delete(*keys)

    # ===== MySQL 数据转存到 Redis =====

    def sync_all(self, mysql_conn_getter):
        """全量同步 MySQL 数据到 Redis"""
        if not self.available:
            logger.warning("Redis 不可用，跳过数据同步")
            return False
        with self._lock:
            try:
                conn = mysql_conn_getter()
                cursor = conn.cursor(dictionary=True, buffered=True)

                # 1. 图书分类 (永久缓存)
                cursor.execute("SELECT * FROM book_categories")
                categories = cursor.fetchall()
                self._redis.set(PREFIX + "ref:categories", json.dumps(categories, ensure_ascii=False, default=str))

                # 2. 出版社 (永久缓存)
                cursor.execute("SELECT * FROM publishers")
                publishers = cursor.fetchall()
                self._redis.set(PREFIX + "ref:publishers", json.dumps(publishers, ensure_ascii=False, default=str))

                # 3. 仓库 (永久缓存)
                cursor.execute("SELECT * FROM warehouses")
                warehouses = cursor.fetchall()
                self._redis.set(PREFIX + "ref:warehouses", json.dumps(warehouses, ensure_ascii=False, default=str))

                # 4. 供应商 (永久缓存)
                cursor.execute("SELECT * FROM suppliers")
                suppliers = cursor.fetchall()
                self._redis.set(PREFIX + "ref:suppliers", json.dumps(suppliers, ensure_ascii=False, default=str))

                # 5. 会员 (TTL 1小时)
                cursor.execute("SELECT * FROM members")
                members = cursor.fetchall()
                self._redis.setex(PREFIX + "ref:members", 3600, json.dumps(members, ensure_ascii=False, default=str))

                # 6. 用户 (TTL 1小时)
                cursor.execute("SELECT * FROM users")
                users = cursor.fetchall()
                self._redis.setex(PREFIX + "ref:users", 3600, json.dumps(users, ensure_ascii=False, default=str))

                # 7. 图书列表 — 按 ISBN 逐条缓存 (TTL 30分钟)
                cursor.execute("""
                    SELECT b.*, p.publisher_name, c.category_name
                    FROM books b
                    LEFT JOIN publishers p ON b.publisher_id = p.publisher_id
                    LEFT JOIN book_categories c ON b.category_id = c.category_id
                """)
                book_count = 0
                for book in cursor:
                    isbn = book.get("isbn", "")
                    if isbn:
                        self._redis.setex(
                            PREFIX + "book:" + str(isbn),
                            1800,
                            json.dumps(book, ensure_ascii=False, default=str)
                        )
                        book_count += 1

                # 8. 图书统计摘要 (TTL 10分钟)
                cursor.execute("SELECT COUNT(*) as c FROM books")
                total_books = cursor.fetchone()["c"]
                cursor.execute("SELECT SUM(current_stock) as s FROM books")
                total_stock = cursor.fetchone()["s"] or 0
                summary = {"total_books": total_books, "total_stock": total_stock}
                self._redis.setex(PREFIX + "summary:books", 600, json.dumps(summary))

                cursor.close()
                self.stats["last_sync"] = datetime.utcnow().isoformat()
                logger.info(
                    "Redis 同步完成: %d 分类, %d 出版社, %d 仓库, %d 供应商, %d 会员, %d 用户, %d 图书",
                    len(categories), len(publishers), len(warehouses),
                    len(suppliers), len(members), len(users), book_count
                )
                return True
            except Exception as e:
                logger.error("Redis 同步失败: %s", e)
                return False

    def sync_book(self, mysql_conn_getter, isbn):
        """同步单本图书到 Redis"""
        if not self.available:
            return
        try:
            conn = mysql_conn_getter()
            cursor = conn.cursor(dictionary=True, buffered=True)
            cursor.execute("""
                SELECT b.*, p.publisher_name, c.category_name
                FROM books b
                LEFT JOIN publishers p ON b.publisher_id = p.publisher_id
                LEFT JOIN book_categories c ON b.category_id = c.category_id
                WHERE b.isbn = %s
            """, (isbn,))
            book = cursor.fetchone()
            cursor.close()
            if book:
                self._redis.setex(
                    PREFIX + "book:" + str(isbn),
                    1800,
                    json.dumps(book, ensure_ascii=False, default=str)
                )
            else:
                self.cache_delete("book:" + str(isbn))
        except Exception as e:
            logger.error("同步图书 %s 失败: %s", isbn, e)

    def invalidate_book(self, isbn):
        """使图书缓存失效"""
        self.cache_delete("book:" + str(isbn))

    # ===== 参考数据获取 =====

    def get_categories(self):
        return self.cache_get("ref:categories")

    def get_publishers(self):
        return self.cache_get("ref:publishers")

    def get_warehouses(self):
        return self.cache_get("ref:warehouses")

    def get_suppliers(self):
        return self.cache_get("ref:suppliers")

    def get_members(self):
        return self.cache_get("ref:members")

    def get_users(self):
        return self.cache_get("ref:users")

    def get_book(self, isbn):
        return self.cache_get("book:" + str(isbn))

    def get_summary(self):
        return self.cache_get("summary:books")

    # ===== 统计 =====

    def get_stats(self):
        """获取缓存统计信息"""
        if not self.available:
            return {"available": False}
        return {
            "available": True,
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "hit_rate": f"{self.stats['hits'] / max(1, self.stats['hits'] + self.stats['misses']) * 100:.1f}%",
            "last_sync": self.stats["last_sync"],
            "db_size": self._redis.dbsize(),
        }


# 全局缓存管理器实例
cache_mgr = RedisCacheManager()
