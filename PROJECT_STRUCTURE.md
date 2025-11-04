# Sentinel Vision 项目结构文档

## 📂 **项目总览**

Sentinel Vision 是一个基于 FastAPI + Next.js 的机器视觉推理平台，采用前后端分离架构。

```
Sentinel-Vision-New/
├── 📁 surveillance-dashboard/     # 前端项目 (Next.js 13+)
├── 📁 router/                     # 后端路由模块
├── 📁 serve/                      # 后端服务模块  
├── 📁 db_model/                   # 数据库模型
├── 📁 config/                     # 配置文件
├── 📁 images/                     # 图像存储目录
├── 📄 main.py                     # 后端主程序入口
├── 📄 requirements.txt            # Python依赖
├── 📄 vision_platform.db          # SQLite数据库
└── 📄 README.md                   # 项目说明
```

---

## 🎯 **后端项目结构**

### 📁 **根目录文件**

```
Sentinel-Vision-New/
├── 📄 main.py                     # FastAPI应用主入口
├── 📄 requirements.txt            # Python包依赖列表
├── 📄 vision_platform.db          # SQLite数据库文件
├── 📄 db_init.py                  # 数据库初始化脚本
├── 📄 generate_realtime_alarms.py # 实时报警生成工具
├── 📄 debug_test.py               # 调试测试脚本
├── 📄 deploy.sh                   # 部署脚本
├── 📄 docker-compose.yml          # Docker编排文件
├── 📄 Dockerfile                  # Docker镜像构建文件
├── 📄 nginx.conf                  # Nginx配置文件
├── 📄 nginx-docker.conf           # Docker版Nginx配置
├── 📄 nginx-local.conf            # 本地版Nginx配置
├── 📄 DEPLOYMENT_README.md        # 部署说明文档
├── 📄 PERFORMANCE_OPTIMIZATION.md # 性能优化文档
├── 📄 FILE_CLEANUP_ANALYSIS.md    # 文件清理分析
├── 📄 API_DOCUMENTATION.md        # API接口文档
├── 📄 PROJECT_STRUCTURE.md        # 项目结构文档
└── 📄 logo.png                    # 项目Logo
```

### 📁 **config/ - 配置模块**

```
config/
└── 📄 database.py                 # 数据库连接配置
```

**作用**: 
- 管理数据库连接设置
- 提供数据库会话依赖注入
- SQLite连接池配置

### 📁 **db_model/ - 数据库模型**

```
db_model/
├── 📄 __init__.py                 # 模块初始化
├── 📄 README.md                   # 数据库模型说明
├── 📄 users.py                    # 用户相关模型
└── 📄 vision_platform.py          # 核心业务模型
```

**核心模型**:
- `Camera` - 摄像头表
- `Algorithm` - 算法表
- `AlgorithmParamDefinition` - 算法参数定义表
- `AlgorithmParamValue` - 算法参数值表
- `CameraAlgorithmConfig` - 摄像头算法配置表
- `AlarmFile` - 报警文件表

### 📁 **router/ - API路由模块**

```
router/
├── 📄 __init__.py                 # 路由模块初始化
├── 📄 camera_routes.py            # 摄像头管理API (1073行)
├── 📄 algorithm_routes.py         # 算法管理API (993行)
├── 📄 alarm_routes.py             # 报警管理API (918行)
└── 📄 system_routes.py            # 系统管理API (233行)
```

**路由分工**:
- `camera_routes.py`: 摄像头CRUD、连接测试、算法配置
- `algorithm_routes.py`: 算法CRUD、参数管理、状态控制
- `alarm_routes.py`: 报警查询、删除、下载、图像优化
- `system_routes.py`: 系统状态、视频流控制

### 📁 **serve/ - 后端服务模块**

```
serve/
├── 📄 __init__.py                 # 服务模块初始化
├── 📄 alarm_handler.py            # 报警处理器
├── 📄 data_seeder.py              # 数据播种器
├── 📄 image_processor.py          # 图像处理器
├── 📄 websocket_manager.py        # WebSocket管理器
├── 📁 algorithms/                 # 算法处理模块
│   ├── 📄 __init__.py
│   └── 📄 processor.py            # 算法处理器
├── 📁 managers/                   # 管理器模块  
│   ├── 📄 __init__.py
│   └── 📄 param_manager.py        # 参数管理器
└── 📁 video/                      # 视频流模块
    ├── 📄 __init__.py
    ├── 📄 stream_manager.py        # 视频流管理器
    ├── 📄 stream_processor.py      # 视频流处理器
    └── 📄 websocket_server.py      # WebSocket服务器
```

