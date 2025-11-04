# Sentinel Vision API 接口文档

## 📖 **API 概览**

Sentinel Vision 平台提供RESTful API和WebSocket接口，支持摄像头管理、算法配置、报警处理等功能。

### 基础信息
- **Base URL**: `http://localhost:8000` (开发环境)
- **API Version**: v1
- **Content-Type**: `application/json`
- **认证方式**: 暂无 (后续可添加JWT)

---

## 🎥 **摄像头管理 API**

### 1. 获取摄像头列表
```http
GET /api/cameras/list-cameras
```

**响应示例:**
```json
{
  "success": true,
  "data": [
    {
      "id": "real_rtsp_camera_001",
      "name": "测试摄像头",
      "description": "用于测试的RTSP摄像头",
      "rtsp_url": "rtsp://example.com/stream",
      "status": "在线",
      "created_at": "2025-01-06T10:30:00Z",
      "algorithms": {
        "fire_detection": true,
        "person_detection": false
      }
    }
  ]
}
```

### 2. 添加摄像头
```http
POST /api/cameras/add-camera
```

**请求体:**
```json
{
  "name": "新摄像头",
  "description": "摄像头描述",
  "rtsp_url": "rtsp://192.168.1.100:554/stream"
}
```

### 3. 更新摄像头信息
```http
PUT /api/cameras/{camera_id}
```

**请求体:**
```json
{
  "name": "更新后的名称",
  "description": "更新后的描述",
  "rtsp_url": "新的RTSP地址"
}
```

### 4. 删除摄像头
```http
DELETE /api/cameras/{camera_id}
```

### 5. 获取摄像头详情
```http
GET /api/cameras/{camera_id}
```

### 6. 测试摄像头连接
```http
POST /api/cameras/test-connection
```

**请求体:**
```json
{
  "camera_id": "real_rtsp_camera_001"
}
```

### 7. 批量测试摄像头连接
```http
POST /api/cameras/batch-test
```

### 8. 获取摄像头算法配置
```http
GET /api/cameras/{camera_id}/algorithms
```

### 9. 切换摄像头算法开关
```http
POST /api/cameras/{camera_id}/algorithms/toggle
```

**请求体:**
```json
{
  "camera_id": "real_rtsp_camera_001",
  "algorithm_id": "fire_detection",
  "enabled": true
}
```

### 10. 获取摄像头算法参数
```http
GET /api/cameras/{camera_id}/algorithms/{algorithm_id}/params
```

### 11. 更新摄像头算法参数
```http
POST /api/cameras/{camera_id}/algorithms/{algorithm_id}/params
```

**请求体:**
```json
{
  "camera_id": "real_rtsp_camera_001",
  "algorithm_id": "fire_detection",
  "params": {
    "sensitivity": 0.8,
    "cooldown_time": 30,
    "schedule": {
      "monday": {"start": "09:00", "end": "18:00"}
    }
  }
}
```

### 12. 获取算法默认参数
```http
GET /api/cameras/{camera_id}/algorithms/{algorithm_id}/params/default
```

### 13. 关闭摄像头所有算法
```http
POST /api/cameras/{camera_id}/algorithms/disable-all
```

### 14. 重置算法参数
```http
POST /api/cameras/{camera_id}/algorithms/{algorithm_id}/reset-to-original
```

---

## 🧠 **算法管理 API**

### 1. 获取算法列表
```http
GET /api/algorithms/list-algorithms
```

**响应示例:**
```json
{
  "success": true,
  "data": [
    {
      "algorithm_id": "fire_detection",
      "algorithm_name": "火焰检测",
      "algorithm_description": "实时火焰检测算法",
      "algorithm_version": "1.0.0",
      "algorithm_status": true,
      "file_path": "/path/to/fire_detection.py"
    }
  ]
}
```

### 2. 获取算法详情
```http
GET /api/algorithms/{algorithm_id}
```

### 3. 添加算法
```http
POST /api/algorithms/add-algorithm
```

**请求体:**
```json
{
  "algorithm_id": "new_algorithm",
  "algorithm_name": "新算法",
  "algorithm_description": "算法描述",
  "algorithm_version": "1.0.0",
  "file_path": "/path/to/algorithm.py"
}
```

### 4. 更新算法
```http
PUT /api/algorithms/{algorithm_id}
```

### 5. 删除算法
```http
DELETE /api/algorithms/{algorithm_id}
```

