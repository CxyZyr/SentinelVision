#!/bin/bash

# Sentinel Vision 后端API启动脚本
# 支持自定义端口和存储路径配置

set -e  # 遇到错误立即退出

# ===========================================
# 脚本配置
# ===========================================

SCRIPT_NAME="Sentinel Vision 启动脚本"
VERSION="3.0.0"
LOG_FILE="sentinel_vision.log"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[0;37m'
NC='\033[0m' # No Color

# ===========================================
# 工具函数
# ===========================================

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
    echo "🔭 Sentinel Vision 后端API启动脚本"
    echo "   版本: $VERSION"
    echo "   时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "=========================================="
    echo -e "${NC}"
}

print_help() {
    echo "使用方法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  -p, --port PORT              设置API端口 (默认: 8000)"
    echo "  -h, --host HOST              设置API主机 (默认: 0.0.0.0)"
    echo "  --images-path PATH           设置图像存储路径 (默认: ./images)"
    echo "  --database-path PATH         设置数据库存储路径 (默认: .)"
    echo "  --cache-path PATH            设置缓存存储路径 (默认: ./images/cache)"
    echo "  --logs-path PATH             设置日志存储路径 (默认: ./logs)"
    echo "  --reload                     启用热重载 (开发模式)"
    echo "  --no-reload                  禁用热重载 (生产模式)"
    echo "  --log-level LEVEL            设置日志级别 (debug/info/warning/error)"
    echo "  --env-file FILE              指定环境变量文件 (默认: .env)"
    echo "  --background                 后台运行"
    echo "  --check                      仅检查环境，不启动服务"
    echo "  --help                       显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0                           # 使用默认配置启动"
    echo "  $0 -p 9000                   # 在端口9000启动"
    echo "  $0 --images-path /data/images # 使用自定义图像路径"
    echo "  $0 --reload                  # 开发模式启动"
    echo "  $0 --background              # 后台运行"
    echo "  $0 --check                   # 检查环境"
}

check_dependencies() {
    log_info "检查依赖..."
    
    # 检查Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 未安装或不在PATH中"
        exit 1
    fi
    
    python_version=$(python3 --version 2>&1)
    # 简化版本检查，只验证能否正常运行Python
    if ! python3 -c "import sys; assert sys.version_info >= (3, 9)" 2>/dev/null; then
        log_error "Python版本过低，需要3.9+，当前版本: $python_version"
        exit 1
    fi
    log_info "✅ Python版本: $python_version"
    
    # 检查pip依赖
    if [ -f "requirements.txt" ]; then
        log_info "检查Python依赖..."
        if ! python3 -m pip check > /dev/null 2>&1; then
            log_warn "检测到依赖问题，建议运行: pip install -r requirements.txt"
        else
            log_info "✅ Python依赖检查通过"
        fi
    fi
    
    # 检查必要文件
    required_files=("main.py" "config/storage.py" "config/database.py")
    for file in "${required_files[@]}"; do
        if [ ! -f "$file" ]; then
            log_error "缺少必要文件: $file"
            exit 1
        fi
    done
    log_info "✅ 必要文件检查通过"
}

prepare_environment() {
    log_info "准备环境..."
    
    # 创建必要目录
    directories=("$IMAGES_PATH" "$DATABASE_PATH" "$CACHE_PATH" "$LOGS_PATH")
    for dir in "${directories[@]}"; do
        if [ ! -d "$dir" ]; then
            mkdir -p "$dir"
            log_info "✅ 创建目录: $dir"
        fi
    done
    
    # 设置环境变量
    export API_HOST="$HOST"
    export API_PORT="$PORT"
    export API_RELOAD="$RELOAD"
    export API_LOG_LEVEL="$LOG_LEVEL"
    export IMAGES_STORAGE_PATH="$IMAGES_PATH"
    export DATABASE_STORAGE_PATH="$DATABASE_PATH"
    export CACHE_STORAGE_PATH="$CACHE_PATH"
    export LOGS_STORAGE_PATH="$LOGS_PATH"
    
    log_info "✅ 环境变量设置完成"
}

start_api() {
    log_info "启动Sentinel Vision 后端API..."
    
    # 显示配置信息
    echo -e "${CYAN}配置信息:${NC}"
    echo "  🌐 API地址: http://$HOST:$PORT"
    echo "  📚 API文档: http://$HOST:$PORT/docs"
    echo "  📁 图像存储: $IMAGES_PATH"
    echo "  🗄️ 数据库存储: $DATABASE_PATH"
    echo "  💾 缓存存储: $CACHE_PATH"
    echo "  📝 日志存储: $LOGS_PATH"
    echo "  🔄 热重载: $RELOAD"
    echo "  📊 日志级别: $LOG_LEVEL"
    echo ""
    
    # 构建启动命令
    if [ "$BACKGROUND" = true ]; then
        log_info "后台模式启动..."
        nohup python3 main.py > "$LOG_FILE" 2>&1 &
        echo $! > sentinel_vision.pid
        log_info "✅ 服务已在后台启动，PID: $(cat sentinel_vision.pid)"
        log_info "📝 日志文件: $LOG_FILE"
        log_info "🛑 停止服务: kill \$(cat sentinel_vision.pid)"
    else
        log_info "前台模式启动..."
        python3 main.py
    fi
}

# ===========================================
# 参数解析
# ===========================================

# 默认配置
PORT=9001
HOST="0.0.0.0"
IMAGES_PATH="./images"
DATABASE_PATH="."
CACHE_PATH="./images/cache"
LOGS_PATH="./logs"
RELOAD="true"
LOG_LEVEL="info"
ENV_FILE=".env"
BACKGROUND=false
CHECK_ONLY=false

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--port)
            PORT="$2"
            shift 2
            ;;
        -h|--host)
            HOST="$2"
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
        --reload)
            RELOAD="true"
            shift
            ;;
        --no-reload)
            RELOAD="false"
            shift
            ;;
        --log-level)
            LOG_LEVEL="$2"
            shift 2
            ;;
        --env-file)
            ENV_FILE="$2"
            shift 2
            ;;
        --background)
            BACKGROUND=true
            shift
            ;;
        --check)
            CHECK_ONLY=true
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

# ===========================================
# 主程序
# ===========================================

main() {
    print_banner
    
    # 加载环境变量文件（如果存在）
    if [ -f "$ENV_FILE" ]; then
        log_info "加载环境变量文件: $ENV_FILE"
        set -a  # 自动导出变量
        source "$ENV_FILE"
        set +a
    fi
    
    # 检查依赖
    check_dependencies
    
    # 准备环境
    prepare_environment
    
    # 如果只是检查环境，则退出
    if [ "$CHECK_ONLY" = true ]; then
        log_info "✅ 环境检查完成，所有依赖都已准备就绪"
        exit 0
    fi
    
    # 启动API服务
    start_api
}

# 信号处理
trap 'log_info "收到中断信号，正在关闭..."; exit 0' INT TERM

# 执行主程序
main "$@" 