**服务分工**:
- `alarm_handler.py`: 处理报警生成、存储、推送
- `data_seeder.py`: 初始化默认数据
- `image_processor.py`: 图像压缩、缓存、优化
- `websocket_manager.py`: WebSocket连接管理
- `algorithms/`: 算法执行和结果处理
- `managers/`: 业务逻辑管理器
- `video/`: 视频流处理和分发

### 📁 **images/ - 图像存储**

```
images/
├── 📁 cache/                      # 优化图像缓存
│   ├── alarm_1_thumbnail_q80.jpg  # 缩略图缓存
│   ├── alarm_1_small_q85.jpg      # 小图缓存
│   ├── alarm_1_medium_q85.jpg     # 中图缓存
│   └── alarm_1_large_q90.jpg      # 大图缓存
├── alarm_xxx_original.jpg         # 原始报警图像
├── alarm_xxx_fire_detect_result.jpg # 火焰检测结果图
└── alarm_xxx_person_detect_result.jpg # 人员检测结果图
```

**存储策略**:
- 原图和结果图分别存储
- 自动生成多尺寸缓存
- 文件命名包含算法类型
- 支持多种图像格式

---

## 🖥️ **前端项目结构**

### 📁 **surveillance-dashboard/ - Next.js应用**

```
surveillance-dashboard/
├── 📁 app/                        # Next.js 13+ App Router
│   ├── 📄 globals.css             # 全局样式
│   ├── 📄 layout.tsx              # 根布局组件
│   ├── 📄 loading.tsx             # 全局加载组件
│   ├── 📄 page.tsx                # 主页面 (实时监控)
│   ├── 📁 login/                  # 登录页面
│   │   └── 📄 page.tsx
│   ├── 📁 cameras/                # 摄像头管理页面
│   │   └── 📄 page.tsx  
│   ├── 📁 algorithms/             # 算法管理页面
│   │   ├── 📄 page.tsx
│   │   ├── 📄 loading.tsx
│   │   └── 📁 [id]/               # 动态路由
│   │       └── 📄 page.tsx
│   └── 📁 data/                   # 数据管理页面
│       └── 📄 page.tsx
├── 📁 components/                 # React组件
│   ├── 📄 header.tsx              # 头部导航组件
│   ├── 📄 protected-layout.tsx    # 路由保护布局
│   ├── 📄 client-only.tsx         # 客户端专用组件
│   ├── 📄 alarm-image-modal.tsx   # 报警图像弹窗
│   ├── 📄 algorithm-config-panel.tsx # 算法配置面板
│   └── 📁 ui/                     # 基础UI组件库
│       ├── 📄 button.tsx          # 按钮组件
│       ├── 📄 card.tsx            # 卡片组件
│       ├── 📄 dialog.tsx          # 对话框组件
│       ├── 📄 input.tsx           # 输入框组件
│       ├── 📄 select.tsx          # 下拉选择组件
│       ├── 📄 switch.tsx          # 开关组件
│       ├── 📄 toast.tsx           # 消息提示组件
│       └── ...                    # 其他UI组件 (50个)
├── 📁 lib/                        # 工具库
│   ├── 📄 api.ts                  # API调用函数
│   ├── 📄 auth.tsx                # 认证管理
│   └── 📄 utils.ts                # 工具函数
├── 📁 hooks/                      # 自定义Hooks
│   ├── 📄 use-mobile.tsx          # 移动端检测
│   └── 📄 use-toast.ts            # 消息提示Hook
├── 📁 public/                     # 静态资源
│   ├── 📄 logo.png                # Logo图片
│   ├── 📄 logo.svg                # Logo矢量图
│   ├── 📄 placeholder-logo.png    # 占位Logo
│   └── 📁 images/                 # 其他图片资源
├── 📁 styles/                     # 样式文件
│   └── 📄 globals.css             # 全局样式
├── 📄 package.json                # 项目配置和依赖
├── 📄 package-lock.json           # 依赖锁定文件
├── 📄 next.config.mjs             # Next.js配置
├── 📄 tailwind.config.ts          # Tailwind CSS配置
├── 📄 tsconfig.json               # TypeScript配置
├── 📄 postcss.config.mjs          # PostCSS配置
├── 📄 components.json             # UI组件库配置
└── 📄 .gitignore                  # Git忽略文件
```

### 🧩 **前端组件架构**

