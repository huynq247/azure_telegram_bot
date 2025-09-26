# 2. LẤY LOGS HOẠT ĐỘNG - Azure VMSS Monitoring

## 📋 Tổng quan
Tính năng "Lấy Logs" cho phép xem các hoạt động gần đây của VMSS, bao gồm:
- Autoscaling events
- Instance health changes
- Application logs
- System logs
- Azure Activity logs

## 🔧 Cách thức hoạt động

### 1. Các loại logs được thu thập

#### 📊 Autoscale Activity Logs
```python
# File: services/autoscale_logs_service.py
async def get_autoscale_activities(self, hours: int = 24) -> List[AutoscaleEvent]:
```

**Thông tin bao gồm:**
- Thời gian scaling event
- Lý do scaling (metric trigger)
- Số instances trước/sau
- Rule được kích hoạt
- Cooldown period

#### 🖥️ VMSS Instance Logs  
```python
# File: services/vmss_service.py
async def get_instance_activity_logs(self) -> Dict:
```

**Thông tin bao gồm:**
- Instance creation/deletion
- Health status changes
- VM power state
- Update operations

#### 📱 Application Logs
```python
# File: services/vmss_service.py
async def get_application_logs(self, instance_id: str) -> str:
```

**Thông tin bao gồm:**
- Demo app request logs
- Error logs
- Performance metrics
- Health check results

### 2. Code Implementation

#### 📄 File: `services/autoscale_logs_service.py`
```python
class AutoscaleLogsService:
    """Service for retrieving autoscale activity logs"""
    
    def __init__(self, azure_service: AzureService, config: BotConfig):
        self.azure_service = azure_service
        self.config = config
        
    async def get_autoscale_activities(self, hours: int = 24) -> List[AutoscaleEvent]:
        """Lấy autoscale activities trong N giờ gần đây"""
        try:
            # Tính toán time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
            
            # Lấy resource group hiện tại
            resource_group = self._get_current_resource_group()
            
            # Query Azure Activity Log
            filter_query = (
                f"eventTimestamp ge '{start_time.isoformat()}' and "
                f"eventTimestamp le '{end_time.isoformat()}' and "
                f"resourceGroupName eq '{resource_group}' and "
                f"operationName.value eq 'Microsoft.Insights/AutoscaleSettings/Scaleup/Action' or "
                f"operationName.value eq 'Microsoft.Insights/AutoscaleSettings/Scaledown/Action'"
            )
            
            # Gọi Azure Monitor API
            activities = self.azure_service.monitor_client.activity_logs.list(
                filter=filter_query,
                select="eventTimestamp,operationName,status,subStatus,resourceId,properties"
            )
            
            # Parse activities thành AutoscaleEvent objects
            events = []
            for activity in activities:
                event = AutoscaleEvent(
                    timestamp=activity.event_timestamp,
                    operation=activity.operation_name.value,
                    status=activity.status.value,
                    resource_id=activity.resource_id,
                    details=activity.properties
                )
                events.append(event)
            
            return sorted(events, key=lambda x: x.timestamp, reverse=True)
            
        except Exception as e:
            logger.error(f"Error getting autoscale activities: {e}")
            return []
    
    async def get_formatted_autoscale_logs(self) -> str:
        """Lấy autoscale logs đã format cho Telegram"""
        try:
            activities = await self.get_autoscale_activities(hours=24)
            
            if not activities:
                return """
📊 *Autoscale Activity Logs*

ℹ️ Không có hoạt động autoscale nào trong 24h qua

💡 Để trigger autoscaling:
• Sử dụng Load Test để tăng CPU
• CPU > 70% trong 5 phút → Scale up
• CPU < 30% trong 10 phút → Scale down
                """
            
            logs_text = "📊 *Autoscale Activity Logs*\n\n"
            
            for activity in activities[:10]:  # Hiển thị 10 activities gần nhất
                time_str = activity.timestamp.strftime('%H:%M:%S %d/%m')
                operation = "📈 Scale Up" if "Scaleup" in activity.operation else "📉 Scale Down"
                status_emoji = "✅" if activity.status == "Succeeded" else "❌"
                
                logs_text += f"{status_emoji} {time_str} - {operation}\n"
                
                # Thêm chi tiết nếu có
                if activity.details:
                    old_capacity = activity.details.get('oldCapacity', 'N/A')
                    new_capacity = activity.details.get('newCapacity', 'N/A')
                    logs_text += f"   └ Instances: {old_capacity} → {new_capacity}\n"
                
                logs_text += "\n"
            
            logs_text += f"🕐 *Cập nhật: {datetime.now().strftime('%H:%M:%S')}*"
            
            return logs_text
            
        except Exception as e:
            logger.error(f"Error formatting autoscale logs: {e}")
            return "❌ Lỗi khi lấy autoscale logs"
```

