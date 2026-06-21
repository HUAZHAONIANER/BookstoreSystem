"""
书店图书管理系统 - Flask后端API
作者：杨炜圣
版本：1.0.0
描述：完整的书店图书管理后端服务
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_mysqldb import MySQL
from nosql_sync import nosql_sync
from datetime import datetime, timedelta
import os
import logging
from decimal import Decimal
from functools import wraps
import jwt

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)
CORS(app)


# ── Gzip compression middleware ──
import gzip, io
@app.after_request
def gzip_response(response):
    accept = request.headers.get("Accept-Encoding", "")
    if "gzip" not in accept or response.content_type is None or "text" not in response.content_type and "json" not in response.content_type:
        return response
    response.direct_passthrough = False
    gzip_buffer = io.BytesIO()
    gzip_file = gzip.GzipFile(mode="wb", fileobj=gzip_buffer, compresslevel=4)
    gzip_file.write(response.get_data())
    gzip_file.close()
    response.set_data(gzip_buffer.getvalue())
    response.headers["Content-Encoding"] = "gzip"
    response.headers["Content-Length"] = str(len(response.get_data()))
    return response


# 数据库配置
app.config['MYSQL_HOST'] = os.environ.get('DB_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('DB_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('DB_PASSWORD', 'aptx4869')
app.config['MYSQL_DB'] = 'bookstore_management'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['MYSQL_CHARSET'] = 'utf8mb4'
app.config['JSON_AS_ASCII'] = False

# JWT配置
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'bookstore-secret-key-2025')

# 初始化MySQL
mysql = MySQL(app)


def api_handler(f):
    """Wrap route handlers to catch + log exceptions, return JSON error."""
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            logger.error('%s failure: %%s' % f.__name__, str(e))
            return jsonify({'success': False, 'message': str(e)}), 500
    return decorated

@app.after_request
def add_utf8_header(response):
    response.headers["Content-Type"] = response.content_type + "; charset=utf-8"
    return response

# 工具函数
def decimal_to_float(data):
    #将Decimal类型转换为float，用于JSON序列化
    if isinstance(data, list):
        return [{k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()} for row in data]
    elif isinstance(data, dict):
        return {k: float(v) if isinstance(v, Decimal) else v for k, v in data.items()}
    return data


def generate_token(username):
    #生成JWT令牌
    payload = {
        'username': username,
        'exp': datetime.utcnow() + timedelta(days=1)
    }
    try:
        cu = mysql.connection.cursor()
        cu.execute("SELECT region_level, store_id FROM users WHERE username=%s", (username,))
        u = cu.fetchone()
        if u:
            payload['region_level'] = u['region_level'] if u.get('region_level') else 'superadmin'
            payload['store_id'] = u['store_id'] if u.get('store_id') else 1
        cu.close()
    except:
        payload['region_level'] = 'superadmin'
        payload['store_id'] = 1
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')


def token_required(f):
    #JWT令牌验证装饰器
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        try:
            jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token is invalid!'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/api/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    username = data.get('username', '')
    password = data.get('password', '')
    
    if username in ['admin', 'manager', 'cashier'] and password == '123456':
        token = generate_token(username)
        write_audit_log('info', 'auth', 'login', username, f'用户 {username} 登录成功')
        return jsonify({
            'success': True,
            'token': token,
            'username': username,
            'role': username
        })
    else:
        return jsonify({
            'success': False,
            'message': '用户名或密码错误'
        }), 401

@app.route('/api/books', methods=['GET'])
def get_books():
    """获取图书列表，支持搜索和分页"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    search = request.args.get('search', '')
    category_id = request.args.get('category_id')
    publisher_id = request.args.get('publisher_id')
    
    cursor = mysql.connection.cursor()
    where_conditions = []
    params = []
    
    if search:
        where_conditions.append("(b.book_name LIKE %s OR b.author LIKE %s OR b.isbn LIKE %s)")
        params.extend(['%' + search + '%'] * 3)
    if category_id:
        where_conditions.append("b.category_id = %s")
        params.append(category_id)
    if publisher_id:
        where_conditions.append("b.publisher_id = %s")
        params.append(publisher_id)
    
    where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
    
    cursor.execute("SELECT COUNT(*) as total FROM books b LEFT JOIN publishers p ON b.publisher_id = p.publisher_id LEFT JOIN book_categories c ON b.category_id = c.category_id " + where_clause, params)
    total = cursor.fetchone()['total']
    
    offset = (page - 1) * per_page
    cursor.execute("SELECT b.*, p.publisher_name, c.category_name, CASE WHEN b.current_stock <= 10 THEN 'low' WHEN b.current_stock <= 20 THEN 'medium' ELSE 'high' END as stock_status FROM books b LEFT JOIN publishers p ON b.publisher_id = p.publisher_id LEFT JOIN book_categories c ON b.category_id = c.category_id " + where_clause + " ORDER BY b.created_at DESC LIMIT %s OFFSET %s", params + [per_page, offset])
    books = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(books),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })


@app.route('/api/books/<isbn>', methods=['GET'])
@token_required
@api_handler
def get_book(isbn):
    #获取单本图书详情
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT 
            b.*,
            p.publisher_name,
            c.category_name
        FROM books b
        LEFT JOIN publishers p ON b.publisher_id = p.publisher_id
        LEFT JOIN book_categories c ON b.category_id = c.category_id
        WHERE b.isbn = %s
    """, (isbn,))
    book = cursor.fetchone()
    cursor.close()
    
    if not book:
        return jsonify({'success': False, 'message': '图书不存在'}), 404
        
    return jsonify({
        'success': True,
        'data': decimal_to_float(book)
    })

@app.route('/api/books', methods=['POST'])
@api_handler
@token_required
@api_handler
def create_book():
    #创建新图书
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    # 验证必填字段
    required_fields = ['isbn', 'book_name', 'author', 'publisher_id', 'price', 'add_quantity']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    
    # 验证ISBN长度
    if len(data['isbn']) != 13:
        return jsonify({'success': False, 'message': 'ISBN必须为13位'}), 400
    
    # 验证新增数量
    add_quantity = data.get('add_quantity', 0)
    if add_quantity <= 0:
        return jsonify({'success': False, 'message': '新增数量必须为正整数'}), 400
    
    cursor = mysql.connection.cursor()
    
    # 检查ISBN是否已存在
    cursor.execute("SELECT COUNT(*) as count FROM books WHERE isbn = %s", (data['isbn'],))
    if cursor.fetchone()['count'] > 0:
        cursor.close()
        return jsonify({'success': False, 'message': 'ISBN已存在'}), 400
    
    # Get active store for store_id
    cursor.execute("SELECT store_id FROM stores WHERE status = 'active' LIMIT 1")
    st = cursor.fetchone()
    store_id = list(st.values())[0] if st else 1

    # 插入图书数据
    cursor.execute("""
        INSERT INTO books 
        (isbn, book_name, author, publisher_id, category_id, price, publish_date, total_stock, current_stock, store_id, description, cover_image)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        data['isbn'], data['book_name'], data['author'], 
        data['publisher_id'], data.get('category_id'),
        data['price'], data.get('publish_date'),
        add_quantity, add_quantity, store_id,
        data.get('description'), data.get('cover_image')
    ))
    
    # 获取第一个可用仓库
    cursor.execute("SELECT warehouse_id FROM warehouses LIMIT 1")
    warehouse = cursor.fetchone()
    
    if warehouse:
        # 插入库存记录
        cursor.execute("""
            INSERT INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold)
            VALUES (%s, %s, %s, %s)
        """, (
            warehouse['warehouse_id'], data['isbn'], add_quantity,
            data.get('low_stock_threshold', 10)
        ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    write_audit_log('info', 'books', 'create', data.get('isbn', 'unknown'), f'创建图书: {data.get("book_name", "")}')
    return jsonify({
        'success': True,
        'message': '图书创建成功'
    })

@app.route('/api/books/<isbn>', methods=['PUT'])
@token_required
@api_handler
def update_book(isbn):
    #更新图书信息
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    cursor = mysql.connection.cursor()
    
    # 检查图书是否存在
    cursor.execute("SELECT COUNT(*) as count FROM books WHERE isbn = %s", (isbn,))
    if cursor.fetchone()['count'] == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '图书不存在'}), 404
    
    # 构建更新语句
    update_fields = []
    params = []
    
    for field in ['book_name', 'author', 'publisher_id', 'category_id', 
                 'price', 'publish_date', 'description', 'cover_image', 'current_stock']:
        if field in data and data[field] != '':
            update_fields.append(f"{field} = %s")
            params.append(data[field])
    
    if not update_fields:
        return jsonify({'success': False, 'message': '没有要更新的字段'}), 400
    
    params.append(isbn)
    query = f"UPDATE books SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE isbn = %s"
    
    cursor.execute(query, params)
    mysql.connection.commit()
    cursor.close()
    
    
    write_audit_log('info', 'books', 'update', isbn, f'更新图书: {data.get("book_name", isbn)}')
    return jsonify({
        'success': True,
        'message': '图书更新成功'
    })

