import logging
import sys


def setup_logging():
    """配置全局日志（只需要执行一次）"""
    # 创建 logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # 创建 handler（输出到控制台/stderr）
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(logging.INFO)
    
    # 设置格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    
    # 添加 handler 到 logger
    logger.addHandler(handler)
    
    return logger