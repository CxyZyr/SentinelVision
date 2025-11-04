#!/usr/bin/env python3
"""
视频流处理核心模块
负责RTSP连接、帧处理、编码缓存等核心功能
"""

import cv2
import numpy as np
import asyncio
import datetime
import time
import base64
import os
from typing import Dict, Optional, Callable
from dataclasses import dataclass
from enum import Enum

class CameraStatus(str, Enum):
    ONLINE = "在线"
    OFFLINE = "离线"
    EXCEPTION = "异常"

@dataclass
class StreamConfig:
    """流配置"""
    buffer_size: int = 3  # 增加缓冲区大小（原来是1）
    fps: int = 20         # 降低目标帧率以减少网络负载（原来是30）
    open_timeout_ms: int = 15000   # 增加连接超时（原来是10000）
    read_timeout_ms: int = 10000   # 增加读取超时（原来是8000）
    encoding_quality: int = 70     # 提高编码质量（原来是40）
    broadcast_fps: int = 20        # 降低广播帧率以减少网络负载（原来是25）
    max_failures: int = 25         # 进一步增加最大失败次数，减少重连频率
    reconnect_interval: int = 15   # 减少重连间隔，加快恢复速度
    
    # 新增：网络优化参数
    tcp_nodelay: bool = True       # 启用TCP_NODELAY减少延迟
    socket_timeout: int = 30       # Socket超时时间
    max_frame_skip: int = 5        # 最大跳帧数量

