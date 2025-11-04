#!/usr/bin/env python3
"""
简化的报警相关API路由 - 只保留查询和删除两个核心接口
增加图像压缩和性能优化功能
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import FileResponse, StreamingResponse
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from pydantic import BaseModel
import datetime
import os
import zipfile
import tempfile
import shutil
import time
import urllib.parse
from pathlib import Path
import pytz
from PIL import Image
import io
from fastapi.staticfiles import StaticFiles

# 数据库相关导入
from config.database import get_db
from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    AlarmFile as AlarmFileModel
)

# 定义时区
BEIJING_TZ = pytz.timezone('Asia/Shanghai')
UTC_TZ = pytz.UTC

def convert_utc_to_beijing(utc_datetime: datetime.datetime) -> datetime.datetime:
    """将UTC时间转换为北京时间"""
    if utc_datetime is None:
        return None
    
    # 如果没有时区信息，假设是UTC时间
    if utc_datetime.tzinfo is None:
        utc_datetime = UTC_TZ.localize(utc_datetime)
    
    # 转换为北京时间
    beijing_datetime = utc_datetime.astimezone(BEIJING_TZ)
    return beijing_datetime

# 创建路由器
router = APIRouter(prefix="/api/alarms", tags=["alarms"])

# ====== 核心接口 ======

@router.get("/query-alarms", name="查询报警图像")
async def query_alarm_images(
    # 层级筛选参数
    camera_id: Optional[str] = Query(None, description="摄像头ID筛选"),
    algorithm_id: Optional[str] = Query(None, description="算法ID筛选"),
    alarm_id: Optional[str] = Query(None, description="报警ID筛选"),
    is_result_image: Optional[bool] = Query(None, description="图像类型筛选，True为结果图，False为原图"),
    
    # 时间筛选参数
    start_date: Optional[str] = Query(None, description="开始日期，ISO格式"),
    end_date: Optional[str] = Query(None, description="结束日期，ISO格式"),
    days_back: Optional[int] = Query(None, description="查询最近几天的数据"),
    
    # 分页参数
    limit: int = Query(100, description="返回数量限制"),
    offset: int = Query(0, description="偏移量"),
    
    db: Session = Depends(get_db)
):
    """
    查询报警图像 - 支持多层级筛选
    筛选优先级：摄像头 -> 算法 -> 时间 -> 报警ID -> 图像类型
    """
    try:
        # 构建查询
        query = db.query(AlarmFileModel)
        filters = []
        
        # 1. 摄像头筛选
        if camera_id:
            camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
            if camera:
                filters.append(AlarmFileModel.camera_id == camera.id)
            else:
                raise HTTPException(status_code=404, detail=f"摄像头 {camera_id} 不存在")
        
        # 2. 算法筛选
        if algorithm_id:
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
            if algorithm:
                filters.append(AlarmFileModel.algorithm_id == algorithm.id)
            else:
                raise HTTPException(status_code=404, detail=f"算法 {algorithm_id} 不存在")
        
        # 3. 时间筛选 - 数据库现在存储北京时间，直接比较
        if days_back:
            # 计算北京时间的cutoff
            beijing_cutoff = datetime.datetime.now(BEIJING_TZ) - datetime.timedelta(days=days_back)
            cutoff_naive = beijing_cutoff.replace(tzinfo=None)  # 转为naive datetime
            filters.append(AlarmFileModel.create_time >= cutoff_naive)
        
        if start_date:
            try:
                # 假设输入的是北京时间
                start_datetime = datetime.datetime.fromisoformat(start_date)
                if start_datetime.tzinfo is not None:
                    # 如果有时区信息，转换为北京时间再去掉时区信息
                    start_datetime = start_datetime.astimezone(BEIJING_TZ).replace(tzinfo=None)
                filters.append(AlarmFileModel.create_time >= start_datetime)
            except ValueError:
                raise HTTPException(status_code=400, detail="开始日期格式错误，请使用ISO格式")
        
        if end_date:
            try:
                # 假设输入的是北京时间
                end_datetime = datetime.datetime.fromisoformat(end_date)
                if end_datetime.tzinfo is not None:
                    # 如果有时区信息，转换为北京时间再去掉时区信息
                    end_datetime = end_datetime.astimezone(BEIJING_TZ).replace(tzinfo=None)
                filters.append(AlarmFileModel.create_time <= end_datetime)
            except ValueError:
                raise HTTPException(status_code=400, detail="结束日期格式错误，请使用ISO格式")
        
        # 4. 报警ID筛选 - 支持单个或多个报警ID
        if alarm_id:
            filters.append(AlarmFileModel.alarm_id == alarm_id)
        
        # 5. 图像类型筛选
        if is_result_image is not None:
            filters.append(AlarmFileModel.is_result_image == is_result_image)
        
        # 应用所有筛选条件
        if filters:
            query = query.filter(and_(*filters))
        
        # 按创建时间倒序排列，然后按报警ID分组，原图在前
        query = query.order_by(desc(AlarmFileModel.create_time), AlarmFileModel.alarm_id, AlarmFileModel.is_result_image)
        
        # 获取总数
        total_count = query.count()
        
        # 应用分页并获取结果
        alarm_files = query.offset(offset).limit(limit).all()
        
        # 按报警ID分组，确保原图和结果图相邻返回
        grouped_alarms = {}
        for alarm_file in alarm_files:
            alarm_id = alarm_file.alarm_id
            if alarm_id not in grouped_alarms:
                grouped_alarms[alarm_id] = []
            grouped_alarms[alarm_id].append(alarm_file)
        
        # 构建返回数据 - 确保每个报警ID的原图和结果图相邻
        result_alarms = []
        for alarm_id in sorted(grouped_alarms.keys(), key=lambda x: max(af.create_time for af in grouped_alarms[x]), reverse=True):
            alarm_group = grouped_alarms[alarm_id]
            # 排序：原图在前，结果图在后
            alarm_group.sort(key=lambda x: x.is_result_image)
            
            for alarm_file in alarm_group:
                # 获取关联的摄像头和算法信息
                camera = db.query(CameraModel).filter(CameraModel.id == alarm_file.camera_id).first()
                algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == alarm_file.algorithm_id).first()
                
                # 数据库存储的是北京时间（naive datetime），添加时区信息
                beijing_create_time = None
                if alarm_file.create_time:
                    # 将naive datetime当作北京时间，添加时区信息
                    beijing_create_time = BEIJING_TZ.localize(alarm_file.create_time)
                
                alarm_dict = {
                    "id": alarm_file.id,
                    "alarm_id": alarm_file.alarm_id,
                    "is_result_image": alarm_file.is_result_image,
                    "image_type": "结果图" if alarm_file.is_result_image else "原图",
                    "file_url": alarm_file.file_url,
                    "file_path": alarm_file.file_path,
                    "file_size": alarm_file.file_size,
                    "file_type": alarm_file.file_type,
                    "created_at": beijing_create_time.isoformat() if beijing_create_time else None,
                    "alarm_time": beijing_create_time.isoformat() if beijing_create_time else None,  # 报警时间（北京时间）
                    "camera_id": camera.camera_id if camera else None,
                    "camera_name": camera.camera_name if camera else None,
                    "algorithm_id": algorithm.algorithm_id if algorithm else None,
                    "algorithm_name": algorithm.algorithm_name if algorithm else None,
                    # 添加文件存在性检查
                    "file_exists": os.path.exists(alarm_file.file_path) if alarm_file.file_path else False
                }
                result_alarms.append(alarm_dict)
        
        # 构建筛选条件描述
        filter_desc = []
        if camera_id:
            filter_desc.append(f"摄像头:{camera_id}")
        if algorithm_id:
            filter_desc.append(f"算法:{algorithm_id}")
        if alarm_id:
            filter_desc.append(f"报警ID:{alarm_id}")
        if is_result_image is not None:
            filter_desc.append(f"图像类型:{'结果图' if is_result_image else '原图'}")
        if days_back:
            filter_desc.append(f"最近{days_back}天")
        if start_date or end_date:
            time_range = f"{start_date or '开始'} ~ {end_date or '现在'}"
            filter_desc.append(f"时间范围:{time_range}")
        
        filter_text = " | ".join(filter_desc) if filter_desc else "无筛选条件"
        
        print(f"📋 查询报警图像: {filter_text}, 总计 {total_count}, 返回 {len(result_alarms)}")
        
        return {
            "success": True,
            "message": f"查询成功 - {filter_text}",
            "data": result_alarms,
            "pagination": {
                "total": total_count,
                "returned": len(result_alarms),
                "offset": offset,
                "limit": limit,
                "has_more": offset + len(result_alarms) < total_count
            },
            "filters": {
                "camera_id": camera_id,
                "algorithm_id": algorithm_id,
                "alarm_id": alarm_id,
                "is_result_image": is_result_image,
                "time_range": {
                    "start_date": start_date,
                    "end_date": end_date,
                    "days_back": days_back
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 查询报警图像失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询报警图像失败: {str(e)}")

@router.delete("/delete-alarms", name="删除报警图像")
async def delete_alarm_images(
    # 层级筛选参数 - 删除操作需要至少一个筛选条件
    camera_id: Optional[str] = Query(None, description="摄像头ID筛选"),
    algorithm_id: Optional[str] = Query(None, description="算法ID筛选"),
    alarm_id: Optional[str] = Query(None, description="报警ID筛选（单个）"),
    alarm_ids: Optional[str] = Query(None, description="多个报警ID筛选，用逗号分隔，如：alarm_001,alarm_002"),
    is_result_image: Optional[bool] = Query(None, description="图像类型筛选，True为结果图，False为原图"),
    
    # 时间筛选参数
    start_date: Optional[str] = Query(None, description="开始日期，ISO格式"),
    end_date: Optional[str] = Query(None, description="结束日期，ISO格式"),
    days_back: Optional[int] = Query(None, description="删除最近几天的数据"),
    
    # 安全确认参数
    confirm: bool = Query(False, description="确认删除操作，必须设置为true"),
    
    db: Session = Depends(get_db)
):
    """
    删除报警图像 - 支持多层级筛选
    安全措施：必须提供至少一个筛选条件，并设置confirm=true
    删除优先级：摄像头 -> 算法 -> 时间 -> 报警ID -> 图像类型
    """
    try:
        # 安全检查：必须确认删除操作
        if not confirm:
            raise HTTPException(
                status_code=400, 
                detail="删除操作需要确认，请设置 confirm=true"
            )
        
        # 构建查询
        query = db.query(AlarmFileModel)
        filters = []
        
        # 1. 摄像头筛选
        if camera_id:
            camera = db.query(CameraModel).filter(CameraModel.camera_id == camera_id).first()
            if camera:
                filters.append(AlarmFileModel.camera_id == camera.id)
            else:
                raise HTTPException(status_code=404, detail=f"摄像头 {camera_id} 不存在")
        
        # 2. 算法筛选
        if algorithm_id:
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
            if algorithm:
                filters.append(AlarmFileModel.algorithm_id == algorithm.id)
            else:
                raise HTTPException(status_code=404, detail=f"算法 {algorithm_id} 不存在")
        
        # 3. 时间筛选
        if days_back:
            cutoff_date = datetime.datetime.now() - datetime.timedelta(days=days_back)
            filters.append(AlarmFileModel.create_time >= cutoff_date)
        
        if start_date:
            try:
                start_datetime = datetime.datetime.fromisoformat(start_date)
                filters.append(AlarmFileModel.create_time >= start_datetime)
            except ValueError:
                raise HTTPException(status_code=400, detail="开始日期格式错误，请使用ISO格式")
        
        if end_date:
            try:
                end_datetime = datetime.datetime.fromisoformat(end_date)
                filters.append(AlarmFileModel.create_time <= end_datetime)
            except ValueError:
                raise HTTPException(status_code=400, detail="结束日期格式错误，请使用ISO格式")
        
        # 4. 报警ID筛选 - 支持单个或多个报警ID
        if alarm_ids:
            # 处理多个报警ID（逗号分隔）
            alarm_id_list = [aid.strip() for aid in alarm_ids.split(',') if aid.strip()]
            if alarm_id_list:
                filters.append(AlarmFileModel.alarm_id.in_(alarm_id_list))
        elif alarm_id:
            filters.append(AlarmFileModel.alarm_id == alarm_id)
        
        # 5. 图像类型筛选
        if is_result_image is not None:
            filters.append(AlarmFileModel.is_result_image == is_result_image)
        
        # 安全检查：必须提供至少一个筛选条件
        if not filters:
            raise HTTPException(
                status_code=400, 
                detail="删除操作必须提供至少一个筛选条件（摄像头ID、算法ID、报警ID、时间范围或图像类型）"
            )
        
        # 应用筛选条件
        query = query.filter(and_(*filters))
        
        # 获取要删除的记录
        alarm_files = query.all()
        
        if not alarm_files:
            return {
                "success": True,
                "message": "没有找到符合条件的报警记录",
                "data": {
                    "deleted_records": 0,
                    "deleted_files": 0,
                    "failed_files": 0
                }
            }
        
        # 删除文件
        deleted_files = []
        failed_files = []
        
        for alarm_file in alarm_files:
            if os.path.exists(alarm_file.file_path):
                try:
                    os.remove(alarm_file.file_path)
                    deleted_files.append(alarm_file.file_path)
                    print(f"✅ 已删除文件: {alarm_file.file_path}")
                except Exception as e:
                    failed_files.append({
                        "path": alarm_file.file_path,
                        "error": str(e)
                    })
                    print(f"⚠️ 删除文件失败: {alarm_file.file_path}, 错误: {e}")
            else:
                print(f"⚠️ 文件不存在: {alarm_file.file_path}")
        
        # 删除数据库记录
        deleted_count = query.delete()
        db.commit()
        
        # 构建删除条件描述
        filter_desc = []
        if camera_id:
            filter_desc.append(f"摄像头:{camera_id}")
        if algorithm_id:
            filter_desc.append(f"算法:{algorithm_id}")
        if alarm_ids:
            filter_desc.append(f"报警ID批量:{alarm_ids}")
        elif alarm_id:
            filter_desc.append(f"报警ID:{alarm_id}")
        if is_result_image is not None:
            filter_desc.append(f"图像类型:{'结果图' if is_result_image else '原图'}")
        if days_back:
            filter_desc.append(f"最近{days_back}天")
        if start_date or end_date:
            time_range = f"{start_date or '开始'} ~ {end_date or '现在'}"
            filter_desc.append(f"时间范围:{time_range}")
        
        filter_text = " | ".join(filter_desc)
        
        print(f"✅ 删除完成: {filter_text}, 删除 {deleted_count} 条数据库记录, {len(deleted_files)} 个文件")
        
        return {
            "success": True,
            "message": f"删除成功 - {filter_text}",
            "data": {
                "deleted_records": deleted_count,
                "deleted_files": len(deleted_files),
                "failed_files": len(failed_files),
                "file_details": {
                    "deleted": deleted_files,
                    "failed": failed_files
                }
            },
            "filters": {
                "camera_id": camera_id,
                "algorithm_id": algorithm_id,
                "alarm_id": alarm_id,
                "alarm_ids": alarm_ids,
                "is_result_image": is_result_image,
                "time_range": {
                    "start_date": start_date,
                    "end_date": end_date,
                    "days_back": days_back
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 删除报警记录失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除报警记录失败: {str(e)}")


# ====== 下载接口 ======

class AlarmDownloadItem(BaseModel):
    """报警下载项"""
    alarm_id: str  # 报警ID
    include_original: bool = True  # 是否包含原图
    include_result: bool = True    # 是否包含结果图

class AlarmDownloadRequest(BaseModel):
    """报警下载请求"""
    alarms: List[AlarmDownloadItem]  # 要下载的报警列表
    filename: Optional[str] = "alarm_images"  # 下载文件名（不含扩展名）

@router.post("/download-alarms", name="批量下载报警图像")
async def download_alarm_images(
    request: AlarmDownloadRequest,
    db: Session = Depends(get_db)
):
    """
    批量下载报警图像
    支持按报警ID选择下载原图、结果图或两者
    返回打包的ZIP文件
    """
    try:
        if not request.alarms:
            raise HTTPException(status_code=400, detail="请至少指定一个报警ID")
        
        # 收集所有要下载的文件
        files_to_download = []
        download_stats = {
            "total_alarms": len(request.alarms),
            "found_alarms": 0,
            "total_files": 0,
            "missing_files": 0,
            "file_details": []
        }
        
        for alarm_item in request.alarms:
            alarm_id = alarm_item.alarm_id
            
            # 查询该报警ID的所有文件
            alarm_files = db.query(AlarmFileModel).filter(
                AlarmFileModel.alarm_id == alarm_id
            ).all()
            
            if not alarm_files:
                print(f"⚠️ 报警ID {alarm_id} 未找到任何文件")
                download_stats["file_details"].append({
                    "alarm_id": alarm_id,
                    "status": "not_found",
                    "message": "报警ID不存在"
                })
                continue
            
            download_stats["found_alarms"] += 1
            alarm_detail = {
                "alarm_id": alarm_id,
                "status": "found",
                "files": []
            }
            
            # 获取摄像头和算法信息（用于文件命名）
            first_file = alarm_files[0]
            camera = db.query(CameraModel).filter(CameraModel.id == first_file.camera_id).first()
            algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == first_file.algorithm_id).first()
            
            # 使用友好的中文名称
            camera_name = camera.camera_name if camera else "未知摄像头"
            algorithm_name = algorithm.algorithm_name if algorithm else "未知算法"
            alarm_time = first_file.create_time.strftime("%Y%m%d_%H%M%S") if first_file.create_time else "未知时间"
            
            for alarm_file in alarm_files:
                # 根据用户选择决定是否包含该文件
                if alarm_file.is_result_image and not alarm_item.include_result:
                    continue
                if not alarm_file.is_result_image and not alarm_item.include_original:
                    continue
                
                if os.path.exists(alarm_file.file_path):
                    # 构建用户友好的中文文件名
                    file_type = "结果图" if alarm_file.is_result_image else "原图"
                    file_ext = Path(alarm_file.file_path).suffix
                    # 格式：摄像头名称-算法名称-报警时间_类型.jpg
                    zip_filename = f"{camera_name}-{algorithm_name}-{alarm_time}_{file_type}{file_ext}"
                    
                    files_to_download.append({
                        "source_path": alarm_file.file_path,
                        "zip_filename": zip_filename,
                        "alarm_id": alarm_id,
                        "file_type": file_type
                    })
                    
                    download_stats["total_files"] += 1
                    alarm_detail["files"].append({
                        "type": "结果图" if alarm_file.is_result_image else "原图",
                        "filename": zip_filename,
                        "size": alarm_file.file_size
                    })
                else:
                    download_stats["missing_files"] += 1
                    alarm_detail["files"].append({
                        "type": "结果图" if alarm_file.is_result_image else "原图",
                        "filename": "文件不存在",
                        "size": 0
                    })
                    print(f"⚠️ 文件不存在: {alarm_file.file_path}")
            
            download_stats["file_details"].append(alarm_detail)
        
        if not files_to_download:
            raise HTTPException(
                status_code=404, 
                detail="没有找到可下载的文件，请检查报警ID和文件选择"
            )
        
        # 创建临时ZIP文件
        temp_dir = tempfile.mkdtemp()
        zip_filename = f"{request.filename}.zip"
        zip_path = os.path.join(temp_dir, zip_filename)
        
        try:
            # 创建ZIP文件，处理中文文件名编码问题
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zipf:
                for file_info in files_to_download:
                    try:
                        filename = file_info["zip_filename"]
                        
                        # 创建ZipInfo对象并设置编码
                        zip_info = zipfile.ZipInfo(filename)
                        zip_info.compress_type = zipfile.ZIP_DEFLATED
                        
                        # 设置文件时间
                        file_stat = os.stat(file_info["source_path"])
                        zip_info.date_time = time.localtime(file_stat.st_mtime)[:6]
                        
                        # 强制使用UTF-8编码标志
                        zip_info.flag_bits |= 0x800  # 设置UTF-8标志位
                        
                        # 读取源文件并写入ZIP
                        with open(file_info["source_path"], 'rb') as src_file:
                            zipf.writestr(zip_info, src_file.read())
                        
                        print(f"✅ 已添加到ZIP: {filename}")
                    except Exception as e:
                        print(f"❌ 添加文件到ZIP失败: {file_info['source_path']}, 错误: {e}")
                        continue
            
            # 检查ZIP文件是否创建成功
            if not os.path.exists(zip_path):
                raise HTTPException(status_code=500, detail="ZIP文件创建失败")
            
            zip_size = os.path.getsize(zip_path)
            
            print(f"📦 ZIP文件创建成功: {zip_filename}, 大小: {zip_size} 字节, 包含 {len(files_to_download)} 个文件")
            
            # 处理中文文件名编码问题
            # 对于包含中文的文件名，使用ASCII安全的文件名作为fallback
            ascii_filename = f"alarm_download_{int(time.time())}.zip"
            encoded_filename = urllib.parse.quote(zip_filename.encode('utf-8'))
            
            # 返回文件下载响应
            return FileResponse(
                path=zip_path,
                filename=ascii_filename,  # 使用ASCII安全的文件名
                media_type="application/zip",
                headers={
                    "Content-Disposition": f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}",
                    "X-Download-Stats": f"alarms:{download_stats['found_alarms']},files:{download_stats['total_files']},missing:{download_stats['missing_files']}"
                }
            )
            
        except Exception as e:
            # 清理临时文件
            if os.path.exists(zip_path):
                os.remove(zip_path)
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
            raise e
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载报警图像失败: {e}")
        raise HTTPException(status_code=500, detail=f"下载报警图像失败: {str(e)}")

@router.get("/download-image/{alarm_file_id}", name="单独下载报警图像")
async def download_single_alarm_image(
    alarm_file_id: int,
    db: Session = Depends(get_db)
):
    """
    下载单个报警图像文件
    直接返回图像文件，支持浏览器直接下载
    """
    try:
        # 查询报警文件记录
        alarm_file = db.query(AlarmFileModel).filter(AlarmFileModel.id == alarm_file_id).first()
        
        if not alarm_file:
            raise HTTPException(status_code=404, detail="报警图像文件不存在")
        
        # 检查文件是否存在
        if not os.path.exists(alarm_file.file_path):
            raise HTTPException(status_code=404, detail="图像文件不存在")
        
        # 获取关联的摄像头和算法信息（用于文件命名）
        camera = db.query(CameraModel).filter(CameraModel.id == alarm_file.camera_id).first()
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.id == alarm_file.algorithm_id).first()
        
        # 构建用户友好的中文文件名
        camera_name = camera.camera_name if camera else "未知摄像头"
        algorithm_name = algorithm.algorithm_name if algorithm else "未知算法"
        file_type = "结果图" if alarm_file.is_result_image else "原图"
        alarm_time = alarm_file.create_time.strftime("%Y%m%d_%H%M%S") if alarm_file.create_time else "未知时间"
        
        # 获取文件扩展名
        file_ext = Path(alarm_file.file_path).suffix
        
        # 格式：摄像头名称-算法名称-报警时间_类型.jpg
        download_filename = f"{camera_name}-{algorithm_name}-{alarm_time}_{file_type}{file_ext}"
        
        print(f"📥 下载单个图像: {download_filename}")
        
        # 处理中文文件名编码 - 使用更安全的方式
        ascii_filename = f"alarm_image_{alarm_file.alarm_id}_{int(time.time())}{file_ext}"
        
        try:
            # URL编码中文文件名
            encoded_filename = urllib.parse.quote(download_filename, safe='')
            
            # 构建Content-Disposition头，避免编码问题
            content_disposition = f'attachment; filename="{ascii_filename}"; filename*=UTF-8\'\'{encoded_filename}'
        except Exception as encoding_error:
            print(f"⚠️ 文件名编码失败，使用ASCII文件名: {encoding_error}")
            content_disposition = f'attachment; filename="{ascii_filename}"'
        
        # 返回文件下载响应
        return FileResponse(
            path=alarm_file.file_path,
            filename=ascii_filename,  # 使用ASCII安全的文件名作为fallback
            media_type=alarm_file.file_type or "image/jpeg",
            headers={
                "Content-Disposition": content_disposition
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载单个报警图像失败: {e}")
        raise HTTPException(status_code=500, detail=f"下载单个报警图像失败: {str(e)}")

@router.get("/download-image-by-url", name="通过文件URL下载报警图像")
async def download_image_by_url(
    file_url: str = Query(..., description="图像文件URL"),
    db: Session = Depends(get_db)
):
    """
    通过文件URL下载报警图像
    兼容前端通过file_url直接下载的场景
    """
    try:
        # 查询匹配的报警文件记录
        alarm_file = db.query(AlarmFileModel).filter(AlarmFileModel.file_url == file_url).first()
        
        if not alarm_file:
            raise HTTPException(status_code=404, detail="报警图像文件不存在")
        
        # 调用单独下载接口
        return await download_single_alarm_image(alarm_file.id, db)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 通过URL下载报警图像失败: {e}")
        raise HTTPException(status_code=500, detail=f"通过URL下载报警图像失败: {str(e)}")

# 添加图像处理路由
@router.get("/image/{image_id}", name="获取优化后的图像")
async def get_optimized_image(
    image_id: int,
    size: Optional[str] = Query("medium", description="图像尺寸: thumbnail(150px), small(300px), medium(600px), large(1200px), original"),
    quality: Optional[int] = Query(85, description="JPEG质量 (1-100)"),
    db: Session = Depends(get_db)
):
    """
    获取优化后的图像 - 支持多种尺寸和质量
    自动缓存生成的图像以提高性能
    """
    try:
        # 查询图像记录
        alarm_file = db.query(AlarmFileModel).filter(AlarmFileModel.id == image_id).first()
        if not alarm_file:
            raise HTTPException(status_code=404, detail="图像不存在")
        
        if not os.path.exists(alarm_file.file_path):
            raise HTTPException(status_code=404, detail="图像文件不存在")
        
        # 定义尺寸映射
        size_map = {
            "thumbnail": 150,
            "small": 300, 
            "medium": 600,
            "large": 1200,
            "original": None
        }
        
        if size not in size_map:
            size = "medium"
        
        target_width = size_map[size]
        
        # 如果是原图，直接返回
        if size == "original":
            return FileResponse(
                path=alarm_file.file_path,
                media_type="image/jpeg",
                headers={
                    "Cache-Control": "public, max-age=86400",  # 缓存1天
                    "ETag": f'"{alarm_file.id}-{size}-{os.path.getmtime(alarm_file.file_path)}"'
                }
            )
        
        # 生成缓存文件路径 - 使用配置化路径
        from config.storage import storage_config
        cache_dir = str(storage_config.cache_dir)
        os.makedirs(cache_dir, exist_ok=True)
        cache_filename = f"alarm_{image_id}_{size}_q{quality}.jpg"
        cache_path = os.path.join(cache_dir, cache_filename)
        
        # 检查缓存是否存在且有效
        if os.path.exists(cache_path):
            cache_mtime = os.path.getmtime(cache_path)
            original_mtime = os.path.getmtime(alarm_file.file_path)
            if cache_mtime > original_mtime:
                # 缓存有效，直接返回
                return FileResponse(
                    path=cache_path,
                    media_type="image/jpeg",
                    headers={
                        "Cache-Control": "public, max-age=86400",
                        "ETag": f'"{alarm_file.id}-{size}-{cache_mtime}"'
                    }
                )
        
        # 生成优化后的图像
        with Image.open(alarm_file.file_path) as img:
            # 转换为RGB（如果需要）
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # 计算新尺寸（保持宽高比）
            original_width, original_height = img.size
            if target_width < original_width:
                ratio = target_width / original_width
                new_height = int(original_height * ratio)
                img = img.resize((target_width, new_height), Image.Resampling.LANCZOS)
            
            # 保存优化后的图像
            img.save(cache_path, "JPEG", quality=quality, optimize=True)
        
        return FileResponse(
            path=cache_path,
            media_type="image/jpeg",
            headers={
                "Cache-Control": "public, max-age=86400",
                "ETag": f'"{alarm_file.id}-{size}-{os.path.getmtime(cache_path)}"'
            }
        )
        
    except Exception as e:
        print(f"❌ 获取优化图像失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取图像失败: {str(e)}")

@router.get("/cache/stats", name="获取缓存统计信息")
async def get_cache_stats():
    """
    获取图像缓存的统计信息
    用于监控性能和存储使用情况
    """
    try:
        from config.storage import storage_config
        cache_dir = str(storage_config.cache_dir)
        if not os.path.exists(cache_dir):
            return {
                "success": True,
                "data": {
                    "total_files": 0,
                    "total_size": 0,
                    "cache_dir": cache_dir,
                    "cache_exists": False
                }
            }
        
        total_files = 0
        total_size = 0
        file_types = {}
        
        for root, dirs, files in os.walk(cache_dir):
            for file in files:
                if file.endswith(('.jpg', '.jpeg', '.png')):
                    file_path = os.path.join(root, file)
                    file_size = os.path.getsize(file_path)
                    total_files += 1
                    total_size += file_size
                    
                    # 统计文件类型
                    if '_thumbnail_' in file:
                        file_types['thumbnail'] = file_types.get('thumbnail', 0) + 1
                    elif '_small_' in file:
                        file_types['small'] = file_types.get('small', 0) + 1
                    elif '_medium_' in file:
                        file_types['medium'] = file_types.get('medium', 0) + 1
                    elif '_large_' in file:
                        file_types['large'] = file_types.get('large', 0) + 1
        
        return {
            "success": True,
            "data": {
                "total_files": total_files,
                "total_size": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "file_types": file_types,
                "cache_dir": cache_dir,
                "cache_exists": True
            }
        }
        
    except Exception as e:
        print(f"❌ 获取缓存统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取缓存统计失败: {str(e)}")

@router.delete("/cache/clear", name="清理图像缓存")
async def clear_image_cache(
    older_than_days: Optional[int] = Query(7, description="清理几天前的缓存文件"),
    size_filter: Optional[str] = Query(None, description="只清理特定尺寸的缓存: thumbnail, small, medium, large")
):
    """
    清理图像缓存文件
    可以按时间和尺寸进行筛选清理
    """
    try:
        from config.storage import storage_config
        cache_dir = str(storage_config.cache_dir)
        if not os.path.exists(cache_dir):
            return {
                "success": True,
                "message": "缓存目录不存在",
                "data": {
                    "deleted_files": 0,
                    "freed_space": 0
                }
            }
        
        cutoff_time = time.time() - (older_than_days * 24 * 60 * 60)
        deleted_files = 0
        freed_space = 0
        
        for root, dirs, files in os.walk(cache_dir):
            for file in files:
                if file.endswith(('.jpg', '.jpeg', '.png')):
                    file_path = os.path.join(root, file)
                    file_mtime = os.path.getmtime(file_path)
                    
                    # 检查时间条件
                    if file_mtime > cutoff_time:
                        continue
                    
                    # 检查尺寸条件
                    if size_filter and f'_{size_filter}_' not in file:
                        continue
                    
                    try:
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        deleted_files += 1
                        freed_space += file_size
                        print(f"✅ 删除缓存文件: {file}")
                    except Exception as e:
                        print(f"⚠️ 删除缓存文件失败: {file}, 错误: {e}")
        
        return {
            "success": True,
            "message": f"缓存清理完成",
            "data": {
                "deleted_files": deleted_files,
                "freed_space": freed_space,
                "freed_space_mb": round(freed_space / (1024 * 1024), 2),
                "filter": {
                    "older_than_days": older_than_days,
                    "size_filter": size_filter
                }
            }
        }
        
    except Exception as e:
        print(f"❌ 清理缓存失败: {e}")
        raise HTTPException(status_code=500, detail=f"清理缓存失败: {str(e)}")