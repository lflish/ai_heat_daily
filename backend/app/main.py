"""
FastAPI 主应用入口
AI Heat Daily - AI 驱动的 Twitter 热点聚合平台
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import logging
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入路由
from .api import keywords, tweets, tasks
from .database import init_db
from .scheduler.jobs import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("🚀 应用启动中...")

    # 初始化数据库
    logger.info("📊 初始化数据库...")
    init_db()

    # 初始化调度器
    try:
        logger.info("⏰ 初始化定时任务调度器...")
        await scheduler.initialize()
        scheduler.start()
        logger.info("✓ 定时任务调度器已启动")
    except Exception as e:
        logger.warning(f"⚠️  定时任务调度器初始化失败: {e}")
        logger.warning("提示：请确保浏览器已启动并配置正确")

    logger.info("✓ 应用启动完成！")

    yield

    # 关闭时执行
    logger.info("🛑 应用关闭中...")
    scheduler.stop()
    logger.info("✓ 应用已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="AI Heat Daily",
    description="AI 驱动的 Twitter 热点聚合平台",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(keywords.router)
app.include_router(tweets.router)
app.include_router(tasks.router)

# 挂载静态文件（前端）
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


@app.get("/", response_class=HTMLResponse)
async def root():
    """根路径，返回前端页面"""
    frontend_index = os.path.join(frontend_path, "index.html")
    if os.path.exists(frontend_index):
        with open(frontend_index, "r", encoding="utf-8") as f:
            return f.read()
    return """
    <html>
        <head>
            <title>AI Heat Daily</title>
        </head>
        <body>
            <h1>🔥 AI Heat Daily</h1>
            <p>AI 驱动的 Twitter 热点聚合平台</p>
            <p>API 文档: <a href="/docs">/docs</a></p>
        </body>
    </html>
    """


@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "service": "AI Heat Daily",
        "version": "1.0.0"
    }


@app.get("/api/info")
async def api_info():
    """API 信息"""
    return {
        "name": "AI Heat Daily API",
        "version": "1.0.0",
        "description": "AI 驱动的 Twitter 热点聚合平台",
        "endpoints": {
            "keywords": "/api/keywords",
            "tweets": "/api/tweets",
            "tasks": "/api/tasks"
        }
    }


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
