"""
FastAPI 应用入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from queue import Queue

from app.api.routes import router
from app.config import GPU_DEVICES
from app.models.detector import GroundingDINODetector
from app.core.video_processor import VideoProcessor

# 全局
detector_pool: Queue = Queue()
video_processor = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时在每张 GPU 上加载一个 detector 实例"""
    global video_processor

    print(f"Loading {len(GPU_DEVICES)} detector(s) on {GPU_DEVICES}...")
    for dev in GPU_DEVICES:
        d = GroundingDINODetector(device=dev)
        d.load_model()
        detector_pool.put(d)
    video_processor = VideoProcessor(detector_pool)
    print(f"All {len(GPU_DEVICES)} detector(s) loaded and pooled")

    yield

    # 关闭时逐个释放
    print("Shutting down, unloading detectors...")
    while not detector_pool.empty():
        try:
            detector_pool.get_nowait().unload_model()
        except Exception:
            break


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
        "gpu_devices": GPU_DEVICES,
        "detectors_available": detector_pool.qsize(),
        "detectors_total": len(GPU_DEVICES),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
