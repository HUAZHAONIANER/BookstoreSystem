"""
MongoDB NoSQL 数据库连接和集合管理
用于审计日志、图书扩展元数据、用户活动追踪
"""
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class MongoManager:
    """MongoDB 连接管理器"""

    def __init__(self, uri="mongodb://localhost:27017/", db_name="bookstore_nosql"):
        self.uri = uri
        self.db_name = db_name
        self.client = None
        self.db = None

    def connect(self):
        """建立 MongoDB 连接"""
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
            self.client.admin.command("ping")
            self.db = self.client[self.db_name]
            logger.info("MongoDB 连接成功: %s", self.db_name)
            self._init_collections()
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.warning("MongoDB 连接失败 (将降级运行): %s", e)
            self.client = None
            self.db = None
            return False

    def _init_collections(self):
        """初始化集合和索引"""
        existing = self.db.list_collection_names()

        # 1. audit_logs - 系统审计日志
        if "audit_logs" not in existing:
            self.db.create_collection("audit_logs")
        self.db.audit_logs.create_index([("timestamp", -1)])
        self.db.audit_logs.create_index([("user", 1), ("timestamp", -1)])
        self.db.audit_logs.create_index([("module", 1)])
        self.db.audit_logs.create_index([("action", 1)])

        # 2. book_metadata - 图书扩展元数据
        if "book_metadata" not in existing:
            self.db.create_collection("book_metadata")
        self.db.book_metadata.create_index("isbn", unique=True)
        self.db.book_metadata.create_index("tags")
        self.db.book_metadata.create_index("reviews.rating")

        # 3. user_activity - 用户活动追踪
        if "user_activity" not in existing:
            self.db.create_collection("user_activity")
        self.db.user_activity.create_index([("user", 1), ("timestamp", -1)])
        self.db.user_activity.create_index([("activity_type", 1)])
        self.db.user_activity.create_index("timestamp", expireAfterSeconds=2592000)  # 30天TTL

    @property
    def available(self):
        return self.client is not None and self.db is not None

    # ===== 审计日志 =====
    def log_audit(self, user, action, module, details=None, ip_address=None, success=True):
        """写入审计日志"""
        if not self.available:
            return None
        doc = {
            "timestamp": datetime.utcnow(),
            "user": user,
            "action": action,
            "module": module,
            "details": details or {},
            "ip_address": ip_address or "127.0.0.1",
            "success": success
        }
        return self.db.audit_logs.insert_one(doc).inserted_id

    def get_audit_logs(self, user=None, module=None, action=None, limit=50, skip=0):
        """查询审计日志"""
        if not self.available:
            return {"data": [], "total": 0}
        filt = {}
        if user: filt["user"] = user
        if module: filt["module"] = module
        if action: filt["action"] = action
        total = self.db.audit_logs.count_documents(filt)
        cursor = self.db.audit_logs.find(filt).sort("timestamp", -1).skip(skip).limit(limit)
        return {
            "data": [self._serialize_doc(d) for d in cursor],
            "total": total
        }

    # ===== 图书扩展元数据 =====
    def get_book_meta(self, isbn):
        """获取图书扩展元数据"""
        if not self.available:
            return None
        return self.db.book_metadata.find_one({"isbn": isbn})

    def upsert_book_meta(self, isbn, description=None, tags=None, keywords=None):
        """更新或插入图书元数据"""
        if not self.available:
            return None
        update = {}
        if description is not None:
            update["description"] = description
        if tags is not None:
            update["tags"] = tags
        if keywords is not None:
            update["keywords"] = keywords
        if update:
            update["updated_at"] = datetime.utcnow()
            return self.db.book_metadata.update_one(
                {"isbn": isbn}, {"$set": update}, upsert=True
            )

    def add_book_review(self, isbn, user, rating, comment):
        """添加书评"""
        if not self.available:
            return None
        return self.db.book_metadata.update_one(
            {"isbn": isbn},
            {"$push": {"reviews": {
                "user": user,
                "rating": int(rating),
                "comment": comment,
                "date": datetime.utcnow()
            }}},
            upsert=True
        )

    def add_book_edition(self, isbn, edition, year, pages, binding):
        """添加版本信息"""
        if not self.available:
            return None
        return self.db.book_metadata.update_one(
            {"isbn": isbn},
            {"$push": {"editions": {
                "edition": edition,
                "year": year,
                "pages": pages,
                "binding": binding
            }}},
            upsert=True
        )

    # ===== 用户活动追踪 =====
    def track_activity(self, user, activity_type, data=None, session_id=None):
        """记录用户活动"""
        if not self.available:
            return None
        doc = {
            "user": user,
            "timestamp": datetime.utcnow(),
            "activity_type": activity_type,
            "data": data or {},
            "session_id": session_id or ""
        }
        return self.db.user_activity.insert_one(doc).inserted_id

    def get_user_activity(self, user=None, activity_type=None, limit=50, skip=0):
        """查询用户活动"""
        if not self.available:
            return {"data": [], "total": 0}
        filt = {}
        if user: filt["user"] = user
        if activity_type: filt["activity_type"] = activity_type
        total = self.db.user_activity.count_documents(filt)
        cursor = self.db.user_activity.find(filt).sort("timestamp", -1).skip(skip).limit(limit)
        return {
            "data": [self._serialize_doc(d) for d in cursor],
            "total": total
        }

    # ===== 聚合统计 =====
    def get_module_stats(self):
        """按模块统计操作频次"""
        if not self.available:
            return []
        pipeline = [
            {"$group": {"_id": "$module", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        return list(self.db.audit_logs.aggregate(pipeline))

    def get_daily_activity_trend(self, days=7):
        """获取每日活动趋势"""
        if not self.available:
            return []
        from datetime import timedelta
        since = datetime.utcnow() - timedelta(days=days)
        pipeline = [
            {"$match": {"timestamp": {"$gte": since}}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}},
                "count": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}}
        ]
        return list(self.db.audit_logs.aggregate(pipeline))

    @staticmethod
    def _serialize_doc(doc):
        """将 MongoDB 文档转为 JSON 可序列化格式"""
        if doc is None:
            return None
        result = {}
        for k, v in doc.items():
            if k == "_id":
                result["id"] = str(v)
            elif isinstance(v, datetime):
                result[k] = v.isoformat()
            else:
                result[k] = v
        return result


# 全局 MongoDB 管理器实例
mongo_mgr = MongoManager()
