# 1. TẠO DEMO - Azure VMSS Autoscaling

## 📋 Tổng quan
Tính năng "Tạo Demo" sẽ tự động tạo một complete Azure infrastructure bao gồm:
- Virtual Machine Scale Set (VMSS)
- Load Balancer
- Public IP
- Virtual Network
- Autoscale Settings
- Demo application

## 🔧 Cách thức hoạt động

### 1. Flow tạo demo trong code

```python
# File: services/demo_service.py
async def create_demo_infrastructure(self, demo_name: str) -> Dict:
```

**Các bước thực hiện:**

1. **Validation**: Kiểm tra tên demo, region availability
2. **Resource Group**: Tạo resource group với prefix `demo-vmss-`
3. **Network**: Tạo VNet và subnet
4. **Public IP**: Tạo static public IP cho load balancer
5. **Load Balancer**: Tạo Azure Load Balancer với health probe
6. **VMSS**: Tạo Virtual Machine Scale Set
7. **Autoscale**: Cấu hình autoscale rules
8. **Demo App**: Deploy demo application lên các VMs

### 2. Azure Resources được tạo

#### 📁 Resource Group
```
Tên: demo-vmss-{timestamp}
Location: East US (mặc định)
```

#### 🌐 Virtual Network
```yaml
Name: {demo-name}-vnet
Address Space: 10.0.0.0/16
Subnet: 
  - Name: default
  - CIDR: 10.0.0.0/24
```

#### 🔗 Load Balancer
```yaml
Name: {demo-name}-lb
Type: Standard
Frontend IP: Public IP
Backend Pool: VMSS instances
Health Probe:
  - Protocol: HTTP
  - Port: 80
  - Path: /health
```

#### 🖥️ Virtual Machine Scale Set
```yaml
Name: {demo-name}-vmss
VM Size: Standard_B1s
OS: Ubuntu 22.04 LTS
Initial Capacity: 2 instances
Max Capacity: 10 instances
Upgrade Policy: Automatic
```

#### ⚙️ Autoscale Settings
```yaml
Name: {demo-name}-autoscale
Rules:
  Scale Out:
    - Metric: CPU Percentage > 70%
    - Duration: 5 minutes
    - Action: +1 instance
    - Cooldown: 5 minutes
  
  Scale In:
    - Metric: CPU Percentage < 30%
    - Duration: 10 minutes  
    - Action: -1 instance
    - Cooldown: 5 minutes
```

### 3. Demo Application

#### 📦 Application Stack
- **Web Server**: Nginx
- **Application**: Node.js Express
- **Monitoring**: Custom health endpoint
- **Load Generator**: Stress testing tools

#### 🚀 Deployment Process
```bash
# Cloud-init script được inject vào VMs
#!/bin/bash
apt-get update -y
apt-get install -y nginx nodejs npm stress-ng

# Clone demo app
git clone https://github.com/<repo>/demo-app.git /opt/demo-app
cd /opt/demo-app
npm install

# Start services
systemctl enable nginx
systemctl start nginx
systemctl enable demo-app
systemctl start demo-app
```

### 4. Code Implementation

#### 📄 File: `services/demo_service.py`
```python
class DemoService:
    async def create_demo_infrastructure(self, demo_name: str):
        """Tạo complete demo infrastructure"""
        
        # 1. Tạo Resource Group
        rg_name = f"demo-vmss-{int(time.time())}"
        await self._create_resource_group(rg_name)
        
        # 2. Tạo Network Infrastructure
        await self._create_network_resources(rg_name, demo_name)
        
        # 3. Tạo Load Balancer
        await self._create_load_balancer(rg_name, demo_name)
        
        # 4. Tạo VMSS
        vmss_result = await self._create_vmss(rg_name, demo_name)
        
        # 5. Cấu hình Autoscale
        await self._create_autoscale_settings(rg_name, demo_name)
        
        # 6. Chờ deployment hoàn thành
        await self._wait_for_deployment(rg_name, demo_name)
        
        return {
            'success': True,
            'resource_group': rg_name,
            'demo_name': demo_name,
            'public_ip': vmss_result.get('public_ip'),
            'instances': vmss_result.get('instance_count', 2)
        }
```

