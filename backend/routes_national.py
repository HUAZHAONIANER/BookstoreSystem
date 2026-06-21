# -*- coding: utf-8 -*-
"""全国书籍大数据管理平台 v2.0 - 新 API 路由模块"""
from flask import Blueprint, request, jsonify, g
from app import app, mysql, token_required, generate_token, decimal_to_float, api_handler
from nosql_sync import nosql_sync
from config import Config
import redis as _rd
from functools import wraps
import redis as rd
import json
import re

# Redis 初始化（连接失败时优雅降级）
try:
    redis_client = rd.Redis(host="127.0.0.1", port=6379, db=0, protocol=2, decode_responses=True)
    redis_client.ping()
except:
    redis_client = None

# ============================================================
# RBAC 权限系统
# ============================================================
def rbac_required(min_level=4):
    """RBAC 权限装饰器：superadmin=0, area_admin=1, province_admin=2, city_admin=3, store_manager=4, cashier=5"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = request.headers.get('Authorization')
            if not token:
                return jsonify({'message': 'Token is missing!'}), 401
            try:
                import jwt
                data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
                g.username = data.get('username', '')
                g.role_level = data.get('region_level', 'store_manager')
                g.store_id = data.get('store_id', 1)
                g.area_id = data.get('area_id')
                g.province_id = data.get('province_id')
                g.city_id = data.get('city_id')

                user_level = Config.ROLE_HIERARCHY.get(g.role_level, {}).get('level', 5)
                if user_level > min_level:
                    return jsonify({'success': False, 'message': '权限不足'}), 403
                return f(*args, **kwargs)
            except jwt.InvalidTokenError:
                return jsonify({'message': 'Token is invalid!'}), 401

        return decorated
    return decorator

# ============================================================
# 区域管理 API
# ============================================================
@app.route('/api/v2/regions/areas', methods=['GET'])
@rbac_required(1)
def get_areas():
    """获取全国大区列表"""
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT area_id, area_name, area_code FROM areas ORDER BY area_id')
    return jsonify({'success': True, 'data': [{'id': r[0], 'name': r[1], 'code': r[2]} for r in cursor.fetchall()]})

@app.route('/api/v2/regions/provinces', methods=['GET'])
@rbac_required(2)
def get_provinces():
    """获取省份列表（按大区筛选）"""
    area_id = request.args.get('area_id', '')
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    if area_id:
        cursor.execute('SELECT province_id, province_name, province_code, area_id FROM provinces WHERE area_id=%s ORDER BY province_id', (area_id,))
    else:
        cursor.execute('SELECT province_id, province_name, province_code, area_id FROM provinces ORDER BY province_id')
    return jsonify({'success': True, 'data': [{'id': r[0], 'name': r[1], 'code': r[2], 'area_id': r[3]} for r in cursor.fetchall()]})

@app.route('/api/v2/regions/cities', methods=['GET'])
@rbac_required(3)
def get_cities():
    """获取城市列表"""
    province_id = request.args.get('province_id', '')
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    if province_id:
        cursor.execute('SELECT city_id, city_name, city_code, province_id FROM cities WHERE province_id=%s ORDER BY city_id', (province_id,))
    else:
        cursor.execute('SELECT city_id, city_name, city_code, province_id FROM cities ORDER BY city_id')
    return jsonify({'success': True, 'data': [{'id': r[0], 'name': r[1], 'code': r[2], 'province_id': r[3]} for r in cursor.fetchall()]})

@app.route('/api/v2/stores', methods=['GET'])
@rbac_required(4)
def get_stores():
    """获取门店列表"""
    city_id = request.args.get('city_id', '')
    status = request.args.get('status', 'active')
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    if city_id:
        cursor.execute('SELECT store_id, store_name, store_code, city_id, address, phone, status FROM stores WHERE city_id=%s AND status=%s ORDER BY store_id', (city_id, status))
    else:
        cursor.execute('SELECT store_id, store_name, store_code, city_id, address, phone, status FROM stores WHERE status=%s ORDER BY store_id', (status,))
    return jsonify({'success': True, 'data': [{'id': r[0], 'name': r[1], 'code': r[2], 'city_id': r[3], 'address': r[4], 'phone': r[5], 'status': r[6]} for r in cursor.fetchall()]})

@app.route('/api/v2/stores', methods=['POST'])
@rbac_required(2)
def create_store():
    """创建新门店"""
    data = request.get_json()
    required = ['store_name', 'store_code', 'city_id']
    for field in required:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('INSERT IGNORE INTO stores (store_name, store_code, city_id, address, phone) VALUES (%s,%s,%s,%s,%s)',
                   (data['store_name'], data['store_code'], data['city_id'], data.get('address', ''), data.get('phone', '')))
    mysql.connection.commit()
    return jsonify({'success': True, 'store_id': cursor.lastrowid})

# ============================================================
# 全国统一图书资源库 API
# ============================================================
@app.route('/api/v2/national/books', methods=['GET'])
@api_handler
@token_required
def get_national_books():
    """获取全国统一图书资源库"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    keyword = request.args.get('keyword', '') or request.args.get('search', '') or request.args.get('book_name', '')
    category = request.args.get('category', '')
    offset = (page - 1) * per_page

    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    base = 'FROM national_book_resource WHERE 1=1'
    params = []
    if keyword:
        base += ' AND (book_name LIKE %s OR author LIKE %s OR isbn LIKE %s)'
        kw = f'%{keyword}%'
        params.extend([kw, kw, kw])
    if category:
        base += ' AND category_name=%s'
        params.append(category)

    cursor.execute(f'SELECT COUNT(*) {base}', params)
    total = list(cursor.fetchone().values())[0]
    cursor.execute(f'SELECT resource_id, isbn, book_name, author, publisher_name, category_name, store_count, is_verified {base} LIMIT %s OFFSET %s', params + [per_page, offset])
    data = [{'id': r['resource_id'], 'isbn': r['isbn'], 'book_name': r['book_name'], 'author': r['author'], 'publisher': r['publisher_name'], 'category': r['category_name'], 'store_count': r['store_count'], 'is_verified': r['is_verified']} for r in cursor.fetchall()]
    return jsonify({'success': True, 'data': data, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/v2/national/books/sync', methods=['POST'])
@rbac_required(3)
def sync_national_books():
    """同步门店图书到全国图书资源库"""
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('''
        INSERT IGNORE INTO national_book_resource (isbn, book_name, author, store_count, is_verified)
        SELECT b.isbn, b.book_name, b.author, COUNT(DISTINCT b.store_id), 0
        FROM books b GROUP BY b.isbn, b.book_name, b.author
        ON DUPLICATE KEY UPDATE store_count=VALUES(store_count)
    ''')
    mysql.connection.commit()
    cursor.execute('SELECT COUNT(*) FROM national_book_resource')
    total = list(cursor.fetchone().values())[0]
    cursor.close()
    return jsonify({'success': True, 'message': f'同步完成，共 {total} 条统一资源', 'total': total})

# ============================================================
# 批量数据导入 API
# ============================================================
@app.route('/api/v2/batch-import/upload', methods=['POST'])
@rbac_required(4)
def batch_import_upload():
    """批量导入CSV文件"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未上传文件'}), 400

    file = request.files['file']
    store_id = int(request.form.get('store_id', g.store_id))

    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('INSERT INTO batch_import_tasks (user_id, store_id, file_name, file_size, status) VALUES (%s,%s,%s,%s,%s)',
                   (1, store_id, file.filename, 0, 'pending'))
    mysql.connection.commit()
    task_id = cursor.lastrowid

    try:
        import pandas as pd
        from io import StringIO
        content = file.read().decode('utf-8')
        df = pd.read_csv(StringIO(content))

        total = len(df)
        success = 0
        errors = 0

        for idx, row in df.iterrows():
            try:
                isbn = str(row.get('isbn', row.get('ISBN', ''))).strip()
                book_name = str(row.get('book_name', row.get('书名', ''))).strip()
                author = str(row.get('author', row.get('作者', ''))).strip()
                price = float(row.get('price', row.get('定价', 0)))
                publisher = str(row.get('publisher', row.get('出版社', ''))).strip()

                if not isbn or len(isbn) != 13:
                    raise ValueError(f'ISBN无效: {isbn}')
                if not book_name:
                    raise ValueError('书名为空')

                cursor.execute('INSERT IGNORE INTO books (isbn, book_name, author, publisher_id, store_id, price, data_source, is_verified) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
                               (isbn, book_name, author, 1, store_id, price, 'import', 0))
                success += 1
            except Exception as e:
                errors += 1
                cursor.execute('INSERT INTO batch_import_records (task_id, row_num, raw_data, isbn, book_name, status, error_msg) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                               (task_id, idx + 1, str(row.to_dict()), isbn if 'isbn' in dir() else '', book_name if 'book_name' in dir() else '', 'error', str(e)[:500]))

        mysql.connection.commit()
        cursor.execute('UPDATE batch_import_tasks SET total_rows=%s, success_rows=%s, error_rows=%s, status=%s WHERE task_id=%s',
                       (total, success, errors, 'completed' if errors == 0 else 'completed', task_id))
        mysql.connection.commit()
        cursor.close()
        return jsonify({'success': True, 'task_id': task_id, 'total': total, 'success': success, 'errors': errors})
    except Exception as e:
        cursor.execute('UPDATE batch_import_tasks SET status=%s, error_detail=%s WHERE task_id=%s',
                       ('failed', str(e)[:500], task_id))
        mysql.connection.commit()
        cursor.close()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/v2/batch-import/tasks', methods=['GET'])
@rbac_required(4)
def get_batch_import_tasks():
    """获取批量导入任务列表"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    offset = (page - 1) * per_page

    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT COUNT(*) FROM batch_import_tasks')
    total = list(cursor.fetchone().values())[0]
    cursor.execute('SELECT task_id, user_id, file_name, total_rows, success_rows, error_rows, status, created_at, finished_at FROM batch_import_tasks ORDER BY task_id DESC LIMIT %s OFFSET %s', (per_page, offset))
    data = [{'id': r[0], 'user_id': r[1], 'file_name': r[2], 'total': r[3], 'success': r[4], 'errors': r[5], 'status': r[6], 'created_at': str(r[7]), 'finished_at': str(r[8])} for r in cursor.fetchall()]
    cursor.close()
    return jsonify({'success': True, 'data': data, 'total': total, 'page': page})

@app.route('/api/v2/batch-import/tasks/<int:task_id>', methods=['GET'])
@rbac_required(4)
def get_batch_import_task_detail(task_id):
    """获取批量导入任务详情"""
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT task_id, user_id, file_name, total_rows, success_rows, error_rows, status, error_detail, created_at FROM batch_import_tasks WHERE task_id=%s', (task_id,))
    task = cursor.fetchone()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    cursor.execute('SELECT row_num, isbn, book_name, status, error_msg FROM batch_import_records WHERE task_id=%s ORDER BY row_num', (task_id,))
    records = [{'row': r[0], 'isbn': r[1], 'book_name': r[2], 'status': r[3], 'error': r[4]} for r in cursor.fetchall()]
    cursor.close()
    return jsonify({'success': True, 'task': {'id': task[0], 'file_name': task[2], 'total': task[3], 'success': task[4], 'errors': task[5], 'status': task[6]}, 'records': records})

# ============================================================
# 全国统计 API
# ============================================================
def _stats_query(level, dim_id=None):
    """????????????"""
    cursor = mysql.connection.cursor()
    
    # Books stats
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(current_stock),0) FROM books")
    r = cursor.fetchone()
    total_books = list(r.values())[0]
    total_stock = float(list(r.values())[1] or 0)
    
    # Stores
    cursor.execute("SELECT COUNT(*) FROM stores")
    store_count = list(cursor.fetchone().values())[0]
    
    # Members
    cursor.execute("SELECT COUNT(*) FROM members")
    total_members = list(cursor.fetchone().values())[0]
    
    # Sales
    cursor.execute("SELECT COALESCE(SUM(total_amount),0) FROM sales_orders")
    total_sales = float(list(cursor.fetchone().values())[0] or 0)
    
    # Low stock
    cursor.execute("SELECT COUNT(*) FROM books WHERE current_stock <= 10 AND current_stock > 0")
    low_stock_books = list(cursor.fetchone().values())[0]
    
    # Out of stock
    cursor.execute("SELECT COUNT(*) FROM books WHERE current_stock = 0")
    out_of_stock = list(cursor.fetchone().values())[0]
    
    cursor.close()
    return {
        "total_books": total_books,
        "total_stock": total_stock,
        "store_count": store_count,
        "total_members": total_members,
        "total_sales": total_sales,
        "low_stock_books": low_stock_books,
        "out_of_stock_books": out_of_stock,
    }
@app.route('/api/v2/statistics/national/dashboard', methods=['GET'])
@token_required
@api_handler
def national_dashboard():
    """全国仪表盘数据"""
    return jsonify({'success': True, 'data': _stats_query('national')})

@app.route('/api/v2/statistics/national/books', methods=['GET'])
@api_handler
@token_required
def national_book_stats():
    dim = request.args.get("dim", "area")
    cursor = mysql.connection.cursor()
    if dim == "area":
        cursor.execute("SELECT a.area_name as name, COUNT(DISTINCT i.isbn) as books, COALESCE(SUM(i.quantity),0) as stock FROM bookstore_management.inventory i JOIN bookstore_management.stores s ON i.store_id=s.store_id JOIN bookstore_management.cities ct ON s.city_id=ct.city_id JOIN bookstore_management.provinces p ON ct.province_id=p.province_id JOIN bookstore_management.areas a ON p.area_id=a.area_id GROUP BY a.area_name ORDER BY books DESC")
    else:
        cursor.execute("SELECT p.province_name as name, COUNT(DISTINCT i.isbn) as books, COALESCE(SUM(i.quantity),0) as stock FROM bookstore_management.inventory i JOIN bookstore_management.stores s ON i.store_id=s.store_id JOIN bookstore_management.cities ct ON s.city_id=ct.city_id JOIN bookstore_management.provinces p ON ct.province_id=p.province_id GROUP BY p.province_name ORDER BY books DESC")
    rows = cursor.fetchall()
    data = []
    for r in rows:
        vals = list(r.values())
        data.append({"name": str(vals[0]) if vals else "", "books": int(vals[1]) if len(vals)>1 else 0, "stock": float(vals[2]) if len(vals)>2 else 0})
    cursor.close()
    return jsonify({"success": True, "data": data})

@app.route('/api/v2/statistics/national/sales', methods=['GET'])
@token_required
@api_handler
def national_sales_stats():
    """全国销售统计"""
    dim = request.args.get('dim', 'area')
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT COALESCE(SUM(total_amount),0), COUNT(*) FROM sales_orders')
    r = cursor.fetchone()
    cursor.close()
    return jsonify({'success': True, 'data': {'total_sales': float(r[0]), 'order_count': r[1]}})

@app.route('/api/v2/statistics/national/inventory', methods=['GET'])
@token_required
@api_handler
def national_inventory_stats():
    """全国库存统计"""
    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT COUNT(*), COALESCE(SUM(total_stock),0), COALESCE(SUM(current_stock),0) FROM books')
    r = cursor.fetchone()
    cursor.close()
    return jsonify({'success': True, 'data': {'book_types': list(r.values())[0], 'total_stock': float(list(r.values())[1] or 0), 'current_stock': float(list(r.values())[2] or 0)}})

# ============================================================
# 升级版登录（Token 包含区域信息）
# ============================================================
@app.route('/api/v2/login', methods=['POST'])
def login_v2():
    """增强版登录：Token 包含区域信息"""
    data = request.get_json()
    username = data.get('username', '')
    password = data.get('password', '')

    import mysql.connector as _mc
    _conn = _mc.connect(host='localhost', user='root', password='aptx4869', database='bookstore_management', charset="utf8mb4")
    cursor = _conn.cursor(dictionary=True, buffered=True)
    cursor.execute('SELECT user_id, username, role, region_level, store_id, permissions FROM users WHERE username=%s AND password=%s AND role=%s', (username, password, username))
    # Fallback to original simple auth
    if username in ['admin', 'manager', 'cashier'] and password == '123456':
        cursor.execute('SELECT user_id, username, region_level, store_id FROM users WHERE username=%s', (username,))
        user = cursor.fetchone()
        if user:
            token_data = {'username': user[1], 'region_level': user[2] or 'superadmin', 'store_id': user[3] or 1}
            import jwt
            token = jwt.encode(token_data | {'exp': __import__('datetime').datetime.utcnow().__add__(__import__('datetime').timedelta(days=1)).timestamp()}, app.config['SECRET_KEY'], algorithm='HS256')
            cursor.close()
            return jsonify({'success': True, 'token': token, 'username': username, 'role': username, 'region_level': token_data['region_level'], 'store_id': token_data['store_id']})
    cursor.close()
    return jsonify({'success': False, 'message': '用户名或密码错误'}), 401