@app.route('/api/books/<isbn>', methods=['DELETE'])
@token_required
@api_handler
def delete_book(isbn):
    #删除图书
    cursor = mysql.connection.cursor()
    
    # 删除关联记录，避免外键约束错误
    # 1. 删除库存变动日志
    cursor.execute("DELETE FROM inventory_logs WHERE isbn = %s", (isbn,))
    
    # 2. 删除销售明细
    cursor.execute("DELETE FROM sales_details WHERE isbn = %s", (isbn,))
    
    # 3. 删除进货明细
    cursor.execute("DELETE FROM purchase_details WHERE isbn = %s", (isbn,))
    
    # 4. 删除库存记录
    cursor.execute("DELETE FROM inventory WHERE isbn = %s", (isbn,))
    
    # 5. 最后删除图书
    cursor.execute("DELETE FROM books WHERE isbn = %s", (isbn,))
    
    if cursor.rowcount == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '图书不存在'}), 404
    
    mysql.connection.commit()
    cursor.close()
    
    
    write_audit_log('info', 'books', 'delete', isbn, f'删除图书: {isbn}')
    return jsonify({
        'success': True,
        'message': '图书删除成功'
    })

# 库存管理API
@app.route('/api/inventory', methods=['GET'])
@token_required
@api_handler
def get_inventory():
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    search = request.args.get('search', '')
    warehouse_id = request.args.get('warehouse_id')
    low_stock = request.args.get('low_stock') == 'true'
    cursor = mysql.connection.cursor()
    base = "FROM inventory i JOIN books b ON i.isbn=b.isbn JOIN warehouses w ON i.warehouse_id=w.warehouse_id"
    params = []
    conditions = []
    if search:
        conditions.append("(b.book_name LIKE %s OR b.isbn LIKE %s)")
        params.extend(['%' + search + '%'] * 2)
    if warehouse_id:
        conditions.append("i.warehouse_id=%s")
        params.append(warehouse_id)
    if low_stock:
        conditions.append("i.quantity<=i.low_stock_threshold")
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    cursor.execute("SELECT COUNT(*) as total " + base + where, params)
    total = cursor.fetchone()['total']
    offset = (page - 1) * per_page
    sel = "SELECT i.*,b.book_name,b.author,b.price,w.warehouse_name, CASE WHEN i.quantity<=i.low_stock_threshold THEN 'low' WHEN i.quantity<=i.low_stock_threshold*3 THEN 'medium' ELSE 'high' END as stock_status "
    cursor.execute(sel + base + where + " ORDER BY i.quantity ASC LIMIT %s OFFSET %s", params + [per_page, offset])
    inventory = cursor.fetchall()
    cursor.close()
    return jsonify({'success':True,'data':decimal_to_float(inventory),'pagination':{'page':page,'per_page':per_page,'total':total,'pages':(total+per_page-1)//per_page}})

@app.route('/api/inventory/<int:warehouse_id>/<string:isbn>', methods=['GET'])
@token_required
@api_handler
def get_inventory_item(warehouse_id, isbn):
    #获取单个库存记录
    cursor = mysql.connection.cursor()
    
    cursor.execute("""
        SELECT 
            i.*, 
            b.book_name, 
            b.author, 
            w.warehouse_name
        FROM inventory i
        JOIN books b ON i.isbn = b.isbn
        JOIN warehouses w ON i.warehouse_id = w.warehouse_id
        WHERE i.warehouse_id = %s AND i.isbn = %s
    """, (warehouse_id, isbn))
    
    inventory_item = cursor.fetchone()
    cursor.close()
    
    if not inventory_item:
        return jsonify({'success': False, 'message': '库存记录不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(inventory_item)
    })

@app.route('/api/inventory', methods=['POST'])
@token_required
@api_handler
def add_inventory():
    #添加库存记录
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    required_fields = ['warehouse_id', 'isbn', 'quantity']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    
    cursor = mysql.connection.cursor()
    
    # 检查库存记录是否已存在
    cursor.execute("""
        SELECT COUNT(*) as count 
        FROM inventory 
        WHERE warehouse_id = %s AND isbn = %s
    """, (data['warehouse_id'], data['isbn']))
    
    if cursor.fetchone()['count'] > 0:
        cursor.close()
        return jsonify({'success': False, 'message': '库存记录已存在'}), 400
    
    # 插入库存记录
    cursor.execute("""
        INSERT INTO inventory 
        (warehouse_id, isbn, quantity, low_stock_threshold)
        VALUES (%s, %s, %s, %s)
    """, (
        data['warehouse_id'], data['isbn'], data['quantity'],
        data.get('low_stock_threshold', 10)
    ))
    
    # 更新图书总库存
    cursor.execute("""
        UPDATE books SET 
            total_stock = total_stock + %s,
            current_stock = current_stock + %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE isbn = %s
    """, (data['quantity'], data['quantity'], data['isbn']))
    
    # 记录库存变动日志
    cursor.execute("""
        INSERT INTO inventory_logs 
        (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        data['isbn'], data['warehouse_id'], 'add', data['quantity'],
        0, data['quantity'], '新增库存记录'
    ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '库存记录添加成功'
    })

@app.route('/api/inventory/<int:warehouse_id>/<string:isbn>', methods=['PUT'])
@token_required
@api_handler
def update_inventory(warehouse_id, isbn):
    #更新库存记录
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    if not data.get('quantity') is None:
        if data['quantity'] < 0:
            return jsonify({'success': False, 'message': '库存数量不能为负数'}), 400
    
    cursor = mysql.connection.cursor()
    
    # 检查库存记录是否存在
    cursor.execute("""
        SELECT quantity FROM inventory 
        WHERE warehouse_id = %s AND isbn = %s
    """, (warehouse_id, isbn))
    
    current = cursor.fetchone()
    if not current:
        cursor.close()
        return jsonify({'success': False, 'message': '库存记录不存在'}), 404
    
    # 构建更新语句
    update_fields = []
    params = []
    
    if not data.get('quantity') is None:
        update_fields.append("quantity = %s")
        params.append(data['quantity'])
    
    if data.get('low_stock_threshold') is not None:
        update_fields.append("low_stock_threshold = %s")
        params.append(data['low_stock_threshold'])
    
    if not update_fields:
        cursor.close()
        return jsonify({'success': False, 'message': '没有要更新的字段'}), 400
    
    params.extend([warehouse_id, isbn])
    query = f"""
        UPDATE inventory 
        SET {', '.join(update_fields)}, last_updated = CURRENT_TIMESTAMP 
        WHERE warehouse_id = %s AND isbn = %s
    """
    
    cursor.execute(query, params)
    
    # 更新图书总库存
    if data.get('quantity') is not None:
        quantity_change = data['quantity'] - current['quantity']
        cursor.execute("""
            UPDATE books SET 
                total_stock = total_stock + %s,
                current_stock = current_stock + %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE isbn = %s
        """, (quantity_change, quantity_change, isbn))
        
        # 记录库存变动日志
        cursor.execute("""
            INSERT INTO inventory_logs 
            (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            isbn, warehouse_id, 'update', quantity_change,
            current['quantity'], data['quantity'], '更新库存记录'
        ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '库存记录更新成功'
    })

@app.route('/api/inventory/<int:warehouse_id>/<string:isbn>', methods=['DELETE'])
@token_required
@api_handler
def delete_inventory(warehouse_id, isbn):
    #删除库存记录
    cursor = mysql.connection.cursor()
    
    # 检查库存记录是否存在
    cursor.execute("""
        SELECT quantity FROM inventory 
        WHERE warehouse_id = %s AND isbn = %s
    """, (warehouse_id, isbn))
    
    current = cursor.fetchone()
    if not current:
        cursor.close()
        return jsonify({'success': False, 'message': '库存记录不存在'}), 404
    
    # 删除库存记录
    cursor.execute("""
        DELETE FROM inventory 
        WHERE warehouse_id = %s AND isbn = %s
    """, (warehouse_id, isbn))
    
    # 更新图书总库存
    cursor.execute("""
        UPDATE books SET 
            total_stock = total_stock - %s,
            current_stock = current_stock - %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE isbn = %s
    """, (current['quantity'], current['quantity'], isbn))
    
    # 记录库存变动日志
    cursor.execute("""
        INSERT INTO inventory_logs 
        (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        isbn, warehouse_id, 'delete', -current['quantity'],
        current['quantity'], 0, '删除库存记录'
    ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '库存记录删除成功'
    })

@app.route('/api/inventory/adjust', methods=['POST'])
@api_handler
@token_required
@api_handler
def adjust_inventory():
    #调整库存
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    required_fields = ['warehouse_id', 'isbn', 'adjustment_quantity', 'reason']
    for field in required_fields:
        if data.get(field) is None or data.get(field) == '':
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    
    
    # Auto-fill warehouse_id from inventory if empty
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    cursor = mysql.connection.cursor()
    
    # 获取当前库存
    cursor.execute("""
        SELECT quantity FROM inventory 
        WHERE warehouse_id = %s AND isbn = %s
    """, (data['warehouse_id'], data['isbn']))
    
    current = cursor.fetchone()
    if not current:
        cursor.close()
        return jsonify({'success': False, 'message': '库存记录不存在'}), 404
    
    new_quantity = current['quantity'] + data['adjustment_quantity']
    
    if new_quantity < 0:
        cursor.close()
        return jsonify({'success': False, 'message': '调整后库存不能为负数'}), 400
    
    # 更新库存
    cursor.execute("""
        UPDATE inventory SET quantity = %s, last_updated = CURRENT_TIMESTAMP
        WHERE warehouse_id = %s AND isbn = %s
    """, (new_quantity, data['warehouse_id'], data['isbn']))
    
    # 更新图书总库存
    cursor.execute("""
        UPDATE books SET 
            current_stock = current_stock + %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE isbn = %s
    """, (data['adjustment_quantity'], data['isbn']))
    
    # 记录库存变动日志
    cursor.execute("""
        INSERT INTO inventory_logs 
        (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
        VALUES (%s, %s, 'adjustment', %s, %s, %s, %s)
    """, (
        data['isbn'], data['warehouse_id'], data['adjustment_quantity'],
        current['quantity'], new_quantity, data['reason']
    ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '库存调整成功'
    })

# 进货管理API
@app.route('/api/purchases', methods=['GET'])
@token_required
@api_handler
def get_purchases():
    #获取进货单列表
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    status = request.args.get('status')
    supplier_id = request.args.get('supplier_id')
    
    cursor = mysql.connection.cursor()
    
    query = """
        SELECT 
            po.*,
            s.supplier_name,
            COUNT(pd.detail_id) as item_count
        FROM purchase_orders po
        JOIN suppliers s ON po.supplier_id = s.supplier_id
        LEFT JOIN purchase_details pd ON po.purchase_id = pd.purchase_id
    """
    
    params = []
    conditions = []
    
    if status:
        conditions.append("po.status = %s")
        params.append(status)
    
    if supplier_id:
        conditions.append("po.supplier_id = %s")
        params.append(supplier_id)
    
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    
    query += " GROUP BY po.purchase_id ORDER BY po.created_at DESC"
    
    # 获取总记录数
    count_query = f"SELECT COUNT(*) as total FROM purchase_orders po {'WHERE ' + ' AND '.join(conditions) if conditions else ''}"
    cursor.execute(count_query, params[:len(conditions)] if conditions else ())
    total = cursor.fetchone()['total']
    
    # 获取分页数据
    offset = (page - 1) * per_page
    query += " LIMIT %s OFFSET %s"
    params.extend([per_page, offset])
    
    cursor.execute(query, params)
    purchases = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(purchases),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })

@app.route('/api/purchases', methods=['POST'])
@token_required
@api_handler
def create_purchase():
    #创建进货单
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    required_fields = ['supplier_id', 'items']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    
    if not data['items']:
        return jsonify({'success': False, 'message': '进货单不能为空'}), 400
    
    cursor = mysql.connection.cursor()
    
    # 调用存储过程生成进货单号
    cursor.execute("CALL GeneratePurchaseOrderId(@order_id)")
    cursor.execute("SELECT @order_id as order_id")
    order_id = cursor.fetchone()['order_id']
    
    # 计算总金额
    total_amount = 0
    for item in data['items']:
        total_amount += item['quantity'] * item['unit_price']
    
    # 插入进货单
    cursor.execute("""
        INSERT INTO purchase_orders (purchase_id, supplier_id, total_amount, notes, operator_id)
        VALUES (%s, %s, %s, %s, %s)
    """, (order_id, data['supplier_id'], total_amount, 
          data.get('notes'), data.get('operator_id', 'admin')))
    
    # 获取第一个可用仓库
    cursor.execute("SELECT warehouse_id FROM warehouses LIMIT 1")
    warehouse = cursor.fetchone()
    
    if not warehouse:
        cursor.close()
        return jsonify({'success': False, 'message': '没有可用的仓库'}), 400
    
    warehouse_id = warehouse['warehouse_id']
    
    # 插入进货明细并更新库存
    for item in data['items']:
        subtotal = item['quantity'] * item['unit_price']
        cursor.execute("""
            INSERT INTO purchase_details (purchase_id, isbn, quantity, unit_price, subtotal)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, item['isbn'], item['quantity'], 
              item['unit_price'], subtotal))
    
    # 更新图书库存
    for item in data['items']:
        # 更新库存表
        cursor.execute("""
            INSERT INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
            quantity = quantity + %s, 
            last_updated = CURRENT_TIMESTAMP
        """, (warehouse_id, item['isbn'], item['quantity'], 10, item['quantity']))
        
        # 更新图书表的当前库存
        cursor.execute("""
            UPDATE books SET 
            total_stock = total_stock + %s, 
            current_stock = current_stock + %s,
            updated_at = CURRENT_TIMESTAMP
            WHERE isbn = %s
        """, (item['quantity'], item['quantity'], item['isbn']))
        
        # 记录库存变动日志
        cursor.execute("""
            INSERT INTO inventory_logs 
            (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            item['isbn'], warehouse_id, 'purchase', item['quantity'],
            0, item['quantity'], f'进货单 {order_id}'
        ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    write_audit_log('info', 'purchases', 'create', data.get('operator_id', 'system'), f'创建进货单: {order_id}, 金额: {total_amount}')
    return jsonify({
        'success': True,
        'message': '进货单创建成功',
        'data': {'purchase_id': order_id}
    })

@app.route('/api/purchases/<purchase_id>', methods=['GET'])
@token_required
@api_handler
def get_purchase_detail(purchase_id):
    #获取进货单详情
    cursor = mysql.connection.cursor()
    
    # 获取进货单基本信息
    cursor.execute("""
        SELECT po.*, s.supplier_name
        FROM purchase_orders po
        JOIN suppliers s ON po.supplier_id = s.supplier_id
        WHERE po.purchase_id = %s
    """, (purchase_id,))
    purchase = cursor.fetchone()
    
    if not purchase:
        cursor.close()
        return jsonify({'success': False, 'message': '进货单不存在'}), 404
    
    # 获取进货明细
    cursor.execute("""
        SELECT pd.*, b.book_name, b.author
        FROM purchase_details pd
        JOIN books b ON pd.isbn = b.isbn
        WHERE pd.purchase_id = %s
    """, (purchase_id,))
    details = cursor.fetchall()
    
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': {
            'purchase': decimal_to_float(purchase),
            'details': decimal_to_float(details)
        }
    })

# 销售管理API
@app.route('/api/sales', methods=['GET'])
@token_required
@api_handler
def get_sales():
    """获取销售单列表"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    payment_method = request.args.get('payment_method')
    
    cursor = mysql.connection.cursor()
    
    query = """
        SELECT 
            so.*,
            m.member_name,
            m.phone as member_phone,
            COUNT(sd.detail_id) as item_count
        FROM sales_orders so
        LEFT JOIN members m ON so.member_id = m.member_id
        LEFT JOIN sales_details sd ON so.sales_id = sd.sales_id
    """
    
    params = []
    conditions = []
    
    if start_date:
        conditions.append("DATE(so.sales_date) >= %s")
        params.append(start_date)
    
    if end_date:
        conditions.append("DATE(so.sales_date) <= %s")
        params.append(end_date)
    
    if payment_method:
        conditions.append("so.payment_method = %s")
        params.append(payment_method)
    
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    
    query += " GROUP BY so.sales_id ORDER BY so.created_at DESC"
    
    # 获取总记录数
    count_query = f"SELECT COUNT(*) as total FROM sales_orders so {'WHERE ' + ' AND '.join(conditions) if conditions else ''}"
    cursor.execute(count_query, params[:len(conditions)] if conditions else ())
    total = cursor.fetchone()['total']
    
    # 获取分页数据
    offset = (page - 1) * per_page
    query += " LIMIT %s OFFSET %s"
    params.extend([per_page, offset])
    
    cursor.execute(query, params)
    sales = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(sales),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })

@app.route('/api/sales', methods=['POST'])
@token_required
@api_handler
def create_sale():
    #创建销售单
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    required_fields = ['items', 'payment_method']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} 不能为空'}), 400
    
    if not data['items']:
        return jsonify({'success': False, 'message': '销售单不能为空'}), 400
    
    cursor = mysql.connection.cursor()
    
    # 调用存储过程生成销售单号
    cursor.execute("CALL GenerateSalesOrderId(@order_id)")
    cursor.execute("SELECT @order_id as order_id")
    order_id = cursor.fetchone()['order_id']
    
    # 计算金额
    total_amount = 0
    for item in data['items']:
        total_amount += item['quantity'] * item['unit_price']
    
    discount_amount = data.get('discount_amount', 0)
    actual_total = total_amount - discount_amount
    
    # 检查库存是否充足
    for item in data['items']:
        cursor.execute("SELECT current_stock FROM books WHERE isbn = %s", (item['isbn'],))
        book = cursor.fetchone()
        if not book:
            raise Exception(f"图书 {item['isbn']} 不存在")
        if book['current_stock'] < item['quantity']:
            raise Exception(f"图书 {item['isbn']} 库存不足，当前库存: {book['current_stock']}")
    
    # 插入销售单
    # ?????
    cursor.execute("""
        INSERT INTO sales_orders 
        (sales_id, member_id, total_amount, 
         payment_method, notes, operator_id)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        order_id, data.get('member_id'), actual_total, 
        data['payment_method'],
        data.get('notes'), data.get('operator_id', 1)
    ))
    # 获取第一个可用仓库
    cursor.execute("SELECT warehouse_id FROM warehouses LIMIT 1")
    warehouse = cursor.fetchone()
    
    if not warehouse:
        raise Exception('没有可用的仓库')
    
    warehouse_id = warehouse['warehouse_id']
    
    # 插入销售明细并更新库存
    for item in data['items']:
        subtotal = item['quantity'] * item['unit_price']
        cursor.execute("""
            INSERT INTO sales_details (sales_id, isbn, quantity, unit_price, subtotal)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, item['isbn'], item['quantity'], item['unit_price'], subtotal))
        
        # 更新库存表
        cursor.execute("""
            UPDATE inventory 
            SET quantity = quantity - %s, 
                last_updated = CURRENT_TIMESTAMP
            WHERE warehouse_id = %s AND isbn = %s
        """, (item['quantity'], warehouse_id, item['isbn']))
        
        # 更新图书表的当前库存
        cursor.execute("""
            UPDATE books SET 
            current_stock = current_stock - %s,
            updated_at = CURRENT_TIMESTAMP
            WHERE isbn = %s
        """, (item['quantity'], item['isbn']))
        
        # 记录库存变动日志
        cursor.execute("""
            INSERT INTO inventory_logs 
            (isbn, warehouse_id, change_type, change_quantity, old_quantity, new_quantity, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            item['isbn'], warehouse_id, 'sale', -item['quantity'],
            0, 0, f'销售单 {order_id}'
        ))
    
    # 更新会员积分和消费金额
    if data.get('member_id'):
        cursor.execute("""
            UPDATE members SET 
            total_spent = total_spent + %s,
            points = points + FLOOR(%s / 10)
            WHERE member_id = %s
        """, (actual_total, actual_total, data['member_id']))
    
    mysql.connection.commit()
    cursor.close()
    
    
    write_audit_log('info', 'sales', 'create', data.get('operator_id', 'system'), f'创建销售单: {order_id}, 金额: {actual_total}')
    return jsonify({
        'success': True,
        'message': '销售单创建成功',
        'data': {'sales_id': order_id}
    })

@app.route('/api/sales/<sales_id>', methods=['GET'])
@token_required
@api_handler
def get_sale_detail(sales_id):
    #获取销售单详情
    cursor = mysql.connection.cursor()
    
    # 获取销售单基本信息
    cursor.execute("""
        SELECT so.*, m.member_name, m.phone as member_phone
        FROM sales_orders so
        LEFT JOIN members m ON so.member_id = m.member_id
        WHERE so.sales_id = %s
    """, (sales_id,))
    sale = cursor.fetchone()
    
    if not sale:
        cursor.close()
        return jsonify({'success': False, 'message': '销售单不存在'}), 404
    
    # 获取销售明细
    cursor.execute("""
        SELECT sd.*, b.book_name, b.author
        FROM sales_details sd
        JOIN books b ON sd.isbn = b.isbn
        WHERE sd.sales_id = %s
    """, (sales_id,))
    details = cursor.fetchall()
    
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': {
            'sale': decimal_to_float(sale),
            'details': decimal_to_float(details)
        }
    })

# 基础数据API
@app.route('/api/categories', methods=['GET'])
@token_required
@api_handler
def get_categories():
    #获取图书分类列表
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM book_categories ORDER BY category_name")
    categories = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': categories
    })

@app.route('/api/categories', methods=['POST'])
@token_required
@api_handler
def create_category():
    data = request.get_json()
    if not data.get('category_name'):
        return jsonify({'success': False, 'message': '????????'}), 400
    cursor = mysql.connection.cursor()
    cursor.execute("INSERT INTO book_categories (category_name, parent_id) VALUES (%s, %s)",
                   (data['category_name'], data.get('parent_id')))
    mysql.connection.commit()
    cursor.close()
    return jsonify({'success': True, 'message': '??????'})

@app.route('/api/categories/<int:category_id>', methods=['DELETE'])
@token_required
@api_handler
def delete_category(category_id):
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM book_categories WHERE category_id = %s", (category_id,))
    if cursor.rowcount == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '?????'}), 404
    mysql.connection.commit()
    cursor.close()
    return jsonify({'success': True, 'message': '??????'})

@app.route('/api/publishers', methods=['GET'])
@token_required
@api_handler
def get_publishers():
    #获取出版社列表
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM publishers ORDER BY publisher_name")
    publishers = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': publishers
    })

@app.route('/api/publishers', methods=['POST'])
@token_required
@api_handler
def create_publisher():
    data = request.get_json()
    if not data.get('publisher_name'):
        return jsonify({'success': False, 'message': '?????????'}), 400
    cursor = mysql.connection.cursor()
    cursor.execute("INSERT INTO publishers (publisher_name, contact_phone, contact_email, address) VALUES (%s, %s, %s, %s)",
                   (data['publisher_name'], data.get('contact_phone', ''), data.get('contact_email', ''), data.get('address', '')))
    mysql.connection.commit()
    cursor.close()
    return jsonify({'success': True, 'message': '???????'})

@app.route('/api/publishers/<int:publisher_id>', methods=['DELETE'])
@token_required
@api_handler
def delete_publisher(publisher_id):
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM publishers WHERE publisher_id = %s", (publisher_id,))
    if cursor.rowcount == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '??????'}), 404
    mysql.connection.commit()
    cursor.close()
    return jsonify({'success': True, 'message': '???????'})

@app.route('/api/suppliers', methods=['GET'])
@token_required
@api_handler
def get_suppliers():
    #获取供应商列表
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM suppliers ORDER BY supplier_name")
    suppliers = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': suppliers
    })

@app.route('/api/suppliers', methods=['POST'])
@token_required
@api_handler
def create_supplier():
    #创建供应商
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    if not data.get('supplier_name'):
        return jsonify({'success': False, 'message': '供应商名称不能为空'}), 400
    
    cursor = mysql.connection.cursor()
    cursor.execute("""
        INSERT INTO suppliers 
        (supplier_name, contact_person, contact_phone, address, settlement_period, status)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        data['supplier_name'],
        data.get('contact_person', ''),
        data.get('contact_phone', ''),
        data.get('address', ''),
        data.get('settlement_period', 'monthly'),
        data.get('status', 'active')
    ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '供应商创建成功'
    })

