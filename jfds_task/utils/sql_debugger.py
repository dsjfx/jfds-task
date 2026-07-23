import logging
from functools import wraps
from typing import Any, Tuple, Optional, Callable
from datetime import datetime, date

def debug_sql(logger: Optional[logging.Logger] = None, enabled: bool = True):
    """
    SQL调试装饰器
    
    Usage:
        @debug_sql(enabled=True)
        async def execute_query(sql, params=None):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 提取sql和params
            sql = kwargs.get('sql')
            if sql is None and args:
                sql = args[0]
            
            params = kwargs.get('params')
            if params is None and len(args) > 1:
                params = args[1]
            
            # 调试日志
            if enabled and sql:
                _log_sql_debug(sql, params, logger)
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def _log_sql_debug(sql: str, params: Optional[Tuple[Any, ...]] = None, 
                   logger: Optional[logging.Logger] = None):
    """内部函数：记录SQL调试信息"""
    if logger is None:
        logger = logging.getLogger(__name__)
    
    logger.debug("=" * 50)
    logger.debug(f"SQL Query: {sql}")
    
    if params:
        logger.debug(f"Parameters: {params}")
        try:
            # 格式化参数
            formatted_params = []
            for p in params:
                if p is None:
                    formatted_params.append('NULL')
                elif isinstance(p, str):
                    # 转义单引号
                    escaped = p.replace("'", "''")
                    formatted_params.append(f"'{escaped}'")
                elif isinstance(p, (int, float, bool)):
                    formatted_params.append(str(p))
                elif isinstance(p, (datetime, date)):
                    formatted_params.append(f"'{p}'")
                else:
                    formatted_params.append(str(p))
            
            # 尝试构建完整SQL
            full_sql = sql % tuple(formatted_params)
            logger.debug(f"Full SQL: {full_sql}")
        except Exception as e:
            logger.debug(f"Could not format full SQL: {e}")
    logger.debug("=" * 50)
