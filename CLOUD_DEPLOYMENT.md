# 🚀 Sentinel Vision 云服务器部署文档

本文档详细介绍如何在云服务器上部署 Sentinel Vision 后端API服务。

## 📋 部署要求

- **端口**: 9001
- **图像存储路径**: `/gcl/sentinel_vision/images`
- **外部访问**: 需要外部IP能调用API接口
- **操作系统**: Linux (Ubuntu/CentOS 等)

## 🔧 环境准备

### 1. 系统要求

```bash
# 检查系统信息
uname -a
cat /etc/os-release

# 更新系统包
sudo apt update && sudo apt upgrade -y  # Ubuntu/Debian
# 或
sudo yum update -y                      # CentOS/RHEL
```

### 2. 安装Python 3.9+

```bash
# Ubuntu/Debian
sudo apt install python3 python3-pip python3-venv -y

# CentOS/RHEL
sudo yum install python3 python3-pip -y

# 验证Python版本
python3 --version
# 确保版本 >= 3.9
```

### 3. 安装系统依赖

```bash
# 图像处理和视频处理依赖
sudo apt install -y libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 \
    libxrender-dev libgomp1 libgtk-3-0 libavcodec-dev libavformat-dev \
    libswscale-dev libv4l-dev libxvidcore-dev libx264-dev

# 或 CentOS
sudo yum install -y mesa-libGL glib2 libSM libXext libXrender \
    libgomp gtk3 ffmpeg-devel opencv-devel
```

## 📁 代码部署

### 1. 创建部署目录

```bash
# 创建项目目录
sudo mkdir -p /opt/sentinel_vision
sudo chown $USER:$USER /opt/sentinel_vision

# 进入目录
cd /opt/sentinel_vision
```

### 2. 上传代码

```bash
# 方法1: 使用git (推荐)
git clone <your_repository_url> .

# 方法2: 使用scp上传
# 在本地执行:
# scp -r /path/to/Sentinel-Vision-New/* user@server:/opt/sentinel_vision/

# 方法3: 使用rsync
# rsync -avz /path/to/Sentinel-Vision-New/ user@server:/opt/sentinel_vision/
```

### 3. 设置Python虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt
```

## 🗂️ 存储路径配置

### 1. 创建存储目录

```bash
# 创建图像存储目录
sudo mkdir -p /gcl/sentinel_vision/images
sudo mkdir -p /gcl/sentinel_vision/images/cache
sudo mkdir -p /gcl/sentinel_vision/logs
sudo mkdir -p /gcl/sentinel_vision/data

# 设置权限
sudo chown -R $USER:$USER /gcl/sentinel_vision
chmod -R 755 /gcl/sentinel_vision
```

### 2. 创建环境配置文件

```bash
# 创建生产环境配置
cat > .env << 'EOF'
# ===========================================
# 生产环境配置
# ===========================================

# 环境类型
ENVIRONMENT=production

# API服务配置
API_HOST=0.0.0.0
API_PORT=9001
API_RELOAD=false
API_LOG_LEVEL=info

# 存储路径配置
IMAGES_STORAGE_PATH=/gcl/sentinel_vision/images
DATABASE_STORAGE_PATH=/gcl/sentinel_vision/data
CACHE_STORAGE_PATH=/gcl/sentinel_vision/images/cache
LOGS_STORAGE_PATH=/gcl/sentinel_vision/logs
IMAGES_URL_PREFIX=/images

# 数据库配置
DATABASE_FILENAME=vision_platform.db

# Python配置
PYTHONPATH=/opt/sentinel_vision
PYTHONUNBUFFERED=1
EOF
```

## 🚀 服务启动

### 1. 测试启动

```bash
# 进入项目目录
cd /opt/sentinel_vision

# 激活虚拟环境
source venv/bin/activate

# 检查环境
./start.sh --check

