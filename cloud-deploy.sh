#!/bin/bash

# Sentinel Vision 云服务器一键部署脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 默认配置
DEFAULT_PORT=9001
DEFAULT_IMAGES_PATH="/gcl/sentinel_vision/images"
DEFAULT_DATABASE_PATH="/gcl/sentinel_vision/data"
DEFAULT_CACHE_PATH="/gcl/sentinel_vision/images/cache"
DEFAULT_LOGS_PATH="/gcl/sentinel_vision/logs"
DEFAULT_PROJECT_PATH="/opt/sentinel_vision"

# 配置变量
PORT=$DEFAULT_PORT
IMAGES_PATH=$DEFAULT_IMAGES_PATH
DATABASE_PATH=$DEFAULT_DATABASE_PATH
CACHE_PATH=$DEFAULT_CACHE_PATH
LOGS_PATH=$DEFAULT_LOGS_PATH
PROJECT_PATH=$DEFAULT_PROJECT_PATH
SKIP_DEPS=false
SETUP_SERVICE=false

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_debug() {
    echo -e "${BLUE}[DEBUG]${NC} $1"
}

print_banner() {
    echo -e "${CYAN}"
    echo "=========================================="
    echo "🚀 Sentinel Vision 云服务器一键部署"
    echo "   时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "=========================================="
    echo -e "${NC}"
}

print_help() {
    echo "使用方法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  -p, --port PORT              API端口 (默认: $DEFAULT_PORT)"
    echo "  --images-path PATH           图像存储路径 (默认: $DEFAULT_IMAGES_PATH)"
    echo "  --database-path PATH         数据库存储路径 (默认: $DEFAULT_DATABASE_PATH)"
    echo "  --cache-path PATH            缓存存储路径 (默认: $DEFAULT_CACHE_PATH)"
    echo "  --logs-path PATH             日志存储路径 (默认: $DEFAULT_LOGS_PATH)"
    echo "  --project-path PATH          项目安装路径 (默认: $DEFAULT_PROJECT_PATH)"
    echo "  --skip-deps                  跳过系统依赖安装"
    echo "  --setup-service              设置系统服务"
    echo "  --help                       显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0                           # 使用默认配置部署"
    echo "  $0 -p 8080                   # 使用端口8080"
    echo "  $0 --setup-service           # 设置为系统服务"
    echo "  $0 --skip-deps               # 跳过依赖安装"
}

check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_error "请不要使用root用户运行此脚本"
        log_info "建议使用普通用户，脚本会在需要时提示输入sudo密码"
        exit 1
    fi
}

detect_os() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        OS=$NAME
        VERSION=$VERSION_ID
        log_info "检测到操作系统: $OS $VERSION"
    else
        log_error "无法检测操作系统"
        exit 1
    fi
}

install_system_deps() {
    if [[ $SKIP_DEPS == true ]]; then
        log_info "跳过系统依赖安装"
        return 0
    fi
    
    log_info "安装系统依赖..."
    
    if [[ "$OS" == *"Ubuntu"* ]] || [[ "$OS" == *"Debian"* ]]; then
        sudo apt update
        sudo apt install -y python3 python3-pip python3-venv \
            libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 \
            libxrender-dev libgomp1 libgtk-3-0 \
            curl wget git unzip
    elif [[ "$OS" == *"CentOS"* ]] || [[ "$OS" == *"Red Hat"* ]]; then
        sudo yum update -y
        sudo yum install -y python3 python3-pip \
            mesa-libGL glib2 libSM libXext libXrender \
            libgomp gtk3 curl wget git unzip
    else
        log_warn "未知操作系统，请手动安装依赖"
    fi
    
    log_info "✅ 系统依赖安装完成"
}

