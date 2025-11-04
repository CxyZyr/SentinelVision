#!/bin/bash

# Sentinel Vision 后端API停止脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_banner() {
    echo -e "${CYAN}"
    echo "=========================================="
    echo "🛑 Sentinel Vision 后端API停止脚本"
    echo "   时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "=========================================="
    echo -e "${NC}"
}

stop_service() {
    # 检查PID文件
    if [ -f "sentinel_vision.pid" ]; then
        PID=$(cat sentinel_vision.pid)
        if ps -p $PID > /dev/null 2>&1; then
            log_info "找到运行中的服务，PID: $PID"
            log_info "正在停止服务..."
            kill $PID
            
            # 等待进程结束
            sleep 3
            
            # 检查是否成功停止
            if ps -p $PID > /dev/null 2>&1; then
                log_warn "服务未正常停止，强制结束..."
                kill -9 $PID
                sleep 1
            fi
            
            if ! ps -p $PID > /dev/null 2>&1; then
                log_info "✅ 服务已成功停止"
                rm -f sentinel_vision.pid
            else
                log_error "❌ 服务停止失败"
                exit 1
            fi
        else
            log_warn "PID文件存在但进程不在运行"
            rm -f sentinel_vision.pid
        fi
    else
        log_info "未找到PID文件，尝试查找运行中的进程..."
        
        # 查找Python进程
        PIDS=$(pgrep -f "python3 main.py" || true)
        if [ -n "$PIDS" ]; then
            log_info "找到运行中的Python进程: $PIDS"
            for pid in $PIDS; do
                log_info "停止进程: $pid"
                kill $pid
            done
            sleep 3
            
            # 检查是否还有残留进程
            REMAINING=$(pgrep -f "python3 main.py" || true)
            if [ -n "$REMAINING" ]; then
                log_warn "强制结束残留进程: $REMAINING"
                pkill -9 -f "python3 main.py"
            fi
            log_info "✅ 所有相关进程已停止"
        else
            log_info "未找到运行中的Sentinel Vision进程"
        fi
    fi
}

# 主程序
print_banner
stop_service

log_info "🎉 停止脚本执行完成" 