"""
MongoDB NoSQL API 路由
提供审计日志、图书元数据、用户活动等接口
"""
from flask import request, jsonify
from app import app, token_required
from mongo_setup import mongo_mgr
from datetime import datetime


def mongo_available():
    """检查 MongoDB 是否可用"""
    if not mongo_mgr.available:
        return jsonify({"success": False, "message": "MongoDB 未连接"}), 503
    return None


# ===== 审计日志 API =====

@app.route("/api/mongo/audit-logs", methods=["GET"])
@token_required
def get_audit_logs():
    """查询审计日志"""
    err = mongo_available()
    if err: return err
    user = request.args.get("user", "")
    module = request.args.get("module", "")
    action = request.args.get("action", "")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    skip = (page - 1) * per_page
    result = mongo_mgr.get_audit_logs(
        user=user, module=module, action=action, limit=per_page, skip=skip
    )
    return jsonify({
        "success": True,
        "data": result["data"],
        "pagination": {"page": page, "per_page": per_page, "total": result["total"]}
    })


@app.route("/api/mongo/audit-logs/stats", methods=["GET"])
@token_required
def get_audit_stats():
    """获取审计日志统计"""
    err = mongo_available()
    if err: return err
    modules = mongo_mgr.get_module_stats()
    trend = mongo_mgr.get_daily_activity_trend()
    return jsonify({
        "success": True,
        "data": {
            "module_stats": modules,
            "daily_trend": trend
        }
    })


@app.route("/api/mongo/audit-logs", methods=["POST"])
@token_required
def create_audit_log():
    """手动创建审计日志"""
    err = mongo_available()
    if err: return err
    data = request.get_json() or {}
    log_id = mongo_mgr.log_audit(
        user=data.get("user", "system"),
        action=data.get("action", "manual"),
        module=data.get("module", "system"),
        details=data.get("details", {}),
        ip_address=request.remote_addr,
        success=data.get("success", True)
    )
    return jsonify({"success": True, "id": str(log_id) if log_id else None})


# ===== 图书扩展元数据 API =====

@app.route("/api/mongo/book-meta/<isbn>", methods=["GET"])
@token_required
def get_book_metadata(isbn):
    """获取图书扩展元数据"""
    err = mongo_available()
    if err: return err
    meta = mongo_mgr.get_book_meta(isbn)
    return jsonify({
        "success": True,
        "data": mongo_mgr._serialize_doc(meta) if meta else None
    })


@app.route("/api/mongo/book-meta/<isbn>", methods=["PUT"])
@token_required
def update_book_metadata(isbn):
    """更新图书元数据"""
    err = mongo_available()
    if err: return err
    data = request.get_json() or {}
    mongo_mgr.upsert_book_meta(
        isbn=isbn,
        description=data.get("description"),
        tags=data.get("tags"),
        keywords=data.get("keywords")
    )
    return jsonify({"success": True, "message": "元数据已更新"})


@app.route("/api/mongo/book-meta/<isbn>/review", methods=["POST"])
@token_required
def add_review(isbn):
    """添加书评"""
    err = mongo_available()
    if err: return err
    data = request.get_json() or {}
    mongo_mgr.add_book_review(
        isbn=isbn,
        user=data.get("user", "unknown"),
        rating=data.get("rating", 0),
        comment=data.get("comment", "")
    )
    return jsonify({"success": True, "message": "书评已添加"})


@app.route("/api/mongo/book-meta/<isbn>/edition", methods=["POST"])
@token_required
def add_edition(isbn):
    """添加图书版本"""
    err = mongo_available()
    if err: return err
    data = request.get_json() or {}
    mongo_mgr.add_book_edition(
        isbn=isbn,
        edition=data.get("edition", ""),
        year=data.get("year", ""),
        pages=data.get("pages", ""),
        binding=data.get("binding", "")
    )
    return jsonify({"success": True, "message": "版本已添加"})


# ===== 用户活动 API =====

@app.route("/api/mongo/user-activity", methods=["GET"])
@token_required
def get_user_activity():
    """查询用户活动"""
    err = mongo_available()
    if err: return err
    user = request.args.get("user", "")
    activity_type = request.args.get("type", "")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    skip = (page - 1) * per_page
    result = mongo_mgr.get_user_activity(
        user=user, activity_type=activity_type, limit=per_page, skip=skip
    )
    return jsonify({
        "success": True,
        "data": result["data"],
        "pagination": {"page": page, "per_page": per_page, "total": result["total"]}
    })


@app.route("/api/mongo/user-activity", methods=["POST"])
@token_required
def track_activity():
    """记录用户活动"""
    err = mongo_available()
    if err: return err
    data = request.get_json() or {}
    mongo_mgr.track_activity(
        user=data.get("user", "anonymous"),
        activity_type=data.get("type", "page_view"),
        data=data.get("data", {}),
        session_id=data.get("session_id", "")
    )
    return jsonify({"success": True, "message": "活动已记录"})
