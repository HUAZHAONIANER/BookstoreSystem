-- 创建完整的数据库表结构
USE bookstore_management;

-- 创建图书分类表
CREATE TABLE IF NOT EXISTS book_categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建出版社表
CREATE TABLE IF NOT EXISTS publishers (
    publisher_id INT AUTO_INCREMENT PRIMARY KEY,
    publisher_name VARCHAR(100) NOT NULL UNIQUE,
    contact_info TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建图书表
CREATE TABLE IF NOT EXISTS books (
    isbn VARCHAR(13) PRIMARY KEY,
    book_name VARCHAR(100) NOT NULL,
    author VARCHAR(50) NOT NULL,
    publisher_id INT,
    category_id INT,
    price DECIMAL(10,2) NOT NULL,
    publish_date DATE,
    total_stock INT DEFAULT 0,
    current_stock INT DEFAULT 0,
    low_stock_threshold INT DEFAULT 10,
    description TEXT,
    cover_image VARCHAR(255),
    status ENUM('active', 'inactive') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (publisher_id) REFERENCES publishers(publisher_id),
    FOREIGN KEY (category_id) REFERENCES book_categories(category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建仓库表
CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id INT AUTO_INCREMENT PRIMARY KEY,
    warehouse_name VARCHAR(100) NOT NULL,
    location VARCHAR(255),
    status ENUM('active', 'inactive') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建库存表
CREATE TABLE IF NOT EXISTS inventory (
    warehouse_id INT,
    isbn VARCHAR(13),
    quantity INT DEFAULT 0,
    low_stock_threshold INT DEFAULT 10,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (warehouse_id, isbn),
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
    FOREIGN KEY (isbn) REFERENCES books(isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建会员表
CREATE TABLE IF NOT EXISTS members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    member_name VARCHAR(50) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100),
    membership_level ENUM('bronze', 'silver', 'gold') DEFAULT 'bronze',
    total_spent DECIMAL(10,2) DEFAULT 0,
    points INT DEFAULT 0,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status ENUM('active', 'inactive') DEFAULT 'active'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建供应商表
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INT AUTO_INCREMENT PRIMARY KEY,
    supplier_name VARCHAR(100) NOT NULL,
    contact_person VARCHAR(50),
    contact_phone VARCHAR(20),
    address TEXT,
    settlement_period ENUM('weekly', 'monthly', 'quarterly') DEFAULT 'monthly',
    status ENUM('active', 'inactive') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建进货订单表
CREATE TABLE IF NOT EXISTS purchase_orders (
    purchase_id VARCHAR(20) PRIMARY KEY,
    supplier_id INT NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2) NOT NULL,
    status ENUM('pending', 'delivered', 'cancelled') DEFAULT 'pending',
    notes TEXT,
    operator_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建进货订单明细表
CREATE TABLE IF NOT EXISTS purchase_details (
    detail_id INT AUTO_INCREMENT PRIMARY KEY,
    purchase_id VARCHAR(20) NOT NULL,
    isbn VARCHAR(13) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (purchase_id) REFERENCES purchase_orders(purchase_id),
    FOREIGN KEY (isbn) REFERENCES books(isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建销售订单表
CREATE TABLE IF NOT EXISTS sales_orders (
    sales_id VARCHAR(20) PRIMARY KEY,
    member_id INT,
    sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    final_amount DECIMAL(10,2) NOT NULL,
    payment_method ENUM('cash', 'credit_card', 'mobile_pay') NOT NULL,
    status ENUM('completed', 'cancelled', 'refunded') DEFAULT 'completed',
    notes TEXT,
    operator_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (member_id) REFERENCES members(member_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建销售订单明细表
CREATE TABLE IF NOT EXISTS sales_details (
    detail_id INT AUTO_INCREMENT PRIMARY KEY,
    sales_id VARCHAR(20) NOT NULL,
    isbn VARCHAR(13) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (sales_id) REFERENCES sales_orders(sales_id),
    FOREIGN KEY (isbn) REFERENCES books(isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建库存变动日志表
CREATE TABLE IF NOT EXISTS inventory_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(13) NOT NULL,
    warehouse_id INT NOT NULL,
    change_type ENUM('add', 'remove', 'adjust', 'purchase', 'sale') NOT NULL,
    change_quantity INT NOT NULL,
    old_quantity INT NOT NULL,
    new_quantity INT NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (isbn) REFERENCES books(isbn),
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建系统日志表
CREATE TABLE IF NOT EXISTS system_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    log_level ENUM('info', 'warning', 'error') DEFAULT 'info',
    module VARCHAR(50),
    operation VARCHAR(50),
    details TEXT,
    operator_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建流水号计数器表
CREATE TABLE IF NOT EXISTS sequence_counters (
    counter_type VARCHAR(20) PRIMARY KEY,
    `current_date` DATE NOT NULL,
    current_number INT NOT NULL DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 初始化数据
-- 1. 插入初始图书分类
INSERT IGNORE INTO book_categories (category_name, description) VALUES
('文学', '各类文学作品'),
('科技', '科技类图书'),
('教育', '教育类图书'),
('生活', '生活类图书'),
('经济', '经济管理类图书'),
('计算机', '计算机技术类图书');

-- 2. 插入初始出版社
INSERT IGNORE INTO publishers (publisher_name) VALUES
('人民出版社'),
('清华大学出版社'),
('机械工业出版社'),
('电子工业出版社'),
('人民邮电出版社');

-- 3. 插入初始仓库
INSERT IGNORE INTO warehouses (warehouse_name, location) VALUES
('主仓库', '北京市朝阳区'),
('备用仓库', '北京市海淀区');

-- 4. 插入初始供应商
INSERT IGNORE INTO suppliers (supplier_name, contact_person, contact_phone, address) VALUES
('北京图书供应商', '张三', '13800138000', '北京市朝阳区'),
('上海图书供应商', '李四', '13900139000', '上海市浦东新区'),
('广州图书供应商', '王五', '13700137000', '广州市天河区');

-- 5. 插入初始图书
INSERT IGNORE INTO books (isbn, book_name, author, publisher_id, category_id, price, publish_date, total_stock, current_stock, low_stock_threshold, description) VALUES
('9787010000001', '平凡的世界', '路遥', 1, 1, 88.00, '1986-12-01', 100, 50, 10, '一部现实主义小说'),
('9787111000002', '深入理解计算机系统', 'Randal E. Bryant', 2, 6, 128.00, '2019-01-01', 50, 30, 10, '计算机科学经典教材'),
('9787115000003', 'Python编程：从入门到实践', 'Eric Matthes', 3, 6, 79.00, '2016-05-01', 80, 40, 10, 'Python入门经典'),
('9787121000004', '人工智能导论', '李航', 4, 6, 99.00, '2020-03-01', 60, 25, 10, '人工智能基础教材'),
('9787510000005', '经济学原理', '曼昆', 5, 5, 92.00, '2015-04-01', 70, 35, 10, '经济学经典教材');

-- 6. 初始化库存
INSERT IGNORE INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold) VALUES
(1, '9787010000001', 50, 10),
(1, '9787111000002', 30, 10),
(1, '9787115000003', 40, 10),
(1, '9787121000004', 25, 10),
(1, '9787510000005', 35, 10);

-- 7. 初始化流水号计数器
INSERT IGNORE INTO sequence_counters (counter_type, `current_date`, current_number) VALUES
('purchase', CURDATE(), 0),
('sales', CURDATE(), 0);

-- 完成提示
SELECT '数据库表结构创建完成！' AS message;
