# Azure VMSS Telegram Bot

Telegram bot để monitor và control Azure Virtual Machine Scale Set (VMSS) autoscaling demo.

## 🚀 Tính năng chính

### 📊 Monitoring & Alerts
- **Real-time Status**: Xem trạng thái VMSS hiện tại
- **Performance Metrics**: CPU, Memory, Network usage
- **Instance Health**: Monitor health của từng VM instance
- **Auto Notifications**: Thông báo tự động khi có scaling events

### 🔧 Control & Management  
- **Manual Scaling**: Scale VMSS từ 1-10 instances
- **Instance Management**: Xem chi tiết instances
- **Log Monitoring**: Xem logs từ applications và system
- **Health Checks**: Kiểm tra tình trạng health endpoints

### 🤖 Interactive Interface
- **Inline Keyboards**: Tương tác qua buttons thay vì gõ lệnh
- **Real-time Updates**: Auto refresh metrics mỗi 30s
- **Smart Notifications**: Tránh spam với intelligent notification throttling

## 📋 Các lệnh Bot

```
/start      - Khởi động bot và hiển thị menu chính
/status     - Xem trạng thái VMSS hiện tại  
/metrics    - Xem CPU, memory và performance metrics
/scale      - Thay đổi số lượng instances
/instances  - Danh sách chi tiết tất cả instances
/logs       - Xem logs gần nhất từ applications
/help       - Hiển thị hướng dẫn sử dụng
```

## 🛠️ Setup Instructions

### 1. Tạo Telegram Bot

