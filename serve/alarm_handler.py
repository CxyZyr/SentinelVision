#!/usr/bin/env python3
"""
报警处理核心模块
负责算法结果处理、报警生成、文件保存、数据库记录等
"""

import os
import uuid
import asyncio
import datetime
import cv2
import numpy as np
from typing import Dict, List
from dataclasses import dataclass
from sqlalchemy.orm import Session
import pytz

# 数据库相关导入
from config.database import get_db_session
from db_model.vision_platform import AlarmFile as AlarmFileModel

# 定义北京时区
BEIJING_TZ = pytz.timezone('Asia/Shanghai')

@dataclass
class AlgorithmResult:
    """算法检测结果"""
    algorithm_id: str
    result_frame: np.ndarray
    detection_data: dict = None

class AlarmHandler:
    """简化的报警处理器"""
    
    def __init__(self):
        # 算法冷却机制
        self.last_alarm_times: Dict[str, Dict[str, datetime.datetime]] = {}
        
        # 导入并使用存储配置
        from config.storage import storage_config
        self.storage_config = storage_config
        self.images_dir = str(storage_config.images_dir)
        
        print(f"📁 图像目录设置: {self.images_dir}")
    
    def get_beijing_time(self) -> datetime.datetime:
        """获取北京时间"""
        return datetime.datetime.now(BEIJING_TZ)
    
    def generate_alarm_id(self) -> str:
        """生成唯一的报警ID"""
        return str(uuid.uuid4())
    
    async def write_image_async(self, file_path: str, image: np.ndarray):
        """异步写入图像文件，避免阻塞事件循环"""
        import functools
        
        try:
            # 在线程池中执行同步的文件写入操作
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, functools.partial(cv2.imwrite, file_path, image))
            print(f"✅ 图像文件已保存: {file_path}")
        except Exception as e:
            print(f"❌ 异步写入图像失败 {file_path}: {e}")
            raise
    
    def is_in_cooldown(self, camera_id: str, algorithm_id: str, cooldown_seconds: int) -> bool:
        """检查算法是否处于冷却期"""
        if camera_id not in self.last_alarm_times:
            return False
        
        if algorithm_id not in self.last_alarm_times[camera_id]:
            return False
        
        last_alarm_time = self.last_alarm_times[camera_id][algorithm_id]
        current_time = self.get_beijing_time()
        
        time_diff = (current_time - last_alarm_time).total_seconds()
        return time_diff < cooldown_seconds
    
    def update_last_alarm_time(self, camera_id: str, algorithm_id: str):
        """更新最后报警时间"""
        if camera_id not in self.last_alarm_times:
            self.last_alarm_times[camera_id] = {}
        
        self.last_alarm_times[camera_id][algorithm_id] = self.get_beijing_time()
    
    async def save_alarm_to_db(self, alarm_id: str, camera_db_id: int, algorithm_db_id: int,
                              original_path: str, result_path: str, 
                              original_size: int, result_size: int, beijing_time: datetime.datetime):
        """保存报警记录到数据库"""
        try:
            # 获取数据库会话
            db = get_db_session()
            
            # 直接使用北京时间，转换为naive datetime存储（去掉时区信息但保持北京时间的数值）
            beijing_naive = beijing_time.replace(tzinfo=None)
            
            # 创建原图记录 - 使用配置化URL前缀
            original_file = AlarmFileModel(
                alarm_id=alarm_id,
                is_result_image=False,
                file_url=self.storage_config.get_image_url(os.path.basename(original_path)),
                file_path=original_path,
                file_size=original_size,
                file_type="image/jpeg",
                camera_id=camera_db_id,
                algorithm_id=algorithm_db_id,
                create_time=beijing_naive,  # 直接使用北京时间
                update_time=beijing_naive
            )
            
            # 创建结果图记录 - 使用配置化URL前缀
            result_file = AlarmFileModel(
                alarm_id=alarm_id,
                is_result_image=True,
                file_url=self.storage_config.get_image_url(os.path.basename(result_path)),
                file_path=result_path,
                file_size=result_size,
                file_type="image/jpeg",
                camera_id=camera_db_id,
                algorithm_id=algorithm_db_id,
                create_time=beijing_naive,  # 直接使用北京时间
                update_time=beijing_naive
            )
            
            # 保存到数据库
            db.add(original_file)
            db.add(result_file)
            db.commit()
            
            print(f"✅ 报警记录已保存到数据库: {alarm_id} (北京时间: {beijing_time.strftime('%Y-%m-%d %H:%M:%S')})")
            
        except Exception as e:
            print(f"❌ 保存报警记录到数据库失败: {e}")
            if 'db' in locals():
                db.rollback()
            raise
        finally:
            if 'db' in locals():
                db.close()
    
    async def handle_algorithm_results(self, camera_id: str, camera_db_id: int,
                                     original_frame: np.ndarray, results: List, 
                                     algorithms: Dict, camera_algorithm_params: Dict,
                                     websocket_broadcaster):
        """处理算法检测结果，生成报警"""
        try:
            # 使用北京时间
            beijing_timestamp = self.get_beijing_time()
            print(f"🚨 处理报警: {len(results)} 个算法触发 (摄像头: {camera_id[:8]}) - 北京时间: {beijing_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 创建异步任务处理报警，不阻塞主流程
            asyncio.create_task(
                self._process_alarm_batch_async(
                    camera_id, camera_db_id, original_frame, results, beijing_timestamp,
                    algorithms, camera_algorithm_params, websocket_broadcaster
                )
            )
            
            print(f"📡 报警任务已创建，继续视频流处理")
            
        except Exception as e:
            print(f"❌ 报警任务创建异常: {e}")
    
    async def _process_alarm_batch_async(self, camera_id: str, camera_db_id: int,
                                       original_frame: np.ndarray, results: List, 
                                       beijing_timestamp: datetime.datetime, algorithms: Dict,
                                       camera_algorithm_params: Dict, websocket_broadcaster):
        """异步处理报警批次"""
        try:
            for result in results:
                algorithm_id = result.algorithm_id
                processed_frame = result.result_frame
                
                if algorithm_id not in algorithms:
                    continue
                
                algorithm = algorithms[algorithm_id]
                
                # 生成报警ID（原图和结果图共用）
                alarm_id = self.generate_alarm_id()
                
                # 准备文件路径（使用绝对路径）
                original_path = os.path.join(self.images_dir, f"alarm_{alarm_id}_original.jpg")
                result_path = os.path.join(self.images_dir, f"alarm_{alarm_id}_{algorithm_id}_result.jpg")
                
                # 异步写入图像文件
                await self.write_image_async(original_path, original_frame)
                await self.write_image_async(result_path, processed_frame)
                
                # 获取文件大小
                original_size = os.path.getsize(original_path) if os.path.exists(original_path) else 0
                result_size = os.path.getsize(result_path) if os.path.exists(result_path) else 0
                
                # 保存到数据库
                await self.save_alarm_to_db(
                    alarm_id=alarm_id,
                    camera_db_id=camera_db_id,
                    algorithm_db_id=algorithm.id,  # 使用数据库ID
                    original_path=original_path,
                    result_path=result_path,
                    original_size=original_size,
                    result_size=result_size,
                    beijing_time=beijing_timestamp
                )
                
                # 更新最后报警时间（启动冷却期）
                self.update_last_alarm_time(camera_id, algorithm_id)
                
                # 异步广播报警（不等待完成，避免阻塞）
                if websocket_broadcaster:
                    # 为实时WebSocket报警生成完整URL，确保跨端口访问
                    original_filename = f"alarm_{alarm_id}_original.jpg"
                    result_filename = f"alarm_{alarm_id}_{algorithm_id}_result.jpg"
                    
                    alarm_data = {
                        "alarm_id": alarm_id,
                        "camera_id": camera_id,
                        "algorithm_id": algorithm_id,
                        "algorithm_name": algorithm.algorithm_name,
                        "timestamp": beijing_timestamp.isoformat(),  # 使用北京时间
                        "original_url": f"http://localhost:8000{self.storage_config.get_image_url(original_filename)}",
                        "result_url": f"http://localhost:8000{self.storage_config.get_image_url(result_filename)}",
                        "result_image_path": result_filename,
                        "original_image_path": original_filename
                    }
                    asyncio.create_task(websocket_broadcaster.broadcast_alarm(alarm_data))
                
                print(f"✅ {algorithm.algorithm_name} 报警处理完成: {alarm_id}")
            
            print(f"📡 异步报警处理完成: {len(results)} 个报警记录")
            
        except Exception as e:
            print(f"❌ 异步报警处理异常: {e}")


# 全局报警处理器实例
alarm_handler = AlarmHandler() 