@app.route('/api/suppliers/<int:supplier_id>', methods=['GET'])
@token_required
@api_handler
def get_supplier(supplier_id):
    #获取单个供应商信息
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM suppliers WHERE supplier_id = %s", (supplier_id,))
    supplier = cursor.fetchone()
    cursor.close()
    
    if not supplier:
        return jsonify({'success': False, 'message': '供应商不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': supplier
    })

@app.route('/api/suppliers/<int:supplier_id>', methods=['PUT'])
@token_required
@api_handler
def update_supplier(supplier_id):
    #更新供应商信息
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    cursor = mysql.connection.cursor()
    
    # 检查供应商是否存在
    cursor.execute("SELECT COUNT(*) as count FROM suppliers WHERE supplier_id = %s", (supplier_id,))
    if cursor.fetchone()['count'] == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '供应商不存在'}), 404
    
    # 构建更新语句
    update_fields = []
    params = []
    
    for field in ['supplier_name', 'contact_person', 'contact_phone', 'address', 'settlement_period', 'status']:
        if field in data:
            update_fields.append(f"{field} = %s")
            params.append(data[field])
    
    if not update_fields:
        cursor.close()
        return jsonify({'success': False, 'message': '没有要更新的字段'}), 400
    
    params.append(supplier_id)
    query = f"UPDATE suppliers SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE supplier_id = %s"
    
    cursor.execute(query, params)
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '供应商更新成功'
    })

