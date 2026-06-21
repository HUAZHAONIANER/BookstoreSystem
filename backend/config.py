"""
书店图书管理系统 - 配置文件
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    #应用配置类
    # 数据库配置
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'aptx4869')
    DB_NAME = 'bookstore_management'
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    
    # JWT配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'bookstore-secret-key-2025')
    JWT_EXPIRATION_DELTA = 86400  # 24小时
    
    # 应用配置
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
    PORT = int(os.environ.get('PORT', 5000))
    HOST = os.environ.get('HOST', '0.0.0.0')
    
    # 分页配置
    PER_PAGE = 20
    MAX_PER_PAGE = 100
    
    # ===== Redis 配置 =====
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    REDIS_PREFIX = 'bps:'
    REDIS_TTL_STATS = 3600
    REDIS_TTL_BOOK = 1800
    
    # ===== 区域命名空间 =====
    REGION_LEVELS = {0: 'national', 1: 'area', 2: 'province', 3: 'city', 4: 'store'}
    ROLE_HIERARCHY = {
        'superadmin': {'level': 0, 'scope': 'national'},
        'area_admin': {'level': 1, 'scope': 'area'},
        'province_admin': {'level': 2, 'scope': 'province'},
        'city_admin': {'level': 3, 'scope': 'city'},
        'store_manager': {'level': 4, 'scope': 'store'},
        'cashier': {'level': 5, 'scope': 'store'},
    }


class DevelopmentConfig(Config):
    #开发环境配置
    DEBUG = True
    
class ProductionConfig(Config):
    #生产环境配置
    DEBUG = False

# 配置映射
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