create_directories() {
    log_info "创建项目目录..."
    
    # 创建项目目录
    sudo mkdir -p "$PROJECT_PATH"
    sudo chown $USER:$USER "$PROJECT_PATH"
    
    # 创建存储目录
    sudo mkdir -p "$IMAGES_PATH" "$DATABASE_PATH" "$CACHE_PATH" "$LOGS_PATH"
    sudo chown -R $USER:$USER /gcl/sentinel_vision
    chmod -R 755 /gcl/sentinel_vision
    
    log_info "✅ 目录创建完成"
}

setup_python_env() {
    log_info "设置Python环境..."
    
    cd "$PROJECT_PATH"
    
    # 创建虚拟环境
    python3 -m venv venv
    source venv/bin/activate
    
    # 升级pip
    pip install --upgrade pip
    
    # 安装依赖
    if [[ -f requirements.txt ]]; then
        pip install -r requirements.txt
        log_info "✅ Python依赖安装完成"
    else
        log_warn "未找到requirements.txt文件"
    fi
}

create_env_file() {
    log_info "创建环境配置文件..."
    
    cat > "$PROJECT_PATH/.env" << EOF
# ===========================================
# 生产环境配置 - 云服务器部署
# ===========================================

# 环境类型
ENVIRONMENT=production

# API服务配置
API_HOST=0.0.0.0
API_PORT=$PORT
API_RELOAD=false
API_LOG_LEVEL=info

# 存储路径配置
IMAGES_STORAGE_PATH=$IMAGES_PATH
DATABASE_STORAGE_PATH=$DATABASE_PATH
CACHE_STORAGE_PATH=$CACHE_PATH
LOGS_STORAGE_PATH=$LOGS_PATH
IMAGES_URL_PREFIX=/images

# 数据库配置
DATABASE_FILENAME=vision_platform.db

# Python配置
PYTHONPATH=$PROJECT_PATH
PYTHONUNBUFFERED=1
EOF
    
    log_info "✅ 环境配置文件创建完成"
}

setup_firewall() {
    log_info "配置防火墙..."
    
    # 检测防火墙类型并开放端口
    if command -v ufw &> /dev/null; then
        sudo ufw allow $PORT/tcp
        log_info "✅ UFW防火墙已配置"
    elif command -v firewall-cmd &> /dev/null; then
        sudo firewall-cmd --permanent --add-port=$PORT/tcp
        sudo firewall-cmd --reload
        log_info "✅ Firewalld防火墙已配置"
    else
        log_warn "未检测到防火墙，请手动开放端口 $PORT"
    fi
}

setup_systemd_service() {
    if [[ $SETUP_SERVICE != true ]]; then
        return 0
    fi
    
    log_info "设置系统服务..."
    
    sudo tee /etc/systemd/system/sentinel-vision.service > /dev/null << EOF
[Unit]
Description=Sentinel Vision API Service
After=network.target

[Service]
Type=simple
User=$USER
Group=$USER
WorkingDirectory=$PROJECT_PATH
Environment=PATH=$PROJECT_PATH/venv/bin
Environment=PYTHONPATH=$PROJECT_PATH
EnvironmentFile=$PROJECT_PATH/.env
ExecStart=$PROJECT_PATH/venv/bin/python main.py
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    sudo systemctl daemon-reload
    sudo systemctl enable sentinel-vision
    
    log_info "✅ 系统服务设置完成"
}

test_deployment() {
    log_info "测试部署..."
    
    cd "$PROJECT_PATH"
    
    # 检查启动脚本
    if [[ ! -f start.sh ]]; then
        log_error "未找到start.sh启动脚本"
        return 1
    fi
    
    # 测试环境
    ./start.sh --check
    
    log_info "✅ 部署测试完成"
}

