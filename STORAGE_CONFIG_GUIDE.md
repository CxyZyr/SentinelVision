# Sentinel Vision 存储配置指南

## 📋 概述

Sentinel Vision 现在支持**配置化存储路径**，允许您根据不同的部署环境（本地开发、Docker、云服务）灵活配置存储位置，无需修改代码。

## 🎯 主要特性

- ✅ **环境变量配置**: 通过环境变量轻松切换存储路径
- ✅ **多环境支持**: 本地开发、Docker、云服务环境自动适配
- ✅ **路径自动创建**: 系统自动创建所需的存储目录
- ✅ **URL动态生成**: 根据配置自动生成正确的访问URL
- ✅ **向后兼容**: 保持原有功能不变，默认使用原路径

## 📂 存储路径类型

| 存储类型 | 环境变量名 | 默认值 | 说明 |
|----------|------------|--------|------|
| 图像存储 | `IMAGES_STORAGE_PATH` | `images` | 存储报警图像和缓存 |
| 数据库存储 | `DATABASE_STORAGE_PATH` | `.` | 存储SQLite数据库文件 |
| 缓存存储 | `CACHE_STORAGE_PATH` | `images/cache` | 存储优化后的图像缓存 |
| 日志存储 | `LOGS_STORAGE_PATH` | `logs` | 存储系统日志文件 |
| URL前缀 | `IMAGES_URL_PREFIX` | `/images` | 图像访问的URL前缀 |

## 🚀 快速开始

### 1. 本地开发环境

使用默认配置（无需任何设置）：

```bash
# 直接运行，使用默认路径
python main.py
```

### 2. 自定义本地路径

```bash
# 设置环境变量
export IMAGES_STORAGE_PATH="/custom/images"
export DATABASE_STORAGE_PATH="/custom/db"
export CACHE_STORAGE_PATH="/custom/cache"

# 运行应用
python main.py
```

### 3. Docker环境

#### 标准Docker部署
```bash
# 使用标准Docker配置（自动设置环境变量）
docker-compose up -d
```

#### 云服务Docker部署
```bash
# 使用云环境配置
docker-compose -f docker-compose.cloud.yml up -d
```

## 📋 环境配置详细说明

### 本地开发环境

```bash
# 复制环境变量示例文件
cp env-example .env

# 编辑 .env 文件，设置本地路径
IMAGES_STORAGE_PATH=./data/images
DATABASE_STORAGE_PATH=./data/db
CACHE_STORAGE_PATH=./data/cache
LOGS_STORAGE_PATH=./data/logs
```

### Docker环境

标准Docker配置已在 `docker-compose.yml` 中预设：

```yaml
environment:
  - IMAGES_STORAGE_PATH=/app/images
  - DATABASE_STORAGE_PATH=/app
  - CACHE_STORAGE_PATH=/app/images/cache
  - LOGS_STORAGE_PATH=/app/logs
  - IMAGES_URL_PREFIX=/images
```

### 云服务环境

#### 方案1: 云盘挂载

```yaml
# docker-compose.cloud.yml
volumes:
  - /data/sentinel/images:/app/images
  - /data/sentinel/db:/app/data
  - /data/sentinel/cache:/app/images/cache
  - /data/sentinel/logs:/app/logs

environment:
  - IMAGES_STORAGE_PATH=/app/images
  - DATABASE_STORAGE_PATH=/app/data
```

#### 方案2: NFS存储

```yaml
volumes:
  - nfs-volume:/app/images
  - nfs-db-volume:/app/data
```

#### 方案3: 对象存储

对于对象存储（如阿里云OSS、AWS S3），需要额外的适配代码，暂不包含在此版本中。

## 🔧 配置验证

运行存储配置测试脚本：

```bash
# 测试当前存储配置
python test_storage_config.py
```

测试输出示例：
```
🚀 Sentinel Vision 存储配置测试
============================================================
🔧 当前环境变量:
  IMAGES_STORAGE_PATH = images
  DATABASE_STORAGE_PATH = .
  CACHE_STORAGE_PATH = images/cache
  ...

📋 当前存储配置:
==================================================
images_dir = /path/to/project/images
database_dir = /path/to/project
cache_dir = /path/to/project/images/cache
...

🎉 所有测试通过! 存储配置工作正常。
```

## 🌍 不同环境的部署指南

### 本地开发

```bash
# 1. 使用默认配置
python main.py

# 2. 使用自定义配置
export IMAGES_STORAGE_PATH="/home/user/sentinel/images"
python main.py
```

