"""
可视化模块 - 绘制检测框
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from app.config import (
    BOX_COLOR, BOX_THICKNESS, LABEL_BG_COLOR,
    LABEL_TEXT_COLOR, FONT_PATH
)


class Visualizer:
    """检测结果可视化"""

    def __init__(self, font_path=FONT_PATH, font_size=20):
        self.font_path = font_path
        self.font_size = font_size
        self.font = None
        self._load_font()

    def _load_font(self):
        """加载中文字体"""
        try:
            self.font = ImageFont.truetype(self.font_path, self.font_size)
        except Exception as e:
            print(f"Warning: Failed to load font {self.font_path}: {e}")
            print("Using default font")
            self.font = ImageFont.load_default()

    def draw_detections(self, image: np.ndarray, detections, user_prompt: str):
        """
        在图像上绘制检测框

        Args:
            image: OpenCV 格式图像 (BGR)
            detections: List of [x1, y1, x2, y2, track_id, score, label]
            user_prompt: 用户输入的检测目标描述

        Returns:
            绘制后的图像 (BGR)
        """
        if len(detections) == 0:
            return image

        # 转换为 PIL 图像以支持中文
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        draw = ImageDraw.Draw(pil_image)

        for det in detections:
            x1, y1, x2, y2 = map(int, det[:4])
            score = det[5] if len(det) > 5 else det[4]

            # 使用用户输入的描述作为标签
            label_text = user_prompt

            # 绘制矩形框（红色）
            draw.rectangle([x1, y1, x2, y2], outline=BOX_COLOR, width=BOX_THICKNESS)

            # 计算文本尺寸
            bbox = draw.textbbox((0, 0), label_text, font=self.font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # 标签背景位置（框上方）
            label_y1 = max(0, y1 - text_height - 10)
            label_y2 = y1
            label_x1 = x1
            label_x2 = x1 + text_width + 10

            # 绘制标签背景
            draw.rectangle(
                [label_x1, label_y1, label_x2, label_y2],
                fill=LABEL_BG_COLOR
            )

            # 绘制文本
            draw.text(
                (label_x1 + 5, label_y1 + 2),
                label_text,
                fill=LABEL_TEXT_COLOR,
                font=self.font
            )

        # 转换回 OpenCV 格式
        result_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        return result_image

    def draw_simple_box(self, image: np.ndarray, box, label: str, score: float):
        """
        绘制单个检测框（简化版）

        Args:
            image: OpenCV 格式图像 (BGR)
            box: [x1, y1, x2, y2]
            label: 标签文本
            score: 置信度

        Returns:
            绘制后的图像 (BGR)
        """
        x1, y1, x2, y2 = map(int, box)

        # 转换为 PIL
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        draw = ImageDraw.Draw(pil_image)

        # 绘制框
        draw.rectangle([x1, y1, x2, y2], outline=BOX_COLOR, width=BOX_THICKNESS)

        # 标签文本
        label_text = f"{label} {score:.2f}"
        bbox = draw.textbbox((0, 0), label_text, font=self.font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # 绘制标签背景
        label_y1 = max(0, y1 - text_height - 10)
        label_y2 = y1
        draw.rectangle(
            [x1, label_y1, x1 + text_width + 10, label_y2],
            fill=LABEL_BG_COLOR
        )

        # 绘制文本
        draw.text((x1 + 5, label_y1 + 2), label_text, fill=LABEL_TEXT_COLOR, font=self.font)

        # 转换回 OpenCV
        result_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        return result_image
