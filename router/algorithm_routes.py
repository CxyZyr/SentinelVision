#!/usr/bin/env python3
"""
算法相关API路由 - 使用新的抽象化参数系统
"""

from fastapi import APIRouter, HTTPException, File, UploadFile, Form, Depends, Query
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
from sqlalchemy.orm import Session
import uuid
import datetime
import os
from dataclasses import asdict

# 数据库相关导入
from config.database import get_db
from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    AlgorithmParamDefinition,
    AlgorithmParamValue,
    CameraAlgorithmConfig as CameraAlgorithmConfigModel,
    AlarmFile as AlarmFileModel,
    CameraStatus as CameraStatusEnum,
    ParamType
)

# 参数管理器
from serve.managers.param_manager import AlgorithmParamManager

# 导入摄像头路由中的数据模型（用于兼容性）
from .camera_routes import Camera, Algorithm, CameraStatus

# 创建路由器
router = APIRouter(prefix="/api/algorithms", tags=["algorithms"])

# ====== 请求模型 ======

class UpdateAlgorithmRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    version: Optional[str] = None

class AlgorithmToggleRequest(BaseModel):
    camera_id: str
    algorithm_id: str
    enabled: bool

class AlgorithmParamsRequest(BaseModel):
    camera_id: Optional[str] = None  # None表示修改默认参数
    algorithm_id: str
    params: Dict[str, Any]

class AddParamDefinitionRequest(BaseModel):
    algorithm_id: str
    param_key: str
    param_name: str
    param_type: str  # "integer", "float", "string", "boolean", "select"
    param_description: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    default_value: str
    select_options: Optional[List[str]] = None
    display_order: Optional[int] = 0
    is_required: Optional[bool] = True
    is_unique: Optional[bool] = False
    is_active: Optional[bool] = True

# ====== 全局数据存储 (应该从主应用中注入) ======
algorithms: Dict[str, Algorithm] = {}
cameras: Dict[str, Camera] = {}
camera_algorithm_params: Dict[str, Dict[str, Dict[str, Any]]] = {}

# ====== 辅助函数 ======

def generate_id() -> str:
    """生成唯一ID"""
    return str(uuid.uuid4())

def init_default_algorithms():
    """初始化默认的火焰和行人检测算法"""
    # 火焰检测算法
    fire_algorithm_id = "fire_detect"
    if fire_algorithm_id not in algorithms:
        fire_algorithm = Algorithm(
            id=fire_algorithm_id,
            name="火焰检测算法",
            description="检测视频流是否存在火情",
            version="1.0.0",
            file_path="serve/fire_detect.py",
            created_at=datetime.datetime.now()
        )
        algorithms[fire_algorithm_id] = fire_algorithm
        print(f"🔥 初始化火焰检测算法: {fire_algorithm_id}")
    
    # 行人检测算法
    person_algorithm_id = "person_detect"
    if person_algorithm_id not in algorithms:
        person_algorithm = Algorithm(
            id=person_algorithm_id,
            name="行人检测算法",
            description="检测视频流是否有人员活动",
            version="1.0.0",
            file_path="serve/person_detect.py",
            created_at=datetime.datetime.now()
        )
        algorithms[person_algorithm_id] = person_algorithm
        print(f"👤 初始化行人检测算法: {person_algorithm_id}")

    # 区域无人算法
    no_person_algorithm_id = "no_person_area"
    if no_person_algorithm_id not in algorithms:
        no_person_algorithm = Algorithm(
            id=no_person_algorithm_id,
            name="区域算法",
            description="检测视频流区域内是否无人",
            version="1.0.0",
            file_path="serve/no_person_area.py",
            created_at=datetime.datetime.now()
        )
        algorithms[no_person_algorithm_id] = no_person_algorithm
        print(f"👤 初始化q区域无人算法: {no_person_algorithm_id}")

    # 安全帽检测算法
    helmet_algorithm_id = "helmet_detect"
    if helmet_algorithm_id not in algorithms:
        helmet_algorithm = Algorithm(
            id=helmet_algorithm_id,
            name="行人检测算法",
            description="检测视频流是否有人员活动",
            version="1.0.0",
            file_path="serve/helmet_detect.py",
            created_at=datetime.datetime.now()
        )
        algorithms[helmet_algorithm_id] = helmet_algorithm
        print(f"👤 初始化行人检测算法: {helmet_algorithm_id}")


