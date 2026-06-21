"""
MongoDB Data Access Layer - 统一 NoSQL 数据访问
所有业务数据的主存储位于 MongoDB，Redis 仅作为缓存加速层
"""
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import logging

logger = logging.getLogger(__name__)

class MongoDataStore:
    """MongoDB 数据访问层 - 所有 API 通过此层读写数据"""

    def __init__(self, uri="mongodb://localhost:27017/", db_name="bookstore_nosql"):
        self.uri = uri
        self.db_name = db_name
        self.client = None
        self.db = None

    def connect(self):
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
            self.client.admin.command("ping")
            self.db = self.client[self.db_name]
            logger.info("MongoDataStore connected to %s", self.db_name)
            return True
        except Exception as e:
            logger.warning("MongoDataStore connection failed: %s", e)
            self.client = None; self.db = None
            return False

    @property
    def ready(self):
        return self.db is not None

    # ===== Books =====
    def get_books(self, page=1, per_page=20, search="", category_id="", publisher_id=""):
        if not self.ready: return {"data": [], "total": 0}
        filt = {}
        if search:
            from re import escape
            kw = escape(search)
            filt["$or"] = [{"book_name": {"$regex": kw, "$options": "i"}},
                           {"author": {"$regex": kw, "$options": "i"}},
                           {"isbn": {"$regex": kw}}]
        if category_id: filt["category_id"] = int(category_id) if category_id.isdigit() else category_id
        if publisher_id: filt["publisher_id"] = int(publisher_id) if publisher_id.isdigit() else publisher_id
        total = self.db.books.count_documents(filt)
        skip = (page - 1) * per_page
        docs = list(self.db.books.find(filt, {"_id": 0}).skip(skip).limit(per_page))
        return {"data": docs, "total": total}

    def get_book(self, isbn):
        if not self.ready: return None
        return self.db.books.find_one({"isbn": str(isbn)}, {"_id": 0})

    # ===== Reference Data =====
    def get_categories(self):
        if not self.ready: return []
        return list(self.db.book_categories.find({}, {"_id": 0}))

    def get_publishers(self):
        if not self.ready: return []
        return list(self.db.publishers.find({}, {"_id": 0}))

    def get_suppliers(self):
        if not self.ready: return []
        return list(self.db.suppliers.find({}, {"_id": 0}))

    def get_warehouses(self):
        if not self.ready: return []
        return list(self.db.warehouses.find({}, {"_id": 0}))

    def get_members(self, page=1, per_page=20):
        if not self.ready: return {"data": [], "total": 0}
        total = self.db.members.count_documents({})
        skip = (page - 1) * per_page
        docs = list(self.db.members.find({}, {"_id": 0}).skip(skip).limit(per_page))
        return {"data": docs, "total": total}

    def get_users(self):
        if not self.ready: return []
        return list(self.db.users.find({}, {"_id": 0}))

    # ===== Inventory =====
    def get_inventory(self, page=1, per_page=20):
        if not self.ready: return {"data": [], "total": 0}
        total = self.db.inventory.count_documents({}) if "inventory" in self.db.list_collection_names() else 0
        skip = (page - 1) * per_page
        docs = list(self.db.inventory.find({}, {"_id": 0}).skip(skip).limit(per_page)) if "inventory" in self.db.list_collection_names() else []
        return {"data": docs, "total": total}

    # ===== Sales =====
    def get_sales(self, page=1, per_page=20):
        if not self.ready: return {"data": [], "total": 0}
        total = self.db.sales_orders.count_documents({}) if "sales_orders" in self.db.list_collection_names() else 0
        skip = (page - 1) * per_page
        docs = list(self.db.sales_orders.find({}, {"_id": 0}).sort("sales_date", -1).skip(skip).limit(per_page)) if "sales_orders" in self.db.list_collection_names() else []
        return {"data": docs, "total": total}

    # ===== Purchases =====
    def get_purchases(self, page=1, per_page=20):
        if not self.ready: return {"data": [], "total": 0}
        total = self.db.purchase_orders.count_documents({}) if "purchase_orders" in self.db.list_collection_names() else 0
        skip = (page - 1) * per_page
        docs = list(self.db.purchase_orders.find({}, {"_id": 0}).sort("order_date", -1).skip(skip).limit(per_page)) if "purchase_orders" in self.db.list_collection_names() else []
        return {"data": docs, "total": total}

    # ===== National Books =====
    def get_national_books(self, page=1, per_page=20, keyword="", category=""):
        if not self.ready: return {"data": [], "total": 0}
        filt = {}
        if keyword:
            kw = keyword
            filt["$or"] = [{"book_name": {"$regex": kw, "$options": "i"}},
                           {"author": {"$regex": kw, "$options": "i"}},
                           {"isbn": {"$regex": kw}}]
        if category: filt["category_name"] = category
        total = self.db.national_book_resource.count_documents(filt) if "national_book_resource" in self.db.list_collection_names() else 0
        skip = (page - 1) * per_page
        docs = list(self.db.national_book_resource.find(filt, {"_id": 0}).skip(skip).limit(per_page)) if "national_book_resource" in self.db.list_collection_names() else []
        return {"data": docs, "total": total}

    # ===== Regions =====
    def get_areas(self):
        if not self.ready: return []
        return list(self.db.areas.find({}, {"_id": 0}))

    def get_provinces(self, area_id=None):
        if not self.ready: return []
        filt = {"area_id": area_id} if area_id else {}
        return list(self.db.provinces.find(filt, {"_id": 0}))

    def get_cities(self, province_id=None):
        if not self.ready: return []
        filt = {"province_id": province_id} if province_id else {}
        return list(self.db.cities.find(filt, {"_id": 0}))

    def get_stores(self, city_id=None):
        if not self.ready: return []
        filt = {"city_id": city_id} if city_id else {}
        return list(self.db.stores.find(filt, {"_id": 0}))


# Global instance
mongo_data = MongoDataStore()
