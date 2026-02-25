from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from src.core.database import engine, Base
from src.models import models
from src.api.routes import router as api_router
from src.services.scheduler import start_scheduler

# 自动生成所有表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="爆款素材收集系统 | Video Intelligence Base", version="1.0")

# 允许跨域（为 Chrome 拓展做准备）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载 API
app.include_router(api_router)

# 挂载 Jinja2 模板引擎并声明渲染文件夹路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

@app.on_event("startup")
async def startup_event():
    # 启动定时预警淘汰引擎
    start_scheduler()

@app.get("/")
async def root(request: Request):
    """
    可视化大屏首页进入点
    """
    return templates.TemplateResponse("index.html", {"request": request})