start_service() {
    log_info "启动服务..."
    
    cd "$PROJECT_PATH"
    
    if [[ $SETUP_SERVICE == true ]]; then
        sudo systemctl start sentinel-vision
        sudo systemctl status sentinel-vision --no-pager
    else
        log_info "使用启动脚本启动服务（后台模式）..."
        ./start.sh -p $PORT \
            --images-path "$IMAGES_PATH" \
            --database-path "$DATABASE_PATH" \
            --cache-path "$CACHE_PATH" \
            --logs-path "$LOGS_PATH" \
            --no-reload \
            --background
    fi
    
    # 等待服务启动
    sleep 5
    
    # 测试服务
    if curl -s http://localhost:$PORT/ > /dev/null; then
        log_info "✅ 服务启动成功"
    else
        log_error "❌ 服务启动失败"
        return 1
    fi
}

print_success() {
    echo -e "${GREEN}"
    echo "=========================================="
    echo "🎉 部署完成！"
    echo "=========================================="
    echo -e "${NC}"
    echo "🌐 API地址: http://$(curl -s ifconfig.me 2>/dev/null || echo 'YOUR_SERVER_IP'):$PORT/"
    echo "📚 API文档: http://$(curl -s ifconfig.me 2>/dev/null || echo 'YOUR_SERVER_IP'):$PORT/docs"
    echo "📁 图像存储: $IMAGES_PATH"
    echo "🗄️ 数据库存储: $DATABASE_PATH"
    echo "📝 日志路径: $LOGS_PATH"
    echo ""
    echo "管理命令:"
    if [[ $SETUP_SERVICE == true ]]; then
        echo "  启动服务: sudo systemctl start sentinel-vision"
        echo "  停止服务: sudo systemctl stop sentinel-vision"
        echo "  查看状态: sudo systemctl status sentinel-vision"
        echo "  查看日志: sudo journalctl -u sentinel-vision -f"
    else
        echo "  停止服务: cd $PROJECT_PATH && ./stop.sh"
        echo "  查看日志: tail -f $PROJECT_PATH/sentinel_vision.log"
    fi
    echo ""
    echo "✅ 外部访问测试:"
    echo "  curl http://YOUR_SERVER_IP:$PORT/"
    echo ""
}

# 参数解析
while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--port)
            PORT="$2"
            shift 2
            ;;
        --images-path)
            IMAGES_PATH="$2"
            shift 2
            ;;
        --database-path)
            DATABASE_PATH="$2"
            shift 2
            ;;
        --cache-path)
            CACHE_PATH="$2"
            shift 2
            ;;
        --logs-path)
            LOGS_PATH="$2"
            shift 2
            ;;
        --project-path)
            PROJECT_PATH="$2"
            shift 2
            ;;
        --skip-deps)
            SKIP_DEPS=true
            shift
            ;;
        --setup-service)
            SETUP_SERVICE=true
            shift
            ;;
        --help)
            print_help
            exit 0
            ;;
        *)
            log_error "未知参数: $1"
            print_help
            exit 1
            ;;
    esac
done

# 主程序
main() {
    print_banner
    
    log_info "部署配置:"
    log_info "  端口: $PORT"
    log_info "  项目路径: $PROJECT_PATH"
    log_info "  图像存储: $IMAGES_PATH"
    log_info "  数据库存储: $DATABASE_PATH"
    log_info "  缓存存储: $CACHE_PATH"
    log_info "  日志存储: $LOGS_PATH"
    log_info "  跳过依赖: $SKIP_DEPS"
    log_info "  系统服务: $SETUP_SERVICE"
    echo ""
    
    # 检查权限
    check_root
    
    # 检测操作系统
    detect_os
    
    # 安装系统依赖
    install_system_deps
    
    # 创建目录
    create_directories
    
    # 设置Python环境
    setup_python_env
    
    # 创建环境配置
    create_env_file
    
    # 配置防火墙
    setup_firewall
    
    # 设置系统服务
    setup_systemd_service
    
    # 测试部署
    test_deployment
    
    # 启动服务
    start_service
    
    # 显示成功信息
    print_success
}

# 信号处理
trap 'log_error "部署被中断"; exit 1' INT TERM

# 执行主程序
main "$@" 