# 测试启动 (前台，用于调试)
./start.sh -p 9001 \
    --images-path /gcl/sentinel_vision/images \
    --database-path /gcl/sentinel_vision/data \
    --cache-path /gcl/sentinel_vision/images/cache \
    --logs-path /gcl/sentinel_vision/logs \
    --no-reload \
    --log-level info

# Ctrl+C 停止测试
```

### 2. 生产环境启动

```bash
# 后台启动
./start.sh -p 9001 \
    --images-path /gcl/sentinel_vision/images \
    --database-path /gcl/sentinel_vision/data \
    --cache-path /gcl/sentinel_vision/images/cache \
    --logs-path /gcl/sentinel_vision/logs \
    --no-reload \
    --background

# 检查进程
ps aux | grep "python3 main.py"

# 查看日志
tail -f sentinel_vision.log
```

## 🔥 防火墙配置

### 1. 开放端口

```bash
# Ubuntu/Debian (ufw)
sudo ufw allow 9001/tcp
sudo ufw status

# CentOS/RHEL (firewalld)
sudo firewall-cmd --permanent --add-port=9001/tcp
sudo firewall-cmd --reload
sudo firewall-cmd --list-ports

# 或使用iptables
sudo iptables -A INPUT -p tcp --dport 9001 -j ACCEPT
sudo iptables-save > /etc/iptables/rules.v4  # Ubuntu
```

### 2. 验证网络连接

```bash
# 检查端口监听
sudo netstat -tlnp | grep 9001
# 或
sudo ss -tlnp | grep 9001

# 本地测试
curl http://localhost:9001/
curl http://localhost:9001/docs
```

## 🌐 外部访问测试

### 1. API接口测试

```bash
# 替换 YOUR_SERVER_IP 为实际服务器IP
SERVER_IP="YOUR_SERVER_IP"

# 测试基本API
curl http://$SERVER_IP:9001/

# 测试API文档
curl http://$SERVER_IP:9001/docs

# 测试摄像头接口
curl http://$SERVER_IP:9001/api/cameras/list-cameras

# 测试算法接口
curl http://$SERVER_IP:9001/api/algorithms/list-algorithms
```

### 2. 浏览器访问

打开浏览器访问以下地址（替换为您的服务器IP）：

- **API信息**: `http://YOUR_SERVER_IP:9001/`
- **API文档**: `http://YOUR_SERVER_IP:9001/docs`
- **交互式文档**: `http://YOUR_SERVER_IP:9001/redoc`

## 🛠️ 系统服务配置（可选）

### 1. 创建Systemd服务

```bash
# 创建服务文件
sudo tee /etc/systemd/system/sentinel-vision.service > /dev/null << 'EOF'
[Unit]
Description=Sentinel Vision API Service
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
Group=YOUR_USERNAME
WorkingDirectory=/opt/sentinel_vision
Environment=PATH=/opt/sentinel_vision/venv/bin
Environment=PYTHONPATH=/opt/sentinel_vision
EnvironmentFile=/opt/sentinel_vision/.env
ExecStart=/opt/sentinel_vision/venv/bin/python main.py
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# 替换用户名
sudo sed -i "s/YOUR_USERNAME/$USER/g" /etc/systemd/system/sentinel-vision.service
```

### 2. 启用和管理服务

```bash
# 重新加载systemd
sudo systemctl daemon-reload

# 启用服务
sudo systemctl enable sentinel-vision

# 启动服务
sudo systemctl start sentinel-vision

# 查看状态
sudo systemctl status sentinel-vision

# 查看日志
sudo journalctl -u sentinel-vision -f

# 停止服务
sudo systemctl stop sentinel-vision
```

## 📊 监控和日志

### 1. 日志监控

```bash
# 实时查看应用日志
tail -f /gcl/sentinel_vision/logs/*.log

# 查看系统服务日志
sudo journalctl -u sentinel-vision -f

# 日志轮转配置
sudo tee /etc/logrotate.d/sentinel-vision > /dev/null << 'EOF'
/gcl/sentinel_vision/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 YOUR_USERNAME YOUR_USERNAME
    postrotate
        systemctl reload sentinel-vision
    endscript
}
EOF

sudo sed -i "s/YOUR_USERNAME/$USER/g" /etc/logrotate.d/sentinel-vision
```