### 6. 切换算法状态
```http
POST /api/algorithms/{algorithm_id}/toggle-status
```

### 7. 全局切换算法开关
```http
POST /api/algorithms/global-toggle
```

**请求体:**
```json
{
  "algorithm_id": "fire_detection",
  "enabled": true
}
```

### 8. 获取算法当前参数
```http
GET /api/algorithms/{algorithm_id}/params/default
```

### 9. 更新算法当前参数
```http
POST /api/algorithms/{algorithm_id}/params/default
```

### 10. 获取算法参数结构
```http
GET /api/algorithms/{algorithm_id}/params/schema
```

### 11. 添加算法参数定义
```http
POST /api/algorithms/{algorithm_id}/params/definitions
```

### 12. 初始化默认算法
```http
POST /api/algorithms/init-defaults
```

### 13. 获取算法统计信息
```http
GET /api/algorithms/stats/summary
```

### 14. 重置算法原始参数
```http
POST /api/algorithms/{algorithm_id}/reset-original-to-default
```

### 15. 获取算法使用情况
```http
GET /api/algorithms/{algorithm_id}/usage
```

---

## 🚨 **报警管理 API**

### 1. 查询报警图像
```http
GET /api/alarms/query-alarms
```

**查询参数:**
- `camera_id`: 摄像头ID (可选)
- `algorithm_id`: 算法ID (可选)
- `alarm_id`: 报警ID (可选)
- `is_result_image`: 图像类型，true为结果图，false为原图 (可选)
- `start_date`: 开始日期 (可选)
- `end_date`: 结束日期 (可选)
- `days_back`: 查询最近几天的数据 (可选)
- `limit`: 返回数量限制 (默认100)
- `offset`: 偏移量 (默认0)

**响应示例:**
```json
{
  "success": true,
  "message": "查询成功",
  "data": [
    {
      "id": 1,
      "alarm_id": "alarm_123",
      "is_result_image": true,
      "image_type": "结果图",
      "file_url": "/images/alarm_123_result.jpg",
      "file_path": "/path/to/alarm_123_result.jpg",
      "file_size": 234567,
      "created_at": "2025-01-06T10:30:00+08:00",
      "camera_name": "测试摄像头",
      "algorithm_name": "火焰检测"
    }
  ],
  "pagination": {
    "total": 150,
    "returned": 50,
    "offset": 0,
    "limit": 50,
    "has_more": true
  }
}
```

### 2. 删除报警图像
```http
DELETE /api/alarms/delete-alarms?confirm=true
```

**查询参数:** (至少提供一个筛选条件)
- `camera_id`: 摄像头ID
- `algorithm_id`: 算法ID
- `alarm_id`: 报警ID
- `is_result_image`: 图像类型
- `start_date`: 开始日期
- `end_date`: 结束日期
- `days_back`: 删除最近几天的数据
- `confirm`: 必须设置为true确认删除

### 3. 批量下载报警图像
```http
POST /api/alarms/download-alarms
```

**请求体:**
```json
{
  "alarms": [
    {
      "alarm_id": "alarm_123",
      "include_original": true,
      "include_result": true
    }
  ],
  "filename": "alarm_images"
}
```

### 4. 下载单个报警图像
```http
GET /api/alarms/download-image/{alarm_file_id}
```

### 5. 通过URL下载报警图像
```http
GET /api/alarms/download-image-by-url?file_url={file_url}
```

### 6. 获取优化后的图像
```http
GET /api/alarms/image/{image_id}
```

**查询参数:**
- `size`: 图像尺寸 (thumbnail/small/medium/large/original, 默认medium)
- `quality`: JPEG质量 (1-100, 默认85)

### 7. 获取缓存统计信息
```http
GET /api/alarms/cache/stats
```

**响应示例:**
```json
{
  "success": true,
  "data": {
    "total_files": 1234,
    "total_size": 52428800,
    "total_size_mb": 50.0,
    "file_types": {
      "thumbnail": 456,
      "small": 234,
      "medium": 234,
      "large": 310
    },
    "cache_exists": true
  }
}
```

### 8. 清理图像缓存
```http
DELETE /api/alarms/cache/clear
```

**查询参数:**
- `older_than_days`: 清理几天前的缓存文件 (默认7)
- `size_filter`: 只清理特定尺寸的缓存 (可选)

---

