# 🔭 Sentinel Vision - 机器视觉推理后端

<div align="center">

**智能视觉监控后端 • 实时算法推理 • 配置化存储**

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)](https://fastapi.tiangolo.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-orange.svg)](https://sqlalchemy.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)

</div>

---

## 📖 **项目简介**

Sentinel Vision 后端是一个基于 **FastAPI** 的现代化机器视觉推理平台，专为多摄像头环境下的实时视觉算法部署和管理而设计。

### 🎯 **核心特性**

- 🎥 **多摄像头管理**: RTSP视频流接入，实时状态监控
- 🧠 **算法引擎**: 火焰检测、人员检测等AI算法
- ⚡ **实时推理**: WebSocket实时视频流和报警推送  
- 📊 **数据管理**: 报警图像存储、查询、批量下载
- 🔧 **参数配置**: 灵活的算法参数和运行时间段配置
- 💾 **配置化存储**: 支持本地、Docker、云环境的灵活存储配置
- 🚀 **性能优化**: 图像压缩、缓存机制、异步处理
- 🌐 **RESTful API**: 完整的API接口，支持前端分离架构

---

## 🏗️ **项目结构**

```
Sentinel-Vision-New/
├── 📁 config/                 # 配置模块
│   ├── database.py            # 数据库配置
│   └── storage.py             # 存储路径配置 ⭐
├── 📁 db_model/               # 数据模型
│   ├── users.py               # 用户模型
│   └── vision_platform.py    # 主要业务模型
├── 📁 router/                 # API路由
│   ├── alarm_routes.py        # 报警管理API
│   ├── camera_routes.py       # 摄像头管理API
│   ├── algorithm_routes.py    # 算法管理API
│   └── system_routes.py       # 系统管理API
├── 📁 serve/                  # 核心服务
│   ├── algorithms/            # 算法处理模块
│   ├── managers/              # 业务管理器
│   ├── video/                 # 视频处理模块
│   └── alarm_handler.py       # 报警处理器
├── 📁 images/                 # 图像存储目录 (可配置)
├── 📄 main.py                 # 应用入口
├── 📄 requirements.txt        # Python依赖
├── 📄 docker-compose.yml      # Docker配置
├── 📄 docker-compose.cloud.yml # 云环境Docker配置
├── 📄 env-example             # 环境变量示例
└── 📄 README.md               # 本文件
```

---

## 🚀 **快速开始**

### 📋 **系统要求**

```bash
Python: 3.9+
操作系统: Windows 10+ / macOS 10.15+ / Ubuntu 20.04+
内存: 4GB+ (推荐8GB)
存储: 5GB+ 可用空间
```

### ⚡ **本地开发**

```bash
# 1. 克隆项目
git clone <repository-url>
cd Sentinel-Vision-New

# 2. 安装依赖
pip install -r requirements.txt

# 3. 使用启动脚本 (推荐)
./start.sh                    # 默认配置启动
./start.sh -p 9000            # 自定义端口
./start.sh --help             # 查看所有选项

# 4. 或直接启动
python main.py

# 5. 访问服务
# API文档: http://localhost:8000/docs
# 后端API: http://localhost:8000/api
```

### 🚀 **启动脚本** ⭐

项目提供了灵活的启动脚本，支持多种配置选项：

```bash
# 基本使用
./start.sh                              # 默认配置启动
./start.sh --help                       # 查看帮助
./start.sh --check                      # 仅检查环境

# 端口和主机配置
./start.sh -p 9000                      # 自定义端口
./start.sh -h 127.0.0.1 -p 8080        # 自定义主机和端口

# 存储路径配置
./start.sh --images-path /data/images   # 自定义图像存储路径
./start.sh --database-path /data/db     # 自定义数据库路径
./start.sh --cache-path /data/cache     # 自定义缓存路径

# 运行模式
./start.sh --reload                     # 开发模式（热重载）
./start.sh --no-reload                  # 生产模式
./start.sh --background                 # 后台运行
./start.sh --log-level debug            # 调试级别日志

# 停止服务
./stop.sh                               # 停止后台运行的服务
```

### 🐳 **Docker部署**

#### 标准Docker部署
```bash
# 启动所有服务
docker-compose up -d

# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

#### 云环境部署
```bash
# 云环境配置
docker-compose -f docker-compose.cloud.yml up -d
```

#### 云服务器一键部署 🌟
```bash
# 上传代码到云服务器后，直接运行：
./cloud-deploy.sh                     # 使用默认配置（端口9001）
./cloud-deploy.sh --setup-service     # 设置为系统服务
./cloud-deploy.sh --help              # 查看所有选项
```

📖 **详细部署文档**: [CLOUD_DEPLOYMENT.md](CLOUD_DEPLOYMENT.md)  
🌐 **前后端分离部署**: [FRONTEND_BACKEND_SEPARATION.md](FRONTEND_BACKEND_SEPARATION.md)

---

## 🔧 **环境配置**

### 📁 **存储路径配置** ⭐

系统支持**配置化存储**，通过环境变量灵活配置存储位置：

```bash
# 复制环境变量示例
cp env-example .env

# 编辑配置
IMAGES_STORAGE_PATH=./images        # 图像存储路径
DATABASE_STORAGE_PATH=.             # 数据库存储路径  
CACHE_STORAGE_PATH=./images/cache   # 缓存存储路径
LOGS_STORAGE_PATH=./logs            # 日志存储路径
IMAGES_URL_PREFIX=/images           # 图像URL前缀
```

### 🌍 **不同环境配置**

#### 本地开发
```bash
# 使用默认配置
python main.py
```

#### 自定义路径
```bash
export IMAGES_STORAGE_PATH="/custom/images"
export DATABASE_STORAGE_PATH="/custom/db"
python main.py
```

#### Docker环境
```yaml
# docker-compose.yml 已预配置
environment:
  - IMAGES_STORAGE_PATH=/app/images
  - DATABASE_STORAGE_PATH=/app
  - CACHE_STORAGE_PATH=/app/images/cache
```

#### 云服务环境
```yaml
# docker-compose.cloud.yml
volumes:
  - /data/sentinel/images:/app/images
  - /data/sentinel/db:/app/data
environment:
  - IMAGES_STORAGE_PATH=/app/images
  - DATABASE_STORAGE_PATH=/app/data
```

---

## 📊 **API接口**

### 🎥 **摄像头管理**
```http
GET    /api/cameras/list-cameras     # 获取摄像头列表
POST   /api/cameras/add-camera       # 添加摄像头
PUT    /api/cameras/update-camera    # 更新摄像头
DELETE /api/cameras/delete-camera    # 删除摄像头
POST   /api/cameras/test-connection  # 测试连接
```

### 🧠 **算法管理**  
```http
GET    /api/algorithms/list-algorithms        # 获取算法列表
GET    /api/algorithms/get-algorithm-params   # 获取算法参数
POST   /api/algorithms/update-algorithm-params # 更新算法参数
POST   /api/algorithms/toggle-algorithm       # 启用/停用算法
```

### 🚨 **报警管理**
```http
GET    /api/alarms/query-alarms       # 查询报警记录
POST   /api/alarms/download-alarms    # 批量下载报警图像
DELETE /api/alarms/delete-alarms      # 批量删除报警记录
GET    /api/alarms/download-image/{id} # 下载单个图像
```

### 📈 **系统管理**
```http
GET    /api/system/health            # 系统健康检查
GET    /api/system/status            # 系统状态信息
POST   /api/system/restart           # 重启服务
```

---

## 🛠️ **核心功能**

### 🎥 **摄像头管理**
- 支持RTSP、HTTP等多种视频流格式
- 实时连接状态检测
- 批量连接测试
- 摄像头参数配置

### 🧠 **算法引擎**
- **火焰检测算法**: 实时火灾监控
- **人员检测算法**: 人员进出管理  
- **灵活参数配置**: 灵敏度、冷却时间等
- **时间段控制**: 支持每周7天独立配置

### 📊 **数据管理**
- **多维度查询**: 按摄像头、算法、时间筛选
- **批量操作**: 支持批量下载、删除
- **图像优化**: 自动缓存、多尺寸支持
- **性能优化**: 异步处理、智能压缩

### ⚡ **实时功能**
- **WebSocket推送**: 实时报警通知
- **视频流处理**: 实时算法推理
- **状态监控**: 摄像头连接状态实时更新

---

## 🔧 **配置文件说明**

### 📁 **主要配置文件**

#### `config/storage.py` - 存储配置 ⭐
```python
# 存储路径统一管理
# 支持环境变量动态配置
# 自动适配不同部署环境
```

#### `config/database.py` - 数据库配置
```python
# SQLite数据库配置
# 支持配置化数据库路径
# 自动表创建和迁移
```

#### `env-example` - 环境变量示例
```bash
# 完整的环境变量配置示例
# 包含所有可配置项说明
# 支持本地、Docker、云环境
```

#### `docker-compose.yml` - Docker配置
```yaml
# 标准Docker部署配置
# 包含nginx代理设置
# 预配置环境变量
```

#### `docker-compose.cloud.yml` - 云环境配置
```yaml
# 云环境专用配置
# 外部存储挂载
# 生产环境优化
```

---

## 🚀 **部署方案**

### 🏠 **本地部署**
适用于开发测试环境
```bash
python main.py
# 访问: http://localhost:8000
```

### 🐳 **容器部署**  
适用于生产环境
```bash
docker-compose up -d
# 访问: http://localhost:8080
```

### ☁️ **云服务部署**
适用于大规模生产环境
```bash
# 1. 准备存储目录
sudo mkdir -p /data/sentinel/{images,db,cache,logs}
sudo chown -R 1000:1000 /data/sentinel

# 2. 启动服务
docker-compose -f docker-compose.cloud.yml up -d
```

---

## 📈 **性能特性**

### 🚀 **优化功能**
- **异步处理**: 报警处理不阻塞视频流
- **图像缓存**: 多尺寸缓存，减少85%带宽使用
- **智能压缩**: 自动压缩优化，保持图像质量
- **懒加载**: 按需加载，提升响应速度

### 📊 **监控指标**
- 算法处理性能监控
- 摄像头连接状态统计
- 存储使用情况分析
- 缓存命中率统计

---

## 🔄 **更新日志**

### v2.0.0 (最新)
- ✅ **存储配置化**: 支持环境变量配置存储路径
- ✅ **前后端分离**: 独立的后端API服务
- ✅ **Docker优化**: 完善的容器化部署方案
- ✅ **性能提升**: 图像缓存和异步处理优化

### v1.x.x
- 基础功能实现
- 算法引擎集成
- WebSocket实时推送

---

## 📞 **技术支持**

### 🛠️ **常见问题**

**Q: 如何更改存储路径？**
```bash
# 方法1: 环境变量
export IMAGES_STORAGE_PATH="/new/path"

# 方法2: .env文件
echo "IMAGES_STORAGE_PATH=/new/path" >> .env
```

**Q: Docker部署失败？**
```bash
# 检查端口占用
docker-compose ps
netstat -tlnp | grep :8000

# 查看日志
docker-compose logs sentinel-vision-app
```

**Q: 算法不工作？**
- 检查摄像头连接状态
- 查看算法参数配置
- 确认运行时间段设置

### 📚 **文档链接**
- [存储配置指南](STORAGE_CONFIG_GUIDE.md)
- [API文档](http://localhost:8000/docs) (启动后访问)
- [项目结构说明](PROJECT_STRUCTURE.md)

---

<div align="center">

**🎉 Sentinel Vision - 让机器视觉更简单！**

</div> 