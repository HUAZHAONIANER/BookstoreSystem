# 📚 BookstoreSystem - 书店图书管理系统

一个基于 **Flask + Vue3** 构建的现代化书店图书管理系统，提供完整的图书管理、库存管理、进货销售等功能。

---

## ✨ 功能特性

### 📖 核心模块

| 模块 | 功能描述 |
|------|----------|
| **图书管理** | 图书信息的增删改查、搜索、分页展示 |
| **库存管理** | 库存查询、库存调整、低库存预警 |
| **进货管理** | 进货单创建、供应商管理、进货记录 |
| **销售管理** | 销售单创建、会员管理、销售统计 |
| **供应商管理** | 供应商信息管理、结算周期设置 |
| **统计报表** | 销售报表、库存报表、数据分析 |
| **全国图书资源库** | 全国图书数据同步与查询 |
| **批量导入** | 支持Excel批量导入图书数据 |
| **审计日志** | 操作记录、系统日志追踪 |

### 🔧 技术特性

- **前后端分离**: Flask 后端 + Vue3 前端
- **JWT认证**: 安全的用户登录验证
- **响应式设计**: 支持桌面端和移动端
- **实时数据**: 数据实时同步更新
- **RESTful API**: 标准化的API接口设计

---

## 🛠️ 技术栈

### 后端技术
| 技术 | 版本 | 说明 |
|------|------|------|
| Flask | 2.3.2 | Web框架 |
| Flask-MySQLdb | - | MySQL数据库连接 |
| Flask-CORS | - | 跨域资源共享 |
| JWT | - | 身份认证 |
| MySQL | 5.7+ | 关系型数据库 |

### 前端技术
| 技术 | 版本 | 说明 |
|------|------|------|
| Vue | 3.4.0 | 前端框架 |
| Vue Router | 4.3.0 | 路由管理 |
| Pinia | 2.1.0 | 状态管理 |
| Axios | 1.7.0 | HTTP客户端 |
| Vite | 5.4.0 | 构建工具 |
| FontAwesome | 7.2.0 | 图标库 |

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Node.js 18+
- MySQL 5.7+ / MariaDB 10.2+

### 1. 克隆项目

bash
git clone https://github.com/HUAZHAONIANER/BookstoreSystem.git
cd BookstoreSystem


### 2. 配置数据库

创建数据库并执行SQL脚本：

sql
CREATE DATABASE bookstore_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;


执行数据库初始化脚本：

bash
mysql -u root -p bookstore_management < database_schema.sql
mysql -u root -p bookstore_management < create_database_tables.sql
mysql -u root -p bookstore_management < create_stored_procedures.sql


### 3. 配置环境变量

复制 `.env.example` 并修改配置：

bash
cd backend
cp .env.example .env


编辑 `.env` 文件：

env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=bookstore_management
SECRET_KEY=bookstore-secret-key-2025


### 4. 安装依赖

#### 后端依赖
bash
cd backend
pip install -r requirements.txt


#### 前端依赖
bash
cd frontend
npm install


### 5. 启动服务

#### 启动后端服务
bash
cd backend
python run.py


后端服务将在 `http://localhost:5000` 启动。

#### 启动前端服务
bash
cd frontend
npm run dev


前端服务将在 `http://localhost:5173` 启动。

### 6. 访问系统

打开浏览器访问 `http://localhost:5173`

**默认账号**:
- 用户名: `admin` / `manager` / `cashier`
- 密码: `123456`

---

## 📁 项目结构

BookstoreSystem/
 backend/                    # Flask后端
    __init__.py
    app.py                  # 主应用入口
    run.py                  # 启动脚本
    config.py               # 配置文件
    routes_mongo.py         # MongoDB路由
    routes_cache.py         # 缓存路由
    routes_national.py      # 全国数据路由
    mongo_setup.py          # MongoDB配置
    cache_manager.py        # 缓存管理
    nosql_sync.py           # NoSQL同步
    redis_server.py         # Redis配置
    seed_inventory_v2.py    # 库存数据初始化
    seed_massive_v2.py      # 批量数据初始化
    books_data.csv          # 图书数据
    .env.example            # 环境变量模板
 frontend/                   # Vue3前端
    src/
       api/                # API接口
       components/         # 公共组件
       router/             # 路由配置
       stores/             # Pinia状态管理
       views/              # 页面视图
          Books.vue       # 图书管理
          Inventory.vue   # 库存管理
          Purchases.vue   # 进货管理
          Sales.vue       # 销售管理
          Suppliers.vue   # 供应商管理
          Dashboard.vue   # 数据概览
          Reports.vue     # 统计报表
          Regions.vue     # 区域管理
          ...
       App.vue
       main.js
       styles/
    public/
    dist/                   # 构建产物
    index.html
    package.json
    vite.config.js
 create_database_tables.sql  # 数据表创建脚本
 create_stored_procedures.sql # 存储过程脚本
 database_schema.sql         # 数据库schema
 migration_v2.sql            # 数据迁移脚本
 requirements.txt            # Python依赖
 start_system.bat            # Windows启动脚本
 README.md                   # 项目说明文档


---

## 🔌 API 接口

### 认证接口
| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/login` | 用户登录 |

### 图书管理
| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/books` | 获取图书列表 |
| GET | `/api/books/<isbn>` | 获取单本图书 |
| POST | `/api/books` | 创建图书 |
| PUT | `/api/books/<isbn>` | 更新图书 |
| DELETE | `/api/books/<isbn>` | 删除图书 |

### 库存管理
| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/inventory` | 获取库存列表 |
| POST | `/api/inventory` | 添加库存记录 |
| PUT | `/api/inventory/<warehouse_id>/<isbn>` | 更新库存 |
| POST | `/api/inventory/adjust` | 调整库存 |

### 进货管理
| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/purchases` | 获取进货单列表 |
| POST | `/api/purchases` | 创建进货单 |
| GET | `/api/purchases/<purchase_id>` | 获取进货单详情 |

### 销售管理
| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/sales` | 获取销售单列表 |
| POST | `/api/sales` | 创建销售单 |
| GET | `/api/sales/<sales_id>` | 获取销售单详情 |

### 基础数据
| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/categories` | 获取图书分类 |
| GET | `/api/publishers` | 获取出版社 |
| GET | `/api/suppliers` | 获取供应商 |
| GET | `/api/members` | 获取会员列表 |

---

## 📊 数据库设计

### 核心数据表

| 表名 | 说明 | 关键字段 |
|------|------|----------|
| `books` | 图书信息表 | isbn, book_name, author, price, current_stock |
| `inventory` | 库存表 | warehouse_id, isbn, quantity, low_stock_threshold |
| `purchase_orders` | 进货订单表 | purchase_id, supplier_id, total_amount |
| `sales_orders` | 销售订单表 | sales_id, member_id, total_amount, payment_method |
| `suppliers` | 供应商表 | supplier_name, contact_person, settlement_period |
| `members` | 会员表 | member_name, phone, points, total_spent |
| `book_categories` | 图书分类表 | category_name, parent_id |
| `publishers` | 出版社表 | publisher_name, contact_phone |
| `warehouses` | 仓库表 | warehouse_name, location |

---

## 📝 更新日志

### v1.0.0 (2025-01-01)
- ✅ 初始版本发布
- ✅ 图书管理功能
- ✅ 库存管理功能
- ✅ 进货管理功能
- ✅ 销售管理功能
- ✅ 供应商管理功能
- ✅ 统计报表功能

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**开发者**: 杨炜圣  
**邮箱**: 1487610440@qq.com  
**GitHub**: [HUAZHAONIANER](https://github.com/HUAZHAONIANER)
