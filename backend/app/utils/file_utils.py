"""
文件处理工具
"""
import os
import shutil
from pathlib import Path
from app.config import SUPPORTED_VIDEO_FORMATS, MAX_VIDEO_SIZE


def validate_video_file(file_path: str) -> tuple[bool, str]:
    """
    验证视频文件

    Args:
        file_path: 视频文件路径

    Returns:
        (is_valid, error_message)
    """
    path = Path(file_path)

    # 检查文件是否存在
    if not path.exists():
        return False, "File does not exist"

    # 检查文件大小
    file_size = path.stat().st_size
    if file_size > MAX_VIDEO_SIZE:
        return False, f"File too large (max {MAX_VIDEO_SIZE / 1024 / 1024:.0f}MB)"

    # 检查文件格式
    if path.suffix.lower() not in SUPPORTED_VIDEO_FORMATS:
        return False, f"Unsupported format. Supported: {', '.join(SUPPORTED_VIDEO_FORMATS)}"

    return True, ""


def cleanup_task_files(task_id: str, result_dir: str = None, zip_path: str = None):
    """
    清理任务文件

    Args:
        task_id: 任务 ID
        result_dir: 结果目录路径
        zip_path: zip 文件路径
    """
    try:
        # 删除结果目录
        if result_dir and os.path.exists(result_dir):
            shutil.rmtree(result_dir)

        # 删除 zip 文件
        if zip_path and os.path.exists(zip_path):
            os.remove(zip_path)

        print(f"Cleaned up files for task {task_id}")
    except Exception as e:
        print(f"Error cleaning up task {task_id}: {e}")


def get_file_size_mb(file_path: str) -> float:
    """获取文件大小（MB）"""
    return Path(file_path).stat().st_size / 1024 / 1024