@app.route('/api/suppliers/<int:supplier_id>', methods=['DELETE'])
@token_required
@api_handler
def delete_supplier(supplier_id):
    #删除供应商
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM suppliers WHERE supplier_id = %s", (supplier_id,))
    
    if cursor.rowcount == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '供应商不存在'}), 404
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '供应商删除成功'
    })

@app.route('/api/warehouses', methods=['GET'])
@token_required
@api_handler
def get_warehouses():
    #获取仓库列表
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM warehouses WHERE status = 'active' ORDER BY warehouse_name")
    warehouses = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': warehouses
    })

@app.route('/api/members', methods=['GET'])
@token_required
@api_handler
def get_members():
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    search = request.args.get('search', '')
    cursor = mysql.connection.cursor()
    base = "FROM members"
    params = []
    if search:
        base += " WHERE member_name LIKE %s OR phone LIKE %s"
        params = ['%' + search + '%', '%' + search + '%']
    cursor.execute("SELECT COUNT(*) as total " + base, params)
    total = cursor.fetchone()['total']
    offset = (page - 1) * per_page
    cursor.execute("SELECT * " + base + " ORDER BY created_at DESC LIMIT %s OFFSET %s", params + [per_page, offset])
    members = cursor.fetchall()
    cursor.close()
    return jsonify({
        'success': True,
        'data': decimal_to_float(members),
        'pagination': {'page': page, 'per_page': per_page, 'total': total, 'pages': (total + per_page - 1) // per_page}
    })

@app.route('/api/members', methods=['POST'])
@token_required
@api_handler
def create_member():
    #创建会员
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    if not data.get('member_name'):
        return jsonify({'success': False, 'message': '会员姓名不能为空'}), 400
    
    cursor = mysql.connection.cursor()
    cursor.execute("""
        INSERT INTO members (member_name, phone, email, membership_level)
        VALUES (%s, %s, %s, %s)
    """, (
        data['member_name'],
        data.get('phone', ''),
        data.get('email', ''),
        data.get('membership_level', 'bronze')
    ))
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '会员创建成功'
    })

