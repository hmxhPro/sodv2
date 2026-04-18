"""
视频处理核心模块
"""
import cv2
import os
import json
import zipfile
from pathlib import Path
from datetime import timedelta
import numpy as np

from app.config import DETECTION_INTERVAL, RESULTS_DIR, JPEG_QUALITY
from app.models.detector import GroundingDINODetector
from app.models.tracker import BYTETracker
from app.core.visualizer import Visualizer
from app.core.task_manager import task_manager


class VideoProcessor:
    """视频处理器"""

    def __init__(self, detector: GroundingDINODetector):
        self.detector = detector
        self.visualizer = Visualizer()

    def process_video(self, task_id: str, video_path: str, text_prompt: str):
        """
        处理视频

        Args:
            task_id: 任务 ID
            video_path: 视频文件路径
            text_prompt: 检测目标描述
        """
        try:
            # 更新任务状态
            task_manager.set_status(task_id, "running")
            task_manager.update_task(task_id, prompt=text_prompt)

            # 创建结果目录
            result_dir = RESULTS_DIR / task_id
            result_dir.mkdir(parents=True, exist_ok=True)
            task_manager.update_task(task_id, result_dir=str(result_dir))

            # 打开视频
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")

            # 获取视频信息
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            task_manager.update_task(task_id, total_frames=total_frames)

            # 初始化跟踪器
            tracker = BYTETracker(frame_rate=fps)

            # 存储检测结果
            all_results = []
            frame_id = 0

            print(f"Processing video: {total_frames} frames, {fps} fps")

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # 计算时间戳
                timestamp_sec = frame_id / fps
                timestamp_str = self._format_timestamp(timestamp_sec)

                # 每 N 帧检测一次
                if frame_id % DETECTION_INTERVAL == 0:
                    # 运行检测
                    detections = self.detector.detect(frame, text_prompt)
                    # 更新跟踪器
                    tracked_objects = tracker.update(detections)
                else:
                    # 仅跟踪
                    tracked_objects = tracker.update([])

                # 绘制检测框
                result_frame = self.visualizer.draw_detections(
                    frame, tracked_objects, text_prompt
                )

                # 保存结果帧
                frame_filename = f"frame_{frame_id:06d}_{timestamp_str.replace(':', '-')}.jpg"
                frame_path = result_dir / frame_filename
                cv2.imwrite(str(frame_path), result_frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])

                # 记录检测结果
                for obj in tracked_objects:
                    x1, y1, x2, y2, track_id, score, label = obj
                    all_results.append({
                        "frame_id": frame_id,
                        "timestamp": timestamp_str,
                        "track_id": int(track_id),
                        "bbox": [float(x1), float(y1), float(x2), float(y2)],
                        "score": float(score),
                        "label": label
                    })

                # 更新任务进度
                task_manager.set_progress(task_id, frame_id + 1, total_frames)
                task_manager.set_latest_result(task_id, str(frame_path))

                frame_id += 1

                # 定期清理 GPU 缓存
                if frame_id % 50 == 0:
                    import torch
                    torch.cuda.empty_cache()

            cap.release()

            # 保存检测结果 JSON
            results_json_path = result_dir / "results.json"
            with open(results_json_path, "w", encoding="utf-8") as f:
                json.dump(all_results, f, ensure_ascii=False, indent=2)

            # 打包 zip 文件
            zip_path = self._create_zip(task_id, result_dir)
            task_manager.set_completed(task_id, str(zip_path))

            print(f"Video processing completed: {task_id}")

        except Exception as e:
            print(f"Error processing video {task_id}: {e}")
            task_manager.set_error(task_id, str(e))
            raise

    def _format_timestamp(self, seconds: float) -> str:
        """格式化时间戳为 HH:MM:SS.mmm"""
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        milliseconds = int((seconds - total_seconds) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"

    def _create_zip(self, task_id: str, result_dir: Path) -> Path:
        """创建结果 zip 文件"""
        zip_path = RESULTS_DIR / f"{task_id}.zip"

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_path in result_dir.iterdir():
                if file_path.is_file():
                    zipf.write(file_path, file_path.name)

        return zip_path
