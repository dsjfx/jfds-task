import logging
import os
import sys
import uvicorn

from fastapi.responses import JSONResponse
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from config import Config
from jfds_task.routes import auth, tasks
from jfds_task.database import get_pool, close_pool
from jfds_task.middleware import setup_logging_middleware
    

logging.basicConfig(
    level=Config.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = logging.getLogger(__name__)
    # --- startup: execute on startup ---
    logger.info("service starting...")
    await get_pool()
    logger.info("database connection pool established.")

    logger.info("Application starting up...")
    
    yield  # serve the application while running
    
    # --- shutdown: execute on shutdown ---
    logger.info("service shutting down...")
    logger.info("Application shutting down...")
    await close_pool()
    logger.info("database connection pool released")


app = FastAPI(
  title="Personal task API",
  description="Personal task management API for Gantt chart visualization",
  version="1.0.0",
  lifespan=lifespan
)

# allow CORS for all origins, methods, and headers
app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

# setup_logging_middleware(app, structured=False, log_request_body=True)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理器"""
    logger = logging.getLogger(__name__)
    logger.error(
        f"HTTP Exception: {exc.status_code} - {exc.detail}",
        exc_info=True,
        extra={"path": request.url.path}
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger = logging.getLogger(__name__)
    logger.error(
        f"Unhandled exception: {str(exc)}",
        exc_info=True,
        extra={"path": request.url.path}
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

app.include_router(tasks.router)
app.include_router(auth.router)

@app.get("/")
async def root():
  return {"message": "Gantt Chart API is running", "docs": "/docs"}

PORT = int(os.getenv("PORT", 8000))
HOST = os.getenv("HOST", "0.0.0.0")

def main():
   logger = logging.getLogger(__name__)
   logger.info(f"Starting server on {HOST}:{PORT}")
   uvicorn.run("jfds_task.main:app", host=HOST, port=PORT, reload=True)

if __name__ == "__main__":
  main()

