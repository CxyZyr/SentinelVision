#!/usr/bin/env python3
"""
系统相关API路由
包含系统状态、视频流控制、WebSocket等接口
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, List, Any

# 数据库相关导入
from config.database import get_db
from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    CameraAlgorithmConfig as CameraAlgorithmConfigModel,
    CameraStatus
)

# 业务服务导入
from serve.video.stream_manager import stream_manager

# 创建路由器
router = APIRouter(prefix="/api/system", tags=["system"])

# ====== 系统状态接口 ======

@router.get("/system-status", name="获取系统状态")
async def get_system_status(db: Session = Depends(get_db)):
    """获取系统状态"""
    try:
        # 统计摄像头数量
        total_cameras = db.query(CameraModel).count()
        online_cameras = db.query(CameraModel).filter(CameraModel.status == CameraStatus.ONLINE).count()
        
        # 统计算法数量
        total_algorithms = db.query(AlgorithmModel).count()
        enabled_algorithms = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_status == True).count()
        
        # 获取视频流状态
        stream_status = stream_manager.get_stream_status()
        
        return {
            "success": True,
            "message": "系统状态获取成功",
            "data": {
                "cameras": {
                    "total": total_cameras,
                    "online": online_cameras,
                    "offline": total_cameras - online_cameras
                },
                "algorithms": {
                    "total": total_algorithms,
                    "enabled": enabled_algorithms,
                    "disabled": total_algorithms - enabled_algorithms
                },
                "streams": {
                    "active": stream_status["active_streams"],
                    "camera_ids": stream_status["camera_ids"]
                },
                "websockets": stream_status["websocket_connections"]
            }
        }
    except Exception as e:
        print(f"❌ 获取系统状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取系统状态失败: {str(e)}")

# ====== 视频流控制接口 ======

@router.post("/streams/{camera_id}/start", name="启动摄像头视频流")
async def start_camera_stream_endpoint(camera_id: str, db: Session = Depends(get_db)):
    """启动摄像头视频流"""
    try:
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        if stream_manager.is_stream_active(camera_id):
            return {
                "success": False, 
                "message": f"摄像头 {camera.camera_name} 视频流已在运行",
                "data": {"camera_id": camera_id, "status": "already_running"}
            }
        
        # 启动视频流
        success = await stream_manager.start_camera_stream(camera_id, db)
        
        if success:
            return {
                "success": True,
                "message": f"摄像头 {camera.camera_name} 视频流启动成功",
                "data": {"camera_id": camera_id, "status": "starting"}
            }
        else:
            return {
                "success": False,
                "message": f"摄像头 {camera.camera_name} 视频流启动失败",
                "data": {"camera_id": camera_id, "status": "failed"}
            }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 启动视频流失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动视频流失败: {str(e)}")

@router.post("/streams/{camera_id}/stop", name="停止摄像头视频流")
async def stop_camera_stream_endpoint(camera_id: str, db: Session = Depends(get_db)):
    """停止摄像头视频流"""
    try:
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        if not stream_manager.is_stream_active(camera_id):
            return {
                "success": False,
                "message": f"摄像头 {camera.camera_name} 视频流未在运行",
                "data": {"camera_id": camera_id, "status": "not_running"}
            }
        
        # 停止视频流
        success = await stream_manager.stop_camera_stream(camera_id)
        
        if success:
            return {
                "success": True,
                "message": f"摄像头 {camera.camera_name} 视频流停止成功",
                "data": {"camera_id": camera_id, "status": "stopped"}
            }
        else:
            return {
                "success": False,
                "message": f"摄像头 {camera.camera_name} 视频流停止失败",
                "data": {"camera_id": camera_id, "status": "failed"}
            }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 停止视频流失败: {e}")
        raise HTTPException(status_code=500, detail=f"停止视频流失败: {str(e)}")

@router.post("/streams/start-all", name="批量启动所有视频流")
async def start_all_streams_endpoint(db: Session = Depends(get_db)):
    """启动所有在线摄像头的视频流"""
    try:
        # 查询所有在线摄像头
        online_cameras = db.query(CameraModel).filter(
            CameraModel.status == CameraStatus.ONLINE
        ).all()
        
        if not online_cameras:
            return {
                "success": True,
                "message": "没有在线的摄像头",
                "data": {"started_count": 0, "skipped_count": 0}
            }
        
        started_count = 0
        skipped_count = 0
        
        # 启动所有在线摄像头的视频流
        for camera in online_cameras:
            if stream_manager.is_stream_active(camera.camera_id):
                skipped_count += 1
                print(f"⚠️  摄像头 {camera.camera_name} 视频流已在运行，跳过")
                continue
            
            success = await stream_manager.start_camera_stream(camera.camera_id, db)
            if success:
                started_count += 1
                print(f"✅ 启动摄像头视频流: {camera.camera_name}")
            else:
                print(f"❌ 启动摄像头视频流失败: {camera.camera_name}")
        
        return {
            "success": True,
            "message": f"批量启动完成：启动 {started_count} 个，跳过 {skipped_count} 个",
            "data": {
                "started_count": started_count,
                "skipped_count": skipped_count,
                "total_online": len(online_cameras)
            }
        }
    except Exception as e:
        print(f"❌ 批量启动视频流失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量启动视频流失败: {str(e)}")

@router.post("/streams/stop-all", name="批量停止所有视频流")
async def stop_all_streams_endpoint():
    """停止所有视频流"""
    try:
        stream_status = stream_manager.get_stream_status()
        active_count = stream_status["active_streams"]
        
        if active_count == 0:
            return {
                "success": True,
                "message": "没有运行中的视频流",
                "data": {"stopped_count": 0}
            }
        
        # 停止所有视频流
        await stream_manager.stop_all_streams()
        
        return {
            "success": True,
            "message": f"已停止所有视频流",
            "data": {"stopped_count": active_count}
        }
    except Exception as e:
        print(f"❌ 停止所有视频流失败: {e}")
        raise HTTPException(status_code=500, detail=f"停止所有视频流失败: {str(e)}")

@router.get("/streams-status", name="获取视频流状态")
async def get_streams_status():
    """获取所有视频流状态"""
    try:
        stream_status = stream_manager.get_stream_status()
        
        return {
            "success": True,
            "message": "视频流状态获取成功",
            "data": stream_status
        }
    except Exception as e:
        print(f"❌ 获取视频流状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取视频流状态失败: {str(e)}")

# ====== WebSocket接口 ======
# 注意：WebSocket路由不能使用APIRouter的prefix，需要在主应用中直接注册

# ====== 静态文件接口已移至主应用 ====== 