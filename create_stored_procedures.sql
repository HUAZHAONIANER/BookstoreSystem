-- 创建生成进货单号的存储过程
DELIMITER //

CREATE PROCEDURE GeneratePurchaseOrderId(OUT order_id VARCHAR(20))
BEGIN
    DECLARE current_date_str VARCHAR(8);
    DECLARE next_number INT;
    
    SET current_date_str = DATE_FORMAT(CURDATE(), '%Y%m%d');
    
    -- 获取或更新当日流水号
    INSERT INTO sequence_counters (counter_type, `current_date`, current_number)
    VALUES ('purchase', CURDATE(), 1)
    ON DUPLICATE KEY UPDATE 
        current_number = IF(`current_date` = CURDATE(), current_number + 1, 1),
        `current_date` = CURDATE();
    
    SELECT current_number INTO next_number 
    FROM sequence_counters 
    WHERE counter_type = 'purchase' AND `current_date` = CURDATE();
    
    SET order_id = CONCAT(current_date_str, '-', LPAD(next_number, 3, '0'));
END //

-- 创建生成销售单号的存储过程
CREATE PROCEDURE GenerateSalesOrderId(OUT order_id VARCHAR(20))
BEGIN
    DECLARE current_date_str VARCHAR(8);
    DECLARE next_number INT;
    
    SET current_date_str = DATE_FORMAT(CURDATE(), '%Y%m%d');
    
    -- 获取或更新当日流水号
    INSERT INTO sequence_counters (counter_type, `current_date`, current_number)
    VALUES ('sales', CURDATE(), 1)
    ON DUPLICATE KEY UPDATE 
        current_number = IF(`current_date` = CURDATE(), current_number + 1, 1),
        `current_date` = CURDATE();
    
    SELECT current_number INTO next_number 
    FROM sequence_counters 
    WHERE counter_type = 'sales' AND `current_date` = CURDATE();
    
    SET order_id = CONCAT(current_date_str, '-', LPAD(next_number, 3, '0'));
END //

DELIMITER ;
