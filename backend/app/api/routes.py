"""
API 路由
"""
import os
import asyncio
import base64
import json
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel

from app.config import UPLOAD_DIR, RESULTS_DIR
from app.core.task_manager import task_manager
from app.utils.file_utils import validate_video_file

router = APIRouter(prefix="/api")


class DetectRequest(BaseModel):
    task_id: str
    prompt: str


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """上传视频文件"""
    try:
        # 保存上传的文件
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 验证视频文件
        is_valid, error_msg = validate_video_file(str(file_path))
        if not is_valid:
            os.remove(file_path)
            raise HTTPException(status_code=400, detail=error_msg)

        # 创建任务
        task_id = task_manager.create_task(str(file_path))

        return {"task_id": task_id, "filename": file.filename}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect")
async def start_detection(request: DetectRequest, background_tasks: BackgroundTasks):
    """启动检测任务"""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task["status"] != "pending":
        raise HTTPException(status_code=400, detail="Task already started")

    # 在后台启动视频处理
    from app.main import video_processor
    background_tasks.add_task(
        video_processor.process_video,
        request.task_id,
        task["video_path"],
        request.prompt
    )

    return {"status": "started", "task_id": request.task_id}


@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": task_id,
        "status": task["status"],
        "progress": task["progress"],
        "current_frame": task["current_frame"],
        "total_frames": task["total_frames"],
        "error": task.get("error")
    }


@router.get("/stream/{task_id}")
async def stream_results(task_id: str):
    """SSE 流式推送检测结果"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    async def event_generator():
        last_frame = -1
        while True:
            task = task_manager.get_task(task_id)
            if not task:
                break

            current_frame = task["current_frame"]
            status = task["status"]

            # 如果有新帧
            if current_frame > last_frame and task["latest_result"]:
                last_frame = current_frame

                # 读取最新结果图像
                try:
                    with open(task["latest_result"], "rb") as f:
                        image_data = f.read()
                        image_base64 = base64.b64encode(image_data).decode()

                    # 从文件名提取时间戳
                    filename = Path(task["latest_result"]).name
                    # frame_000125_00-00-05-000.jpg
                    parts = filename.split("_")
                    if len(parts) >= 3:
                        timestamp = parts[2].replace("-", ":").replace(".jpg", "")
                    else:
                        timestamp = "00:00:00.000"

                    # 发送 SSE 事件
                    event_data = {
                        "type": "progress",
                        "frame_id": current_frame,
                        "timestamp": timestamp,
                        "progress": task["progress"],
                        "image_base64": f"data:image/jpeg;base64,{image_base64}"
                    }
                    yield f"data: {json.dumps(event_data)}\n\n"

                except Exception as e:
                    print(f"Error reading frame: {e}")

            # 任务完成
            if status in ["completed", "failed"]:
                completion_data = {
                    "type": "complete",
                    "status": status,
                    "error": task.get("error")
                }
                yield f"data: {json.dumps(completion_data)}\n\n"
                break

            # 等待一小段时间
            await asyncio.sleep(0.1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/download/{task_id}")
async def download_results(task_id: str):
    """下载结果 zip 文件"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task["status"] != "completed":
        raise HTTPException(status_code=400, detail="Task not completed yet")

    zip_path = task.get("zip_path")
    if not zip_path or not os.path.exists(zip_path):
        raise HTTPException(status_code=404, detail="Result file not found")

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"detection_results_{task_id}.zip"
    )