#### 📄 File: `services/vmss_service.py`
```python
async def get_instance_activity_logs(self) -> Dict:
    """Lấy logs hoạt động của các instances"""
    try:
        resource_group = self._get_current_resource_group()
        vmss_name = self.config.demo.vmss_name
        
        # Lấy danh sách instances
        instances = list(
            self.azure_service.compute_client.virtual_machine_scale_set_vms.list(
                resource_group, vmss_name
            )
        )
        
        activities = []
        
        for instance in instances:
            # Lấy instance view để biết power state
            instance_view = self.azure_service.compute_client.virtual_machine_scale_set_vms.get_instance_view(
                resource_group, vmss_name, instance.instance_id
            )
            
            # Parse power state
            power_state = "Unknown"
            for status in instance_view.statuses:
                if status.code.startswith('PowerState/'):
                    power_state = status.code.split('/')[-1]
                    break
            
            # Lấy health status từ load balancer
            health_status = await self._get_instance_health_status(instance.instance_id)
            
            activity = {
                'instance_id': instance.instance_id,
                'power_state': power_state,
                'health_status': health_status,
                'private_ip': instance.network_profile.network_interfaces[0].ip_configurations[0].private_ip_address if instance.network_profile else 'N/A',
                'provisioning_state': instance.provisioning_state,
                'created_time': instance.time_created or 'Recently'
            }
            
            activities.append(activity)
        
        return {
            'total_instances': len(activities),
            'instances': activities,
            'updated_at': datetime.utcnow()
        }
        
    except Exception as e:
        logger.error(f"Error getting instance activity logs: {e}")
        return {
            'total_instances': 0,
            'instances': [],
            'error': str(e)
        }

async def get_application_logs(self, instance_id: str, lines: int = 100) -> str:
    """Lấy application logs từ specific instance"""
    try:
        resource_group = self._get_current_resource_group()
        vmss_name = self.config.demo.vmss_name
        
        # Script để lấy logs từ VM
        script_content = f"""
#!/bin/bash
echo "=== Demo App Logs ==="
tail -n {lines} /var/log/demo-app/app.log 2>/dev/null || echo "Demo app logs not found"

echo -e "\n=== Nginx Access Logs ==="
tail -n {lines//2} /var/log/nginx/access.log 2>/dev/null || echo "Nginx logs not found"

echo -e "\n=== System Messages ==="
tail -n {lines//4} /var/log/syslog | grep -E "(demo-app|nginx|stress)" 2>/dev/null || echo "No relevant system logs"
        """
        
        # Chạy script trên VM
        run_command_result = self.azure_service.compute_client.virtual_machine_scale_set_vms.begin_run_command(
            resource_group,
            vmss_name,
            instance_id,
            {
                'command_id': 'RunShellScript',
                'script': script_content.split('\n')
            }
        )
        
        # Chờ kết quả
        result = run_command_result.result()
        
        if result.value and len(result.value) > 0:
            return result.value[0].message or "No output from script"
        else:
            return "No logs available from instance"
            
    except Exception as e:
        logger.error(f"Error getting application logs from instance {instance_id}: {e}")
        return f"Error retrieving logs: {str(e)}"
```

#### 📄 File: `handlers/callback_handlers.py`
```python
async def handle_logs_callback(self, query: CallbackQuery) -> None:
    """Handle logs button callback"""
    try:
        # Lấy autoscale logs
        autoscale_logs = await self.autoscale_logs_service.get_formatted_autoscale_logs()
        
        # Lấy instance status
        instance_data = await self.vmss_service.get_instance_activity_logs()
        
        # Format thông tin instances
        instance_summary = ""
        if instance_data['instances']:
            running_count = sum(1 for i in instance_data['instances'] 
                              if i['power_state'] == 'running')
            healthy_count = sum(1 for i in instance_data['instances'] 
                               if i['health_status'] == 'Healthy')
            
            instance_summary = f"""
🖥️ *Instance Status:*
• Total: {instance_data['total_instances']} instances
• Running: {running_count}/{instance_data['total_instances']}
• Healthy: {healthy_count}/{instance_data['total_instances']}
            """
        
        # Tạo menu cho detailed logs
        keyboard = [
            [
                InlineKeyboardButton("📊 Chi tiết Autoscale", callback_data="autoscale_logs"),
                InlineKeyboardButton("🖥️ Instance Logs", callback_data="instance_logs")
            ],
            [
                InlineKeyboardButton("📱 App Logs", callback_data="app_logs"),
                InlineKeyboardButton("🔄 Refresh", callback_data="logs")
            ],
            [InlineKeyboardButton("◀️ Back", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        current_time = datetime.now().strftime('%H:%M:%S')
        logs_text = f"""
📋 *VMSS Activity Overview*

{autoscale_logs}

{instance_summary}

🕐 *Cập nhật: {current_time}*

💡 Chọn loại logs chi tiết bên dưới:
        """
        
        await query.edit_message_text(
            logs_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in logs callback: {e}")
        await query.edit_message_text("❌ Lỗi khi lấy logs")

async def handle_app_logs_callback(self, query: CallbackQuery) -> None:
    """Handle application logs callback"""
    try:
        await query.edit_message_text("📱 Đang lấy application logs...")
        
        # Lấy instance đầu tiên để xem logs
        instance_data = await self.vmss_service.get_instance_activity_logs()
        
        if not instance_data['instances']:
            await query.edit_message_text("❌ Không tìm thấy instance nào để lấy logs")
            return
        
        first_instance = instance_data['instances'][0]
        app_logs = await self.vmss_service.get_application_logs(
            first_instance['instance_id'], 
            lines=50
        )
        
        # Format logs cho Telegram
        formatted_logs = f"""
📱 *Application Logs* 
🖥️ Instance: {first_instance['instance_id']}

```
{app_logs[:1800]}...
```

🕐 *Thời gian: {datetime.now().strftime('%H:%M:%S')}*

💡 Để xem logs chi tiết hơn, truy cập Azure Portal
        """
        
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data="app_logs")],
            [InlineKeyboardButton("◀️ Back", callback_data="logs")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            formatted_logs,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in app logs callback: {e}")
        await query.edit_message_text("❌ Lỗi khi lấy application logs")
```

