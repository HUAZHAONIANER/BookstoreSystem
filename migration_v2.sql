-- ============================================================
-- 全国书籍大数据管理平台 v2.0 - 数据库迁移脚本
-- ============================================================

-- 一、新增表

-- 1. 大区表
CREATE TABLE IF NOT EXISTS areas (
    area_id INT PRIMARY KEY AUTO_INCREMENT,
    area_name VARCHAR(50) NOT NULL UNIQUE COMMENT '大区名称',
    area_code VARCHAR(10) NOT NULL UNIQUE COMMENT '大区编码',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='全国大区表';

-- 2. 省份表
CREATE TABLE IF NOT EXISTS provinces (
    province_id INT PRIMARY KEY AUTO_INCREMENT,
    province_name VARCHAR(50) NOT NULL COMMENT '省份名称',
    province_code VARCHAR(10) NOT NULL UNIQUE COMMENT '省份编码',
    area_id INT NOT NULL COMMENT '所属大区',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (area_id) REFERENCES areas(area_id),
    INDEX idx_area_id (area_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='省份表';

-- 3. 城市表
CREATE TABLE IF NOT EXISTS cities (
    city_id INT PRIMARY KEY AUTO_INCREMENT,
    city_name VARCHAR(50) NOT NULL COMMENT '城市名称',
    city_code VARCHAR(10) NOT NULL UNIQUE COMMENT '城市编码',
    province_id INT NOT NULL COMMENT '所属省份',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (province_id) REFERENCES provinces(province_id),
    INDEX idx_province_id (province_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='地级市表';

-- 4. 门店表
CREATE TABLE IF NOT EXISTS stores (
    store_id INT PRIMARY KEY AUTO_INCREMENT,
    store_name VARCHAR(100) NOT NULL COMMENT '门店名称',
    store_code VARCHAR(20) NOT NULL UNIQUE COMMENT '门店编码',
    city_id INT NOT NULL COMMENT '所属城市',
    address VARCHAR(255) COMMENT '详细地址',
    phone VARCHAR(20) COMMENT '联系电话',
    manager_id INT COMMENT '店长用户ID',
    max_capacity INT DEFAULT 10000 COMMENT '最大库存容量',
    status ENUM('active','inactive','suspended') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (city_id) REFERENCES cities(city_id),
    INDEX idx_city_id (city_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='门店表';

-- 5. 批量导入任务表
CREATE TABLE IF NOT EXISTS batch_import_tasks (
    task_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '导入操作人',
    store_id INT COMMENT '目标门店',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_size BIGINT DEFAULT 0 COMMENT '文件大小(字节)',
    total_rows INT DEFAULT 0,
    success_rows INT DEFAULT 0,
    error_rows INT DEFAULT 0,
    status ENUM('pending','processing','completed','failed') DEFAULT 'pending',
    error_detail TEXT COMMENT '错误汇总',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='批量导入任务表';

-- 6. 批量导入明细表
CREATE TABLE IF NOT EXISTS batch_import_records (
    record_id INT PRIMARY KEY AUTO_INCREMENT,
    task_id INT NOT NULL,
    row_number INT NOT NULL COMMENT '行号',
    raw_data JSON COMMENT '原始数据',
    isbn VARCHAR(13) COMMENT 'ISBN',
    book_name VARCHAR(200) COMMENT '书名',
    status ENUM('success','error','skipped') DEFAULT 'success',
    error_msg VARCHAR(500) COMMENT '错误信息',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES batch_import_tasks(task_id) ON DELETE CASCADE,
    INDEX idx_task_id (task_id),
    INDEX idx_isbn (isbn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='批量导入明细表';

-- 7. 数据清洗规则表
CREATE TABLE IF NOT EXISTS data_clean_rules (
    rule_id INT PRIMARY KEY AUTO_INCREMENT,
    rule_name VARCHAR(100) NOT NULL COMMENT '规则名称',
    target_table VARCHAR(50) NOT NULL COMMENT '目标表',
    target_field VARCHAR(50) NOT NULL COMMENT '目标字段',
    rule_type ENUM('trim','normalize','validate','dedup','format','custom') NOT NULL,
    rule_config JSON COMMENT '规则配置(JSON)',
    priority INT DEFAULT 0 COMMENT '优先级',
    enabled TINYINT(1) DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_enabled (enabled)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据清洗规则表';

-- 8. 数据清洗日志表
CREATE TABLE IF NOT EXISTS data_clean_log (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    rule_id INT NOT NULL,
    affected_rows INT DEFAULT 0,
    execution_time_ms INT DEFAULT 0,
    status ENUM('success','error') DEFAULT 'success',
    error_msg TEXT,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rule_id) REFERENCES data_clean_rules(rule_id),
    INDEX idx_executed_at (executed_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据清洗执行日志';

-- 9. 全国统一图书资源库
CREATE TABLE IF NOT EXISTS national_book_resource (
    resource_id INT PRIMARY KEY AUTO_INCREMENT,
    isbn VARCHAR(13) NOT NULL UNIQUE COMMENT 'ISBN',
    book_name VARCHAR(200) NOT NULL,
    author VARCHAR(100) NOT NULL,
    publisher_name VARCHAR(100) COMMENT '出版社名称(标准化)',
    category_name VARCHAR(50) COMMENT '分类名称(标准化)',
    unified_code VARCHAR(20) COMMENT '统一编目代码',
    cover_image VARCHAR(255) COMMENT '封面图片URL',
    description TEXT COMMENT '图书简介',
    store_count INT DEFAULT 1 COMMENT '覆盖门店数',
    is_verified TINYINT(1) DEFAULT 0 COMMENT '是否已校验',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_book_name (book_name),
    INDEX idx_author (author),
    INDEX idx_category (category_name),
    INDEX idx_unified_code (unified_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='全国统一图书资源库';

-- 10. 统计缓存表
CREATE TABLE IF NOT EXISTS statistics_cache (
    cache_id INT PRIMARY KEY AUTO_INCREMENT,
    cache_level ENUM('national','area','province','city','store') NOT NULL,
    dim_id INT NOT NULL COMMENT '维度ID(area_id/province_id/city_id/store_id)',
    stat_date DATE NOT NULL COMMENT '统计日期',
    total_books INT DEFAULT 0 COMMENT '图书总数',
    total_stock INT DEFAULT 0 COMMENT '库存总量',
    total_sales DECIMAL(15,2) DEFAULT 0 COMMENT '销售总额',
    total_purchases DECIMAL(15,2) DEFAULT 0 COMMENT '采购总额',
    store_count INT DEFAULT 0 COMMENT '门店数量',
    active_members INT DEFAULT 0 COMMENT '活跃会员数',
    metrics_json JSON COMMENT '扩展指标',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_level_dim_date (cache_level, dim_id, stat_date),
    INDEX idx_level (cache_level),
    INDEX idx_date (stat_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='统计预聚合缓存表';

-- 二、修改现有表

ALTER TABLE books 
    ADD COLUMN IF NOT EXISTS store_id INT AFTER description,
    ADD COLUMN IF NOT EXISTS data_source VARCHAR(20) DEFAULT 'manual',
    ADD COLUMN IF NOT EXISTS is_verified TINYINT(1) DEFAULT 0,
    ADD INDEX IF NOT EXISTS idx_store_id (store_id),
    ADD INDEX IF NOT EXISTS idx_data_source (data_source);

ALTER TABLE users 
    ADD COLUMN IF NOT EXISTS store_id INT AFTER role,
    ADD COLUMN IF NOT EXISTS region_level VARCHAR(30) DEFAULT 'store_manager',
    ADD COLUMN IF NOT EXISTS permissions JSON,
    ADD INDEX IF NOT EXISTS idx_store_id (store_id),
    ADD INDEX IF NOT EXISTS idx_region_level (region_level);

ALTER TABLE inventory 
    ADD COLUMN IF NOT EXISTS store_id INT AFTER warehouse_id,
    ADD INDEX IF NOT EXISTS idx_store_id (store_id);

ALTER TABLE purchase_orders 
    ADD COLUMN IF NOT EXISTS store_id INT AFTER operator_id,
    ADD INDEX IF NOT EXISTS idx_store_id (store_id);

ALTER TABLE sales_orders 
    ADD COLUMN IF NOT EXISTS store_id INT AFTER operator_id,
    ADD INDEX IF NOT EXISTS idx_store_id (store_id);

-- 三、种子数据：7大区 + 省份

INSERT IGNORE INTO areas (area_name, area_code) VALUES 
('华东', 'HD'),('华北', 'HB'),('华南', 'HN'),
('西南', 'XN'),('西北', 'XB'),('东北', 'DB'),('华中', 'HZ');

-- 华北区省份 (area_id=2)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('北京市','BJ',2),('天津市','TJ',2),('河北省','HE',2),
('山西省','SX',2),('内蒙古自治区','NM',2);

-- 东北区省份 (area_id=6)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('辽宁省','LN',6),('吉林省','JL',6),('黑龙江省','HL',6);

-- 华东区省份 (area_id=1)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('上海市','SH',1),('江苏省','JS',1),('浙江省','ZJ',1),
('安徽省','AH',1),('福建省','FJ',1),('江西省','JX',1),('山东省','SD',1);

-- 华中区省份 (area_id=7)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('河南省','HA',7),('湖北省','HB',7),('湖南省','HN',7);

-- 华南区省份 (area_id=3)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('广东省','GD',3),('广西壮族自治区','GX',3),('海南省','HI',3);

-- 西南区省份 (area_id=4)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('重庆市','CQ',4),('四川省','SC',4),('贵州省','GZ',4),
('云南省','YN',4),('西藏自治区','XZ',4);

-- 西北区省份 (area_id=5)
INSERT IGNORE INTO provinces (province_name, province_code, area_id) VALUES 
('陕西省','SN',5),('甘肃省','GS',5),('青海省','QH',5),
('宁夏回族自治区','NX',5),('新疆维吾尔自治区','XJ',5);

-- 示例城市
INSERT IGNORE INTO cities (city_name, city_code, province_id) VALUES 
('东城区','DCQ',1),('南开区','NKQ',2),('石家庄市','SJZ',3),
('沈阳市','SY',6),('大连市','DL',6),('长春市','CC',7),
('浦东新区','PDX',9),('南京市','NJ',10),('杭州市','HZ',11),
('武汉市','WH',17),('广州市','GZ',19),('成都市','CD',22);

-- 默认门店(测试)
INSERT IGNORE INTO stores (store_name, store_code, city_id, address) VALUES 
('北京王府井旗舰店','BJ001',1,'北京市东城区王府井大街'),
('上海浦东分店','SH001',7,'上海市浦东新区陆家嘴'),
('广州天河分店','GZ001',12,'广州市天河区天河路');

-- 默认数据清洗规则
INSERT IGNORE INTO data_clean_rules (rule_name, target_table, target_field, rule_type, rule_config, priority) VALUES 
('ISBN去空格','books','isbn','trim','',1),
('书名去首尾空格','books','book_name','trim','',2),
('ISBN格式校验','books','isbn','validate','{"pattern":"^97[89]\\\\d{10}$"}',3),
('价格范围校验','books','price','validate','{"min":0,"max":99999}',4),
('作者名标准化','national_book_resource','author','normalize','{"replace_map":{"佚名":"未知"}}',5);
