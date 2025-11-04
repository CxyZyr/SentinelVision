from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont
import base64
import requests
import numpy as np
import cv2
import tempfile
import os


class NOPersonDetectServer(object):
    def __init__(self):
        self.detect_params = {
            "model_name": "swint",
            "sensitivity": 0.25,  # 统一使用sensitivity参数
            "text_threshold": 0.2   # 保留text_threshold作为固定参数
        }

        # self.FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
        self.FONT_PATH = "/System/Library/Fonts/PingFang.ttc"
        self.GROUNDING_URL = "http://180.213.184.248:7579/detect/"

    def update_params(self, params: dict):
        """更新检测参数"""
        if "sensitivity" in params:
            self.detect_params["sensitivity"] = params["sensitivity"]
        if "text_threshold" in params:
            self.detect_params["text_threshold"] = params["text_threshold"]
        if "model_name" in params:
            self.detect_params["model_name"] = params["model_name"]
        print(f"区域无人 参数已更新: {self.detect_params}")

    def get_params(self):
        """获取当前检测参数"""
        return self.detect_params.copy()

    # 1. 加载图片并编码为 Base64
    def image_to_base64(self, image_path: str) -> str:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    def detect_objects(self, image_base64: str, model_name: str = "swint",
                       sensitivity: float = 0.25, text_threshold: float = 0.2):
        payload = {
            "image_base64": image_base64,
            "text_prompt": "person",
            "model_name": model_name,
            "box_threshold": sensitivity,  # 使用sensitivity作为box_threshold
            "text_threshold": text_threshold,
        }
        response = requests.post(self.GROUNDING_URL, json=payload)
        return response

    def groundingdino_request(self, image_path: str, text_prompt: str):
        image_base64 = self.image_to_base64(image_path)
        response = self.detect_objects(image_base64, self.detect_params["model_name"], 
                                     self.detect_params["sensitivity"], self.detect_params["text_threshold"])

        if response.status_code == 200:
            result = response.json()
            print(result)
            if "error" in result:
                return {"error": result["error"]}

            # 返回检测结果
            return {
                "boxes": np.array(result["boxes_filt"]),
                "labels": [pred for pred in result["pred_phrases"]]
            }
        else:
            return {"error": f"API request failed with status code: {response.status_code}"}

    def groundingdino_request_from_base64(self, image_base64: str, text_prompt: str):
        """直接使用base64编码数据进行检测，避免重复编码"""
        response = self.detect_objects(image_base64, self.detect_params["model_name"], 
                                     self.detect_params["sensitivity"], self.detect_params["text_threshold"])

        if response.status_code == 200:
            result = response.json()
            print(result)
            if "error" in result:
                return {"error": result["error"]}

            # 返回检测结果
            return {
                "boxes": np.array(result["boxes_filt"]),
                "labels": [pred for pred in result["pred_phrases"]]
            }
        else:
            return {"error": f"API request failed with status code: {response.status_code}"}

    def visualize_detection_from_base64(self, image_base64: str, save_path: str, tgt: dict, use_chinese_labels: bool = True):
        """从base64数据生成可视化结果"""
        try:
            # 解码base64图像
            image_data = base64.b64decode(image_base64)
            nparr = np.frombuffer(image_data, np.uint8)
            image_cv = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image_cv is None:
                raise ValueError("无法解码图像数据")
            
            # 转换为PIL图像
            image_pil = Image.fromarray(cv2.cvtColor(image_cv, cv2.COLOR_BGR2RGB))
            
            W, H = image_pil.size
            boxes = tgt["boxes"]
            labels = tgt["labels"]
            assert len(boxes) == len(labels)  # "boxes and labels must have same length"

            draw = ImageDraw.Draw(image_pil)

            # 加载中文字体
            if use_chinese_labels:
                try:
                    font = ImageFont.truetype(self.FONT_PATH, 20)  # 设置字体大小为20
                except Exception as e:
                    print(f"Warning: Could not load font {self.FONT_PATH}, falling back to default font: {e}")
                    font = ImageFont.load_default()
            else:
                font = ImageFont.load_default()

            # draw boxes and masks
            for box, label in zip(boxes, labels):
                # from 0..1 to 0..W, 0..H
                box = box * np.array([W, H, W, H])
                # from xywh to xyxy
                box[:2] -= box[2:] / 2
                box[2:] += box[:2]
                # random color
                color = tuple(np.random.randint(0, 255, size=3).tolist())
                # draw
                x0, y0, x1, y1 = box
                x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)

                draw.rectangle([x0, y0, x1, y1], outline=color, width=6)

                # 获取文本大小
                if hasattr(font, "getbbox"):
                    bbox = draw.textbbox((x0, y0), label, font=font)
                else:
                    w, h = draw.textsize(label, font=font)
                    bbox = (x0, y0, w + x0, y0 + h)

                # 绘制文本背景
                draw.rectangle(bbox, fill=color)
                # 绘制文本
                draw.text((x0, y0), label, fill="white", font=font)
            
            # 保存图像
            image_pil.save(save_path)
            return save_path
            
        except Exception as e:
            print(f"❌ 可视化处理异常: {e}")
            return None

    def visualize_detection(self, image_path: str, save_path: str, tgt: dict, use_chinese_labels: bool = True):
        image_pil = Image.open(image_path).convert("RGB")
        W, H = image_pil.size
        boxes = tgt["boxes"]
        labels = tgt["labels"]
        assert len(boxes) == len(labels)  # "boxes and labels must have same length"

        draw = ImageDraw.Draw(image_pil)

        # 加载中文字体
        if use_chinese_labels:
            try:
                font = ImageFont.truetype(self.FONT_PATH, 20)  # 设置字体大小为20
            except Exception as e:
                print(f"Warning: Could not load font {self.FONT_PATH}, falling back to default font: {e}")
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()

        # draw boxes and masks
        for box, label in zip(boxes, labels):
            # from 0..1 to 0..W, 0..H
            box = box * np.array([W, H, W, H])
            # from xywh to xyxy
            box[:2] -= box[2:] / 2
            box[2:] += box[:2]
            # random color
            color = tuple(np.random.randint(0, 255, size=3).tolist())
            # draw
            x0, y0, x1, y1 = box
            x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)

            draw.rectangle([x0, y0, x1, y1], outline=color, width=6)

            # 获取文本大小
            if hasattr(font, "getbbox"):
                bbox = draw.textbbox((x0, y0), label, font=font)
            else:
                w, h = draw.textsize(label, font=font)
                bbox = (x0, y0, w + x0, y0 + h)

            # 绘制文本背景
            draw.rectangle(bbox, fill=color)
            # 绘制文本
            draw.text((x0, y0), label, fill="white", font=font)
        # 保存图像
        image_pil.save(save_path)

        return save_path


if __name__ == "__main__":
    server = NOPersonDetectServer()

