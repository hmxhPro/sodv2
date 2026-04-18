"""
FastAPI 应用入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.api.routes import router
from app.models.detector import GroundingDINODetector
from app.core.video_processor import VideoProcessor

# 全局变量
detector = None
video_processor = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global detector, video_processor

    # 启动时加载模型
    print("Loading Grounding DINO model...")
    detector = GroundingDINODetector()
    detector.load_model()
    video_processor = VideoProcessor(detector)
    print("Model loaded successfully")

    yield

    # 关闭时清理
    print("Shutting down...")
    if detector:
        detector.unload_model()


# 创建 FastAPI 应用
app = FastAPI(
    title="视频目标检测系统",
    description="基于 Grounding DINO 和 ByteTrack 的视频目标检测 API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)

# 静态文件服务（前端）
from pathlib import Path
frontend_dir = Path(__file__).parent.parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "model_loaded": detector is not None
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
