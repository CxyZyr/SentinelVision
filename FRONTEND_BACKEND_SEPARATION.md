# 🌐 前后端分离部署指南

本文档详细说明如何将 Sentinel Vision 前端和后端部署在不同服务器上。

## 📊 **架构概览**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   用户终端       │───▶│   前端服务器     │───▶│   后端服务器     │
│  (任意IP访问)    │    │  192.168.1.101  │    │  192.168.1.100  │
│                │    │   Port: 3000    │    │   Port: 9001    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                               │                        │
                               │                        │
                               ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │  前端静态文件    │    │   图像文件存储   │
                       │   React应用     │    │ /gcl/sentinel_  │
                       │                │    │ vision/images   │
                       └─────────────────┘    └─────────────────┘
```

## ✅ **可行性确认**

### 1. **前端能否获取图像？** ✅
- 通过API接口获取图像URL
- 后端提供图像静态文件服务
- 支持不同尺寸和优化选项

### 2. **用户从任意IP访问前端？** ✅
- 前端是独立的Web服务
- 支持任意用户访问前端服务器
- 前端通过API与后端通信

## 🔧 **配置步骤**

### 步骤1: 后端服务器配置

#### 1.1 更新CORS配置

编辑 `main.py` 中的 `FRONTEND_ORIGINS`：

```python
FRONTEND_ORIGINS = [
    "http://192.168.1.101:3000",       # 前端服务器地址
    "https://your-frontend-domain.com", # 如果有域名
    "http://localhost:3000",           # 本地开发
]
```

#### 1.2 部署后端服务

```bash
# 在后端服务器 (192.168.1.100) 上执行
./cloud-deploy.sh -p 9001 \
    --images-path /gcl/sentinel_vision/images \
    --setup-service
```

#### 1.3 配置防火墙

```bash
# 开放API端口给前端服务器
sudo ufw allow from 192.168.1.101 to any port 9001

# 如果需要外部访问API（可选）
sudo ufw allow 9001/tcp
```

### 步骤2: 前端服务器配置

#### 2.1 前端项目配置

在前端项目中创建环境配置文件：

```bash
# .env.production
REACT_APP_API_BASE_URL=http://192.168.1.100:9001
REACT_APP_API_TIMEOUT=30000
```

```bash
# .env.development
REACT_APP_API_BASE_URL=http://192.168.1.100:9001
REACT_APP_API_TIMEOUT=30000
```

#### 2.2 前端API调用配置

```javascript
// src/lib/api.ts
const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: parseInt(process.env.REACT_APP_API_TIMEOUT || '30000'),
  headers: {
    'Content-Type': 'application/json',
  },
});
```

#### 2.3 部署前端应用

```bash
# 在前端服务器 (192.168.1.101) 上执行