# ====== 依赖注入函数 ======

def get_algorithms():
    """获取算法存储 - 依赖注入"""
    return algorithms

def get_cameras():
    """获取摄像头存储 - 依赖注入"""
    return cameras

def get_camera_algorithm_params():
    """获取摄像头算法参数存储 - 依赖注入"""
    return camera_algorithm_params

# ====== 路由处理函数 ======

@router.get("/list-algorithms", name="获取算法列表")
async def get_algorithms_list(
    # 分页参数
    limit: int = Query(100, description="返回数量限制"),
    offset: int = Query(0, description="偏移量"),
    
    db: Session = Depends(get_db)
):
    """获取算法列表 - 支持分页"""
    try:
        # 构建查询
        query = db.query(AlgorithmModel)
        
        # 获取总数
        total_count = query.count()
        
        # 应用分页并获取结果
        algorithms = query.offset(offset).limit(limit).all()
        
        algorithms_list = []
        for algorithm in algorithms:
            # 查询使用该算法的摄像头数量
            usage_count = db.query(CameraAlgorithmConfigModel).filter(
                CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
                CameraAlgorithmConfigModel.is_enabled == True
            ).count()
            
            # 查询算法参数定义数量
            param_count = db.query(AlgorithmParamDefinition).filter(
                AlgorithmParamDefinition.algorithm_id == algorithm.id
            ).count()
            
            algorithm_dict = {
                "id": algorithm.algorithm_id,
                "name": algorithm.algorithm_name,
                "description": algorithm.algorithm_description,
                "version": algorithm.algorithm_version,
                "file_path": algorithm.file_path,
                "status": algorithm.algorithm_status,
                "created_at": algorithm.create_time.isoformat() if algorithm.create_time else None,
                "updated_at": algorithm.update_time.isoformat() if algorithm.update_time else None,
                "usage_count": usage_count,
                "param_count": param_count
            }
            algorithms_list.append(algorithm_dict)
        
        print(f"📋 获取算法列表: 总计 {total_count}, 返回 {len(algorithms_list)} 个")
        
        return {
            "success": True,
            "message": f"获取到 {len(algorithms_list)} 个算法",
            "data": algorithms_list,
            "pagination": {
                "total": total_count,
                "returned": len(algorithms_list),
                "offset": offset,
                "limit": limit,
                "has_more": offset + len(algorithms_list) < total_count
            }
        }
    except Exception as e:
        print(f"❌ 获取算法列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取算法列表失败: {str(e)}")

