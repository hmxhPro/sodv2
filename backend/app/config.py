"""
配置管理模块
"""
import os
from pathlib import Path

import torch

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = BASE_DIR / "backend"

# 上传和结果目录
UPLOAD_DIR = BACKEND_DIR / "uploads"
RESULTS_DIR = BACKEND_DIR / "results"

# 确保目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# 模型配置
MODEL_NAME = "IDEA-Research/grounding-dino-base"

# GPU 自动探测：开发机 1 卡、服务器 4 卡都无需改代码
_gpu_count = torch.cuda.device_count()
GPU_DEVICES = [f"cuda:{i}" for i in range(_gpu_count)] if _gpu_count > 0 else ["cpu"]
DEVICE = GPU_DEVICES[0]  # 保留首设备作默认，兼容旧引用

# 检测配置
DETECTION_INTERVAL = 5  # 每 5 帧检测一次
BOX_THRESHOLD = 0.35  # 检测框置信度阈值
TEXT_THRESHOLD = 0.25  # 文本匹配置信度阈值

# ByteTrack 配置
TRACK_THRESH = 0.5  # 高置信度检测阈值
TRACK_BUFFER = 30  # 保持未匹配轨迹的帧数
MATCH_THRESH = 0.8  # IoU 匹配阈值

# 可视化配置
BOX_COLOR = (0, 0, 255)  # 红色 BGR
BOX_THICKNESS = 3
LABEL_BG_COLOR = (255, 178, 102)  # 浅蓝色 BGR
LABEL_TEXT_COLOR = (255, 255, 255)  # 白色
FONT_PATH = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"  # 中文字体路径

# 视频处理配置
MAX_VIDEO_SIZE = 5 * 1024 * 1024 * 1024  # 5GB
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1MB 流式上传分块
SUPPORTED_VIDEO_FORMATS = [".mp4", ".avi", ".mov", ".mkv"]

# JPEG 质量
JPEG_QUALITY = 85