### 2. 性能监控

```bash
# 监控服务资源使用
top -p $(pgrep -f "python3 main.py")

# 磁盘使用监控
df -h /gcl/sentinel_vision

# 内存使用
free -h

# 监控API响应
watch -n 5 'curl -s http://localhost:9001/ | jq .'
```

## 🔧 故障排查

### 1. 常见问题

```bash
# 问题1: 端口被占用
sudo netstat -tlnp | grep 9001
sudo lsof -i :9001

# 问题2: 权限问题
ls -la /gcl/sentinel_vision/
sudo chown -R $USER:$USER /gcl/sentinel_vision

# 问题3: Python依赖问题
source venv/bin/activate
pip list
pip install -r requirements.txt

# 问题4: 数据库问题
ls -la /gcl/sentinel_vision/data/
python3 -c "from config.database import get_db; print('Database OK')"
```

### 2. 日志分析

```bash
# 查看错误日志
grep -i error /gcl/sentinel_vision/logs/*.log

# 查看最近的访问日志
tail -100 sentinel_vision.log | grep -E "(GET|POST|PUT|DELETE)"

# 性能分析
grep -i "slow" /gcl/sentinel_vision/logs/*.log
```

## 🔄 更新和维护

### 1. 应用更新

```bash
# 停止服务
./stop.sh
# 或
sudo systemctl stop sentinel-vision

# 备份数据
cp -r /gcl/sentinel_vision/data /gcl/sentinel_vision/data.backup.$(date +%Y%m%d_%H%M%S)

# 更新代码
git pull origin main
# 或重新上传代码

# 更新依赖
source venv/bin/activate
pip install -r requirements.txt

# 重启服务
sudo systemctl start sentinel-vision
# 或使用启动脚本
```

### 2. 定期维护

```bash
# 创建维护脚本
cat > /opt/sentinel_vision/maintenance.sh << 'EOF'
#!/bin/bash

echo "$(date): 开始维护任务"

# 清理缓存
find /gcl/sentinel_vision/images/cache -name "*.jpg" -mtime +7 -delete

# 清理旧日志
find /gcl/sentinel_vision/logs -name "*.log.*" -mtime +30 -delete

# 数据库优化
sqlite3 /gcl/sentinel_vision/data/vision_platform.db "VACUUM;"

# 磁盘使用报告
df -h /gcl/sentinel_vision

echo "$(date): 维护任务完成"
EOF

chmod +x /opt/sentinel_vision/maintenance.sh

# 添加到crontab (每天凌晨2点执行)
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/sentinel_vision/maintenance.sh >> /gcl/sentinel_vision/logs/maintenance.log 2>&1") | crontab -
```

## ✅ 部署验证清单

- [ ] Python 3.9+ 已安装
- [ ] 依赖包已安装
- [ ] 存储目录已创建并设置权限
- [ ] 环境配置文件已创建
- [ ] 服务可以正常启动
- [ ] 端口9001已开放
- [ ] 本地API访问正常
- [ ] 外部API访问正常
- [ ] 日志记录正常
- [ ] 系统服务已配置（可选）
- [ ] 监控和维护脚本已设置

## 📞 技术支持

如果遇到问题，请提供以下信息：

1. 操作系统版本: `cat /etc/os-release`
2. Python版本: `python3 --version`
3. 错误日志: `tail -50 /gcl/sentinel_vision/logs/*.log`
4. 服务状态: `sudo systemctl status sentinel-vision`
5. 网络状态: `sudo netstat -tlnp | grep 9001`

---

🎉 **恭喜！您已完成 Sentinel Vision 的云服务器部署！**

访问地址: `http://YOUR_SERVER_IP:9001/docs` 