@app.route('/api/members/<int:member_id>', methods=['GET'])
@token_required
@api_handler
def get_member(member_id):
    #获取单个会员信息
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
    member = cursor.fetchone()
    cursor.close()
    
    if not member:
        return jsonify({'success': False, 'message': '会员不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(member)
    })

@app.route('/api/members/<int:member_id>', methods=['PUT'])
@token_required
@api_handler
def update_member(member_id):
    #更新会员信息
    data = request.get_json()
    # Auto-fill warehouse_id from ISBN if missing
    if not data.get("warehouse_id") and data.get("isbn"):
        c2 = mysql.connection.cursor()
        c2.execute("SELECT warehouse_id FROM inventory WHERE isbn = %s LIMIT 1", (data["isbn"],))
        inv_rec = c2.fetchone()
        c2.close()
        if inv_rec:
            data["warehouse_id"] = list(inv_rec.values())[0]
    
    
    cursor = mysql.connection.cursor()
    
    # 检查会员是否存在
    cursor.execute("SELECT COUNT(*) as count FROM members WHERE member_id = %s", (member_id,))
    if cursor.fetchone()['count'] == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '会员不存在'}), 404
    
    # 构建更新语句
    update_fields = []
    params = []
    
    for field in ['member_name', 'phone', 'email', 'membership_level']:
        if field in data:
            update_fields.append(f"{field} = %s")
            params.append(data[field])
    
    if not update_fields:
        cursor.close()
        return jsonify({'success': False, 'message': '没有要更新的字段'}), 400
    
    params.append(member_id)
    query = f"UPDATE members SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE member_id = %s"
    
    cursor.execute(query, params)
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '会员更新成功'
    })

@app.route('/api/members/<int:member_id>', methods=['DELETE'])
@token_required
@api_handler
def delete_member(member_id):
    #删除会员
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
    
    if cursor.rowcount == 0:
        cursor.close()
        return jsonify({'success': False, 'message': '会员不存在'}), 404
    
    mysql.connection.commit()
    cursor.close()
    
    
    return jsonify({
        'success': True,
        'message': '会员删除成功'
    })

# 统计报表API
@app.route('/api/statistics/sales', methods=['GET'])
@token_required
@api_handler
def get_sales_statistics():
    #获取销售统计
    start_date = request.args.get('start_date', 
                                (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    cursor = mysql.connection.cursor()
    
    # 销售统计
    cursor.execute("""
        SELECT 
            DATE(sales_date) as date,
            COUNT(*) as order_count,
            SUM(total_amount) as revenue,
            payment_method
        FROM sales_orders
        WHERE DATE(sales_date) BETWEEN %s AND %s
        AND 1=1
        GROUP BY DATE(sales_date), payment_method
        ORDER BY date DESC
    """, (start_date, end_date))
    
    statistics = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': decimal_to_float(statistics)
    })

@app.route('/api/statistics/inventory', methods=['GET'])
@token_required
@api_handler
def get_inventory_statistics():
    #获取库存统计
    cursor = mysql.connection.cursor()
    
    # 库存统计
    cursor.execute("""
        SELECT 
            COUNT(*) as total_books,
            COALESCE(SUM(current_stock),0) as total_stock,
            SUM(CASE WHEN current_stock <= 5 THEN 1 ELSE 0 END) as low_stock_books,
            SUM(CASE WHEN current_stock = 0 THEN 1 ELSE 0 END) as out_of_stock_books
        FROM books
    """)
    
    stats = cursor.fetchone()
    cursor.execute("SELECT COALESCE(SUM(total_amount),0) AS total FROM sales_orders")
    sales_row = cursor.fetchone()
    sales_val = sales_row['total'] if isinstance(sales_row, dict) else sales_row[0]
    total_sales = float(sales_val or 0)
    cursor.close()
    return jsonify({
        "success": True,
        "data": {
            "total_books": int(stats['total_books']),
            "total_stock": float(stats['total_stock'] or 0),
            "low_stock_books": int(stats['low_stock_books']),
            "out_of_stock_books": int(stats['out_of_stock_books']),
            "total_sales": total_sales
        }
    })

@app.route('/api/statistics/purchases', methods=['GET'])
@token_required
@api_handler
def get_purchases_statistics():
    #获取进货统计
    start_date = request.args.get('start_date', 
                                (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    cursor = mysql.connection.cursor()
    
    # 进货统计
    cursor.execute("""
        SELECT 
            DATE(order_date) as date,
            COUNT(*) as order_count,
            SUM(total_amount) as total_amount,
            status
        FROM purchase_orders
        WHERE DATE(order_date) BETWEEN %s AND %s
        GROUP BY DATE(order_date), status
        ORDER BY date DESC
    """, (start_date, end_date))
    
    daily_stats = cursor.fetchall()
    
    # 供应商统计
    cursor.execute("""
        SELECT 
            s.supplier_name,
            COUNT(*) as order_count,
            SUM(po.total_amount) as total_amount
        FROM purchase_orders po
        JOIN suppliers s ON po.supplier_id = s.supplier_id
        WHERE DATE(po.order_date) BETWEEN %s AND %s
        GROUP BY s.supplier_name
        ORDER BY total_amount DESC
    """, (start_date, end_date))
    
    supplier_stats = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': {
            'daily_stats': decimal_to_float(daily_stats),
            'supplier_stats': decimal_to_float(supplier_stats)
        }
    })