#### 📄 File: `handlers/callback_handlers.py`
```python
async def handle_create_demo_callback(self, query: CallbackQuery):
    """Xử lý callback tạo demo"""
    try:
        # Show progress
        await query.edit_message_text("🏗️ Đang tạo demo infrastructure...")
        
        # Tạo demo với tên ngẫu nhiên
        demo_name = f"demo-{random.randint(1000, 9999)}"
        
        # Gọi service tạo demo
        result = await self.demo_service.create_demo_infrastructure(demo_name)
        
        if result['success']:
            success_message = f"""
✅ **Demo đã được tạo thành công!**

🎯 **Thông tin Demo:**
📝 Tên: {result['demo_name']}
🏠 Resource Group: {result['resource_group']}
🌐 Public IP: {result['public_ip']}
🖥️ Instances: {result['instances']}

⚡ **Autoscaling Rules:**
• Scale Out: CPU > 70% trong 5 phút
• Scale In: CPU < 30% trong 10 phút
• Capacity: 1-10 instances

🚀 **Demo App URL:**
http://{result['public_ip']}

💡 **Sử dụng Load Test để trigger autoscaling**
            """
            
            await query.edit_message_text(
                success_message,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_demo_management_menu()
            )
        else:
            await query.edit_message_text(f"❌ Tạo demo thất bại: {result['error']}")
            
    except Exception as e:
        logger.error(f"Error creating demo: {e}")
        await query.edit_message_text("❌ Lỗi khi tạo demo. Vui lòng thử lại.")
```

### 5. Error Handling

#### 🚨 Các lỗi phổ biến:
1. **Quota exceeded**: Vượt quá limit của subscription
2. **Resource name conflict**: Tên resource đã tồn tại
3. **Network errors**: Timeout khi gọi Azure API
4. **Permission denied**: Không đủ quyền tạo resources

#### 🔧 Xử lý lỗi:
```python
try:
    result = await self.azure_service.create_resource(...)
except ResourceExistsError:
    # Thử với tên khác
    result = await self.azure_service.create_resource_with_suffix(...)
except QuotaExceededError:
    return {'success': False, 'error': 'Đã vượt quá quota. Thử region khác.'}
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    return {'success': False, 'error': 'Lỗi không xác định'}
```

### 6. Monitoring & Logs

#### 📊 Theo dõi quá trình tạo:
- Real-time progress updates qua Telegram
- Detailed logs trong `logs/bot.log`
- Azure Activity Log tracking
- Resource creation timestamps

#### 📝 Sample Log Output:
```
2025-09-26 11:30:00 - INFO - Starting demo creation: demo-1234
2025-09-26 11:30:05 - INFO - Resource group created: demo-vmss-1727347800
2025-09-26 11:30:30 - INFO - Virtual network created successfully
2025-09-26 11:31:00 - INFO - Load balancer deployment started
2025-09-26 11:32:00 - INFO - VMSS creation initiated
2025-09-26 11:35:00 - INFO - Autoscale settings configured
2025-09-26 11:36:00 - INFO - Demo creation completed successfully
```

## 🎯 Kết quả

Sau khi hoàn thành, bạn sẽ có:
- ✅ Complete Azure infrastructure
- ✅ Working demo application
- ✅ Configured autoscaling
- ✅ Monitoring and logging
- ✅ Load testing capabilities

## 💰 Chi phí dự kiến

- **VMSS (2x Standard_B1s)**: ~$30/tháng
- **Load Balancer Standard**: ~$20/tháng
- **Public IP**: ~$4/tháng
- **Network egress**: ~$5/tháng

**Tổng**: ~$59/tháng (khi chạy 24/7)

💡 **Lưu ý**: Nhớ xóa demo sau khi test để tránh chi phí không cần thiết!
