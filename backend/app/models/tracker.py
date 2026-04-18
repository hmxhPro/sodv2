"""
ByteTrack 跟踪器封装
"""
import numpy as np
from collections import defaultdict


class BYTETracker:
    """简化版 ByteTrack 实现"""

    def __init__(self, track_thresh=0.5, track_buffer=30, match_thresh=0.8, frame_rate=30):
        self.track_thresh = track_thresh
        self.track_buffer = track_buffer
        self.match_thresh = match_thresh
        self.frame_rate = frame_rate

        self.tracked_stracks = []  # 活跃轨迹
        self.lost_stracks = []  # 丢失轨迹
        self.removed_stracks = []  # 移除轨迹

        self.frame_id = 0
        self.track_id_count = 0

    def update(self, detections):
        """
        更新跟踪器

        Args:
            detections: List of [x1, y1, x2, y2, score, label]

        Returns:
            List of tracked objects: [[x1, y1, x2, y2, track_id, score, label], ...]
        """
        self.frame_id += 1

        if len(detections) == 0:
            # 没有检测结果，返回现有轨迹
            return self._get_tracked_results()

        # 分离高低置信度检测
        high_dets = [d for d in detections if d[4] >= self.track_thresh]
        low_dets = [d for d in detections if d[4] < self.track_thresh]

        # 简化版：直接使用 IoU 匹配
        unmatched_tracks = list(range(len(self.tracked_stracks)))
        unmatched_dets = list(range(len(high_dets)))

        matches = []
        for t_idx in unmatched_tracks[:]:
            track = self.tracked_stracks[t_idx]
            best_iou = 0
            best_det_idx = -1

            for d_idx in unmatched_dets:
                det = high_dets[d_idx]
                iou = self._calculate_iou(track['bbox'], det[:4])
                if iou > best_iou and iou > self.match_thresh:
                    best_iou = iou
                    best_det_idx = d_idx

            if best_det_idx >= 0:
                matches.append((t_idx, best_det_idx))
                unmatched_tracks.remove(t_idx)
                unmatched_dets.remove(best_det_idx)

        # 更新匹配的轨迹
        for t_idx, d_idx in matches:
            det = high_dets[d_idx]
            self.tracked_stracks[t_idx]['bbox'] = det[:4]
            self.tracked_stracks[t_idx]['score'] = det[4]
            self.tracked_stracks[t_idx]['label'] = det[5]
            self.tracked_stracks[t_idx]['age'] = 0

        # 创建新轨迹
        for d_idx in unmatched_dets:
            det = high_dets[d_idx]
            self.tracked_stracks.append({
                'track_id': self._next_id(),
                'bbox': det[:4],
                'score': det[4],
                'label': det[5],
                'age': 0
            })

        # 处理未匹配的轨迹
        for t_idx in sorted(unmatched_tracks, reverse=True):
            track = self.tracked_stracks[t_idx]
            track['age'] += 1
            if track['age'] > self.track_buffer:
                self.tracked_stracks.pop(t_idx)

        return self._get_tracked_results()

    def _get_tracked_results(self):
        """获取当前跟踪结果"""
        results = []
        for track in self.tracked_stracks:
            x1, y1, x2, y2 = track['bbox']
            results.append([
                x1, y1, x2, y2,
                track['track_id'],
                track['score'],
                track['label']
            ])
        return results

    def _calculate_iou(self, box1, box2):
        """计算两个框的 IoU"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2

        # 交集
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)

        if x2_i < x1_i or y2_i < y1_i:
            return 0.0

        inter_area = (x2_i - x1_i) * (y2_i - y1_i)

        # 并集
        box1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
        box2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
        union_area = box1_area + box2_area - inter_area

        return inter_area / union_area if union_area > 0 else 0.0

    def _next_id(self):
        """生成下一个轨迹 ID"""
        self.track_id_count += 1
        return self.track_id_count

    def reset(self):
        """重置跟踪器"""
        self.tracked_stracks = []
        self.lost_stracks = []
        self.removed_stracks = []
        self.frame_id = 0
        self.track_id_count = 0