class StreamProcessor:
    """视频流处理器"""
    
    def __init__(self, config: StreamConfig = None):
        self.config = config or StreamConfig()
        
        # 帧缓存
        self.frame_cache: Dict[str, np.ndarray] = {}
        self.frame_cache_time: Dict[str, datetime.datetime] = {}
        
        # 编码缓存（共用编码）
        self.encoded_frame_cache: Dict[str, str] = {}
        self.encoded_frame_time: Dict[str, datetime.datetime] = {}
        
        # 广播控制
        self.last_frame_broadcast_time: Dict[str, datetime.datetime] = {}
        self.frame_broadcast_interval = 1.0 / self.config.broadcast_fps
        
        # 设置全局TCP协议和FFmpeg日志级别
        os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'rtsp_transport;tcp'
        os.environ['OPENCV_FFMPEG_LOGLEVEL'] = '-8'  # 抑制FFmpeg错误日志
        
        # 设置FFmpeg以减少H.264解码错误输出
        try:
            import cv2
            cv2.setLogLevel(0)  # 禁用OpenCV日志
        except:
            pass
            
        print(f"🔧 视频流处理器初始化: {self.config.broadcast_fps}fps广播，H.264解码优化已启用")
    
    def test_rtsp_connection(self, rtsp_url: str) -> CameraStatus:
        """测试RTSP连接状态"""
        try:
            # print(f"🔗 测试RTSP连接: {rtsp_url}")
            
            cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
            
            # 优化设置
            cap.set(cv2.CAP_PROP_BUFFERSIZE, self.config.buffer_size)
            cap.set(cv2.CAP_PROP_FPS, self.config.fps)
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, self.config.open_timeout_ms)
            cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, self.config.read_timeout_ms)
            
            if not cap.isOpened():
                # print(f"❌ 无法建立连接")
                cap.release()
                return CameraStatus.OFFLINE
            
            # print(f"✅ 连接建立成功，测试帧读取...")
            
            # 等待连接稳定
            time.sleep(0.5)
            
            # 连续测试3帧
            success_count = 0
            for attempt in range(3):
                ret, frame = cap.read()
                if ret and frame is not None and frame.size > 0:
                    success_count += 1
                    # print(f"📄 第{attempt+1}帧读取成功 (尺寸: {frame.shape})")
                    
                    if success_count >= 2:
                        cap.release()
                        # print(f"✅ TCP连接测试成功")
                        return CameraStatus.ONLINE
                else:
                    # print(f"📄 第{attempt+1}帧读取失败")
                    pass
                
                time.sleep(0.2)
            
            cap.release()
            
            if success_count > 0:
                # print(f"⚠️  部分成功 ({success_count}/3)，标记为异常")
                return CameraStatus.EXCEPTION
            else:
                # print(f"❌ 完全失败")
                return CameraStatus.OFFLINE
                
        except Exception as e:
            # print(f"❌ 连接测试异常: {e}")
            return CameraStatus.OFFLINE
    
    def cv2_to_base64(self, frame: np.ndarray) -> str:
        """将OpenCV图像转换为base64编码，使用优化质量"""
        _, buffer = cv2.imencode('.jpg', frame, [
            cv2.IMWRITE_JPEG_QUALITY, self.config.encoding_quality,
            cv2.IMWRITE_JPEG_OPTIMIZE, 1
        ])
        return base64.b64encode(buffer).decode('utf-8')
    
    def encode_and_cache_frame(self, camera_id: str, frame: np.ndarray) -> str:
        """编码帧并缓存，返回base64编码字符串（一次编码，多处使用）"""
        current_time = datetime.datetime.now()
        
        # 快速压缩编码
        encoded_frame = self.cv2_to_base64(frame)
        
        # 缓存编码结果
        self.encoded_frame_cache[camera_id] = encoded_frame
        self.encoded_frame_time[camera_id] = current_time
        
        return encoded_frame
    
    def is_frame_valid(self, frame: np.ndarray) -> bool:
        """检查帧是否有效，增强H.264解码错误处理"""
        try:
            if frame is None or frame.size == 0:
                return False
            
            # 检查帧尺寸
            if len(frame.shape) != 3 or frame.shape[2] != 3:
                return False
            
            # 检查帧尺寸是否合理
            height, width = frame.shape[:2]
            if height < 100 or width < 100 or height > 4096 or width > 4096:
                return False
            
            # 检查是否为全黑帧
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if cv2.countNonZero(gray) == 0:
                return False
            
            # 检查帧的数据完整性
            if np.any(np.isnan(frame)) or np.any(np.isinf(frame)):
                return False
            
            return True
            
        except Exception as e:
            # 捕获任何转换或处理异常
            # print(f"⚠️  帧验证异常: {e}")
            return False
    
    def should_broadcast_frame(self, camera_id: str) -> bool:
        """检查是否应该广播帧"""
        current_time = datetime.datetime.now()
        
        if camera_id not in self.last_frame_broadcast_time:
            return True
        
        time_since_last_broadcast = (current_time - self.last_frame_broadcast_time[camera_id]).total_seconds()
        return time_since_last_broadcast >= self.frame_broadcast_interval
    
    def update_broadcast_time(self, camera_id: str):
        """更新广播时间"""
        self.last_frame_broadcast_time[camera_id] = datetime.datetime.now()
    
    def cache_frame(self, camera_id: str, frame: np.ndarray):
        """缓存帧数据"""
        current_time = datetime.datetime.now()
        self.frame_cache[camera_id] = frame.copy()
        self.frame_cache_time[camera_id] = current_time
    
    def get_cached_frame(self, camera_id: str) -> Optional[np.ndarray]:
        """获取缓存的帧"""
        return self.frame_cache.get(camera_id)
    
    def get_encoded_frame(self, camera_id: str) -> Optional[str]:
        """获取编码缓存的帧"""
        return self.encoded_frame_cache.get(camera_id)
    
    def create_rtsp_capture(self, rtsp_url: str) -> cv2.VideoCapture:
        """创建优化的RTSP视频捕获对象 - 强制TCP协议"""
        try:
            # print(f"🔗 创建RTSP连接: {rtsp_url}")
            
            # 确保全局环境变量设置TCP协议
            os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'rtsp_transport;tcp|buffer_size;1048576|max_delay;1000000'
            # print(f"🔧 强制TCP协议: {os.environ.get('OPENCV_FFMPEG_CAPTURE_OPTIONS')}")
            
            # 使用FFmpeg后端，强制TCP协议
            cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
            
            # 基础设置 - 优化TCP连接
            cap.set(cv2.CAP_PROP_BUFFERSIZE, self.config.buffer_size)
            cap.set(cv2.CAP_PROP_FPS, self.config.fps)
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, self.config.open_timeout_ms)
            cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, self.config.read_timeout_ms)
            
            # 网络优化设置 - 针对TCP优化
            if hasattr(cv2, 'CAP_PROP_FOURCC'):
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('H', '2', '6', '4'))
            
            # 缓冲区优化 - 防止TCP丢帧
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            
            # TCP专用优化设置
            try:
                # 设置更大的接收缓冲区
                cap.set(cv2.CAP_PROP_BUFFERSIZE, max(3, self.config.buffer_size))
                
                # 设置码率限制（如果支持）
                if hasattr(cv2, 'CAP_PROP_BITRATE'):
                    cap.set(cv2.CAP_PROP_BITRATE, 2000000)  # 2Mbps
                    
                # 设置解码线程数（如果支持）
                if hasattr(cv2, 'CAP_PROP_BACKEND'):
                    cap.set(cv2.CAP_PROP_BACKEND, cv2.CAP_FFMPEG)
                
                # TCP特定设置
                if hasattr(cv2, 'CAP_PROP_FORMAT'):
                    cap.set(cv2.CAP_PROP_FORMAT, cv2.CAP_PROP_FORMAT)
                    
            except Exception as e:
                # print(f"⚠️  高级TCP设置失败（非关键）: {e}")
                pass
            
            # print(f"✅ RTSP TCP连接配置完成")
            return cap
            
        except Exception as e:
            print(f"❌ RTSP连接创建失败: {e}")
            raise
    
    async def process_camera_stream(self, camera_id: str, rtsp_url: str, 
                                  frame_callback: Callable = None,
                                  algorithm_callback: Callable = None):
        """处理摄像头视频流的主要方法"""
        cap = None
        
        try:
            print(f"🎥 摄像头 {camera_id[:8]} 建立TCP连接: {rtsp_url}")
            
            cap = self.create_rtsp_capture(rtsp_url)
            
            if not cap.isOpened():
                print(f"❌ 摄像头 {camera_id[:8]} 无法建立连接")
                return CameraStatus.OFFLINE
            
            # 验证连接
            time.sleep(0.5)
            ret, frame = cap.read()
            if not ret or not self.is_frame_valid(frame):
                print(f"❌ 摄像头 {camera_id[:8]} 无法读取帧")
                cap.release()
                return CameraStatus.OFFLINE
                
            print(f"✅ 摄像头 {camera_id[:8]} TCP连接成功，开始处理视频流")
            
        except Exception as e:
            print(f"❌ 摄像头 {camera_id[:8]} 连接异常: {e}")
            return CameraStatus.OFFLINE
        
        if not cap or not cap.isOpened():
            print(f"摄像头 {camera_id[:8]} 所有连接方式都失败")
            return CameraStatus.OFFLINE
        
        consecutive_failures = 0
        
        print(f"✅ 摄像头 {camera_id[:8]} 开始处理TCP视频流")
        
        while True:  # 这里需要外部控制循环
            try:
                ret, frame = cap.read()
                
                # 检查帧的有效性
                if not ret or not self.is_frame_valid(frame):
                    consecutive_failures += 1
                    
                    # 对于H.264解码错误，先尝试跳过几帧
                    if consecutive_failures < 5:
                        # 跳过损坏的帧，继续读取
                        await asyncio.sleep(0.1)
                        continue
                    
                    if consecutive_failures >= self.config.max_failures:
                        print(f"摄像头 {camera_id[:8]} 连续失败 {consecutive_failures} 次，尝试重连...")
                        cap.release()
                        await asyncio.sleep(5)
                        
                        # 重连
                        try:
                            print(f"🔄 摄像头 {camera_id[:8]} TCP重连中...")
                            new_cap = self.create_rtsp_capture(rtsp_url)
                            
                            if new_cap.isOpened():
                                time.sleep(0.5)
                                ret, frame = new_cap.read()
                                if ret and self.is_frame_valid(frame):
                                    cap = new_cap
                                    consecutive_failures = 0
                                    print(f"✅ 摄像头 {camera_id[:8]} TCP重连成功")
                                else:
                                    new_cap.release()
                                    print(f"❌ 摄像头 {camera_id[:8]} 重连失败，无法读取帧")
                                    await asyncio.sleep(self.config.reconnect_interval)
                                    continue
                            else:
                                new_cap.release()
                                print(f"❌ 摄像头 {camera_id[:8]} 重连失败，无法建立连接")
                                await asyncio.sleep(self.config.reconnect_interval)
                                continue
                                
                        except Exception as e:
                            print(f"❌ 摄像头 {camera_id[:8]} 重连异常: {e}")
                            await asyncio.sleep(self.config.reconnect_interval)
                            continue
                    else:
                        await asyncio.sleep(0.5)
                        continue
                        
            except Exception as e:
                # 捕获读取帧时的任何异常（包括H.264解码错误）
                consecutive_failures += 1
                print(f"⚠️  摄像头 {camera_id[:8]} 帧读取异常: {e}")
                
                if consecutive_failures >= self.config.max_failures:
                    print(f"❌ 摄像头 {camera_id[:8]} 异常过多，尝试重连...")
                    cap.release()
                    await asyncio.sleep(5)
                    
                    # 重建连接
                    try:
                        cap = self.create_rtsp_capture(rtsp_url)
                        if cap.isOpened():
                            consecutive_failures = 0
                            print(f"✅ 摄像头 {camera_id[:8]} 异常恢复重连成功")
                        else:
                            await asyncio.sleep(self.config.reconnect_interval)
                            continue
                    except Exception as reconnect_e:
                        print(f"❌ 摄像头 {camera_id[:8]} 异常恢复失败: {reconnect_e}")
                        await asyncio.sleep(self.config.reconnect_interval)
                        continue
                else:
                    # 短暂等待后继续尝试
                    await asyncio.sleep(0.2)
                    continue
            
            # 帧有效，继续处理
            consecutive_failures = 0
            
            # 1. 立即缓存最新帧
            self.cache_frame(camera_id, frame)
            
            # 2. 编码帧并缓存（一次编码，多处使用）
            encoded_frame = self.encode_and_cache_frame(camera_id, frame)
            
            # 3. 检查是否需要广播
            if self.should_broadcast_frame(camera_id):
                if frame_callback:
                    # 异步广播实时帧
                    asyncio.create_task(frame_callback(camera_id, encoded_frame))
                self.update_broadcast_time(camera_id)
            
            # 4. 算法处理回调
            if algorithm_callback:
                asyncio.create_task(algorithm_callback(camera_id, encoded_frame, frame))
            
            # 控制读取频率（约30fps）
            await asyncio.sleep(0.033)
        
        if cap:
            cap.release()
        
        return CameraStatus.OFFLINE 