@router.get("/{algorithm_id}", name="获取算法详情")
async def get_algorithm_detail(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """获取算法详细信息"""
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器获取参数
        param_manager = AlgorithmParamManager(db)
        default_params = param_manager.get_algorithm_params(algorithm_id, "default")
        
        # 查询参数定义
        param_definitions = db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id
        ).order_by(AlgorithmParamDefinition.display_order).all()
        
        param_schema = []
        for param_def in param_definitions:
            schema_item = {
                "param_key": param_def.param_key,
                "param_name": param_def.param_name,
                "param_type": param_def.param_type.value,
                "param_description": param_def.param_description,
                "min_value": param_def.min_value,
                "max_value": param_def.max_value,
                "default_value": param_def.default_value,
                "select_options": param_def.select_options,
                "display_order": param_def.display_order,
                "is_required": param_def.is_required,
                "is_unique": param_def.is_unique,
                "is_active": param_def.is_active
            }
            param_schema.append(schema_item)
        
        # 查询使用该算法的摄像头
        camera_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        using_cameras = []
        for config in camera_configs:
            camera = db.query(CameraModel).filter(CameraModel.id == config.camera_id).first()
            if camera:
                using_cameras.append({
                    "camera_id": camera.camera_id,
                    "camera_name": camera.camera_name,
                    "status": camera.status.value
                })
        
        algorithm_dict = {
            "id": algorithm.algorithm_id,
            "name": algorithm.algorithm_name,
            "description": algorithm.algorithm_description,
            "version": algorithm.algorithm_version,
            "file_path": algorithm.file_path,
            "status": algorithm.algorithm_status,
            "created_at": algorithm.create_time.isoformat() if algorithm.create_time else None,
            "updated_at": algorithm.update_time.isoformat() if algorithm.update_time else None,
            "default_params": default_params,
            "param_schema": param_schema,
            "using_cameras": using_cameras,
            "usage_count": len(using_cameras)
        }
        
        print(f"📋 获取算法详情: {algorithm_id}")
        
        return {
            "success": True,
            "message": f"获取算法 {algorithm_id} 详情成功",
            "data": algorithm_dict
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取算法详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取算法详情失败: {str(e)}")

@router.get("/{algorithm_id}/params/original", name="获取算法当前默认参数")
async def get_algorithm_default_params(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """获取算法当前参数（original参数）"""
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器获取original参数值（当前参数）
        param_manager = AlgorithmParamManager(db)
        param_values = param_manager.get_algorithm_params(algorithm_id, "original")
        
        # 获取参数定义
        param_definitions = db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id
        ).order_by(AlgorithmParamDefinition.display_order).all()
        
        # 组合参数定义和值
        params_with_definitions = []
        for param_def in param_definitions:
            param_info = {
                "param_name": param_def.param_key,  # 使用param_key作为param_name以兼容前端
                "param_display_name": param_def.param_name,
                "param_type": param_def.param_type.value.upper(),  # 转换为大写以兼容前端
                "param_description": param_def.param_description,
                "param_value": param_values.get(param_def.param_key, param_def.default_value),
                "min_value": param_def.min_value,
                "max_value": param_def.max_value,
                "default_value": param_def.default_value,
                "select_options": param_def.select_options,
                "display_order": param_def.display_order,
                "is_required": param_def.is_required,
                "is_active": param_def.is_active
            }
            params_with_definitions.append(param_info)
        
        return {
            "success": True,
            "message": "获取算法当前参数成功",
            "data": params_with_definitions
        }
    except Exception as e:
        print(f"❌ 获取算法当前参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取算法当前参数失败: {str(e)}")

@router.post("/{algorithm_id}/params/original", name="更新算法当前默认参数")
async def update_algorithm_default_params(
    algorithm_id: str,
    request: dict,
    db: Session = Depends(get_db)
):
    """更新算法当前参数（original参数）"""
    try:
        params = request.get('params', {})
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器更新original参数
        param_manager = AlgorithmParamManager(db)
        param_manager.update_algorithm_params(algorithm_id, params, "original")
        
        return {
            "success": True,
            "message": "算法当前参数更新成功",
            "data": {
                "algorithm_id": algorithm_id,
                "params": params
            }
        }
    except Exception as e:
        print(f"❌ 更新算法当前参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新算法当前参数失败: {str(e)}")

@router.get("/{algorithm_id}/params", name="获取算法参数")
async def get_algorithm_params(
    algorithm_id: str,
    value_type: str = "default",  # default, original, runtime
    db: Session = Depends(get_db)
):
    """获取算法参数"""
    try:
        # 验证算法存在
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器获取参数
        param_manager = AlgorithmParamManager(db)
        params = param_manager.get_algorithm_params(algorithm_id, value_type)
        
        return {
            "success": True,
            "message": f"获取算法 {algorithm_id} 的 {value_type} 参数成功",
            "data": {
                "algorithm_id": algorithm_id,
                "value_type": value_type,
                "params": params
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取算法参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取算法参数失败: {str(e)}")

@router.post("/{algorithm_id}/params", name="更新算法参数")
async def update_algorithm_params(
    algorithm_id: str,
    request: AlgorithmParamsRequest,
    value_type: str = "default",  # default, original
    db: Session = Depends(get_db)
):
    """更新算法参数"""
    try:
        # 验证算法存在
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器更新参数
        param_manager = AlgorithmParamManager(db)
        param_manager.update_algorithm_params(algorithm_id, request.params, value_type)
        
        db.commit()
        
        # 获取更新后的参数
        updated_params = param_manager.get_algorithm_params(algorithm_id, value_type)
        
        print(f"✅ 更新算法 {algorithm_id} 的 {value_type} 参数: {list(request.params.keys())}")
        
        return {
            "success": True,
            "message": f"更新算法 {algorithm_id} 的 {value_type} 参数成功",
            "data": {
                "algorithm_id": algorithm_id,
                "value_type": value_type,
                "updated_keys": list(request.params.keys()),
                "params": updated_params
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新算法参数失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新算法参数失败: {str(e)}")

@router.post("/{algorithm_id}/params/definitions", name="添加算法参数定义")
async def add_param_definition(
    algorithm_id: str,
    request: AddParamDefinitionRequest,
    db: Session = Depends(get_db)
):
    """为算法添加新的参数定义"""
    try:
        # 验证算法存在
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 验证参数类型
        try:
            param_type = ParamType(request.param_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"无效的参数类型: {request.param_type}")
        
        # 检查参数键是否已存在
        existing_param = db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id,
            AlgorithmParamDefinition.param_key == request.param_key
        ).first()
        
        if existing_param:
            raise HTTPException(status_code=400, detail=f"参数 {request.param_key} 已存在")
        
        # 创建参数定义
        param_def = AlgorithmParamDefinition(
            algorithm_id=algorithm.id,
            param_key=request.param_key,
            param_name=request.param_name,
            param_type=param_type,
            param_description=request.param_description,
            min_value=request.min_value,
            max_value=request.max_value,
            default_value=request.default_value,
            select_options=request.select_options,
            display_order=request.display_order,
            is_required=request.is_required,
            is_unique=request.is_unique,
            is_active=request.is_active
        )
        db.add(param_def)
        db.flush()
        
        # 创建默认值和初始值
        default_param = AlgorithmParamValue(
            param_definition_id=param_def.id,
            value_type="default",
            param_value=request.default_value
        )
        db.add(default_param)
        
        original_param = AlgorithmParamValue(
            param_definition_id=param_def.id,
            value_type="original",
            param_value=request.default_value
        )
        db.add(original_param)
        
        db.commit()
        
        print(f"✅ 为算法 {algorithm_id} 添加参数定义: {request.param_key}")
        
        return {
            "success": True,
            "message": f"成功为算法 {algorithm_id} 添加参数 {request.param_key}",
            "data": {
                "algorithm_id": algorithm_id,
                "param_key": request.param_key,
                "param_name": request.param_name,
                "param_type": request.param_type,
                "default_value": request.default_value
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 添加参数定义失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"添加参数定义失败: {str(e)}")

@router.get("/{algorithm_id}/params/schema", name="获取算法参数结构")
async def get_algorithm_param_schema(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """获取算法参数结构定义"""
    try:
        # 验证算法存在
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 查询参数定义
        param_definitions = db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id
        ).order_by(AlgorithmParamDefinition.display_order).all()
        
        schema = []
        for param_def in param_definitions:
            schema_item = {
                "param_key": param_def.param_key,
                "param_name": param_def.param_name,
                "param_type": param_def.param_type.value,
                "param_description": param_def.param_description,
                "min_value": param_def.min_value,
                "max_value": param_def.max_value,
                "default_value": param_def.default_value,
                "select_options": param_def.select_options,
                "display_order": param_def.display_order,
                "is_required": param_def.is_required,
                "is_unique": param_def.is_unique,
                "is_active": param_def.is_active
            }
            schema.append(schema_item)
        
        return {
            "success": True,
            "message": f"获取算法 {algorithm_id} 参数结构成功",
            "data": {
                "algorithm_id": algorithm_id,
                "param_count": len(schema),
                "schema": schema
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取参数结构失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取参数结构失败: {str(e)}")

# ====== 保持原有的其他接口 ======

@router.post("/add-algorithm", name="添加算法")
async def add_algorithm(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: Optional[str] = Form(None),
    version: str = Form(...)
):
    """新增视觉算法接口（伪接口，仅返回状态）"""
    try:
        # 验证文件类型
        if not file.filename.endswith('.pth'):
            raise HTTPException(status_code=400, detail="只支持pth算法文件(pytorch模型文件)")
        
        # 生成临时ID用于返回
        algorithm_id = generate_id()
        
        print(f"📥 收到算法添加请求: {name} - {file.filename} (伪接口，未实际处理)")
        
        return {
            "success": True,
            "message": "算法添加请求已接收（伪接口实现）",
            "data": {
                "algorithm_id": algorithm_id,
                "name": name,
                "version": version,
                "filename": file.filename,
                "note": "这是一个伪接口，未实际添加到数据库"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 添加算法请求处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加算法请求处理失败: {str(e)}")

@router.put("/{algorithm_id}", name="更新算法")
async def update_algorithm(
    algorithm_id: str,
    file: Optional[UploadFile] = File(None),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    version: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """修改算法接口"""
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        updated_fields = []
        
        # 更新文件
        if file:
            if not file.filename.endswith('.py'):
                raise HTTPException(status_code=400, detail="只支持Python算法文件(.py)")
            
            # 保存文件
            os.makedirs("algorithms", exist_ok=True)
            file_path = f"algorithms/{algorithm_id}_{file.filename}"
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            algorithm.file_path = file_path
            updated_fields.append("算法文件")
        
        # 更新其他信息
        if name:
            # 检查名称是否重复
            existing_algorithm = db.query(AlgorithmModel).filter(
                AlgorithmModel.algorithm_name == name,
                AlgorithmModel.id != algorithm.id
            ).first()
            if existing_algorithm:
                raise HTTPException(status_code=400, detail="算法名称已存在")
            
            algorithm.algorithm_name = name
            updated_fields.append("名称")
            
        if description is not None:
            algorithm.algorithm_description = description
            updated_fields.append("描述")
            
        if version:
            algorithm.algorithm_version = version
            updated_fields.append("版本")
        
        # 提交更改
        db.commit()
        
        print(f"✅ 算法更新成功: {algorithm.algorithm_name} - 更新字段: {', '.join(updated_fields)}")
        
        algorithm_dict = {
            "id": algorithm.algorithm_id,
            "name": algorithm.algorithm_name,
            "description": algorithm.algorithm_description,
            "version": algorithm.algorithm_version,
            "file_path": algorithm.file_path,
            "status": algorithm.algorithm_status,
            "updated_at": algorithm.update_time.isoformat() if algorithm.update_time else None
        }
        
        return {
            "success": True,
            "message": f"算法更新成功，已更新: {', '.join(updated_fields)}",
            "data": algorithm_dict
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 更新算法失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新算法失败: {str(e)}")

@router.delete("/{algorithm_id}", name="删除算法")
async def delete_algorithm(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """删除算法"""
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 检查是否有摄像头正在使用此算法
        using_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        if using_configs:
            using_camera_names = []
            for config in using_configs:
                camera = db.query(CameraModel).filter(CameraModel.id == config.camera_id).first()
                if camera:
                    using_camera_names.append(camera.camera_name)
            
            raise HTTPException(
                status_code=400, 
                detail=f"算法正在被以下摄像头使用，无法删除: {', '.join(using_camera_names)}"
            )
        
        # 删除算法文件
        if algorithm.file_path and os.path.exists(algorithm.file_path):
            os.remove(algorithm.file_path)
        
        # 删除算法记录（级联删除会自动删除相关配置和参数）
        algorithm_name = algorithm.algorithm_name
        db.delete(algorithm)
        db.commit()
        
        print(f"🗑️  算法删除成功: {algorithm_name} ({algorithm_id[:8]}...)")
        
        return {
            "success": True,
            "message": f"算法删除成功: {algorithm_name}",
            "data": {
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm_name
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 删除算法失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除算法失败: {str(e)}")

@router.post("/{algorithm_id}/toggle-status", name="切换算法状态")
async def toggle_algorithm_status(
    algorithm_id: str,
    request: dict,
    db: Session = Depends(get_db)
):
    """切换算法启用/禁用状态"""
    try:
        enabled = request.get('enabled', False)
        
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 更新算法状态
        algorithm.algorithm_status = enabled
        
        affected_cameras = []
        
        # 如果禁用算法，需要关闭所有摄像头的该算法配置
        if not enabled:
            # 查找所有使用该算法且启用的摄像头配置
            enabled_configs = db.query(CameraAlgorithmConfigModel).filter(
                CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
                CameraAlgorithmConfigModel.is_enabled == True
            ).all()
            
            # 关闭所有摄像头的该算法配置
            for config in enabled_configs:
                config.is_enabled = False
                
                # 获取摄像头信息用于日志
                camera = db.query(CameraModel).filter(CameraModel.id == config.camera_id).first()
                if camera:
                    affected_cameras.append(camera.camera_name)
            
            if affected_cameras:
                print(f"🔄 算法 {algorithm.algorithm_name} 禁用，同时关闭了 {len(affected_cameras)} 个摄像头的该算法配置")
        
        db.commit()
        
        action = "启用" if enabled else "禁用"
        message = f"算法已{action}"
        if affected_cameras:
            message += f"，同时关闭了 {len(affected_cameras)} 个摄像头的该算法配置"
        
        print(f"🔄 算法 {algorithm_id} 状态已切换为: {action}")
        
        return {
            "success": True,
            "message": message,
            "data": {
                "algorithm_id": algorithm_id,
                "enabled": enabled,
                "affected_cameras_count": len(affected_cameras),
                "affected_cameras": affected_cameras
            }
        }
    except Exception as e:
        db.rollback()
        print(f"❌ 切换算法状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"切换算法状态失败: {str(e)}")

@router.post("/global-toggle", name="全局切换算法开关")
async def toggle_algorithm(
    request: AlgorithmToggleRequest,
    cameras_db: Dict[str, Camera] = Depends(get_cameras),
    algorithms_db: Dict[str, Algorithm] = Depends(get_algorithms)
):
    """算法开关接口"""
    if request.camera_id not in cameras_db:
        raise HTTPException(status_code=404, detail="摄像头不存在")
    
    if request.algorithm_id not in algorithms_db:
        raise HTTPException(status_code=404, detail="算法不存在")
    
    camera = cameras_db[request.camera_id]
    algorithm = algorithms_db[request.algorithm_id]
    
    camera.algorithms[request.algorithm_id] = request.enabled
    
    action = "启用" if request.enabled else "禁用"
    print(f"🔧 算法状态切换: {camera.name} - {algorithm.name} 已{action}")
    
    return {
        "success": True,
        "message": f"摄像头 {camera.name} 的 {algorithm.name} 已{action}",
        "data": {
            "camera_id": request.camera_id,
            "camera_name": camera.name,
            "algorithm_id": request.algorithm_id,
            "algorithm_name": algorithm.name,
            "enabled": request.enabled
        }
    }

@router.post("/init-defaults", name="初始化默认算法")
async def initialize_default_algorithms(db: Session = Depends(get_db)):
    """初始化默认算法和参数"""
    try:
        param_manager = AlgorithmParamManager(db)
        
        # 初始化火焰检测算法参数
        try:
            param_manager.init_algorithm_params("fire_detect")
            print("🔥 火焰检测算法参数初始化成功")
        except Exception as e:
            print(f"⚠️ 火焰检测算法参数已存在或初始化失败: {e}")
        
        # 初始化人体检测算法参数
        try:
            param_manager.init_algorithm_params("person_detect")
            print("👤 人体检测算法参数初始化成功")
        except Exception as e:
            print(f"⚠️ 人体检测算法参数已存在或初始化失败: {e}")
        
        db.commit()
        
        return {
            "success": True,
            "message": "默认算法参数初始化完成",
            "data": {
                "initialized_algorithms": ["fire_detect", "person_detect"]
            }
        }
    except Exception as e:
        print(f"❌ 初始化默认算法参数失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"初始化失败: {str(e)}")

@router.get("/stats/summary", name="获取算法统计信息")
async def get_algorithm_statistics(db: Session = Depends(get_db)):
    """获取算法统计信息"""
    try:
        # 总算法数量
        total_algorithms = db.query(AlgorithmModel).count()
        
        # 启用的算法数量
        enabled_algorithms = db.query(AlgorithmModel).filter(
            AlgorithmModel.algorithm_status == True
        ).count()
        
        # 总参数定义数量
        total_param_definitions = db.query(AlgorithmParamDefinition).count()
        
        # 总参数值数量
        total_param_values = db.query(AlgorithmParamValue).count()
        
        # 按算法统计参数数量
        algorithms = db.query(AlgorithmModel).all()
        algorithm_stats = []
        
        for algorithm in algorithms:
            param_count = db.query(AlgorithmParamDefinition).filter(
                AlgorithmParamDefinition.algorithm_id == algorithm.id
            ).count()
            
            usage_count = db.query(CameraAlgorithmConfigModel).filter(
                CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
                CameraAlgorithmConfigModel.is_enabled == True
            ).count()
            
            algorithm_stats.append({
                "algorithm_id": algorithm.algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "param_count": param_count,
                "usage_count": usage_count,
                "status": algorithm.algorithm_status
            })
        
        return {
            "success": True,
            "message": "获取算法统计信息成功",
            "data": {
                "total_algorithms": total_algorithms,
                "enabled_algorithms": enabled_algorithms,
                "total_param_definitions": total_param_definitions,
                "total_param_values": total_param_values,
                "algorithm_stats": algorithm_stats
            }
        }
    except Exception as e:
        print(f"❌ 获取算法统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

@router.post("/{algorithm_id}/reset-original-to-default", name="将当前默认参数重置为系统默认参数")
async def reset_algorithm_original_to_default(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """将算法的original参数重置为default参数值"""
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 使用参数管理器
        param_manager = AlgorithmParamManager(db)
        
        # 获取default参数
        default_params = param_manager.get_algorithm_params(algorithm_id, "default")
        if not default_params:
            raise HTTPException(status_code=404, detail="算法没有default参数")
        
        # 获取旧的original参数（用于返回）
        old_original_params = param_manager.get_algorithm_params(algorithm_id, "original")
        
        # 更新original参数为default值
        param_manager.update_algorithm_params(algorithm_id, default_params, "original")
        
        print(f"🔄 算法 {algorithm.algorithm_name} 的original参数已重置为default")
        
        return {
            "success": True,
            "message": f"算法 {algorithm.algorithm_name} 的original参数已重置为default",
            "data": {
                "algorithm_id": algorithm_id,
                "algorithm_name": algorithm.algorithm_name,
                "old_original_params": old_original_params,
                "new_original_params": default_params
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ 重置算法original参数失败: {e}")
        raise HTTPException(status_code=500, detail=f"重置算法original参数失败: {str(e)}")

@router.get("/{algorithm_id}/usage", name="获取算法使用情况")
async def get_algorithm_usage(
    algorithm_id: str,
    db: Session = Depends(get_db)
):
    """
    获取算法的使用情况
    返回算法是否被摄像头使用以及使用的摄像头数量
    """
    try:
        # 根据algorithm_id查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise HTTPException(status_code=404, detail="算法不存在")
        
        # 查询使用该算法的摄像头配置
        camera_configs = db.query(CameraAlgorithmConfigModel).filter(
            CameraAlgorithmConfigModel.algorithm_id == algorithm.id,
            CameraAlgorithmConfigModel.is_enabled == True
        ).all()
        
        in_use = len(camera_configs) > 0
        camera_count = len(camera_configs)
        
        # 如果有摄像头在使用，获取摄像头信息
        using_cameras = []
        if in_use:
            for config in camera_configs:
                camera = db.query(CameraModel).filter(CameraModel.id == config.camera_id).first()
                if camera:
                    using_cameras.append({
                        "camera_id": camera.camera_id,
                        "camera_name": camera.camera_name
                    })
        
        print(f"📊 算法使用情况查询: {algorithm.algorithm_name} - 使用中: {in_use}, 摄像头数量: {camera_count}")
        
        return {
            "success": True,
            "message": f"算法使用情况查询成功",
            "data": {
                "in_use": in_use,
                "camera_count": camera_count,
                "using_cameras": using_cameras
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 查询算法使用情况失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询算法使用情况失败: {str(e)}")