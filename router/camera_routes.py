#!/usr/bin/env python3
"""
摄像头相关API路由
"""

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
from sqlalchemy.orm import Session
import cv2
import numpy as np
import asyncio
import uuid
import datetime
import time
import os
from dataclasses import dataclass, asdict
from enum import Enum

# 数据库相关导入
from config.database import get_db
from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    AlgorithmParamDefinition,
    AlgorithmParamValue,
    CameraAlgorithmConfig as CameraAlgorithmConfigModel,
    AlarmFile as AlarmFileModel,
    CameraStatus as CameraStatusEnum
)

# 参数管理器
from serve.managers.param_manager import AlgorithmParamManager

# 创建路由器
router = APIRouter(prefix="/api/cameras", tags=["cameras"])

# ====== 数据模型 ======

class CameraStatus(str, Enum):
    ONLINE = "在线"
    OFFLINE = "离线" 
    EXCEPTION = "异常"

@dataclass
class Camera:
    id: str
    name: str
    description: Optional[str]
    rtsp_url: str
    status: CameraStatus
    created_at: datetime.datetime
    algorithms: Dict[str, bool] = None  # 算法ID -> 是否启用

    def __post_init__(self):
        if self.algorithms is None:
            self.algorithms = {}

@dataclass
class Algorithm:
    id: str
    name: str
    description: Optional[str]
    version: str
    file_path: str
    created_at: datetime.datetime
    default_params: Dict[str, Any] = None

    def __post_init__(self):
        if self.default_params is None:
            self.default_params = {
                "sensitivity": 0.5,
                "schedule": {
                    "monday": {"start": "00:00", "end": "24:00"},
                    "tuesday": {"start": "00:00", "end": "24:00"},
                    "wednesday": {"start": "00:00", "end": "24:00"},
                    "thursday": {"start": "00:00", "end": "24:00"},
                    "friday": {"start": "00:00", "end": "24:00"},
                    "saturday": {"start": "00:00", "end": "24:00"},
                    "sunday": {"start": "00:00", "end": "24:00"}
                },
                "cooldown_time": 30,  # 秒
                "save_original": True
            }

# 请求模型
class AddCameraRequest(BaseModel):
    name: str
    description: Optional[str] = None
    rtsp_url: str

class UpdateCameraRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    rtsp_url: Optional[str] = None

class TestConnectionRequest(BaseModel):
    camera_id: str

# 算法相关请求模型
class AlgorithmToggleRequest(BaseModel):
    camera_id: str
    algorithm_id: str
    enabled: bool

class CameraAlgorithmParamsRequest(BaseModel):
    camera_id: str
    algorithm_id: str
    params: Dict[str, Any]

# ====== 全局数据存储 (这里应该从主应用中注入) ======
# 注意：在实际使用中，这些应该通过依赖注入获取
cameras: Dict[str, Camera] = {}
algorithms: Dict[str, Algorithm] = {}
camera_algorithm_params: Dict[str, Dict[str, Dict[str, Any]]] = {}

# 视频流处理任务存储
# 视频流任务管理已移至stream_manager

# ====== 导入视频流管理器 ======
from serve.video.stream_manager import stream_manager

# ====== 辅助函数 ======

def generate_id() -> str:
    """生成唯一ID"""
    return str(uuid.uuid4())

def test_rtsp_connection(rtsp_url: str) -> CameraStatus:
    """测试RTSP连接状态 - 使用经过验证的TCP连接方法"""
    
    try:
        # print(f"🔗 测试RTSP连接: {rtsp_url}")
        
        # 使用FFmpeg后端和TCP协议 (已通过全局环境变量设置)
        cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
        
        # 优化设置
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 最小缓冲区
        cap.set(cv2.CAP_PROP_FPS, 25)        # 适中帧率
        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 8000)   # 8秒连接超时
        cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)   # 5秒读取超时
        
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
                
                # 如果成功读取到2帧，认为连接稳定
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

# ====== 依赖注入函数 ======

