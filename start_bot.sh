#!/bin/bash

# Startup script for Azure VMSS Telegram Bot
# Usage: ./start_bot.sh [config_file]

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${1:-${SCRIPT_DIR}/config.json}"
VENV_PATH="${SCRIPT_DIR}/venv"
LOG_FILE="${SCRIPT_DIR}/bot.log"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 not found. Please install Python 3.8+"
        exit 1
    fi
    
    # Check config file
    if [[ ! -f "$CONFIG_FILE" ]]; then
        log_error "Config file not found: $CONFIG_FILE"
        log_info "Please copy config.json.example to config.json and configure it"
        exit 1
    fi
    
    # Check if bot token is configured
    if grep -q "YOUR_TELEGRAM_BOT_TOKEN_HERE" "$CONFIG_FILE"; then
        log_error "Bot token not configured in $CONFIG_FILE"
        log_info "Please set your Telegram bot token in the config file"
        exit 1
    fi
    
    log_info "Prerequisites check passed"
}

# Setup virtual environment
setup_venv() {
    log_info "Setting up virtual environment..."
    
    if [[ ! -d "$VENV_PATH" ]]; then
        python3 -m venv "$VENV_PATH"
        log_info "Created virtual environment at $VENV_PATH"
    fi
    
    source "$VENV_PATH/bin/activate"
    
    # Install/upgrade requirements
    pip install --upgrade pip
    pip install -r "$SCRIPT_DIR/requirements.txt"
    
    log_info "Virtual environment ready"
}

# Start the bot
start_bot() {
    log_info "Starting Azure VMSS Telegram Bot..."
    
    source "$VENV_PATH/bin/activate"
    
    # Set environment variables
    export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"
    
    # Start bot with logging
    cd "$SCRIPT_DIR"
    python3 main.py 2>&1 | tee "$LOG_FILE"
}

# Start monitoring service in background
start_monitoring() {
    log_info "Starting monitoring service..."
    
    source "$VENV_PATH/bin/activate"
    
    # Start monitoring in background
    cd "$SCRIPT_DIR" 
    nohup python3 monitor.py > monitor.log 2>&1 &
    
    echo $! > monitor.pid
    log_info "Monitoring service started (PID: $(cat monitor.pid))"
}

# Stop services
stop_services() {
    log_info "Stopping services..."
    
    # Stop monitoring if running
    if [[ -f "$SCRIPT_DIR/monitor.pid" ]]; then
        local monitor_pid=$(cat "$SCRIPT_DIR/monitor.pid")
        if kill -0 "$monitor_pid" 2>/dev/null; then
            kill "$monitor_pid"
            log_info "Stopped monitoring service (PID: $monitor_pid)"
        fi
        rm -f "$SCRIPT_DIR/monitor.pid"
    fi
    
    # Kill bot processes
    pkill -f "python3 main.py" || true
    
    log_info "Services stopped"
}

# Show status
show_status() {
    log_info "Service Status:"
    
    # Check bot process
    if pgrep -f "python3 main.py" > /dev/null; then
        echo "✅ Bot: Running"
    else
        echo "❌ Bot: Stopped"
    fi
    
    # Check monitor process
    if [[ -f "$SCRIPT_DIR/monitor.pid" ]]; then
        local monitor_pid=$(cat "$SCRIPT_DIR/monitor.pid")
        if kill -0 "$monitor_pid" 2>/dev/null; then
            echo "✅ Monitor: Running (PID: $monitor_pid)"
        else
            echo "❌ Monitor: Stopped"
            rm -f "$SCRIPT_DIR/monitor.pid"
        fi
    else
        echo "❌ Monitor: Stopped"
    fi
    
    # Show recent logs
    if [[ -f "$LOG_FILE" ]]; then
        echo ""
        log_info "Recent bot logs:"
        tail -n 10 "$LOG_FILE" | sed 's/^/  /'
    fi
}

# Test bot configuration
test_config() {
    log_info "Testing bot configuration..."
    
    source "$VENV_PATH/bin/activate"
    
    # Test imports
    python3 -c "
import json
from telegram import Bot
from azure.identity import DefaultAzureCredential

# Load config
with open('$CONFIG_FILE', 'r') as f:
    config = json.load(f)

print('✅ Config loaded successfully')
print('✅ Required packages imported')
print('✅ Configuration test passed')
"
    
    log_info "Configuration test completed"
}

# Main function
main() {
    case "${1:-start}" in
        "start")
            check_prerequisites
            setup_venv
            start_monitoring
            start_bot
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            stop_services
            sleep 2
            check_prerequisites
            setup_venv
            start_monitoring
            start_bot
            ;;
        "status")
            show_status
            ;;
        "test")
            check_prerequisites
            setup_venv
            test_config
            ;;
        "setup")
            check_prerequisites
            setup_venv
            log_info "Setup completed. Run './start_bot.sh start' to start the bot"
            ;;
        *)
            echo "Usage: $0 {start|stop|restart|status|test|setup}"
            echo ""
            echo "Commands:"
            echo "  start   - Start the bot and monitoring service"
            echo "  stop    - Stop all services"
            echo "  restart - Restart all services"
            echo "  status  - Show service status"
            echo "  test    - Test configuration"
            echo "  setup   - Setup environment only"
            exit 1
            ;;
    esac
}

# Cleanup on exit
cleanup() {
    if [[ $? -ne 0 ]]; then
        log_error "Script failed. Check the logs for details."
    fi
}

trap cleanup EXIT

# Run main function
main "$@"
