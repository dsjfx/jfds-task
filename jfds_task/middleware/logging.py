import time
import uuid
import logging
import json
import sys
import traceback
from datetime import datetime
from typing import Callable, Optional
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    完整的日志中间件，提供：
    1. 请求/响应日志记录
    2. 完整的异常栈捕获
    3. 请求追踪ID
    4. 响应时间监控
    5. 请求体/响应体记录（可选）
    """
    
    def __init__(
        self,
        app: ASGIApp,
        log_request_body: bool = False,
        log_response_body: bool = False,
        max_body_length: int = 1000
    ):
        super().__init__(app)
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.max_body_length = max_body_length
        self.logger = logging.getLogger("fastapi.middleware")
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # 生成请求追踪ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # 记录请求开始时间
        start_time = time.perf_counter()
        
        # 收集请求信息
        client_host = request.client.host if request.client else "unknown"
        client_port = request.client.port if request.client else "unknown"
        method = request.method
        url = str(request.url)
        path = request.url.path
        query_params = str(request.query_params)
        
        # 获取请求体（如果需要）
        request_body = None
        if self.log_request_body and method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                if body:
                    request_body = body.decode("utf-8", errors="ignore")
                    if len(request_body) > self.max_body_length:
                        request_body = request_body[:self.max_body_length] + "... (truncated)"
            except Exception as e:
                request_body = f"<Error reading body: {str(e)}>"
        
        # 记录请求日志
        self.logger.info(
            f"[{request_id}] Request: {method} {path} from {client_host}:{client_port}",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "url": url,
                "query_params": query_params,
                "client_host": client_host,
                "client_port": client_port,
                "request_body": request_body,
            }
        )
        
        try:
            # 处理请求
            response = await call_next(request)
            
            # 计算处理时间
            process_time = time.perf_counter() - start_time
            
            # 获取响应体（如果需要）
            response_body = None
            if self.log_response_body:
                try:
                    # 注意：这里需要额外处理才能读取响应体，需要自定义响应类
                    # 为简化，这里只记录响应头信息
                    response_body = f"<Response body logging requires custom response class>"
                except Exception as e:
                    response_body = f"<Error reading response body: {str(e)}>"
            
            # 记录响应日志
            log_level = logging.INFO if response.status_code < 400 else logging.ERROR
            self.logger.log(
                log_level,
                f"[{request_id}] Response: {response.status_code} in {process_time*1000:.2f}ms",
                extra={
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "process_time_ms": round(process_time * 1000, 2),
                    "response_body": response_body,
                    "response_headers": dict(response.headers),
                }
            )
            
            # 添加自定义响应头
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time*1000:.2f}ms"
            
            return response
            
        except Exception as e:
            # 计算处理时间
            process_time = time.perf_counter() - start_time
            
            # 获取完整的异常栈
            exc_type, exc_value, exc_traceback = sys.exc_info()
            exc_stack = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
            
            # 记录详细的错误日志（包含完整的异常栈）
            self.logger.error(
                f"[{request_id}] Exception occurred: {str(e)}",
                extra={
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "url": url,
                    "error_type": exc_type.__name__ if exc_type else "Unknown",
                    "error_message": str(e),
                    "traceback": exc_stack,  # 完整的堆栈信息
                    "process_time_ms": round(process_time * 1000, 2),
                    "client_host": client_host,
                },
                exc_info=False  # 因为我们已经手动处理了异常栈
            )
            
            # 重新抛出异常，让 FastAPI 的异常处理器处理
            raise


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """
    结构化日志中间件（JSON格式），适合生产环境
    这个版本将日志输出为JSON格式，便于日志收集和分析
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.logger = logging.getLogger("fastapi.structured")
    
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()
        
        # 收集请求信息
        log_data = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "query_params": str(request.query_params),
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        self.logger.info(f"Request started: {json.dumps(log_data)}")
        
        try:
            response = await call_next(request)
            
            process_time = time.perf_counter() - start_time
            
            # 更新日志数据
            log_data.update({
                "status_code": response.status_code,
                "process_time_ms": round(process_time * 1000, 2),
                "timestamp": datetime.utcnow().isoformat(),
            })
            
            log_level = logging.INFO if response.status_code < 400 else logging.ERROR
            self.logger.log(
                log_level,
                f"Request completed: {json.dumps(log_data)}"
            )
            
            response.headers["X-Request-ID"] = request_id
            return response
            
        except Exception as e:
            process_time = time.perf_counter() - start_time
            
            # 获取异常栈
            exc_type, exc_value, exc_traceback = sys.exc_info()
            exc_stack = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
            
            log_data.update({
                "status_code": 500,
                "error_type": exc_type.__name__ if exc_type else "Unknown",
                "error_message": str(e),
                "traceback": exc_stack,
                "process_time_ms": round(process_time * 1000, 2),
                "timestamp": datetime.utcnow().isoformat(),
            })
            
            self.logger.error(f"Request failed: {json.dumps(log_data)}")
            raise


# 便捷函数，用于快速添加日志中间件
def setup_logging_middleware(app: FastAPI, structured: bool = False, **kwargs):
    """
    设置日志中间件的便捷函数
    
    Args:
        app: FastAPI 应用实例
        structured: 是否使用结构化日志（JSON格式）
        **kwargs: 传递给 LoggingMiddleware 的参数
            - log_request_body: 是否记录请求体
            - log_response_body: 是否记录响应体
            - max_body_length: 最大记录长度
    """
    if structured:
        app.add_middleware(StructuredLoggingMiddleware)
    else:
        app.add_middleware(LoggingMiddleware, **kwargs)