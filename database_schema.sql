-- 书店图书管理数据库系统
-- 数据库：bookstore_management
-- 版本：1.0.0
-- 作者：杨炜圣
-- 描述：完整的书店图书管理数据库系统

-- 创建数据库
CREATE DATABASE IF NOT EXISTS bookstore_management 
    DEFAULT CHARACTER SET utf8mb4 
    COLLATE utf8mb4_unicode_ci;

USE bookstore_management;
-- 基础信息模块
-- 出版社表
CREATE TABLE IF NOT EXISTS publishers (
    publisher_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '出版社ID',
    publisher_name VARCHAR(100) NOT NULL UNIQUE COMMENT '出版社名称',
    contact_phone VARCHAR(20) COMMENT '联系电话',
    contact_email VARCHAR(100) COMMENT '邮箱',
    address TEXT COMMENT '详细地址',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_publisher_name (publisher_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='出版社信息表';

-- 图书分类表
CREATE TABLE IF NOT EXISTS book_categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '分类ID',
    category_name VARCHAR(50) NOT NULL UNIQUE COMMENT '分类名称',
    description TEXT COMMENT '分类描述',
    parent_id INT DEFAULT NULL COMMENT '父分类ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (parent_id) REFERENCES book_categories(category_id) ON DELETE SET NULL,
    INDEX idx_category_name (category_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='图书分类表';

-- 图书表
CREATE TABLE IF NOT EXISTS books (
    isbn VARCHAR(13) PRIMARY KEY COMMENT '国际标准书号',
    book_name VARCHAR(200) NOT NULL COMMENT '书名',
    author VARCHAR(100) NOT NULL COMMENT '作者',
    publisher_id INT NOT NULL COMMENT '出版社ID',
    category_id INT COMMENT '图书分类ID',
    price DECIMAL(10,2) NOT NULL CHECK (price >= 0) COMMENT '定价',
    publish_date DATE COMMENT '出版日期',
    total_stock INT NOT NULL DEFAULT 0 CHECK (total_stock >= 0) COMMENT '总库存量',
    current_stock INT NOT NULL DEFAULT 0 CHECK (current_stock >= 0) COMMENT '当前库存',
    description TEXT COMMENT '图书描述',
    cover_image VARCHAR(255) COMMENT '封面图片URL',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (publisher_id) REFERENCES publishers(publisher_id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id) REFERENCES book_categories(category_id) ON DELETE SET NULL,
    INDEX idx_book_name (book_name),
    INDEX idx_author (author),
    INDEX idx_publisher (publisher_id),
    INDEX idx_category (category_id),
    CONSTRAINT chk_isbn_length CHECK (CHAR_LENGTH(isbn) = 13)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='图书信息表';

-- 供应商表
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '供应商ID',
    supplier_name VARCHAR(100) NOT NULL UNIQUE COMMENT '供应商名称',
    contact_person VARCHAR(50) COMMENT '联系人',
    contact_phone VARCHAR(20) COMMENT '联系电话',
    settlement_period ENUM('weekly', 'monthly', 'quarterly') NOT NULL DEFAULT 'monthly' COMMENT '结算周期：周结/月结/季结',
    address TEXT COMMENT '地址',
    bank_account VARCHAR(50) COMMENT '银行账号',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    status ENUM('active', 'inactive') DEFAULT 'active' COMMENT '状态',
    INDEX idx_supplier_name (supplier_name),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='供应商信息表';

-- 会员表
CREATE TABLE IF NOT EXISTS members (
    member_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '会员ID',
    member_name VARCHAR(50) NOT NULL COMMENT '会员姓名',
    phone VARCHAR(20) UNIQUE COMMENT '手机号',
    email VARCHAR(100) COMMENT '邮箱',
    registration_date DATE DEFAULT CURRENT_DATE COMMENT '注册日期',
    total_spent DECIMAL(12,2) DEFAULT 0.00 COMMENT '累计消费',
    points INT DEFAULT 0 COMMENT '积分',
    membership_level ENUM('bronze', 'silver', 'gold') DEFAULT 'bronze' COMMENT '会员等级',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_phone (phone),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会员信息表';

-- 仓库管理模块
-- 仓库表
CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '仓库ID',
    warehouse_name VARCHAR(100) NOT NULL UNIQUE COMMENT '仓库名称',
    location VARCHAR(200) NOT NULL COMMENT '仓库位置描述',
    max_capacity INT NOT NULL CHECK (max_capacity > 0) COMMENT '最大存储容量',
    current_capacity INT NOT NULL DEFAULT 0 CHECK (current_capacity >= 0) COMMENT '当前存储量',
    manager VARCHAR(50) COMMENT '负责人',
    phone VARCHAR(20) COMMENT '联系电话',
    status ENUM('active', 'full', 'maintenance') DEFAULT 'active' COMMENT '状态',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_location (location),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='仓库信息表';

-- 库存表
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '库存ID',
    warehouse_id INT NOT NULL COMMENT '仓库ID',
    isbn VARCHAR(13) NOT NULL COMMENT '图书ISBN',
    quantity INT NOT NULL DEFAULT 0 CHECK (quantity >= 0) COMMENT '库存数量',
    low_stock_threshold INT DEFAULT 10 COMMENT '低库存预警阈值',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最后更新时间',
    UNIQUE KEY uk_warehouse_book (warehouse_id, isbn),
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE CASCADE,
    INDEX idx_isbn (isbn),
    INDEX idx_quantity (quantity)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='库存明细表';

-- 进销存模块
-- 单据流水号计数器表
CREATE TABLE IF NOT EXISTS sequence_counters (
    counter_type VARCHAR(20) PRIMARY KEY COMMENT '计数器类型：purchase/sales',
    current_date DATE NOT NULL COMMENT '当前日期',
    current_number INT NOT NULL DEFAULT 0 COMMENT '当日流水号',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='单据流水号计数器';

-- 进货单表
CREATE TABLE IF NOT EXISTS purchase_orders (
    purchase_id VARCHAR(20) PRIMARY KEY COMMENT '进货单号：YYYYMMDD+三位流水号',
    supplier_id INT NOT NULL COMMENT '供应商ID',
    total_amount DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0) COMMENT '总金额',
    order_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '下单时间',
    delivery_date DATETIME COMMENT '到货时间',
    status ENUM('pending', 'delivered', 'cancelled') DEFAULT 'pending' COMMENT '状态',
    notes TEXT COMMENT '备注',
    operator_id VARCHAR(50) COMMENT '操作人',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id) ON DELETE RESTRICT,
    INDEX idx_supplier (supplier_id),
    INDEX idx_order_date (order_date),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='进货单表';

-- 进货明细表
CREATE TABLE IF NOT EXISTS purchase_details (
    detail_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '明细ID',
    purchase_id VARCHAR(20) NOT NULL COMMENT '进货单号',
    isbn VARCHAR(13) NOT NULL COMMENT '图书ISBN',
    quantity INT NOT NULL CHECK (quantity > 0) COMMENT '进货数量',
    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0) COMMENT '进货单价',
    subtotal DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0) COMMENT '小计',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (purchase_id) REFERENCES purchase_orders(purchase_id) ON DELETE CASCADE,
    FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE RESTRICT,
    INDEX idx_purchase (purchase_id),
    INDEX idx_isbn (isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='进货明细表';

-- 销售单表
CREATE TABLE IF NOT EXISTS sales_orders (
    sales_id VARCHAR(20) PRIMARY KEY COMMENT '销售单号：YYYYMMDD+三位流水号',
    member_id INT COMMENT '会员ID（非会员留空）',
    total_amount DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0) COMMENT '总金额',
    discount_amount DECIMAL(10,2) DEFAULT 0.00 COMMENT '折扣金额',
    final_amount DECIMAL(12,2) NOT NULL CHECK (final_amount >= 0) COMMENT '实付金额',
    payment_method ENUM('cash', 'credit_card', 'mobile_pay') NOT NULL COMMENT '支付方式',
    sale_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '销售时间',
    status ENUM('completed', 'refunded', 'cancelled') DEFAULT 'completed' COMMENT '状态',
    notes TEXT COMMENT '备注',
    operator_id VARCHAR(50) COMMENT '操作人',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE SET NULL,
    INDEX idx_member (member_id),
    INDEX idx_sale_date (sale_date),
    INDEX idx_payment_method (payment_method),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='销售单表';

-- 销售明细表
CREATE TABLE IF NOT EXISTS sales_details (
    detail_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '明细ID',
    sales_id VARCHAR(20) NOT NULL COMMENT '销售单号',
    isbn VARCHAR(13) NOT NULL COMMENT '图书ISBN',
    quantity INT NOT NULL CHECK (quantity > 0) COMMENT '销售数量',
    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0) COMMENT '销售单价',
    subtotal DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0) COMMENT '小计',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (sales_id) REFERENCES sales_orders(sales_id) ON DELETE CASCADE,
    FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE RESTRICT,
    INDEX idx_sales (sales_id),
    INDEX idx_isbn (isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='销售明细表';

-- 日志与审计表
-- 库存变动日志表
CREATE TABLE IF NOT EXISTS inventory_logs (
    log_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '日志ID',
    isbn VARCHAR(13) NOT NULL COMMENT '图书ISBN',
    warehouse_id INT NOT NULL COMMENT '仓库ID',
    change_type ENUM('purchase', 'sale', 'adjustment', 'transfer') NOT NULL COMMENT '变动类型',
    change_quantity INT NOT NULL COMMENT '变动数量（正数增加，负数减少）',
    old_quantity INT NOT NULL COMMENT '变动前数量',
    new_quantity INT NOT NULL COMMENT '变动后数量',
    related_order VARCHAR(20) COMMENT '关联订单号',
    notes TEXT COMMENT '备注',
    operator_id VARCHAR(50) COMMENT '操作人',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (isbn) REFERENCES books(isbn) ON DELETE CASCADE,
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    INDEX idx_isbn (isbn),
    INDEX idx_warehouse (warehouse_id),
    INDEX idx_change_type (change_type),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='库存变动日志表';

-- 系统操作日志表
CREATE TABLE IF NOT EXISTS system_logs (
    log_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '日志ID',
    log_level ENUM('info', 'warning', 'error') NOT NULL COMMENT '日志级别',
    module VARCHAR(50) NOT NULL COMMENT '模块',
    operation VARCHAR(100) NOT NULL COMMENT '操作',
    operator_id VARCHAR(50) COMMENT '操作人',
    details TEXT COMMENT '详细信息',
    ip_address VARCHAR(45) COMMENT 'IP地址',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_module (module),
    INDEX idx_created_at (created_at),
    INDEX idx_level (log_level)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统操作日志表';

-- 触发器实现
DELIMITER //

-- 生成进货单号的存储过程
CREATE PROCEDURE GeneratePurchaseOrderId(OUT order_id VARCHAR(20))
BEGIN
    DECLARE current_date_str VARCHAR(8);
    DECLARE next_number INT;
    
    SET current_date_str = DATE_FORMAT(CURDATE(), '%Y%m%d');
    
    -- 获取或更新当日流水号
    INSERT INTO sequence_counters (counter_type, current_date, current_number)
    VALUES ('purchase', CURDATE(), 1)
    ON DUPLICATE KEY UPDATE 
        current_number = IF(current_date = CURDATE(), current_number + 1, 1),
        current_date = CURDATE();
    
    SELECT current_number INTO next_number 
    FROM sequence_counters 
    WHERE counter_type = 'purchase' AND current_date = CURDATE();
    
    SET order_id = CONCAT(current_date_str, '-', LPAD(next_number, 3, '0'));
END //

-- 生成销售单号的存储过程
CREATE PROCEDURE GenerateSalesOrderId(OUT order_id VARCHAR(20))
BEGIN
    DECLARE current_date_str VARCHAR(8);
    DECLARE next_number INT;
    
    SET current_date_str = DATE_FORMAT(CURDATE(), '%Y%m%d');
    
    -- 获取或更新当日流水号
    INSERT INTO sequence_counters (counter_type, current_date, current_number)
    VALUES ('sales', CURDATE(), 1)
    ON DUPLICATE KEY UPDATE 
        current_number = IF(current_date = CURDATE(), current_number + 1, 1),
        current_date = CURDATE();
    
    SELECT current_number INTO next_number 
    FROM sequence_counters 
    WHERE counter_type = 'sales' AND current_date = CURDATE();
    
    SET order_id = CONCAT(current_date_str, '-', LPAD(next_number, 3, '0'));
END //

-- 进货明细插入触发器：自动更新图书库存
CREATE TRIGGER trg_after_purchase_detail_insert
AFTER INSERT ON purchase_details
FOR EACH ROW
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE warehouse_id INT;
    DECLARE cur CURSOR FOR SELECT warehouse_id FROM warehouses WHERE status = 'active' LIMIT 1;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;
    
    -- 更新图书总库存
    UPDATE books SET 
        total_stock = total_stock + NEW.quantity,
        current_stock = current_stock + NEW.quantity,
        updated_at = CURRENT_TIMESTAMP
    WHERE isbn = NEW.isbn;
    
    -- 获取第一个可用仓库
    OPEN cur;
    FETCH cur INTO warehouse_id;
    CLOSE cur;
    
    IF warehouse_id IS NOT NULL THEN
        -- 插入或更新库存记录
        INSERT INTO inventory (warehouse_id, isbn, quantity)
        VALUES (warehouse_id, NEW.isbn, NEW.quantity)
        ON DUPLICATE KEY UPDATE 
            quantity = quantity + NEW.quantity,
            last_updated = CURRENT_TIMESTAMP;
        
        -- 记录库存变动日志
        INSERT INTO inventory_logs (
            isbn, warehouse_id, change_type, change_quantity, 
            old_quantity, new_quantity, related_order, notes
        )
        VALUES (
            NEW.isbn, warehouse_id, 'purchase', NEW.quantity,
            (SELECT quantity - NEW.quantity FROM inventory WHERE warehouse_id = warehouse_id AND isbn = NEW.isbn),
            (SELECT quantity FROM inventory WHERE warehouse_id = warehouse_id AND isbn = NEW.isbn),
            NEW.purchase_id,
            '进货入库'
        );
    END IF;
END //

-- 销售明细插入触发器：自动扣减库存
CREATE TRIGGER trg_after_sales_detail_insert
AFTER INSERT ON sales_details
FOR EACH ROW
BEGIN
    DECLARE warehouse_id INT;
    DECLARE current_qty INT;
    
    -- 获取第一个有库存的仓库
    SELECT warehouse_id, quantity INTO warehouse_id, current_qty
    FROM inventory 
    WHERE isbn = NEW.isbn AND quantity >= NEW.quantity 
    LIMIT 1;
    
    IF warehouse_id IS NOT NULL THEN
        -- 扣减库存
        UPDATE inventory SET 
            quantity = quantity - NEW.quantity,
            last_updated = CURRENT_TIMESTAMP
        WHERE warehouse_id = warehouse_id AND isbn = NEW.isbn;
        
        -- 更新图书总库存
        UPDATE books SET 
            current_stock = current_stock - NEW.quantity,
            updated_at = CURRENT_TIMESTAMP
        WHERE isbn = NEW.isbn;
        
        -- 记录库存变动日志
        INSERT INTO inventory_logs (
            isbn, warehouse_id, change_type, change_quantity, 
            old_quantity, new_quantity, related_order, notes
        )
        VALUES (
            NEW.isbn, warehouse_id, 'sale', -NEW.quantity,
            current_qty,
            current_qty - NEW.quantity,
            NEW.sales_id,
            '销售出库'
        );
        
        -- 检查低库存预警
        IF (current_qty - NEW.quantity) <= 10 THEN
            INSERT INTO system_logs (log_level, module, operation, details)
            VALUES ('warning', 'inventory', 'low_stock_alert', 
                    CONCAT('图书ISBN:', NEW.isbn, ' 库存低于预警线，当前库存：', current_qty - NEW.quantity));
        END IF;
    ELSE
        -- 库存不足，记录错误日志
        INSERT INTO system_logs (log_level, module, operation, details)
        VALUES ('error', 'sales', 'insufficient_stock', 
                CONCAT('图书ISBN:', NEW.isbn, ' 库存不足，无法完成销售'));
        
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '库存不足，无法完成销售';
    END IF;
END //

-- 进货单状态更新触发器
CREATE TRIGGER trg_purchase_status_update
AFTER UPDATE ON purchase_orders
FOR EACH ROW
BEGIN
    IF NEW.status = 'delivered' AND OLD.status != 'delivered' THEN
        UPDATE purchase_orders SET delivery_date = CURRENT_TIMESTAMP WHERE purchase_id = NEW.purchase_id;
    END IF;
END //

DELIMITER ;

-- 视图创建
-- 库存预警视图
CREATE OR REPLACE VIEW low_stock_alert AS
SELECT 
    b.isbn,
    b.book_name,
    b.author,
    b.current_stock,
    COALESCE(SUM(i.quantity), 0) as total_warehouse_stock,
    GROUP_CONCAT(CONCAT(w.warehouse_name, ':', i.quantity) SEPARATOR ', ') as warehouse_breakdown
FROM books b
LEFT JOIN inventory i ON b.isbn = i.isbn
LEFT JOIN warehouses w ON i.warehouse_id = w.warehouse_id
WHERE b.current_stock <= 10
GROUP BY b.isbn, b.book_name, b.author, b.current_stock;

-- 销售统计视图
CREATE OR REPLACE VIEW sales_statistics AS
SELECT 
    DATE(sale_date) as sale_date,
    COUNT(*) as total_orders,
    SUM(final_amount) as total_revenue,
    SUM(discount_amount) as total_discount,
    payment_method,
    COUNT(CASE WHEN member_id IS NOT NULL THEN 1 END) as member_orders
FROM sales_orders
WHERE status = 'completed'
GROUP BY DATE(sale_date), payment_method
ORDER BY sale_date DESC;

-- 进货统计视图
CREATE OR REPLACE VIEW purchase_statistics AS
SELECT 
    DATE(order_date) as order_date,
    COUNT(*) as total_orders,
    SUM(total_amount) as total_amount,
    s.supplier_name,
    COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered_orders
FROM purchase_orders po
JOIN suppliers s ON po.supplier_id = s.supplier_id
GROUP BY DATE(order_date), s.supplier_name
ORDER BY order_date DESC;

-- 初始数据插入
-- 插入图书分类数据
INSERT INTO book_categories (category_name, description) VALUES
('文学小说', '各类文学作品、小说'),
('人文社科', '历史、哲学、社会学等'),
('经济管理', '经济、管理、金融类'),
('科技科普', '计算机、自然科学、科普读物'),
('生活艺术', '生活、艺术、设计类'),
('教育考试', '教材、考试辅导、教育类'),
('少儿读物', '儿童读物、青少年读物'),
('医学健康', '医学、健康、养生类');

-- 插入出版社数据
INSERT INTO publishers (publisher_name, contact_phone, contact_email, address) VALUES
('人民文学出版社', '010-65253996', 'contact@rw-cn.com', '北京市东城区朝阳门内大街166号'),
('商务印书馆', '010-65253995', 'info@cp.com.cn', '北京市东城区王府井大街36号'),
('中信出版社', '010-84861388', 'service@citicpub.com', '北京市朝阳区惠新东街甲4号富盛大厦'),
('机械工业出版社', '010-88379681', 'service@cmpedu.com', '北京市西城区百万庄大街22号'),
('电子工业出版社', '010-88254020', 'service@phei.com.cn', '北京市海淀区万寿路173信箱'),
('清华大学出版社', '010-62795954', 'service@tup.tsinghua.edu.cn', '北京市海淀区清华大学学研大厦');

-- 插入供应商数据
INSERT INTO suppliers (supplier_name, contact_person, contact_phone, settlement_period, address, bank_account) VALUES
('北京图书批发中心', '张经理', '13800138001', 'monthly', '北京市朝阳区图书批发市场A区', '6222000012345678'),
('上海文华图书有限公司', '李主管', '13900139002', 'monthly', '上海市徐汇区文化街88号', '6222000012345679'),
('广州知识源图书发行', '王主任', '13700137003', 'weekly', '广州市天河区图书城201室', '6222000012345680'),
('深圳学海书店供应链', '刘经理', '13600136004', 'quarterly', '深圳市福田区书城大厦15楼', '6222000012345681');

-- 插入仓库数据
INSERT INTO warehouses (warehouse_name, location, max_capacity, manager, phone) VALUES
('中心仓库', '北京市大兴区物流园区1号', 50000, '赵主任', '13500135001'),
('东区仓库', '上海市浦东新区仓储中心2号', 30000, '孙经理', '13400134002'),
('南区仓库', '广州市白云区物流基地3号', 20000, '周主管', '13300133003');

-- 插入图书数据
INSERT INTO books (isbn, book_name, author, publisher_id, category_id, price, publish_date, total_stock, current_stock, description) VALUES
('9787020123421', '平凡的世界', '路遥', 1, 1, 128.00, '2017-06-01', 50, 45, '一部描写中国当代城乡社会生活的长篇小说'),
('9787100000000', '史记', '司马迁', 2, 2, 125.00, '1959-09-01', 30, 28, '中国第一部纪传体通史'),
('9787508635516', '原则', '瑞·达利欧', 3, 3, 98.00, '2018-01-01', 40, 38, '桥水创始人的人生智慧和工作原则'),
('9787111600000', '深入理解计算机系统', '兰德尔·布莱恩特', 4, 4, 139.00, '2016-11-01', 25, 22, '计算机科学经典教材'),
('9787121300000', 'Python编程：从入门到实践', '埃里克·马瑟斯', 5, 4, 89.00, '2016-07-01', 60, 55, 'Python编程入门经典'),
('9787302500000', '高等数学', '同济大学数学系', 6, 6, 45.00, '2014-06-01', 100, 95, '大学高等数学教材'),
('9787020000000', '红楼梦', '曹雪芹', 1, 1, 59.70, '2008-07-01', 80, 75, '中国古典四大名著之首'),
('9787100000001', '论语', '孔子', 2, 2, 36.00, '2012-01-01', 60, 58, '儒家经典著作'),
('9787508635517', '思考，快与慢', '丹尼尔·卡尼曼', 3, 3, 69.00, '2012-07-01', 35, 32, '诺贝尔经济学奖得主的心理学巨著'),
('9787111600001', '算法导论', '托马斯·科尔曼', 4, 4, 128.00, '2013-01-01', 20, 18, '计算机算法经典教材'),
('9787121300001', 'JavaScript高级程序设计', '马特·弗里斯比', 5, 4, 99.00, '2020-08-01', 45, 42, 'JavaScript开发者必读'),
('9787302500001', '线性代数', '同济大学数学系', 6, 6, 39.00, '2014-06-01', 80, 78, '大学线性代数教材'),
('9787020000001', '活着', '余华', 1, 1, 28.00, '2012-08-01', 70, 65, '余华代表作，讲述人如何承受苦难'),
('9787100000002', '道德经', '老子', 2, 2, 25.00, '2013-01-01', 50, 48, '道家经典著作'),
('9787508635518', '影响力', '罗伯特·西奥迪尼', 3, 3, 45.00, '2010-09-01', 55, 50, '社会心理学经典著作'),
('9787111600002', '数据密集型应用系统设计', '马丁·克莱普曼', 4, 4, 128.00, '2019-05-01', 30, 28, '现代数据系统设计权威指南'),
('9787121300002', '代码大全', '史蒂夫·迈康奈尔', 5, 4, 128.00, '2006-03-01', 25, 23, '软件构建实践指南'),
('9787302500002', '概率论与数理统计', '盛骤', 6, 6, 42.00, '2015-01-01', 60, 58, '大学概率统计教材'),
('9787020000002', '白鹿原', '陈忠实', 1, 1, 45.00, '2012-06-01', 40, 38, '第四届茅盾文学奖获奖作品'),
('9787100000003', '孟子', '孟子', 2, 2, 32.00, '2013-01-01', 45, 43, '儒家经典四书之一'),
('9787508635519', '非暴力沟通', '马歇尔·卢森堡', 3, 3, 39.00, '2015-01-01', 65, 60, '沟通技巧经典著作'),
('9787111600003', '计算机网络：自顶向下方法', '詹姆斯·库罗斯', 4, 4, 89.00, '2018-06-01', 35, 32, '计算机网络经典教材');

-- 初始化库存数据
INSERT INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold)
SELECT 
    1 as warehouse_id,
    isbn,
    FLOOR(current_stock * 0.6) as quantity,
    10 as low_stock_threshold
FROM books;

INSERT INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold)
SELECT 
    2 as warehouse_id,
    isbn,
    FLOOR(current_stock * 0.3) as quantity,
    10 as low_stock_threshold
FROM books
WHERE isbn NOT IN (SELECT isbn FROM inventory WHERE warehouse_id = 2);

INSERT INTO inventory (warehouse_id, isbn, quantity, low_stock_threshold)
SELECT 
    3 as warehouse_id,
    isbn,
    current_stock - FLOOR(current_stock * 0.9) as quantity,
    10 as low_stock_threshold
FROM books
WHERE isbn NOT IN (SELECT isbn FROM inventory WHERE warehouse_id = 3);

-- 插入会员数据
INSERT INTO members (member_name, phone, email, membership_level, total_spent, points) VALUES
('杨炜圣', '13800138001', 'zhangsan@example.com', 'gold', 2580.50, 2580),
('武家瑞', '13800138002', 'lisi@example.com', 'silver', 1280.00, 1280),
('齐华扬', '13800138003', 'wangwu@example.com', 'bronze', 580.00, 580),
('闫烁伟', '13800138004', 'zhaoliu@example.com', 'gold', 3560.00, 3560),
('陈澂宸', '13800138005', 'sunqi@example.com', 'silver', 890.50, 890);

-- 记录系统初始化日志
INSERT INTO system_logs (log_level, module, operation, details) VALUES
('info', 'system', 'database_init', '数据库初始化完成，包含完整的表结构和初始数据');

-- 设置数据库版本信息
CREATE TABLE IF NOT EXISTS db_version (
    version VARCHAR(20) PRIMARY KEY COMMENT '版本号',
    description TEXT COMMENT '版本描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
);

INSERT INTO db_version (version, description) VALUES ('1.0.0', '书店图书管理数据库系统初始版本');

-- 用户表创建
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    user_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码',
    full_name VARCHAR(100) COMMENT '姓名',
    role VARCHAR(20) DEFAULT 'user' COMMENT '角色',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';

-- 插入默认用户数据
INSERT IGNORE INTO users (username, password, full_name, role) VALUES 
('admin', '123456', '系统管理员', 'admin'),
('manager', '123456', '经理', 'manager'),
('cashier', '123456', '收银员', 'cashier');

-- 完成提示
SELECT '数据库 bookstore_management 创建成功！' AS message;
