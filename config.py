import logging
import os

class Config:
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    SQL_DEBUG = os.getenv('SQL_DEBUG', 'False').lower() == 'true'
    
    # 日志配置
    LOG_LEVEL = logging.DEBUG if DEBUG else logging.INFO