# 方法1: 使用nginx部署
npm run build
sudo cp -r build/* /var/www/html/

# 方法2: 使用PM2部署
npm install -g pm2
npm run build
pm2 serve build 3000 --name "sentinel-frontend"

# 方法3: 使用Docker部署
docker build -t sentinel-frontend .
docker run -d -p 3000:3000 --name frontend sentinel-frontend
```

### 步骤3: 网络连通性验证

#### 3.1 后端服务验证

```bash
# 在前端服务器上测试后端连接
curl http://192.168.1.100:9001/
curl http://192.168.1.100:9001/api/cameras/list-cameras
```

#### 3.2 图像访问验证

```bash
# 测试图像文件访问
curl http://192.168.1.100:9001/images/test.jpg
```

#### 3.3 前端服务验证

```bash
# 在任意机器上测试前端访问
curl http://192.168.1.101:3000/
```

## 🖼️ **图像访问方案**

### 方案1: 直接API访问 (推荐)

前端通过后端API获取图像：

```javascript
// 获取优化后的图像
const imageUrl = `${API_BASE_URL}/api/alarms/image/${imageId}?size=medium&quality=85`;

// 或者使用原始图像路径
const originalUrl = `${API_BASE_URL}${imagePath}`;
```

### 方案2: CDN分发 (高级)

如果图像访问量很大，可以考虑CDN：

```bash
# 1. 配置对象存储 (阿里云OSS/腾讯云COS等)
# 2. 后端上传图像到OSS
# 3. 前端直接从CDN获取图像
```

### 方案3: 图像代理服务

前端服务器配置nginx代理：

```nginx
# /etc/nginx/sites-available/frontend
server {
    listen 3000;
    
    # 前端静态文件
    location / {
        root /var/www/html;
        try_files $uri $uri/ /index.html;
    }
    
    # 图像代理到后端
    location /images/ {
        proxy_pass http://192.168.1.100:9001/images/;
        proxy_set_header Host $host;
        proxy_cache_valid 200 1d;
    }
    
    # API代理（可选）
    location /api/ {
        proxy_pass http://192.168.1.100:9001/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🔒 **安全配置**

### 1. 网络安全

```bash
# 后端服务器防火墙配置
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow from 192.168.1.101 to any port 9001  # 只允许前端服务器访问
sudo ufw enable
```

### 2. API访问控制

```python
# 可以在后端添加IP白名单中间件
ALLOWED_IPS = [
    "192.168.1.101",  # 前端服务器
    "127.0.0.1",      # 本地访问
]

@app.middleware("http")
async def limit_access_by_ip(request: Request, call_next):
    client_ip = request.client.host
    if client_ip not in ALLOWED_IPS:
        raise HTTPException(status_code=403, detail="Access forbidden")
    response = await call_next(request)
    return response
```

### 3. 前端访问控制

```javascript
// 前端可以添加基本的访问验证
const checkApiAccess = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/api/system/health`);
    if (!response.ok) {
      throw new Error('后端服务不可用');
    }
  } catch (error) {
    console.error('API连接失败:', error);
    // 显示错误提示
  }
};
```

## 📈 **性能优化**

### 1. 图像缓存

```nginx
# nginx缓存配置
location /images/ {
    proxy_pass http://192.168.1.100:9001/images/;
    proxy_cache_valid 200 1d;
    proxy_cache_key $uri$is_args$args;
    add_header X-Cache-Status $upstream_cache_status;
}
```

### 2. API缓存

```javascript
// 前端API缓存
const apiCache = new Map();

const cachedFetch = async (url, options = {}) => {
  const cacheKey = `${url}_${JSON.stringify(options)}`;
  
  if (apiCache.has(cacheKey)) {
    return apiCache.get(cacheKey);
  }
  
  const response = await fetch(url, options);
  apiCache.set(cacheKey, response.clone());
  
  // 5分钟后清除缓存
  setTimeout(() => apiCache.delete(cacheKey), 5 * 60 * 1000);
  
  return response;
};
```

### 3. 图像懒加载

```javascript
// 使用Intersection Observer实现图像懒加载
const LazyImage = ({ src, alt, ...props }) => {
  const [isLoaded, setIsLoaded] = useState(false);
  const imgRef = useRef();

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsLoaded(true);
          observer.disconnect();
        }
      },
      { threshold: 0.1 }
    );

    if (imgRef.current) {
      observer.observe(imgRef.current);
    }

    return () => observer.disconnect();
  }, []);

  return (
    <div ref={imgRef} {...props}>
      {isLoaded && <img src={src} alt={alt} />}
    </div>
  );
};
```

## 🚀 **一键部署脚本**

创建自动化部署脚本：

```bash
#!/bin/bash
# deploy-separated.sh

# 配置变量
BACKEND_SERVER="192.168.1.100"
FRONTEND_SERVER="192.168.1.101"
BACKEND_PORT="9001"
FRONTEND_PORT="3000"

echo "🚀 开始前后端分离部署..."

# 1. 部署后端
echo "📡 部署后端服务到 $BACKEND_SERVER:$BACKEND_PORT"
ssh $BACKEND_SERVER "cd /opt/sentinel_vision && ./cloud-deploy.sh -p $BACKEND_PORT --setup-service"

# 2. 部署前端
echo "🌐 部署前端服务到 $FRONTEND_SERVER:$FRONTEND_PORT"
ssh $FRONTEND_SERVER "cd /opt/frontend && npm run build && pm2 restart sentinel-frontend"

# 3. 验证部署
echo "✅ 验证部署结果..."
curl -f http://$BACKEND_SERVER:$BACKEND_PORT/ && echo "后端服务正常"
curl -f http://$FRONTEND_SERVER:$FRONTEND_PORT/ && echo "前端服务正常"

echo "🎉 前后端分离部署完成！"
echo "📱 用户访问地址: http://$FRONTEND_SERVER:$FRONTEND_PORT"
echo "📡 API服务地址: http://$BACKEND_SERVER:$BACKEND_PORT"
```

## 📋 **部署检查清单**

- [ ] 后端服务已启动并监听指定端口
- [ ] 前端服务已启动并可访问
- [ ] CORS配置正确，允许前端域名
- [ ] 防火墙已配置，开放必要端口
- [ ] 网络连通性正常
- [ ] 图像文件可以正常访问
- [ ] API接口调用正常
- [ ] 用户可以从外部IP访问前端
- [ ] 前端可以正常获取和显示后端数据
- [ ] 性能和安全配置已完成

## 🎯 **总结**

✅ **前端完全可以部署在另一台服务器上**  
✅ **前端可以正常获取后端图像和数据**  
✅ **用户可以从任意IP访问前端服务**  
✅ **通过合理配置可以保证安全性和性能**

这种架构具有很好的**可扩展性**、**维护性**和**安全性**，是现代Web应用的推荐部署方式。 