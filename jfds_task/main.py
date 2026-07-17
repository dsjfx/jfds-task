import os
import uvicorn

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from jfds_task.routes import auth, tasks
from jfds_task.database import get_pool, close_pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- startup: execute on startup ---
    print("🚀 service starting...")
    await get_pool()
    print("✅ database connection pool established.")
    
    yield  # serve the application while running
    
    # --- shutdown: execute on shutdown ---
    print("🛑 service shutting down...")
    await close_pool()
    print("✅ database connection pool released")

app = FastAPI(
  title="Personal task API",
  description="personal task management API for Gantt chart visualization",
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

app.include_router(tasks.router)
app.include_router(auth.router)

@app.get("/")
async def root():
  return {"message": "Gantt Chart API is running", "docs": "/docs"}

PORT = int(os.getenv("PORT", 8000))
HOST = os.getenv("HOST", "0.0.0.0")

def main():
   print(f"Starting server on {HOST}:{PORT}")
   uvicorn.run("jfds_task.main:app", host=HOST, port=PORT, reload=True)

if __name__ == "__main__":
  # 从 app.main 模块中导入 app 对象，然后启动服务器
  main()

