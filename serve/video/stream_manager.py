#!/usr/bin/env python3
"""
视频流管理服务
负责摄像头视频流的启动、停止、状态管理
"""

import asyncio
import datetime
from typing import Dict, Callable, Optional
from sqlalchemy.orm import Session

from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    CameraAlgorithmConfig as CameraAlgorithmConfigModel,
    CameraStatus
)
from serve.managers.param_manager import AlgorithmParamManager
from serve.video.stream_processor import StreamProcessor
from serve.algorithms.processor import AlgorithmProcessor
from serve.video.websocket_broadcaster import WebSocketBroadcaster
from serve.alarm_handler import alarm_handler


class StreamManager:
    """视频流管理器"""
    
    def __init__(self):
        self.stream_processor = StreamProcessor()
        self.algorithm_processor = AlgorithmProcessor()
        self.websocket_broadcaster = WebSocketBroadcaster()
        
        # 视频流任务管理
        self.camera_stream_tasks: Dict[str, asyncio.Task] = {}
        
        print("🎥 视频流管理器初始化完成")
    
    async def on_frame_received(self, camera_id: str, encoded_frame: str):
        """视频帧接收回调"""
        # 广播实时视频流
        await self.websocket_broadcaster.broadcast_live_frame(camera_id, encoded_frame)
    
    async def on_algorithm_process(self, camera_id: str, encoded_frame: str, original_frame, db: Session):
        """算法处理回调"""
        # 检查是否应该处理算法
        if not self.algorithm_processor.should_process_algorithms(camera_id):
            return
        
        # 获取摄像头信息
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            return
        
        # 获取摄像头启用的算法配置
        camera_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        if not camera_configs:
            return
        
        # 准备算法和参数数据
        algorithms = {}
        camera_algorithm_params = {camera_id: {}}
        param_manager = AlgorithmParamManager(db)
        
        for config in camera_configs:
            algorithm = config.algorithm
            algorithms[algorithm.algorithm_id] = algorithm
            
            # 获取运行时参数
            runtime_params = param_manager.get_camera_runtime_params(camera_id, algorithm.algorithm_id)
            camera_algorithm_params[camera_id][algorithm.algorithm_id] = runtime_params
        
        # 处理算法
        results = await self.algorithm_processor.process_algorithms_for_camera(
            camera_id, encoded_frame, original_frame, 
            {alg_id: True for alg_id in algorithms.keys()}, algorithms, camera_algorithm_params
        )
        
        # 处理报警结果
        if results:
            await alarm_handler.handle_algorithm_results(
                camera_id, camera.id, original_frame, results, 
                algorithms, camera_algorithm_params, self.websocket_broadcaster
            )
        
        # 更新处理时间
        self.algorithm_processor.update_algorithm_process_time(camera_id)
    
    async def start_camera_stream(self, camera_id: str, db: Session) -> bool:
        """启动摄像头视频流"""
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            return False
        
        if camera_id in self.camera_stream_tasks:
            print(f"⚠️  摄像头 {camera_id[:8]} 视频流已在运行")
            return False
        
        print(f"🎥 启动摄像头视频流: {camera.camera_name} ({camera_id[:8]})")
        
        # 创建视频流处理任务
        try:
            task = asyncio.create_task(
                self.stream_processor.process_camera_stream(
                    camera_id, 
                    camera.rtsp_url,
                    frame_callback=self.on_frame_received,
                    algorithm_callback=lambda cid, ef, of: self.on_algorithm_process(cid, ef, of, db)
                )
            )
            self.camera_stream_tasks[camera_id] = task
            
            # 异步等待任务完成
            asyncio.create_task(self._monitor_camera_stream(camera_id, task, db))
            
            return True
            
        except Exception as e:
            print(f"❌ 摄像头 {camera_id[:8]} 视频流启动失败: {e}")
            return False
    
    async def _monitor_camera_stream(self, camera_id: str, task: asyncio.Task, db: Session):
        """监控摄像头视频流任务"""
        try:
            # 等待任务完成或异常
            status = await task
            
            # 更新摄像头状态
            camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
            if camera:
                camera.status = status
                db.commit()
                
        except Exception as e:
            print(f"❌ 摄像头 {camera_id[:8]} 视频流异常: {e}")
            camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
            if camera:
                camera.status = CameraStatus.OFFLINE
                db.commit()
        finally:
            # 安全清理任务，避免重复删除
            if camera_id in self.camera_stream_tasks:
                try:
                    del self.camera_stream_tasks[camera_id]
                    print(f"🧹 摄像头 {camera_id[:8]} 视频流任务清理完成")
                except KeyError:
                    # 键已被其他地方删除，忽略错误
                    print(f"🧹 摄像头 {camera_id[:8]} 视频流任务已被清理")
    
    async def stop_camera_stream(self, camera_id: str) -> bool:
        """停止摄像头视频流"""
        if camera_id not in self.camera_stream_tasks:
            print(f"⚠️  摄像头 {camera_id[:8]} 视频流未在运行")
            return False
        
        task = self.camera_stream_tasks[camera_id]
        task.cancel()
        
        try:
            await task
        except asyncio.CancelledError:
            pass
        
        # 安全删除，检查键是否仍然存在
        if camera_id in self.camera_stream_tasks:
            del self.camera_stream_tasks[camera_id]
        print(f"🛑 摄像头 {camera_id[:8]} 视频流已停止")
        return True
    
    async def stop_all_streams(self):
        """停止所有视频流"""
        camera_ids = list(self.camera_stream_tasks.keys())
        for camera_id in camera_ids:
            await self.stop_camera_stream(camera_id)
        print(f"🛑 所有视频流已停止 ({len(camera_ids)} 个)")
    
    def get_stream_status(self) -> Dict:
        """获取视频流状态"""
        return {
            "active_streams": len(self.camera_stream_tasks),
            "camera_ids": list(self.camera_stream_tasks.keys()),
            "websocket_connections": {
                "alarm_connections": len(self.websocket_broadcaster.alarm_connections),
                "live_connections": sum(len(conns) for conns in self.websocket_broadcaster.live_connections.values())
            }
        }
    
    def is_stream_active(self, camera_id: str) -> bool:
        """检查指定摄像头的视频流是否活跃"""
        return camera_id in self.camera_stream_tasks


# 全局实例
stream_manager = StreamManager() 