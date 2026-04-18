"""
Grounding DINO 检测器封装
"""
import torch
import numpy as np
from PIL import Image
from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
from app.config import MODEL_NAME, DEVICE, BOX_THRESHOLD, TEXT_THRESHOLD


class GroundingDINODetector:
    """Grounding DINO 目标检测器"""

    def __init__(self, device: str = None):
        self.device = device or DEVICE
        self.model = None
        self.processor = None

    def load_model(self):
        """加载模型到指定 GPU"""
        print(f"Loading Grounding DINO model on {self.device}: {MODEL_NAME}")
        self.processor = AutoProcessor.from_pretrained(MODEL_NAME)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(MODEL_NAME)
        self.model.to(self.device)
        self.model.eval()
        print(f"Model loaded successfully on {self.device}")

    def detect(self, image: np.ndarray, text_prompt: str):
        """
        检测图像中的目标

        Args:
            image: OpenCV 格式图像 (BGR)
            text_prompt: 自然语言描述

        Returns:
            List of detections: [[x1, y1, x2, y2, score, label], ...]
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        # 转换 BGR 到 RGB
        image_rgb = Image.fromarray(image[:, :, ::-1])

        # 预处理
        inputs = self.processor(images=image_rgb, text=text_prompt, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # 推理
        with torch.inference_mode():
            outputs = self.model(**inputs)

        # 后处理
        results = self.processor.post_process_grounded_object_detection(
            outputs,
            inputs["input_ids"],
            box_threshold=BOX_THRESHOLD,
            text_threshold=TEXT_THRESHOLD,
            target_sizes=[image_rgb.size[::-1]]
        )[0]

        # 转换为标准格式
        detections = []
        if len(results["boxes"]) > 0:
            boxes = results["boxes"].cpu().numpy()
            scores = results["scores"].cpu().numpy()
            labels = results["labels"]

            for box, score, label in zip(boxes, scores, labels):
                x1, y1, x2, y2 = box
                detections.append([x1, y1, x2, y2, score, label])

        return detections

    def unload_model(self):
        """卸载模型释放显存"""
        if self.model is not None:
            del self.model
            del self.processor
            self.model = None
            self.processor = None
            if str(self.device).startswith("cuda"):
                with torch.cuda.device(self.device):
                    torch.cuda.empty_cache()
            print(f"Model unloaded from {self.device}")
