from flask import request, jsonify
from app import app, token_required, mysql
from cache_manager import cache_mgr

def _get_conn():
    """获取 MySQL 连接 (传递给 cache_mgr 的工厂函数)"""
    return mysql.connection._c  # 底层 raw 连接

@app.route("/api/cache/stats", methods=["GET"])
@token_required
def get_cache_stats():
    """获取 Redis 缓存统计"""
    return jsonify({"success": True, "data": cache_mgr.get_stats()})

@app.route("/api/cache/sync", methods=["POST"])
@token_required
def trigger_cache_sync():
    """手动触发全量数据同步"""
    ok = cache_mgr.sync_all(_get_conn)
    return jsonify({"success": ok, "message": "sync completed" if ok else "sync failed"})

@app.route("/api/cache/books/<isbn>", methods=["POST"])
@token_required
def sync_single_book(isbn):
    """同步单本图书到缓存"""
    cache_mgr.sync_book(_get_conn, isbn)
    return jsonify({"success": True, "message": f"book {isbn} synced"})

@app.route("/api/cache/books/<isbn>", methods=["DELETE"])
@token_required
def invalidate_book_cache(isbn):
    """使图书缓存失效"""
    cache_mgr.invalidate_book(isbn)
    return jsonify({"success": True, "message": f"cache for {isbn} invalidated"})

@app.route("/api/cache/ref/<ref_type>", methods=["GET"])
@token_required
def get_cached_ref(ref_type):
    """获取缓存的参考数据"""
    getters = {
        "categories": cache_mgr.get_categories,
        "publishers": cache_mgr.get_publishers,
        "warehouses": cache_mgr.get_warehouses,
        "suppliers": cache_mgr.get_suppliers,
        "members": cache_mgr.get_members,
        "users": cache_mgr.get_users,
    }
    if ref_type not in getters:
        return jsonify({"success": False, "message": "invalid ref_type"}), 400
    data = getters[ref_type]()
    return jsonify({"success": True, "data": data})