@app.route('/api/statistics/members', methods=['GET'])
@token_required
@api_handler
def get_members_statistics():
    #获取会员消费统计
    start_date = request.args.get('start_date', 
                                (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    cursor = mysql.connection.cursor()
    
    # 会员消费排名
    cursor.execute("""
        SELECT 
            m.member_id,
            m.member_name,
            m.membership_level,
            SUM(so.total_amount) as total_spent,
            m.points
        FROM members m
        JOIN sales_orders so ON m.member_id = so.member_id
        WHERE DATE(so.sales_date) BETWEEN %s AND %s
        AND 1=1
        GROUP BY m.member_id, m.member_name, m.membership_level, m.points
        ORDER BY total_spent DESC
        LIMIT 10
    """, (start_date, end_date))
    
    top_members = cursor.fetchall()
    
    # 会员等级分布
    cursor.execute("""
        SELECT 
            membership_level,
            COUNT(*) as member_count,
            AVG(total_spent) as avg_spent
        FROM members
        GROUP BY membership_level
    """)
    
    level_distribution = cursor.fetchall()
    
    # 会员消费趋势
    cursor.execute("""
        SELECT 
            DATE(so.sales_date) as date,
            COUNT(DISTINCT so.member_id) as active_members,
            SUM(so.total_amount) as total_revenue
        FROM sales_orders so
        WHERE so.member_id IS NOT NULL
        AND DATE(so.sales_date) BETWEEN %s AND %s
        AND 1=1
        GROUP BY DATE(so.sales_date)
        ORDER BY date ASC
    """, (start_date, end_date))
    
    member_trend = cursor.fetchall()
    cursor.close()
    
    return jsonify({
        'success': True,
        'data': {
            'top_members': decimal_to_float(top_members),
            'level_distribution': decimal_to_float(level_distribution),
            'member_trend': decimal_to_float(member_trend)
        }
    })

# ============================================================
# V2 ??????????????????????
# ============================================================
@app.route('/api/v2/statistics/national/dashboard', methods=['GET'])
@token_required
@api_handler
def national_dashboard():
    """???????"""
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(current_stock),0) FROM books")
    r = cursor.fetchone()
    total_books = list(r.values())[0]
    total_stock = float(list(r.values())[1] or 0)
    cursor.execute("SELECT COUNT(*) FROM stores")
    store_count = list(cursor.fetchone().values())[0]
    cursor.execute("SELECT COUNT(*) FROM members")
    total_members = list(cursor.fetchone().values())[0]
    cursor.execute("SELECT COALESCE(SUM(total_amount),0) FROM sales_orders WHERE 1=1")
    total_sales = float(list(cursor.fetchone().values())[0] or 0)
    cursor.execute("SELECT COUNT(*) FROM books WHERE current_stock <= 10 AND current_stock > 0")
    low_stock_books = list(cursor.fetchone().values())[0]
    cursor.execute("SELECT COUNT(*) FROM books WHERE current_stock = 0")
    out_of_stock = list(cursor.fetchone().values())[0]
    cursor.close()
    return jsonify({'success': True, 'data': {
        "total_books": total_books, "total_stock": total_stock,
        "store_count": store_count, "total_members": total_members,
        "total_sales": total_sales, "low_stock_books": low_stock_books,
        "out_of_stock_books": out_of_stock
    }})

@app.route('/api/v2/statistics/national/books', methods=['GET'])
@token_required
@api_handler
def national_book_stats():
    """???????/????"""
    dim = request.args.get("dim", "area")
    cursor = mysql.connection.cursor()
    if dim == "area":
        cursor.execute("SELECT a.area_name as name, COUNT(DISTINCT i.isbn) as books, COALESCE(SUM(i.quantity),0) as stock FROM areas a LEFT JOIN provinces p ON a.area_id=p.area_id LEFT JOIN cities c ON p.province_id=c.province_id LEFT JOIN stores s ON c.city_id=s.city_id LEFT JOIN inventory i ON s.store_id=i.store_id LEFT JOIN books b ON i.isbn=b.isbn GROUP BY a.area_name ORDER BY books DESC")
    else:
        cursor.execute("SELECT p.province_name as name, COUNT(DISTINCT i.isbn) as books, COALESCE(SUM(i.quantity),0) as stock FROM provinces p LEFT JOIN cities c ON p.province_id=c.province_id LEFT JOIN stores s ON c.city_id=s.city_id LEFT JOIN inventory i ON s.store_id=i.store_id LEFT JOIN books b ON i.isbn=b.isbn LEFT JOIN areas a ON p.area_id=a.area_id GROUP BY p.province_name ORDER BY books DESC")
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
    """??????"""
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT COALESCE(SUM(total_amount),0), COUNT(*) FROM sales_orders WHERE 1=1")
    r = cursor.fetchone()
    cursor.close()
    vals = list(r.values()); return jsonify({'success': True, 'data': {'total_sales': float(vals[0] or 0), 'order_count': vals[1]}})

@app.route('/api/v2/statistics/national/inventory', methods=['GET'])
@token_required
@api_handler
def national_inventory_stats():
    """??????"""
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT COUNT(*), COALESCE(SUM(total_stock),0), COALESCE(SUM(current_stock),0) FROM books')
    r = cursor.fetchone()
    cursor.close()
    vals = list(r.values()); return jsonify({'success': True, 'data': {'total_books': vals[0], 'total_stock': float(vals[1] or 0), 'current_stock': float(vals[2] or 0)}})
# V2 ????????
@app.route('/api/v2/national/books', methods=['GET'])
@token_required
@api_handler
def national_books_search():
    """????????"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    search = request.args.get('search', '')
    dim = request.args.get('dim', 'area')
    region_name = request.args.get('region_name', '')

    cursor = mysql.connection.cursor()
    where_clauses = []
    params = []

    if search:
        where_clauses.append("(b.book_name LIKE %s OR b.author LIKE %s OR b.isbn LIKE %s)")
        params.extend(['%%' + search + '%%'] * 3)

    if dim == 'area' and region_name:
        where_clauses.append("a.area_name LIKE %s")
        params.append('%%' + region_name + '%%')
    elif dim == 'province' and region_name:
        where_clauses.append("p.province_name LIKE %s")
        params.append('%%' + region_name + '%%')

    where = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    cursor.execute(
        "SELECT COUNT(*) as total FROM books b "
        "LEFT JOIN stores s ON b.store_id = s.store_id "
        "LEFT JOIN cities c ON s.city_id = c.city_id "
        "LEFT JOIN provinces p ON c.province_id = p.province_id "
        "LEFT JOIN areas a ON p.area_id = a.area_id " + where, params
    )
    total = cursor.fetchone()['total']

    offset = (page - 1) * per_page
    cursor.execute(
        "SELECT b.isbn, b.book_name, b.author, b.price, "
        "COALESCE(b.current_stock,0) as total_stock, "
        "COALESCE(pub.publisher_name, '') as publisher_name, "
        "COALESCE(cat.category_name, '') as category_name "
        "FROM books b "
        "LEFT JOIN publishers pub ON b.publisher_id = pub.publisher_id "
        "LEFT JOIN book_categories cat ON b.category_id = cat.category_id "
        "LEFT JOIN stores s ON b.store_id = s.store_id "
        "LEFT JOIN cities c ON s.city_id = c.city_id "
        "LEFT JOIN provinces p ON c.province_id = p.province_id "
        "LEFT JOIN areas a ON p.area_id = a.area_id " +
        where + " ORDER BY b.created_at DESC LIMIT %s OFFSET %s",
        params + [per_page, offset]
    )
    rows = cursor.fetchall()
    cursor.close()
    return jsonify({
        'success': True,
        'data': decimal_to_float(rows),
        'pagination': {'page': page, 'per_page': per_page, 'total': total,
                       'pages': (total + per_page - 1) // per_page}
    })
# ============================================================
# ?????? API?matplotlib ???????????
# ============================================================
from io import BytesIO
import base64

def _get_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    # ??????
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    return plt, ticker

def _chart_not_available():
    return jsonify({"success": False, "message": "matplotlib ??????????????: pip install matplotlib"}), 501

@app.route("/api/charts/sales_trend", methods=["GET"])
@token_required
@api_handler
def chart_sales_trend():
    """?????????"""
    start_date = request.args.get("start_date", (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
    end_date = request.args.get("end_date", datetime.now().strftime("%Y-%m-%d"))

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT DATE(sales_date) as date, COALESCE(SUM(total_amount), 0) as revenue
        FROM sales_orders
        WHERE DATE(sales_date) BETWEEN %s AND %s
        GROUP BY DATE(sales_date) ORDER BY date ASC
    """, (start_date, end_date))
    rows = cursor.fetchall()
    cursor.close()

    dates = [str(r["date"])[5:] for r in rows] if rows else []
    revenues = [float(r["revenue"] or 0) for r in rows] if rows else []

    try: plt, ticker = _get_matplotlib()
    except ImportError: return _chart_not_available()
    fig, ax = plt.subplots(figsize=(12, 5))
    colors = ["#52c41a" if v > 0 else "#d9d9d9" for v in revenues]
    bars = ax.bar(range(len(dates)), revenues, color=colors, width=0.6)

    for bar, val in zip(bars, revenues):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(revenues) * 0.01,
                    f"{val:.0f}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(range(len(dates)))
    ax.set_xticklabels(dates, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("??? (?)", fontsize=12)
    ax.set_title(f"?????? ({start_date} ~ {end_date})", fontsize=14, fontweight="bold")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    return jsonify({"success": True, "data": {"image": f"data:image/png;base64,{img_base64}"}})


@app.route("/api/charts/purchases_trend", methods=["GET"])
@token_required
@api_handler
def chart_purchases_trend():
    """?????????"""
    start_date = request.args.get("start_date", (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
    end_date = request.args.get("end_date", datetime.now().strftime("%Y-%m-%d"))

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT DATE(order_date) as date, COALESCE(SUM(total_amount), 0) as total_amount
        FROM purchase_orders
        WHERE DATE(order_date) BETWEEN %s AND %s
        GROUP BY DATE(order_date) ORDER BY date ASC
    """, (start_date, end_date))
    rows = cursor.fetchall()
    cursor.close()

    dates = [str(r["date"])[5:] for r in rows] if rows else []
    amounts = [float(r["total_amount"] or 0) for r in rows] if rows else []

    try: plt, ticker = _get_matplotlib()
    except ImportError: return _chart_not_available()
    try: plt, ticker = _get_matplotlib()
    except ImportError: return _chart_not_available()
    fig, ax = plt.subplots(figsize=(12, 5))
    colors = ["#fa8c16" if v > 0 else "#d9d9d9" for v in amounts]
    bars = ax.bar(range(len(dates)), amounts, color=colors, width=0.6)

    for bar, val in zip(bars, amounts):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(amounts) * 0.01,
                    f"{val:.0f}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(range(len(dates)))
    ax.set_xticklabels(dates, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("??? (?)", fontsize=12)
    ax.set_title(f"?????? ({start_date} ~ {end_date})", fontsize=14, fontweight="bold")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    return jsonify({"success": True, "data": {"image": f"data:image/png;base64,{img_base64}"}})


@app.route("/api/charts/members_level", methods=["GET"])
@token_required
@api_handler
def chart_members_level():
    """????????"""
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT membership_level, COUNT(*) as cnt
        FROM members GROUP BY membership_level ORDER BY cnt DESC
    """)
    rows = cursor.fetchall()
    cursor.close()

    labels = [r["membership_level"] for r in rows]
    sizes = [r["cnt"] for r in rows]
    level_colors = {"gold": "#faad14", "silver": "#bfbfbf", "bronze": "#d4885e"}
    colors = [level_colors.get(l, "#1890ff") for l in labels]

    try: plt, ticker = _get_matplotlib()
    except ImportError: return _chart_not_available()
    fig, ax = plt.subplots(figsize=(6, 6))
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors,
                                       autopct="%1.1f%%", startangle=90,
                                       textprops={"fontsize": 12})
    ax.set_title("??????", fontsize=14, fontweight="bold")
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    return jsonify({"success": True, "data": {"image": f"data:image/png;base64,{img_base64}"}})


@app.route("/api/charts/supplier_ranking", methods=["GET"])
@token_required
@api_handler
def chart_supplier_ranking():
    """????????????"""
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT s.supplier_name, COALESCE(SUM(po.total_amount), 0) as total_amount
        FROM purchase_orders po
        JOIN suppliers s ON po.supplier_id = s.supplier_id
        GROUP BY s.supplier_name ORDER BY total_amount DESC LIMIT 10
    """)
    rows = cursor.fetchall()
    cursor.close()

    names = [r["supplier_name"][:10] for r in rows][::-1]
    amounts = [float(r["total_amount"] or 0) for r in rows][::-1]

    try: plt, ticker = _get_matplotlib()
    except ImportError: return _chart_not_available()
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(range(len(names)), amounts, color="#1677ff", height=0.6)

    for bar, val in zip(bars, amounts):
        ax.text(bar.get_width() + max(amounts) * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{val:,.0f}", va="center", fontsize=10)

    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=10)
    ax.set_xlabel("??? (?)", fontsize=12)
    ax.set_title("??????? TOP 10", fontsize=14, fontweight="bold")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    return jsonify({"success": True, "data": {"image": f"data:image/png;base64,{img_base64}"}})
# ============================================================
# ??????
# ============================================================
@app.route('/api/regions', methods=['GET'])
@token_required
@api_handler
def get_regions():
    """?????????+??+?????"""
    cursor = mysql.connection.cursor()

    # ????
    cursor.execute('SELECT area_id as region_id, area_name as region_name, area_code as region_code FROM areas ORDER BY area_id')
    areas = [dict(r) for r in cursor.fetchall()]

    # ????
    cursor.execute('SELECT province_id as region_id, province_name as region_name, province_code as region_code, area_id as parent_id FROM provinces ORDER BY province_id')
    provinces = [dict(r) for r in cursor.fetchall()]

    # ????
    cursor.execute('SELECT city_id as region_id, city_name as region_name, city_code as region_code, province_id as parent_id FROM cities ORDER BY city_id')
    cities = [dict(r) for r in cursor.fetchall()]

    cursor.close()

    # ??????? -> ?? -> ??
    result = []
    for a in areas:
        a['region_level'] = 'area'
        a['children'] = []
        for p in provinces:
            if p.get('parent_id') == a['region_id']:
                p['region_level'] = 'province'
                p['children'] = []
                for c in cities:
                    if c.get('parent_id') == p['region_id']:
                        c['region_level'] = 'city'
                        p['children'].append(c)
                a['children'].append(p)
        result.append(a)

    # ??????????????
    flat = []
    for a in areas:
        flat.append({'region_id': a['region_id'], 'region_name': a['region_name'],
                      'region_code': a['region_code'], 'region_level': 'area',
                      'description': f'{len(a.get("children",[]))} ???'})
    for p in provinces:
        flat.append({'region_id': p['region_id'], 'region_name': p['region_name'],
                      'region_code': p['region_code'], 'region_level': 'province',
                      'description': f'{len(p.get("children",[]))} ???'})
    for c in cities:
        flat.append({'region_id': c['region_id'], 'region_name': c['region_name'],
                      'region_code': c['region_code'], 'region_level': 'city',
                      'description': ''})

    return jsonify({'success': True, 'data': flat})


@app.route('/api/stores', methods=['GET'])
@token_required
@api_handler
def get_stores_list():
    """??????"""
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT s.store_id, s.store_name, s.store_code, s.address, s.phone, s.status,
               COALESCE(c.city_name, '') as city_name,
               COALESCE(p.province_name, '') as province_name,
               COALESCE(a.area_name, '') as area_name
        FROM stores s
        LEFT JOIN cities c ON s.city_id = c.city_id
        LEFT JOIN provinces p ON c.province_id = p.province_id
        LEFT JOIN areas a ON p.area_id = a.area_id
        ORDER BY s.store_id
    """)
    stores = cursor.fetchall()
    cursor.close()

    data = []
    for s in stores:
        r = dict(s)
        r['region_name'] = r.get('area_name', '') or r.get('province_name', '') or r.get('city_name', '')
        data.append(r)

    return jsonify({'success': True, 'data': decimal_to_float(data)})