### Docker本地部署

```bash
# 标准部署
docker-compose up -d

# 访问地址
echo "应用: http://localhost:8000"
echo "前端: http://localhost:3000"
```

### 云服务部署

```bash
# 1. 准备云服务器存储目录
sudo mkdir -p /data/sentinel/{images,db,cache,logs}
sudo chown -R 1000:1000 /data/sentinel
sudo chmod -R 755 /data/sentinel

# 2. 部署应用
docker-compose -f docker-compose.cloud.yml up -d

# 3. 验证部署
docker-compose -f docker-compose.cloud.yml ps
```

## 🔗 nginx代理配置

nginx配置**无需修改**，已经支持动态路径：

```nginx
# nginx-docker.conf (已经配置好)
location /images/ {
    alias /var/www/images/;  # 映射到容器内路径
}
```

容器挂载关系：
```
宿主机路径 -> 容器内路径 -> nginx别名
/data/sentinel/images -> /app/images -> /var/www/images
```

## 🛠️ 高级配置

### 自定义存储配置类

```python
from config.storage import StorageConfig

# 创建自定义配置
custom_config = StorageConfig()

# 设置云环境
custom_config.set_cloud_environment(
    images_path="/data/sentinel/images",
    database_path="/data/sentinel/db"
)

# 获取配置信息
info = custom_config.get_environment_info()
print(info)
```

### 程序化路径管理

```python
from config.storage import get_images_dir, get_image_url, get_image_path

# 获取路径
images_dir = get_images_dir()
image_url = get_image_url("test.jpg")
image_path = get_image_path("test.jpg")
```

## 🚨 注意事项

### 权限要求

确保应用对存储目录有读写权限：

```bash
# 本地环境
chmod -R 755 /path/to/storage

# Docker环境
sudo chown -R 1000:1000 /data/sentinel
```

### 路径格式

- **相对路径**: 相对于项目根目录 (如: `images`, `data/images`)
- **绝对路径**: 系统绝对路径 (如: `/data/sentinel/images`)

### 数据库迁移

从旧路径迁移到新路径：

```bash
# 复制数据库文件
cp vision_platform.db /new/database/path/

# 复制图像文件
cp -r images/* /new/images/path/
```

## 🔄 迁移指南

### 从旧版本升级

1. **备份数据**:
   ```bash
   cp -r images images_backup
   cp vision_platform.db vision_platform.db.backup
   ```

2. **更新代码**: 已自动完成，无需手动修改

3. **配置环境变量**（可选）:
   ```bash
   # 如果要改变存储位置
   export IMAGES_STORAGE_PATH="/new/path"
   ```

4. **验证配置**:
   ```bash
   python test_storage_config.py
   ```

## 🆘 故障排除

### 常见问题

#### 1. 路径权限错误
```bash
# 错误信息: Permission denied
# 解决方案:
sudo chown -R $(whoami) /path/to/storage
chmod -R 755 /path/to/storage
```

#### 2. 目录不存在
```bash
# 错误信息: No such file or directory
# 解决方案: 目录会自动创建，检查父目录权限
mkdir -p /parent/directory
```

#### 3. nginx无法访问图像
```bash
# 检查nginx容器内的路径挂载
docker exec sentinel-vision-nginx ls -la /var/www/images/

# 检查文件权限
docker exec sentinel-vision-nginx ls -la /var/www/images/
```

### 调试命令

```bash
# 查看当前配置
python -c "from config.storage import storage_config; print(storage_config.get_environment_info())"

# 测试路径生成
python -c "from config.storage import get_image_url; print(get_image_url('test.jpg'))"

# 检查目录权限
ls -la $(python -c "from config.storage import get_images_dir; print(get_images_dir())")
```

## 📈 性能优化建议

### 云环境存储优化

1. **使用SSD存储**: 提高图像读写性能
2. **配置缓存目录**: 使用快速存储作为缓存
3. **定期清理**: 设置自动清理旧图像的策略

### 网络优化

1. **CDN加速**: 将图像存储配置到CDN
2. **压缩传输**: nginx启用gzip压缩
3. **缓存策略**: 配置适当的HTTP缓存头

---

## 📞 技术支持

如有问题，请：

1. 首先运行 `python test_storage_config.py` 检查配置
2. 查看应用日志中的存储相关信息
3. 检查环境变量设置是否正确

**配置化存储让 Sentinel Vision 更加灵活，适应各种部署场景！** 🎉 