#### **页面组件 (app/)**
- `page.tsx`: 主监控界面，包含实时视频流、算法控制、报警展示
- `login/page.tsx`: 登录页面，提供用户认证
- `cameras/page.tsx`: 摄像头管理界面，CRUD操作
- `algorithms/page.tsx`: 算法管理界面，参数配置
- `data/page.tsx`: 数据管理界面，报警图像查询下载

#### **核心组件 (components/)**
- `header.tsx`: 导航栏，包含用户菜单和页面切换
- `protected-layout.tsx`: 认证保护，非登录用户重定向
- `alarm-image-modal.tsx`: 报警图像弹窗，支持原图/结果图切换
- `algorithm-config-panel.tsx`: 算法配置面板，参数调整

#### **工具模块 (lib/)**
- `api.ts`: 封装所有API调用，包含图像优化URL生成
- `auth.tsx`: 认证状态管理，localStorage持久化
- `utils.ts`: 通用工具函数，类名合并等

---

## 🔄 **数据流架构**

### **前端数据流**
```
用户交互 → React组件 → API调用 → 后端接口
    ↓
状态更新 ← 组件重渲染 ← API响应 ← 数据处理
```

### **后端数据流**
```
HTTP请求 → FastAPI路由 → 业务逻辑 → 数据库操作
    ↓
响应生成 ← JSON序列化 ← 数据处理 ← 查询结果
```

### **实时通信流**
```
WebSocket连接 → 事件监听 → 消息推送 → 前端更新
    ↓
视频流/报警 → 后端处理 → 实时分发 → 界面刷新
```

---

## 📊 **技术栈详情**

### **后端技术栈**
```yaml
框架: FastAPI 0.104.1
数据库: SQLite + SQLAlchemy 2.0.23
视频处理: OpenCV 4.8.1.78
图像处理: Pillow 10.1.0
Web服务器: Uvicorn 0.24.0
WebSocket: websockets 12.0
时区处理: pytz 2023.3
```

### **前端技术栈**
```yaml
框架: Next.js 15.2.4 (App Router)
语言: TypeScript 5.6.3
样式: Tailwind CSS 3.4.1
UI组件: Radix UI + shadcn/ui
状态管理: React useState + Context
网络请求: Fetch API + WebSocket
构建工具: Next.js内置 (Webpack + SWC)
```

---

## 🔧 **开发工具配置**

### **代码质量**
```yaml
TypeScript: 严格模式 + 路径映射
ESLint: Next.js推荐配置
Prettier: 代码格式化
Git Hooks: 提交前检查
```

### **构建优化**
```yaml
Next.js: SSR + 静态优化
Tree Shaking: 自动代码分割
图像优化: Next.js内置优化
缓存策略: HTTP缓存 + 浏览器缓存
```

---

## 📁 **目录规范**

### **命名规范**
- **文件名**: kebab-case (alarm-image-modal.tsx)
- **组件名**: PascalCase (AlarmImageModal)
- **函数名**: camelCase (handleSubmit)
- **常量名**: UPPER_SNAKE_CASE (API_BASE_URL)

### **目录组织原则**
1. **按功能分组**: 相关功能放在同一目录
2. **层次清晰**: 避免过深的嵌套
3. **职责单一**: 每个模块只负责一个功能
4. **易于维护**: 新增功能时目录结构清晰

### **文件组织原则**
1. **模块化**: 每个文件只导出相关功能
2. **依赖明确**: import/export关系清晰
3. **注释充分**: 复杂逻辑有详细说明
4. **类型安全**: TypeScript严格类型检查

---

## 🚀 **扩展建议**

### **功能扩展**
```yaml
用户管理: 添加角色权限系统
算法市场: 支持第三方算法插件
报表系统: 数据分析和可视化
移动端: 响应式设计优化
多语言: 国际化支持
```

### **技术升级**
```yaml
数据库: 迁移到PostgreSQL
缓存: 集成Redis
消息队列: 添加RabbitMQ
监控: 集成Prometheus
日志: 结构化日志系统
```

### **架构优化**
```yaml
微服务: 拆分为独立服务
容器化: 完整Docker支持
CI/CD: 自动化部署流水线
负载均衡: 多实例部署
API网关: 统一入口管理
```

---

## 📚 **相关文档**

- [API接口文档](./API_DOCUMENTATION.md)
- [数据库设计文档](./DATABASE_DESIGN.md)
- [性能优化指南](./PERFORMANCE_OPTIMIZATION.md)
- [文件清理分析](./FILE_CLEANUP_ANALYSIS.md)
- [部署说明文档](./DEPLOYMENT_README.md)

---

**最后更新**: 2025年7月1日 