# ============================================================
# ?????? API?MySQL system_logs ??
# ============================================================

def write_audit_log(level, module, operation, operator_id='unknown', details=''):
    """? system_logs ???????"""
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""
            INSERT INTO system_logs (log_level, module, operation, operator_id, details)
            VALUES (%s, %s, %s, %s, %s)
        """, (level, module, operation, str(operator_id)[:50], str(details)[:1000]))
        mysql.connection.commit()
        cursor.close()
    except Exception as e:
        pass  # ????????????


@app.route('/api/audit/logs', methods=['GET'])
@token_required
@api_handler
def get_audit_logs():
    """?? MySQL ????"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    module = request.args.get('module', '')
    level = request.args.get('level', '')
    action = request.args.get('action', '')
    user = request.args.get('user', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    cursor = mysql.connection.cursor()
    where_clauses = []
    params = []

    if module:
        where_clauses.append("module = %s")
        params.append(module)
    if level:
        where_clauses.append("log_level = %s")
        params.append(level)
    if action:
        where_clauses.append("operation = %s")
        params.append(action)
    if user:
        where_clauses.append("operator_id LIKE %s")
        params.append('%' + user + '%')
    if start_date:
        where_clauses.append("DATE(created_at) >= %s")
        params.append(start_date)
    if end_date:
        where_clauses.append("DATE(created_at) <= %s")
        params.append(end_date)

    where = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    cursor.execute(f"SELECT COUNT(*) as total FROM system_logs {where}", params)
    total = cursor.fetchone()['total']

    offset = (page - 1) * per_page
    cursor.execute(
        f"SELECT log_id, log_level, module, operation, operator_id, details, ip_address, created_at "
        f"FROM system_logs {where} ORDER BY created_at DESC LIMIT %s OFFSET %s",
        params + [per_page, offset]
    )
    rows = cursor.fetchall()
    cursor.close()

    # ??????????
    data = []
    for r in rows:
        data.append({
            'id': r['log_id'],
            'level': r['log_level'],
            'module': r['module'],
            'action': r['operation'],
            'user': r['operator_id'] or 'unknown',
            'details': r['details'] or '',
            'ip': r['ip_address'] or '',
            'timestamp': r['created_at'].isoformat() if r['created_at'] else '',
            'success': r['log_level'] != 'error'
        })

    return jsonify({
        'success': True,
        'data': data,
        'pagination': {'page': page, 'per_page': per_page, 'total': total,
                       'pages': (total + per_page - 1) // per_page}
    })


@app.route('/api/audit/stats', methods=['GET'])
@token_required
@api_handler
def get_audit_stats():
    """??????"""
    cursor = mysql.connection.cursor()

    # ?????
    cursor.execute("""
        SELECT module as _id, COUNT(*) as count
        FROM system_logs GROUP BY module ORDER BY count DESC
    """)
    module_stats = [dict(r) for r in cursor.fetchall()]

    # ?????
    cursor.execute("""
        SELECT DATE(created_at) as date, COUNT(*) as count
        FROM system_logs
        WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY DATE(created_at) ORDER BY date ASC
    """)
    daily_trend = [dict(r) for r in cursor.fetchall()]

    cursor.close()
    return jsonify({
        'success': True,
        'data': {'module_stats': module_stats, 'daily_trend': daily_trend}
    })

# MongoDB ??????????????????? MySQL system_logs?
@app.route('/mongo/audit-logs', methods=['GET'])
@token_required
@api_handler
def mongo_audit_logs():
    return get_audit_logs()

@app.route('/mongo/audit-logs/stats', methods=['GET'])
@token_required
@api_handler
def mongo_audit_stats():
    return get_audit_stats()

# ============================================================
# ??????? API
# ============================================================

def _check_mongo():
    """?? MongoDB ????"""
    try:
        from pymongo import MongoClient
        c = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        c.admin.command("ping")
        db = c["bookstore_nosql"]
        cols = db.list_collection_names()
        total_docs = sum(db[col].count_documents({}) for col in cols)
        c.close()
        return {"connected": True, "collections": len(cols), "total_documents": total_docs}
    except Exception as e:
        return {"connected": False, "error": str(e)[:120]}


def _check_redis():
    """?? Redis ????"""
    try:
        import redis
        r = redis.Redis(host="127.0.0.1", port=6379, db=0, protocol=2, decode_responses=True, socket_connect_timeout=2)
        r.ping()
        info = r.info("server")
        keys_count = r.dbsize()
        r.close()
        return {"connected": True, "version": info.get("redis_version", "unknown"),
                "keys": keys_count, "used_memory_mb": round(info.get("used_memory", 0) / 1024 / 1024, 2)}
    except Exception as e:
        return {"connected": False, "error": str(e)[:120]}


def _check_mysql():
    """?? MySQL ????"""
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM system_logs")
        log_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM books")
        book_count = cursor.fetchone()["c"]
        cursor.close()
        return {"connected": True, "database": "bookstore_management",
                "books": book_count, "audit_logs": log_count}
    except Exception as e:
        return {"connected": False, "error": str(e)[:120]}


@app.route('/api/system/databases', methods=['GET'])
@token_required
@api_handler
def get_db_status():
    """???????????"""
    mongo_status = _check_mongo()
    redis_status = _check_redis()
    mysql_status = _check_mysql()
    return jsonify({
        "success": True,
        "data": {
            "mysql": mysql_status,
            "mongodb": mongo_status,
            "redis": redis_status
        }
    })


@app.route('/api/system/audit/all', methods=['GET'])
@token_required
@api_handler
def get_all_audit_logs():
    """?????????????MySQL + MongoDB ???"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))

    all_logs = []

    # 1. MySQL system_logs
    try:
        cursor = mysql.connection.cursor()
        cursor.execute("""
            SELECT log_id, log_level, module, operation, operator_id, details, ip_address, created_at
            FROM system_logs ORDER BY created_at DESC LIMIT 200
        """)
        for r in cursor.fetchall():
            all_logs.append({
                "id": f"mysql_{r['log_id']}",
                "source": "MySQL",
                "timestamp": r["created_at"].isoformat() if r["created_at"] else "",
                "user": r["operator_id"] or "unknown",
                "module": r["module"],
                "action": r["operation"],
                "details": r["details"] or "",
                "ip": r["ip_address"] or "",
                "level": r["log_level"],
                "success": r["log_level"] != "error"
            })
        cursor.close()
    except Exception as e:
        pass

    # 2. MongoDB audit_logs
    try:
        from pymongo import MongoClient
        c = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        db = c["bookstore_nosql"]
        for doc in db["audit_logs"].find().sort("timestamp", -1).limit(200):
            all_logs.append({
                "id": str(doc.get("_id", "")),
                "source": "MongoDB",
                "timestamp": doc.get("timestamp", ""),
                "user": doc.get("username", doc.get("user", "unknown")),
                "module": doc.get("module", ""),
                "action": doc.get("action", ""),
                "details": doc.get("details", ""),
                "ip": doc.get("ip", ""),
                "level": "info",
                "success": doc.get("success", True)
            })
        c.close()
    except Exception as e:
        pass

    # 3. MongoDB system_logs collection
    try:
        from pymongo import MongoClient
        c = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        db = c["bookstore_nosql"]
        for doc in db["system_logs"].find().sort("created_at", -1).limit(200):
            all_logs.append({
                "id": str(doc.get("_id", "")),
                "source": "MongoDB",
                "timestamp": str(doc.get("created_at", "")),
                "user": str(doc.get("operator_id", "unknown")),
                "module": doc.get("module", ""),
                "action": doc.get("operation", ""),
                "details": doc.get("details", ""),
                "ip": doc.get("ip_address", ""),
                "level": doc.get("log_level", "info"),
                "success": True
            })
        c.close()
    except Exception as e:
        pass

    # ?????????
    for log in all_logs:
        ts = log["timestamp"]
        if not isinstance(ts, str):
            log["timestamp"] = ts.isoformat() if ts else ""
    all_logs.sort(key=lambda x: x["timestamp"], reverse=True)
    total = len(all_logs)
    offset = (page - 1) * per_page
    paged = all_logs[offset:offset + per_page]

    return jsonify({
        "success": True,
        "data": paged,
        "pagination": {"page": page, "per_page": per_page, "total": total,
                       "pages": (total + per_page - 1) // per_page}
    })

import os
from pathlib import Path

SPA_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

# 主程序入口
# 根路径和静态文件服务 - 服务 Vue SPA
@app.route('/')
def index():
    return send_from_directory(str(SPA_DIR), "index.html")

@app.route('/<path:filename>')
def static_files(filename):
    file_path = SPA_DIR / filename
    if file_path.exists() and file_path.is_file():
        return send_from_directory(str(SPA_DIR), filename)
    return send_from_directory(str(SPA_DIR), "index.html")

# V2 routes
try:
    import routes_national
except AssertionError:
    pass
except Exception as e:
    pass

# MongoDB NoSQL
try:
    import routes_mongo
    print("[MongoDB] NoSQL ?????")
except Exception as e:
    print(f"[MongoDB] NoSQL ??????: {e}")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)





