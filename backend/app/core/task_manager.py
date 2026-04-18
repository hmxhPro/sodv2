"""
任务状态管理
"""
import uuid
from typing import Dict, Optional
from datetime import datetime


class TaskManager:
    """任务状态管理器（内存版）"""

    def __init__(self):
        self.tasks: Dict[str, dict] = {}

    def create_task(self, video_path: str) -> str:
        """
        创建新任务

        Args:
            video_path: 视频文件路径

        Returns:
            task_id: 任务 ID
        """
        task_id = str(uuid.uuid4())
        self.tasks[task_id] = {
            "task_id": task_id,
            "video_path": video_path,
            "status": "pending",  # pending/running/completed/failed
            "progress": 0,
            "total_frames": 0,
            "current_frame": 0,
            "latest_result": None,
            "result_dir": None,
            "zip_path": None,
            "error": None,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "prompt": None
        }
        return task_id

    def get_task(self, task_id: str) -> Optional[dict]:
        """获取任务信息"""
        return self.tasks.get(task_id)

    def update_task(self, task_id: str, **kwargs):
        """更新任务信息"""
        if task_id in self.tasks:
            self.tasks[task_id].update(kwargs)
            self.tasks[task_id]["updated_at"] = datetime.now().isoformat()

    def set_status(self, task_id: str, status: str):
        """设置任务状态"""
        self.update_task(task_id, status=status)

    def set_progress(self, task_id: str, current_frame: int, total_frames: int):
        """设置任务进度"""
        progress = int((current_frame / total_frames) * 100) if total_frames > 0 else 0
        self.update_task(
            task_id,
            current_frame=current_frame,
            total_frames=total_frames,
            progress=progress
        )

    def set_latest_result(self, task_id: str, result_path: str):
        """设置最新结果帧路径"""
        self.update_task(task_id, latest_result=result_path)

    def set_error(self, task_id: str, error: str):
        """设置错误信息"""
        self.update_task(task_id, status="failed", error=error)

    def set_completed(self, task_id: str, zip_path: str):
        """设置任务完成"""
        self.update_task(task_id, status="completed", zip_path=zip_path, progress=100)

    def delete_task(self, task_id: str):
        """删除任务"""
        if task_id in self.tasks:
            del self.tasks[task_id]

    def list_tasks(self) -> list:
        """列出所有任务"""
        return list(self.tasks.values())


# 全局任务管理器实例
task_manager = TaskManager()