def get_cameras():
    """获取摄像头存储 - 依赖注入"""
    return cameras

def get_algorithms():
    """获取算法存储 - 依赖注入"""
    return algorithms

def get_camera_algorithm_params():
    """获取摄像头算法参数存储 - 依赖注入"""
    return camera_algorithm_params

# ====== 路由处理函数 ======

@router.post("/add-camera", name="添加摄像头")
async def add_camera(
    request: AddCameraRequest,
    db: Session = Depends(get_db)
):
    """添加视频流接口"""
    try:
        # 验证RTSP URL
        if not request.rtsp_url or not request.rtsp_url.startswith('rtsp://'):
            raise HTTPException(status_code=400, detail="无效的RTSP地址")
        
        # 检查名称是否重复
        existing_camera = db.query(CameraModel).filter(CameraModel.camera_name == request.name).first()
        if existing_camera:
            raise HTTPException(status_code=400, detail="摄像头名称已存在")
        
        # 测试RTSP连接
        print(f"🔗 测试新摄像头连接: {request.name} - {request.rtsp_url}")
        rtsp_status = test_rtsp_connection(request.rtsp_url)
        
        # 映射状态
        if rtsp_status == CameraStatus.ONLINE:
            db_status = CameraStatusEnum.ONLINE
        elif rtsp_status == CameraStatus.EXCEPTION:
            db_status = CameraStatusEnum.ERROR
        else:
            db_status = CameraStatusEnum.OFFLINE
        
        # 生成唯一的摄像头ID
        camera_id = generate_id()
        
        # 创建摄像头记录
        new_camera = CameraModel(
            camera_id=camera_id,
            camera_name=request.name,
            camera_description=request.description,
            rtsp_url=request.rtsp_url,
            status=db_status
        )
        
        # 保存摄像头到数据库
        db.add(new_camera)
        db.flush()  # 获取ID但不提交
        
        # 获取所有可用算法
        all_algorithms = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_status == True).all()
        
        # 初始化参数管理器
        param_manager = AlgorithmParamManager(db)
        
        # 为该摄像头配置所有可用算法（默认禁用）
        for algorithm in all_algorithms:
            # 创建摄像头算法配置
            camera_algorithm_config = CameraAlgorithmConfigModel(
                camera_id=new_camera.id,
                algorithm_id=algorithm.id,
                is_enabled=False  # 默认禁用
            )
            db.add(camera_algorithm_config)
            db.flush()  # 获取配置ID
            
            # 为该摄像头的算法创建运行时参数（使用original默认参数）
            original_params = param_manager.get_algorithm_params(algorithm.algorithm_id, "original")
            if original_params:
                # 将original参数写入runtime参数
                param_manager.update_camera_runtime_params(
                    new_camera.camera_id, 
                    algorithm.algorithm_id, 
                    original_params
                )
        
        # 提交所有更改
        db.commit()
        
        # 如果连接成功，启动视频流处理
        if rtsp_status == CameraStatus.ONLINE:
            print(f"🎥 启动摄像头 {camera_id[:8]} 的视频流处理...")
            # 启动视频流
            asyncio.create_task(stream_manager.start_camera_stream(camera_id, db))
        
        print(f"✅ 摄像头添加成功: {request.name} ({camera_id[:8]}...)")
        
        return {
            "success": True,
            "message": "摄像头添加成功",
            "data": {
                "camera_id": camera_id,
                "status": rtsp_status.value,
                "name": request.name,
                "rtsp_url": request.rtsp_url,
                "algorithms_configured": len(all_algorithms)
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 添加摄像头失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加摄像头失败: {str(e)}")

@router.delete("/{camera_id}", name="删除摄像头")
async def delete_camera(
    camera_id: str,
    db: Session = Depends(get_db)
):
    """删除摄像头接口"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        camera_name = camera.camera_name
        
        # 检查是否有启用的算法配置
        enabled_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        if enabled_configs:
            enabled_algorithms = []
            for config in enabled_configs:
                algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == config.algorithm_id).first()
                if algorithm:
                    enabled_algorithms.append(algorithm.algorithm_name)
            
            raise HTTPException(
                status_code=400, 
                detail=f"无法删除摄像头，请先关闭以下算法配置: {', '.join(enabled_algorithms)}"
            )
        
        # 停止视频流处理
        asyncio.create_task(stream_manager.stop_camera_stream(camera_id))
        
        # 删除摄像头（级联删除会自动删除相关配置和报警文件）
        db.delete(camera)
        db.commit()
        
        print(f"🗑️  摄像头删除成功: {camera_name} ({camera_id[:8]}...)")
        
        return {
            "success": True,
            "message": f"摄像头删除成功: {camera_name}",
            "data": {
                "camera_id": camera_id,
                "camera_name": camera_name
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 删除摄像头失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除摄像头失败: {str(e)}")

@router.get("/list-cameras", name="获取摄像头列表")
async def get_cameras_list(
    # 分页参数
    limit: int = Query(100, description="返回数量限制"),
    offset: int = Query(0, description="偏移量"),
    
    db: Session = Depends(get_db)
):
    """获取摄像头列表 - 支持分页"""
    try:
        # 构建查询
        query = db.query(CameraModel)
        
        # 获取总数
        total_count = query.count()
        
        # 应用分页并获取结果
        cameras = query.offset(offset).limit(limit).all()
        
        cameras_list = []
        for camera in cameras:
            # 查询该摄像头启用的算法数量
            enabled_algorithms_count = db.query(CameraAlgorithmConfigModel).filter(
                CameraAlgorithmConfigModel.camera_id == camera.id,
                CameraAlgorithmConfigModel.is_enabled == True
            ).count()
            
            camera_dict = {
                "id": camera.camera_id,
                "name": camera.camera_name,
                "description": camera.camera_description,
                "rtsp_url": camera.rtsp_url,
                "status": camera.status.value,
                "created_at": camera.create_time.isoformat() if camera.create_time else None,
                "updated_at": camera.update_time.isoformat() if camera.update_time else None,
                "algorithms_count": enabled_algorithms_count
            }
            cameras_list.append(camera_dict)
        
        print(f"📋 获取摄像头列表: 总计 {total_count}, 返回 {len(cameras_list)} 个")
        
        return {
            "success": True,
            "message": f"获取到 {len(cameras_list)} 个摄像头",
            "data": cameras_list,
            "pagination": {
                "total": total_count,
                "returned": len(cameras_list),
                "offset": offset,
                "limit": limit,
                "has_more": offset + len(cameras_list) < total_count
            }
        }
    except Exception as e:
        print(f"❌ 获取摄像头列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取摄像头列表失败: {str(e)}")

@router.get("/{camera_id}", name="获取摄像头详情")
async def get_camera_detail(
    camera_id: str,
    db: Session = Depends(get_db)
):
    """获取摄像头详细信息"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查询算法配置信息
        algorithm_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id
        ).all()
        
        # 统计启用的算法
        enabled_algorithms_count = sum(1 for config in algorithm_configs if config.is_enabled)
        
        # 获取算法详细信息
        algorithms_info = []
        for config in algorithm_configs:
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == config.algorithm_id).first()
            if algorithm:
                algorithms_info.append({
                    "algorithm_id": algorithm.algorithm_id,
                    "algorithm_name": algorithm.algorithm_name,
                    "enabled": config.is_enabled
                })
        
        camera_dict = {
            "id": camera.camera_id,
            "name": camera.camera_name,
            "description": camera.camera_description,
            "rtsp_url": camera.rtsp_url,
            "status": camera.status.value,
            "created_at": camera.create_time.isoformat() if camera.create_time else None,
            "updated_at": camera.update_time.isoformat() if camera.update_time else None,
            "algorithms_count": enabled_algorithms_count,
            "algorithms": algorithms_info
        }
        
        print(f"📋 获取摄像头详情: {camera.camera_name}")
        
        return {
            "success": True,
            "message": f"获取摄像头详情成功: {camera.camera_name}",
            "data": camera_dict
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取摄像头详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取摄像头详情失败: {str(e)}")

@router.put("/{camera_id}", name="更新摄像头信息")
async def update_camera(
    camera_id: str,
    request: UpdateCameraRequest,
    db: Session = Depends(get_db)
):
    """更新摄像头信息"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 更新字段
        updated_fields = []
        if request.name is not None:
            # 检查名称是否重复
            existing_camera = db.query(CameraModel).filter(
                CameraModel.camera_name == request.name,
                CameraModel.camera_id != camera_id
            ).first()
            if existing_camera:
                raise HTTPException(status_code=400, detail="摄像头名称已存在")
            
            camera.camera_name = request.name
            updated_fields.append("name")
        
        if request.description is not None:
            camera.camera_description = request.description
            updated_fields.append("description")
        
        if request.rtsp_url is not None:
            if not request.rtsp_url.startswith('rtsp://'):
                raise HTTPException(status_code=400, detail="无效的RTSP地址")
            
            camera.rtsp_url = request.rtsp_url
            updated_fields.append("rtsp_url")
            
            # 重新测试连接
            rtsp_status = test_rtsp_connection(request.rtsp_url)
            if rtsp_status == CameraStatus.ONLINE:
                camera.status = CameraStatusEnum.ONLINE
            elif rtsp_status == CameraStatus.EXCEPTION:
                camera.status = CameraStatusEnum.ERROR
            else:
                camera.status = CameraStatusEnum.OFFLINE
            updated_fields.append("status")
        
        db.commit()
        
        print(f"✏️  摄像头更新成功: {camera.camera_name} - 更新字段: {', '.join(updated_fields)}")
        
        return {
            "success": True,
            "message": f"摄像头更新成功: {camera.camera_name}",
            "data": {
                "camera_id": camera_id,
                "updated_fields": updated_fields,
                "name": camera.camera_name,
                "description": camera.camera_description,
                "rtsp_url": camera.rtsp_url,
                "status": camera.status.value
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 更新摄像头失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新摄像头失败: {str(e)}")

@router.get("/{camera_id}/algorithms", name="获取摄像头算法配置")
async def get_camera_algorithms(
    camera_id: str,
    db: Session = Depends(get_db)
):
    """获取摄像头配置的算法列表"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 获取该摄像头的所有算法配置
        camera_algorithm_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id
        ).all()
        
        camera_algorithms = []
        for config in camera_algorithm_configs:
            # 获取算法信息
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == config.algorithm_id).first()
            if algorithm:
                camera_algorithms.append({
                    "algorithm_id": algorithm.algorithm_id,
                    "algorithm_name": algorithm.algorithm_name,
                    "is_enabled": config.is_enabled,
                    "config_name": config.config_name,
                    "config_description": config.config_description
                })
        
        return {
            "success": True,
            "data": camera_algorithms
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取摄像头算法列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取摄像头算法列表失败: {str(e)}")

@router.post("/test-connection", name="测试摄像头连接")
async def test_camera_connection(
    request: TestConnectionRequest,
    db: Session = Depends(get_db)
):
    """测试摄像头连接"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == request.camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        print(f"🔗 测试摄像头连接: {camera.camera_name}")
        
        # 测试连接
        rtsp_status = test_rtsp_connection(camera.rtsp_url)
        
        # 映射状态并更新数据库
        if rtsp_status == CameraStatus.ONLINE:
            camera.status = CameraStatusEnum.ONLINE
            db_status_text = "在线"
        elif rtsp_status == CameraStatus.EXCEPTION:
            camera.status = CameraStatusEnum.ERROR
            db_status_text = "异常"
        else:
            camera.status = CameraStatusEnum.OFFLINE
            db_status_text = "离线"
        
        # 提交状态更新
        db.commit()
        
        return {
            "success": True,
            "message": f"摄像头 {camera.camera_name} 连接测试完成",
            "data": {
                "camera_id": request.camera_id,
                "camera_name": camera.camera_name,
                "rtsp_url": camera.rtsp_url,
                "status": db_status_text,
                "test_time": datetime.datetime.now().isoformat()
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 测试摄像头连接失败: {e}")
        raise HTTPException(status_code=500, detail=f"测试摄像头连接失败: {str(e)}")

@router.post("/batch-test", name="批量测试摄像头连接")
async def batch_test_cameras(db: Session = Depends(get_db)):
    """批量测试所有摄像头连接"""
    try:
        # 查询所有摄像头
        cameras = db.query(CameraModel).all()
        
        if not cameras:
            return {
                "success": True,
                "message": "没有摄像头需要测试",
                "data": {"results": [], "total": 0, "online": 0, "offline": 0}
            }
        
        print(f"🔗 开始批量测试 {len(cameras)} 个摄像头连接...")
        
        # 创建异步任务列表
        tasks = []
        for camera in cameras:
            task = test_single_camera_async_db(camera)
            tasks.append(task)
        
        # 并发执行所有测试
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果并更新数据库
        test_results = []
        success_count = 0
        
        for i, camera in enumerate(cameras):
            result = results[i]
            if isinstance(result, Exception):
                test_result = {
                    "camera_id": camera.camera_id,
                    "camera_name": camera.camera_name,
                    "status": "异常",
                    "error": str(result)
                }
            else:
                test_result = result
                # 更新数据库中的摄像头状态
                try:
                    rtsp_status = CameraStatus(result["rtsp_status"])
                    if rtsp_status == CameraStatus.ONLINE:
                        camera.status = CameraStatusEnum.ONLINE
                        if result["status"] == "在线":
                            success_count += 1
                    elif rtsp_status == CameraStatus.EXCEPTION:
                        camera.status = CameraStatusEnum.ERROR
                    else:
                        camera.status = CameraStatusEnum.OFFLINE
                except Exception as e:
                    print(f"⚠️ 更新摄像头 {camera.camera_name} 状态失败: {e}")
            
            test_results.append(test_result)
        
        # 提交所有状态更新
        try:
            db.commit()
        except Exception as e:
            print(f"⚠️ 批量更新摄像头状态失败: {e}")
            db.rollback()
        
        print(f"✅ 批量测试完成: {success_count}/{len(cameras)} 个摄像头在线")
        
        return {
            "success": True,
            "message": f"批量测试完成: {success_count}/{len(cameras)} 个摄像头在线",
            "data": {
                "total": len(cameras),
                "online": success_count,
                "offline": len(cameras) - success_count,
                "results": test_results
            }
        }
    except Exception as e:
        print(f"❌ 批量测试摄像头失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量测试摄像头失败: {str(e)}")

async def test_single_camera_async_db(camera: CameraModel) -> dict:
    """异步测试单个摄像头连接 - 数据库版本"""
    try:
        # 在线程池中执行阻塞的连接测试
        loop = asyncio.get_event_loop()
        rtsp_status = await loop.run_in_executor(None, test_rtsp_connection, camera.rtsp_url)
        
        # 映射状态文本
        if rtsp_status == CameraStatus.ONLINE:
            status_text = "在线"
        elif rtsp_status == CameraStatus.EXCEPTION:
            status_text = "异常"
        else:
            status_text = "离线"
        
        return {
            "camera_id": camera.camera_id,
            "camera_name": camera.camera_name,
            "rtsp_url": camera.rtsp_url,
            "status": status_text,
            "rtsp_status": rtsp_status.value,  # 用于状态更新
            "test_time": datetime.datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "camera_id": camera.camera_id,
            "camera_name": camera.camera_name,
            "rtsp_url": camera.rtsp_url,
            "status": "异常",
            "rtsp_status": "异常",
            "error": str(e),
            "test_time": datetime.datetime.now().isoformat()
        }

async def test_single_camera_async(camera: Camera) -> dict:
    """异步测试单个摄像头连接 - 保留原版本用于兼容性"""
    try:
        # 在线程池中执行阻塞的连接测试
        loop = asyncio.get_event_loop()
        status = await loop.run_in_executor(None, test_rtsp_connection, camera.rtsp_url)
        
        return {
            "camera_id": camera.id,
            "camera_name": camera.name,
            "rtsp_url": camera.rtsp_url,
            "status": status.value,
            "test_time": datetime.datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "camera_id": camera.id,
            "camera_name": camera.name,
            "rtsp_url": camera.rtsp_url,
            "status": "异常",
            "error": str(e),
            "test_time": datetime.datetime.now().isoformat()
        }

@router.post("/{camera_id}/algorithms/toggle", name="切换摄像头算法开关")
async def toggle_camera_algorithm(
    camera_id: str,
    request: AlgorithmToggleRequest,
    db: Session = Depends(get_db)
):
    """启用/禁用摄像头算法"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == request.algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 查找摄像头算法配置
        camera_algorithm_config = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id
        ).first()
        
        if not camera_algorithm_config:
            raise HTTPException(status_code=404, detail="摄像头算法配置不存在")
        
        # 更新算法启用状态
        camera_algorithm_config.is_enabled = request.enabled
        db.commit()
        
        action = "启用" if request.enabled else "禁用"
        print(f"✅ 摄像头 {camera.camera_name} {action}算法: {algorithm.algorithm_name}")
        
        return {
            "success": True,
            "message": f"成功{action}算法: {algorithm.algorithm_name}",
            "data": {
                "camera_id": camera_id,
                "algorithm_id": request.algorithm_id,
                "enabled": request.enabled,
                "algorithm_name": algorithm.algorithm_name
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 配置摄像头算法失败: {e}")
        raise HTTPException(status_code=500, detail=f"配置摄像头算法失败: {str(e)}")

@router.get("/{camera_id}/algorithms/{algorithm_id}/params", name="获取摄像头算法参数")
async def get_camera_algorithm_params(
    camera_id: str,
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """获取摄像头算法运行参数"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 查找摄像头算法配置
        camera_algorithm_config = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id
        ).first()
        
        if not camera_algorithm_config:
            raise HTTPException(status_code=404, detail="摄像头算法配置不存在")
        
        # 使用参数管理器获取参数
        param_manager = AlgorithmParamManager(db)
        
        # 获取默认参数
        default_params = param_manager.get_algorithm_params(algorithm_id, "default")
        
        # 获取运行时参数（摄像头级别）
        runtime_params = param_manager.get_camera_runtime_params(camera_id, algorithm_id)
        
        # 检查是否使用默认参数
        is_using_default = runtime_params == default_params
        
        return {
            "success": True,
            "data": {
                "camera_id": camera_id,
                "camera_name": camera.camera_name,
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "runtime_params": runtime_params,
                "default_params": default_params,
                "is_using_default": is_using_default,
                "enabled": camera_algorithm_config.is_enabled
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取摄像头算法参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取摄像头算法参数失败: {str(e)}")

@router.post("/{camera_id}/algorithms/{algorithm_id}/params", name="更新摄像头算法参数")
async def update_camera_algorithm_params(
    camera_id: str,
    algorithm_id: str,
    request: CameraAlgorithmParamsRequest,
    db: Session = Depends(get_db)
):
    """修改摄像头算法运行参数接口"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 查找摄像头算法配置
        camera_algorithm_config = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id
        ).first()
        
        if not camera_algorithm_config:
            raise HTTPException(status_code=404, detail="摄像头算法配置不存在")
        
        # 使用参数管理器更新运行时参数
        param_manager = AlgorithmParamManager(db)
        
        # 获取旧参数（用于返回）
        old_params = param_manager.get_camera_runtime_params(camera_id, algorithm_id)
        
        # 更新运行时参数
        param_manager.update_camera_runtime_params(camera_id, algorithm_id, request.params)
        
        # 获取更新后的参数
        new_params = param_manager.get_camera_runtime_params(camera_id, algorithm_id)
        db.commit()
        
        updated_keys = list(request.params.keys())
        print(f"⚙️  算法运行参数更新: {camera.camera_name} - {algorithm.algorithm_name} - 更新字段: {', '.join(updated_keys)}")
        
        return {
            "success": True,
            "message": f"{camera.camera_name} 的 {algorithm.algorithm_name} 运行参数更新成功",
            "data": {
                "camera_id": camera_id,
                "camera_name": camera.camera_name,
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "old_params": old_params,
                "new_params": new_params,
                "updated_keys": updated_keys
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 更新摄像头算法参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新摄像头算法参数失败: {str(e)}")

@router.get("/{camera_id}/algorithms/{algorithm_id}/params/default", name="获取摄像头算法默认参数")
async def get_camera_algorithm_default_params(
    camera_id: str,
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """获取摄像头算法默认参数"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器获取默认参数
        param_manager = AlgorithmParamManager(db)
        default_params = param_manager.get_algorithm_params(algorithm_id, "default")
        
        return {
            "success": True,
            "data": {
                "camera_id": camera_id,
                "camera_name": camera.camera_name,
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "default_params": default_params
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取算法默认参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取算法默认参数失败: {str(e)}")

@router.post("/{camera_id}/algorithms/disable-all", name="关闭摄像头所有算法")
async def disable_all_camera_algorithms(
    camera_id: str,
    db: Session = Depends(get_db)
):
    """一键关闭摄像头的所有算法"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找所有启用的算法配置
        enabled_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        if not enabled_configs:
            return {
                "success": True,
                "message": f"摄像头 {camera.camera_name} 没有启用的算法",
                "data": {
                    "camera_id": camera_id,
                    "camera_name": camera.camera_name,
                    "disabled_count": 0
                }
            }
        
        # 关闭所有启用的算法
        disabled_algorithms = []
        for config in enabled_configs:
            config.is_enabled = False
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == config.algorithm_id).first()
            if algorithm:
                disabled_algorithms.append(algorithm.algorithm_name)
        
        # 提交更改
        db.commit()
        
        print(f"🔧 摄像头 {camera.camera_name} 已关闭 {len(disabled_algorithms)} 个算法")
        
        return {
            "success": True,
            "message": f"已关闭摄像头 {camera.camera_name} 的所有算法",
            "data": {
                "camera_id": camera_id,
                "camera_name": camera.camera_name,
                "disabled_count": len(disabled_algorithms),
                "disabled_algorithms": disabled_algorithms
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 关闭摄像头算法失败: {e}")
        raise HTTPException(status_code=500, detail=f"关闭摄像头算法失败: {str(e)}")

@router.post("/{camera_id}/algorithms/{algorithm_id}/reset-to-original", name="重置摄像头算法参数")
async def reset_camera_algorithm_to_original(
    camera_id: str,
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """将摄像头算法参数重置为original默认值"""
    try:
        # 查找摄像头
        camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="摄像头不存在")
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 检查摄像头算法配置是否存在
        config = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.camera_id == camera.id,
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id
        ).first()
        
        if not config:
            raise HTTPException(status_code=404, detail="摄像头未配置该算法")
        
        # 使用参数管理器获取original参数并更新运行时参数
        param_manager = AlgorithmParamManager(db)
        original_params = param_manager.get_algorithm_params(algorithm_id, "original")
        
        if not original_params:
            raise HTTPException(status_code=404, detail="算法没有original参数")
        
        # 更新运行时参数为original值
        param_manager.update_camera_runtime_params(camera_id, algorithm_id, original_params)
        
        print(f"🔄 摄像头 {camera.camera_name} 的算法 {algorithm.algorithm_name} 参数已重置为original")
        
        return {
            "success": True,
            "message": f"摄像头 {camera.camera_name} 的算法 {algorithm.algorithm_name} 参数已重置为original",
            "data": {
                "camera_id": camera_id,
                "camera_name": camera.camera_name,
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "reset_params": original_params
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 重置摄像头算法参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"重置摄像头算法参数失败: {str(e)}") 