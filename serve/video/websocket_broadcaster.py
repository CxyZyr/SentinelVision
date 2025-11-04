#!/usr/bin/env python3
"""
WebSocket广播模块
负责实时视频流和报警信息的WebSocket传输
"""

import asyncio
import json
import datetime
from typing import List, Dict
from fastapi import WebSocket
from dataclasses import asdict

class WebSocketBroadcaster:
    """WebSocket广播器"""
    
    def __init__(self):
        # 全局WebSocket连接（报警）
        self.alarm_connections: List[WebSocket] = []
        
        # 实时视频流连接（按摄像头分组）
        self.live_connections: Dict[str, List[WebSocket]] = {}
    
    def add_alarm_connection(self, websocket: WebSocket):
        """添加报警WebSocket连接"""
        self.alarm_connections.append(websocket)
    
    def remove_alarm_connection(self, websocket: WebSocket):
        """移除报警WebSocket连接"""
        if websocket in self.alarm_connections:
            self.alarm_connections.remove(websocket)
    
    def add_live_connection(self, camera_id: str, websocket: WebSocket):
        """添加实时视频流WebSocket连接"""
        if camera_id not in self.live_connections:
            self.live_connections[camera_id] = []
        
        self.live_connections[camera_id].append(websocket)
        print(f"📡 摄像头 {camera_id[:8]} 新增实时连接，当前连接数: {len(self.live_connections[camera_id])}")
    
    def remove_live_connection(self, camera_id: str, websocket: WebSocket):
        """移除实时视频流WebSocket连接"""
        if (camera_id in self.live_connections and 
            websocket in self.live_connections[camera_id]):
            self.live_connections[camera_id].remove(websocket)
            print(f"📡 摄像头 {camera_id[:8]} 移除实时连接，当前连接数: {len(self.live_connections[camera_id])}")
            
            # 如果没有连接了，清理空列表
            if not self.live_connections[camera_id]:
                del self.live_connections[camera_id]
    
    async def broadcast_live_frame(self, camera_id: str, frame_base64: str):
        """广播实时视频帧"""
        if camera_id not in self.live_connections:
            return  # 没有连接，跳过广播
        
        connections = self.live_connections[camera_id][:]  # 创建副本避免并发修改
        
        if not connections:
            return
        
        message = {
            "type": "live_frame",
            "data": {
                "camera_id": camera_id,
                "frame": frame_base64,
                "timestamp": datetime.datetime.now().isoformat(),
                "frame_size": len(frame_base64)
            }
        }
        
        # 并发发送给所有连接，使用优化的超时时间
        tasks = []
        for websocket in connections:
            tasks.append(asyncio.create_task(
                self._send_live_message_safe(websocket, message, camera_id)
            ))
        
        # 快速发送，不等待太久（优化：减少等待时间）
        if tasks:
            await asyncio.wait(tasks, timeout=0.01)  # 10ms超时
    
    async def _send_live_message_safe(self, websocket: WebSocket, message: dict, camera_id: str):
        """安全发送实时视频WebSocket消息"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            # 连接断开，从列表中移除
            self.remove_live_connection(camera_id, websocket)
    
    async def broadcast_alarm(self, alarm_data):
        """广播报警信息"""
        print(f"📡 准备广播报警: 连接数 {len(self.alarm_connections)}")
        
        if not self.alarm_connections:
            print("⚠️  没有报警WebSocket连接，跳过广播")
            return
        
        # 如果是dataclass，转换为字典
        if hasattr(alarm_data, '__dataclass_fields__'):
            alarm_dict = asdict(alarm_data)
            # 处理datetime序列化
            if 'timestamp' in alarm_dict:
                alarm_dict['timestamp'] = alarm_dict['timestamp'].isoformat()
        else:
            alarm_dict = alarm_data
        
        message = {
            "type": "alarm_image",
            "data": alarm_dict
        }
        
        print(f"📡 广播报警消息: {alarm_dict.get('algorithm_name', 'Unknown')} - {alarm_dict.get('alarm_id', 'Unknown')}")
        
        connections = self.alarm_connections[:]  # 创建副本避免并发修改
        
        # 并发发送给所有连接
        tasks = []
        for websocket in connections:
            tasks.append(asyncio.create_task(
                self._send_alarm_message_safe(websocket, message)
            ))
        
        # 等待所有发送完成
        if tasks:
            await asyncio.wait(tasks, timeout=0.5)
            print(f"✅ 报警广播完成: {len(tasks)} 个连接")
    
    async def _send_alarm_message_safe(self, websocket: WebSocket, message: dict):
        """安全发送报警WebSocket消息"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            # 连接断开，从列表中移除
            self.remove_alarm_connection(websocket)
    
    def get_connection_stats(self) -> dict:
        """获取连接统计信息"""
        live_stats = {}
        for camera_id, connections in self.live_connections.items():
            live_stats[camera_id] = len(connections)
        
        return {
            "alarm_connections": len(self.alarm_connections),
            "live_connections": live_stats,
            "total_live_connections": sum(len(conns) for conns in self.live_connections.values())
        } 