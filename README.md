# 视频目标检测系统

基于 **Grounding DINO** 和 **ByteTrack** 的智能视频目标检测系统，支持自然语言描述检测目标，实时流式返回检测结果。

## 技术栈

### 后端
- **FastAPI**: Web 框架
- **Grounding DINO**: 零样本目标检测模型（支持自然语言提示）
- **ByteTrack**: 多目标跟踪算法
- **OpenCV**: 视频处理
- **PyTorch**: 深度学习框架

### 前端
- **原生 JavaScript + HTML5 + CSS3**
- **Server-Sent Events (SSE)**: 实时流式传输

## 项目结构

```
sod_v2/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI 应用入口
│   │   ├── config.py               # 配置管理
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── detector.py         # Grounding DINO 封装
│   │   │   └── tracker.py          # ByteTrack 封装
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── video_processor.py  # 视频处理核心逻辑
│   │   │   ├── visualizer.py       # 绘制检测框
│   │   │   └── task_manager.py     # 任务状态管理
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes.py           # API 路由
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── file_utils.py       # 文件处理工具
│   ├── uploads/                    # 上传视频存储
│   ├── results/                    # 检测结果存储
│   └── requirements.txt
├── frontend/
│   ├── index.html                  # 单页应用
│   ├── app.js                      # 前端逻辑
│   └── style.css                   # 样式
├── example_pro.png                 # 示例图
├── Prompt.md                       # 需求文档
└── README.md                       # 项目文档
```

## 核心功能

### 1. 视频上传 + 自然语言输入
- 支持 MP4、AVI、MOV、MKV 格式
- 最大文件大小：500MB
- 中文自然语言描述检测目标

### 2. 实时检测结果展示
- 使用 SSE 流式推送检测结果
- 每处理完一帧立即返回给前端
- 显示当前帧序号、时间戳、进度百分比

### 3. 检测框可视化
- 红色矩形框标注目标区域
- 框上方显示中文标签
- 浅蓝色背景 + 白色文字，清晰易读

### 4. 结果保存与下载
- 每帧保存为 JPEG 格式（带时间戳文件名）
- 生成 `results.json` 记录所有检测信息
- 打包为 ZIP 文件供下载

## 安装部署

### 环境要求
- Python 3.10+
- CUDA 11.8+ / PyTorch 2.0+
- NVIDIA GPU（至少 6GB VRAM）
- Linux 系统

### 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

如果需要 GPU 支持，请安装对应版本的 PyTorch：

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### 安装中文字体（Ubuntu/Debian）

```bash
sudo apt-get install fonts-wqy-zenhei
```

### 启动服务

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

访问前端页面：`http://localhost:8000`

## API 接口

### 1. 上传视频
```
POST /api/upload
Content-Type: multipart/form-data

Response:
{
  "task_id": "uuid",
  "filename": "video.mp4"
}
```

### 2. 启动检测
```
POST /api/detect
Content-Type: application/json

Body:
{
  "task_id": "uuid",
  "prompt": "临水菜园"
}

Response:
{
  "status": "started",
  "task_id": "uuid"
}
```

### 3. 查询任务状态
```
GET /api/task/{task_id}

Response:
{
  "task_id": "uuid",
  "status": "running",
  "progress": 45,
  "current_frame": 135,
  "total_frames": 300,
  "error": null
}
```

### 4. SSE 流式推送结果
```
GET /api/stream/{task_id}

SSE Event:
data: {
  "type": "progress",
  "frame_id": 125,
  "timestamp": "00:00:05.000",
  "progress": 45,
  "image_base64": "data:image/jpeg;base64,..."
}

data: {
  "type": "complete",
  "status": "completed",
  "error": null
}
```

### 5. 下载结果
```
GET /api/download/{task_id}

Response: application/zip
```

## 使用示例

### 1. 通过前端页面
1. 打开 `http://localhost:8000`
2. 上传视频文件
3. 输入检测目标（如："临水菜园"）
4. 点击"开始检测"
5. 实时查看检测结果
6. 检测完成后下载 ZIP 包

### 2. 通过 API 调用

```python
import requests

# 1. 上传视频
with open("video.mp4", "rb") as f:
    files = {"file": f}
    res = requests.post("http://localhost:8000/api/upload", files=files)
    task_id = res.json()["task_id"]

# 2. 启动检测
data = {"task_id": task_id, "prompt": "临水菜园"}
requests.post("http://localhost:8000/api/detect", json=data)

# 3. 查询状态
res = requests.get(f"http://localhost:8000/api/task/{task_id}")
print(res.json())

# 4. 下载结果
res = requests.get(f"http://localhost:8000/api/download/{task_id}")
with open("results.zip", "wb") as f:
    f.write(res.content)
```

## 性能优化策略

### 1. 检测频率优化
- 每 5 帧检测一次（可在 `config.py` 中调整 `DETECTION_INTERVAL`）
- 中间帧使用 ByteTrack 跟踪
- 减少 GPU 计算量，提升处理速度

### 2. 内存管理
- 每 50 帧清理一次 GPU 缓存
- 使用 `torch.inference_mode()` 减少内存占用

### 3. 图像压缩
- JPEG 质量设置为 85（可调整）
- 减少存储空间和传输带宽

## 扩展方向

### 1. 多 GPU 支持
使用 Ray 或 Celery 分布式任务队列：

```python
# 使用 Celery
from celery import Celery

celery_app = Celery('tasks', broker='redis://localhost:6379')

@celery_app.task
def process_video_task(task_id, video_path, prompt):
    # 视频处理逻辑
    pass
```

### 2. Redis 任务队列
替换内存字典，支持多进程和持久化：

```python
import redis

redis_client = redis.Redis(host='localhost', port=6379, db=0)

# 存储任务状态
redis_client.set(f"task:{task_id}:status", "running")
redis_client.set(f"task:{task_id}:progress", 45)
```

### 3. 模型优化
使用 TensorRT 加速推理：

```python
import torch_tensorrt

# 转换为 TensorRT
trt_model = torch_tensorrt.compile(
    model,
    inputs=[torch.randn(1, 3, 800, 800).cuda()],
    enabled_precisions={torch.float16}
)
```

### 4. 视频预处理
支持视频压缩和分辨率调整：

```python
# 使用 FFmpeg 压缩视频
import subprocess

subprocess.run([
    "ffmpeg", "-i", input_video,
    "-vf", "scale=1280:720",
    "-c:v", "libx264", "-crf", "23",
    output_video
])
```

### 5. 结果缓存
相同视频 + 提示词复用结果：

```python
import hashlib

def get_cache_key(video_path, prompt):
    video_hash = hashlib.md5(open(video_path, 'rb').read()).hexdigest()
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    return f"{video_hash}_{prompt_hash}"
```

## 常见问题

### 1. 模型加载失败
- 检查网络连接（需要从 HuggingFace 下载模型）
- 手动下载模型到本地并修改 `config.py` 中的 `MODEL_NAME`

### 2. GPU 内存不足
- 减少 `DETECTION_INTERVAL`（增大检测间隔）
- 降低视频分辨率
- 使用更小的模型变体

### 3. 中文字体显示异常
- 确保安装了中文字体
- 修改 `config.py` 中的 `FONT_PATH` 指向正确的字体文件

### 4. SSE 连接中断
- 检查防火墙设置
- 增加服务器超时时间
- 使用 Nginx 反向代理时配置正确的超时参数

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交 Issue。