1. Chat với [@BotFather](https://t.me/BotFather) trên Telegram
2. Gửi `/newbot` và đặt tên cho bot
3. Copy `Bot Token` được cung cấp
4. Tùy chọn: Thiết lập bot commands bằng `/setcommands`:

```
start - Khởi động bot
status - Xem trạng thái VMSS
metrics - Xem performance metrics  
scale - Thay đổi số lượng instances
instances - Danh sách instances
logs - Xem logs
help - Hướng dẫn sử dụng
```

### 2. Lấy Chat ID

1. Start bot và gửi tin nhắn bất kỳ
2. Truy cập: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Copy `chat.id` từ response JSON

### 3. Cấu hình Bot

Cấu hình file `config.json`:

```json
{
  "telegram": {
    "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
    "chat_id": "your_chat_id_here"
  },
  "azure": {
    "subscription_id": "your-azure-subscription-id",
    "resource_group": "demo-autoscale-rg", 
    "vmss_name": "demo-vmss",
    "location": "eastus"
  }
}
```

### 4. Azure Authentication

Bot sử dụng `DefaultAzureCredential` để authenticate. Có thể setup qua:

**Option A: Azure CLI (Recommended for development)**
```bash
az login
```

**Option B: Service Principal (Recommended for production)**
```bash
export AZURE_CLIENT_ID="your-client-id"
export AZURE_CLIENT_SECRET="your-client-secret"  
export AZURE_TENANT_ID="your-tenant-id"
```

**Option C: Managed Identity (For Azure VMs)**
- Không cần cấu hình thêm nếu chạy trên Azure VM với managed identity

### 5. Cài đặt và chạy

```bash
# Setup environment
./start_bot.sh setup

# Test configuration  
./start_bot.sh test

# Start bot và monitoring service
./start_bot.sh start

# Check status
./start_bot.sh status

# Stop services
./start_bot.sh stop
```

## 🏗️ Architecture

```
telegram-bot/
├── bot.py              # Main bot application
├── monitor.py          # Background monitoring service
├── config.json         # Configuration file
├── requirements.txt    # Python dependencies
├── start_bot.sh       # Startup script
└── README.md          # This file
```

### Components

**bot.py**: Main Telegram bot application
- Handle user commands và callbacks
- Interactive menus với inline keyboards  
- Azure API integration cho VMSS operations

**monitor.py**: Background monitoring service
- Continuous monitoring của VMSS metrics
- Auto notifications cho scaling events
- Performance alerts và health checks
- Intelligent notification throttling

**start_bot.sh**: Automation script
- Virtual environment management
- Service startup/shutdown
- Configuration validation
- Log management

## 📱 Bot Interface Examples

### Main Menu
```
🤖 Azure VMSS Bot 🚀

Chào mừng bạn đến với Azure VMSS Monitoring Bot!

[📊 Status] [📈 Metrics]
[🔧 Scale Up] [🔽 Scale Down]  
[📋 Instances] [📝 Logs]
```

### Status Display
```
📊 Trạng thái Azure VMSS

🖥️ VMSS: demo-vmss
• Trạng thái: Succeeded
• Số instances: 3/10
• SKU: Standard_B2s
• Location: eastus

⚙️ Autoscale: Enabled
• Range: 1-10 instances

🕐 Cập nhật: 14:30:25
[🔄 Refresh] [📈 Metrics]
```

### Metrics Display  
```
📈 Azure VMSS Metrics

🖥️ CPU Usage (5 phút gần nhất):
• Trung bình: 45.2%
• Cao nhất: 78.1%
• Thấp nhất: 12.3%

💾 Memory Usage: 62.4%
🌐 Network In: 15.8 MB
⚡ Disk Read: 2.1 MB/s

🎯 Autoscale Trigger:
• Scale Out nếu CPU > 75%  
• Scale In nếu CPU < 30%
```

## 🔔 Automatic Notifications

Bot tự động gửi thông báo khi:

### Autoscale Events
```
🤖 Azure VMSS Autoscale Alert

📈 Action: Scale Out
📊 Capacity: 2 → 5 instances  
💡 Reason: CPU threshold exceeded
🕐 Time: 14:25:30 22/09/2025
```

### Performance Alerts
```
⚠️ Azure VMSS Performance Alert

🔥 Severity: WARNING
📊 CPU Usage: 85.2%
🖥️ VMSS: demo-vmss

Recommendation:
• Monitor for automatic scale-out events
• Consider checking application performance
```

### Health Alerts
```
🏥 Azure VMSS Health Alert

❌ Unhealthy Instances: 1
• Instance 2: Application not responding

Actions:
• Check instance logs with /logs
• Consider manual intervention if needed  
```

## 🔧 Advanced Configuration

### Monitoring Settings
```json
{
  "monitoring": {
    "check_interval_seconds": 300,
    "cpu_threshold_warning": 80,
    "cpu_threshold_critical": 90,
    "enable_notifications": true
  }
}
```

### Feature Toggles
```json
{
  "features": {
    "auto_scaling_alerts": true,
    "performance_monitoring": true, 
    "log_monitoring": true,
    "health_checks": true
  }
}
```

## 🚀 Production Deployment

### Systemd Service
Tạo `/etc/systemd/system/vmss-telegram-bot.service`:

```ini
[Unit]
Description=Azure VMSS Telegram Bot
After=network.target

[Service]
Type=simple
User=azureuser
WorkingDirectory=/opt/vmss-telegram-bot
ExecStart=/opt/vmss-telegram-bot/start_bot.sh start
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "bot.py"]
```

### Security Considerations
- Sử dụng Azure Key Vault cho bot token
- Restrict bot permissions với RBAC
- Enable audit logging
- Use managed identity khi deploy trên Azure

## 🐛 Troubleshooting

### Common Issues

**Bot không start:**
```bash
# Check config
./start_bot.sh test

# Check logs
tail -f bot.log
```

**Azure authentication failed:**
```bash
# Re-login to Azure
az login

# Check permissions
az role assignment list --assignee $(az account show --query user.name -o tsv)
```

**Notifications không hoạt động:**
- Kiểm tra chat_id trong config
- Verify bot token
- Check bot permissions

### Logs
- Bot logs: `bot.log`
- Monitor logs: `monitor.log`
- System logs: `journalctl -u vmss-telegram-bot`

## 📝 Development

### Adding New Commands
1. Thêm command handler trong `bot.py`
2. Implement Azure API calls
3. Add inline keyboard buttons nếu cần
4. Update help text

### Extending Monitoring
1. Thêm new alert types trong `monitor.py`  
2. Configure thresholds trong `config.json`
3. Design notification templates
4. Test notification throttling

## 📞 Support

- Kiểm tra logs để troubleshoot issues
- Verify Azure permissions và authentication
- Test bot configuration với `./start_bot.sh test`
- Monitor Azure resource quotas và limits
