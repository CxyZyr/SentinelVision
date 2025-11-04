#!/usr/bin/env python3
"""
Sentinel Vision 机器视觉推理平台 - 主应用程序
负责平台启动、路由注册、中间件配置
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import asyncio

# 🔧 全局设置OpenCV使用TCP协议
os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'rtsp_transport;tcp'
print(f"🔧 已设置全局TCP协议: OPENCV_FFMPEG_CAPTURE_OPTIONS={os.environ.get('OPENCV_FFMPEG_CAPTURE_OPTIONS')}")

# 创建FastAPI应用
app = FastAPI(
    title="Sentinel Vision 机器视觉推理平台", 
    version="3.0.0",
    description="基于FastAPI的智能视觉监控平台，支持实时视频流处理、算法推理、报警管理"
)

# 添加CORS中间件
# 生产环境建议配置具体的前端域名
FRONTEND_ORIGINS = [
    "http://localhost:3000",           # 本地开发
    "http://localhost:3001",           # 本地开发备用
    "*",                               # 开发阶段允许所有域名，生产环境应指定具体域名
    # "http://前端服务器IP:3000",        # 生产环境前端地址
    # "https://your-frontend-domain.com", # 生产环境域名
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====== 导入和注册路由 ======
from router.camera_routes import router as camera_router
from router.algorithm_routes import router as algorithm_router
from router.alarm_routes import router as alarm_router
from router.system_routes import router as system_router

# 注册所有路由
app.include_router(camera_router)
app.include_router(algorithm_router)
app.include_router(alarm_router)
app.include_router(system_router)

print("✅ 所有API路由注册完成")

# ====== 静态文件服务 ======
# 导入存储配置
from config.storage import storage_config

# 挂载图像文件 - 使用配置化路径
app.mount(storage_config.images_url_prefix, StaticFiles(directory=str(storage_config.images_dir)), name="images")
print(f"✅ 图像文件服务已启用: {storage_config.images_url_prefix} -> {storage_config.images_dir}")

# ====== 导入全局服务 ======
from serve.video.stream_manager import stream_manager

# ====== WebSocket路由 ======
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/alarms")
async def websocket_alarms_endpoint(websocket: WebSocket):
    """WebSocket接口用于实时推送报警图像"""
    await websocket.accept()
    stream_manager.websocket_broadcaster.add_alarm_connection(websocket)
    
    try:
        while True:
            # 保持连接活跃
            await websocket.receive_text()
    except WebSocketDisconnect:
        stream_manager.websocket_broadcaster.remove_alarm_connection(websocket)
    except Exception as e:
        print(f"⚠️  报警WebSocket连接异常: {e}")
        stream_manager.websocket_broadcaster.remove_alarm_connection(websocket)

@app.websocket("/ws/live/{camera_id}")
async def websocket_live_stream_endpoint(websocket: WebSocket, camera_id: str):
    """WebSocket接口用于单个摄像头的实时视频流"""
    await websocket.accept()
    stream_manager.websocket_broadcaster.add_live_connection(camera_id, websocket)
    
    try:
        while True:
            # 保持连接活跃
            await websocket.receive_text()
    except WebSocketDisconnect:
        stream_manager.websocket_broadcaster.remove_live_connection(camera_id, websocket)
    except Exception as e:
        print(f"⚠️  实时视频WebSocket连接异常: {e}")
        stream_manager.websocket_broadcaster.remove_live_connection(camera_id, websocket)

# ====== API根路由 ======
@app.get("/")
async def read_root():
    """API根路径 - 返回系统信息"""
    from config.storage import storage_config
    return {
        "name": "Sentinel Vision API",
        "version": "1.0.0",
        "description": "机器视觉推理平台后端API",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc",
        "storage_info": {
            "images_dir": str(storage_config.images_dir),
            "images_url_prefix": storage_config.images_url_prefix,
            "database_path": storage_config.database_path
        }
    }

# ====== 应用生命周期事件 ======

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    print("🚀 Sentinel Vision 后端API启动中...")
    
    # 初始化数据库
    try:
        from db_init import init_database
        init_database()
        print("✅ 数据库初始化完成")
    except Exception as e:
        print(f"⚠️  数据库初始化失败: {e}")
    
    # 自动恢复在线摄像头的视频流
    try:
        from config.database import get_db
        from db_model.vision_platform import Camera as CameraModel, CameraStatus
        
        db = next(get_db())
        online_cameras = db.query(CameraModel).filter(
            CameraModel.status == CameraStatus.ONLINE
        ).all()
        
        if online_cameras:
            print(f"🔄 发现 {len(online_cameras)} 个在线摄像头，正在恢复视频流...")
            for camera in online_cameras:
                asyncio.create_task(
                    stream_manager.start_camera_stream(camera.camera_id, db)
                )
                print(f"🎥 恢复摄像头视频流: {camera.camera_name} ({camera.camera_id[:8]})")
        else:
            print("📹 未发现需要恢复的在线摄像头")
            
    except Exception as e:
        print(f"⚠️  恢复摄像头视频流失败: {e}")
    
    print("🎉 Sentinel Vision 后端API启动完成！")
    PORT = int(os.getenv("API_PORT", "8000"))
    print(f"📡 API文档地址: http://localhost:{PORT}/docs")

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    print("🛑 Sentinel Vision 后端API关闭中...")
    
    # 停止所有视频流
    try:
        await stream_manager.stop_all_streams()
        print("✅ 所有视频流已停止")
    except Exception as e:
        print(f"⚠️  停止视频流失败: {e}")
    
    print("👋 Sentinel Vision 后端API已关闭")

# ====== 主程序入口 ======
if __name__ == "__main__":
    import uvicorn
    
    # 从环境变量获取配置
    HOST = os.getenv("API_HOST", "0.0.0.0")
    PORT = int(os.getenv("API_PORT", "9001"))
    RELOAD = os.getenv("API_RELOAD", "true").lower() == "true"
    LOG_LEVEL = os.getenv("API_LOG_LEVEL", "info")
    
    print("🔥 启动 Sentinel Vision 后端API...")
    print(f"🌐 访问地址: http://localhost:{PORT}")
    print(f"📚 API文档: http://localhost:{PORT}/docs")
    print(f"🔧 API信息: http://localhost:{PORT}/")
    
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=RELOAD,
        log_level=LOG_LEVEL
    ) 