### 3. Data Models

#### 📄 File: `models/vmss_models.py`
```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class AutoscaleEvent:
    """Model for autoscale activity events"""
    timestamp: datetime
    operation: str  # 'Scaleup' hoặc 'Scaledown'
    status: str     # 'Succeeded', 'Failed', etc.
    resource_id: str
    details: Optional[Dict[str, Any]] = None
    
    @property
    def is_scale_up(self) -> bool:
        return 'Scaleup' in self.operation
    
    @property  
    def is_successful(self) -> bool:
        return self.status == 'Succeeded'

@dataclass
class InstanceActivity:
    """Model for instance activity"""
    instance_id: str
    power_state: str        # 'running', 'stopped', etc.
    health_status: str      # 'Healthy', 'Unhealthy', 'Unknown'
    private_ip: str
    provisioning_state: str # 'Succeeded', 'Creating', etc.
    created_time: str
```

### 4. Error Handling & Fallbacks

#### 🚨 Xử lý lỗi phổ biến:
```python
async def get_logs_with_fallback(self) -> str:
    """Lấy logs với fallback khi có lỗi"""
    try:
        # Thử lấy logs từ Azure
        return await self.get_autoscale_activities()
    except ResourceNotFoundError:
        return "⚠️ VMSS không tồn tại hoặc đã bị xóa"
    except AuthenticationError:
        return "🔐 Lỗi xác thực. Kiểm tra Azure credentials"
    except TimeoutError:
        return "⏱️ Timeout khi truy cập Azure. Thử lại sau."
    except Exception as e:
        logger.error(f"Unexpected error getting logs: {e}")
        return f"❌ Lỗi không xác định: {str(e)[:100]}"
```

### 5. Log Caching & Performance

#### ⚡ Caching mechanism:
```python
class LogCache:
    """Simple in-memory cache for logs"""
    def __init__(self, ttl_minutes: int = 5):
        self.cache = {}
        self.ttl = timedelta(minutes=ttl_minutes)
    
    def get(self, key: str) -> Optional[str]:
        if key in self.cache:
            data, timestamp = self.cache[key]
            if datetime.now() - timestamp < self.ttl:
                return data
        return None
    
    def set(self, key: str, data: str):
        self.cache[key] = (data, datetime.now())

# Usage
log_cache = LogCache(ttl_minutes=2)

async def get_cached_logs(self) -> str:
    cache_key = f"autoscale_logs_{self.resource_group}"
    
    # Check cache first
    cached_logs = log_cache.get(cache_key)
    if cached_logs:
        return cached_logs + "\n\n📋 *Cached data*"
    
    # Fetch fresh data
    logs = await self.get_autoscale_activities()
    log_cache.set(cache_key, logs)
    
    return logs
```

## 🎯 Kết quả

Người dùng có thể xem:
- ✅ Real-time autoscale activities
- ✅ Instance health status  
- ✅ Application logs từ VMs
- ✅ System logs và errors
- ✅ Historical data (24h)

## 💡 Tips sử dụng

1. **Refresh thường xuyên** để xem logs mới nhất
2. **Check logs trước khi troubleshoot** 
3. **App logs** hữu ích khi debug demo application
4. **Autoscale logs** giúp hiểu tại sao VMSS scale up/down
5. **Instance logs** để kiểm tra VM health
