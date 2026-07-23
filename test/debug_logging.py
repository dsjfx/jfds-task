import logging
import sys
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

# ============================================
# 1. 强制配置日志（放在最前面）
# ============================================
def force_setup_logging():
    """强制配置日志，忽略所有其他配置"""
    # 清除所有现有的 handler
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 设置最基本的配置
    logging.basicConfig(
        level=logging.DEBUG,  # 最低级别，显示所有日志
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.StreamHandler(sys.stdout),  # 输出到 stdout
            logging.StreamHandler(sys.stderr)   # 输出到 stderr
        ]
    )
    
    # 打印确认信息
    print("=" * 50)
    print("LOGGING FORCEFULLY ENABLED")
    print(f"Log level: {logging.getLevelName(logging.getLogger().getEffectiveLevel())}")
    print(f"Handlers: {logging.getLogger().handlers}")
    print("=" * 50)
    
    # 测试日志
    logging.info("✅ Logging is working!")
    logging.warning("⚠️ Warning level works!")
    logging.error("❌ Error level works!")

# 立即执行
force_setup_logging()

# ============================================
# 2. 调试中间件
# ============================================
class DebugLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        logger = logging.getLogger("debug.middleware")
        
        # 记录请求开始
        logger.info(f"🔵 REQUEST START: {request.method} {request.url.path}")
        
        try:
            response = await call_next(request)
            logger.info(f"🟢 RESPONSE: {response.status_code}")
            return response
        except Exception as e:
            # 记录完整的异常信息
            logger.error(f"🔴 EXCEPTION CAUGHT: {type(e).__name__}: {str(e)}")
            logger.error("Full traceback:", exc_info=True)
            
            # 额外输出到 stderr（确保 journalctl 能看到）
            import traceback
            traceback.print_exc()
            
            # 重新抛出
            raise e

# ============================================
# 3. 创建应用
# ============================================
app = FastAPI()

# 添加调试中间件
app.add_middleware(DebugLoggingMiddleware)

# 打印中间件列表
print("Registered middlewares:", app.user_middleware)

# ============================================
# 4. 测试路由
# ============================================
@app.get("/")
async def root():
    logging.info("✅ Root endpoint called")
    return {"message": "Hello World"}

@app.get("/test-error")
async def test_error():
    logging.info("🔴 Test error endpoint called")
    # 故意触发异常
    raise ValueError("This is a test error for debugging!")

@app.get("/test-log")
async def test_log():
    """测试各种日志级别"""
    logging.debug("🐛 DEBUG message")
    logging.info("ℹ️ INFO message")
    logging.warning("⚠️ WARNING message")
    logging.error("❌ ERROR message")
    return {"message": "Logs generated"}

# ============================================
# 5. 启动脚本（如果直接运行）
# ============================================
if __name__ == "__main__":
    import uvicorn
    
    print("\n🚀 Starting server with DEBUG logging...")
    print("Test endpoints:")
    print("  - GET /test-log     (test logging)")
    print("  - GET /test-error   (test error handling)")
    print("\n")
    
    uvicorn.run(
        "debug_logging:app",
        host="0.0.0.0",
        port=8000,
        log_level="debug",      # Uvicorn 日志级别
        log_config=None,        # 禁用 Uvicorn 的日志配置
        access_log=True,        # 开启访问日志
        reload=False
    )