## ⚙️ **系统管理 API**

### 1. 获取系统状态
```http
GET /api/system/system-status
```

**响应示例:**
```json
{
  "success": true,
  "data": {
    "platform_name": "Sentinel Vision",
    "version": "1.0.0",
    "status": "运行中",
    "uptime": "2天3小时45分钟",
    "cameras": {
      "total": 5,
      "online": 3,
      "offline": 2
    },
    "algorithms": {
      "total": 3,
      "enabled": 2,
      "disabled": 1
    }
  }
}
```

### 2. 启动摄像头视频流
```http
POST /api/system/streams/{camera_id}/start
```

### 3. 停止摄像头视频流
```http
POST /api/system/streams/{camera_id}/stop
```

### 4. 批量启动所有视频流
```http
POST /api/system/streams/start-all
```

### 5. 批量停止所有视频流
```http
POST /api/system/streams/stop-all
```

### 6. 获取视频流状态
```http
GET /api/system/streams-status
```

---

## 🔌 **WebSocket 接口**

### 1. 实时视频流
```
WebSocket: /ws/live/{camera_id}
```

**用途**: 接收指定摄像头的实时视频帧

**消息格式:**
```json
{
  "type": "video_frame",
  "camera_id": "real_rtsp_camera_001",
  "timestamp": "2025-01-06T10:30:00Z",
  "frame_data": "base64编码的图像数据"
}
```

### 2. 实时报警推送
```
WebSocket: /ws/alarms
```

**用途**: 接收实时报警通知

**消息格式:**
```json
{
  "type": "new_alarm",
  "alarm_id": "alarm_123",
  "camera_id": "real_rtsp_camera_001",
  "algorithm_id": "fire_detection",
  "timestamp": "2025-01-06T10:30:00Z",
  "image_url": "/images/alarm_123_result.jpg",
  "confidence": 0.85
}
```

---

## 📝 **错误响应格式**

### 标准错误响应
```json
{
  "success": false,
  "error": "错误类型",
  "message": "详细错误信息",
  "details": "额外的错误详情"
}
```

### 常见错误码
- `400 Bad Request`: 请求参数错误
- `404 Not Found`: 资源不存在
- `500 Internal Server Error`: 服务器内部错误
- `422 Unprocessable Entity`: 数据验证失败

---

## 🔧 **开发调试**

### 启动开发服务器
```bash
cd /path/to/Sentinel-Vision-New
python main.py
```

### API文档地址
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### 测试WebSocket连接
```javascript
// 测试实时报警
const ws = new WebSocket('ws://localhost:8000/ws/alarms');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('收到报警:', data);
};

// 测试视频流
const videoWs = new WebSocket('ws://localhost:8000/ws/live/real_rtsp_camera_001');
videoWs.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('收到视频帧:', data.timestamp);
};
```

---

## 📊 **性能优化**

### 图像处理优化
- 支持多种图像尺寸 (thumbnail/small/medium/large/original)
- 自动缓存处理结果
- HTTP缓存头优化 (1天缓存)
- ETag支持避免重复下载

### 查询优化
- 支持分页查询 (limit/offset)
- 多层级筛选 (摄像头/算法/时间/类型)
- 数据库索引优化

### WebSocket优化  
- 连接池管理
- 自动重连机制
- 数据压缩传输

---

## 🛡️ **安全建议**

### 生产环境配置
1. **启用HTTPS**: 配置SSL证书
2. **添加认证**: 实现JWT token验证
3. **限制访问**: 配置CORS和IP白名单
4. **数据验证**: 严格验证所有输入参数
5. **日志监控**: 记录所有API访问日志

### 示例安全配置
```python
# 启用CORS
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# 添加认证中间件
from fastapi.security import HTTPBearer
security = HTTPBearer()
```

---

## 📚 **相关文档**

- [项目使用说明](./README.md) - 项目介绍和快速开始
- [项目结构说明](./PROJECT_STRUCTURE.md) - 详细的项目架构
- [数据库设计文档](./DATABASE_DESIGN.md) - 完整的数据库设计
- [性能优化指南](./PERFORMANCE_OPTIMIZATION.md) - 性能优化策略
- [文件清理分析](./FILE_CLEANUP_ANALYSIS.md) - 项目文件整理

---

## 📞 **技术支持**

如有问题或建议，请联系开发团队。

**最后更新**: 2025年7月1日 