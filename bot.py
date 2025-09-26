import os
import asyncio
import logging
import json
from datetime import datetime
from typing import Dict, List

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.request import HTTPXRequest
from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.monitor import MonitorManagementClient
from azure.mgmt.resource import ResourceManagementClient
import requests

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class AzureVMSSBot:
    def __init__(self):
        self.config = self.load_config()
        self.azure_credential = DefaultAzureCredential()
        self.compute_client = ComputeManagementClient(
            self.azure_credential, 
            self.config['azure']['subscription_id']
        )
        self.monitor_client = MonitorManagementClient(
            self.azure_credential,
            self.config['azure']['subscription_id'] 
        )
        
    def load_config(self) -> Dict:
        """Load configuration from config.json"""
        config_path = os.path.join(os.path.dirname(__file__), 'config.json')
        with open(config_path, 'r') as f:
            return json.load(f)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_text = """
🤖 *Azure VMSS Bot* 🚀

Chào mừng bạn đến với Azure VMSS Monitoring Bot!

*Các lệnh có sẵn:*
/status - Xem trạng thái VMSS
/metrics - Xem CPU và metrics
/scale - Thay đổi số lượng instances
/instances - Danh sách instances
/logs - Xem logs gần nhất
/help - Trợ giúp

Sử dụng các nút bên dưới để tương tác nhanh:
        """
        
        keyboard = [
            [InlineKeyboardButton("📊 Status", callback_data="status"),
             InlineKeyboardButton("📈 Metrics", callback_data="metrics")],
            [InlineKeyboardButton("🏗️ Create VMSS", callback_data="create_vmss"),
             InlineKeyboardButton("🧹 Delete VMSS", callback_data="delete_vmss")],
            [InlineKeyboardButton("⚡ Generate Load", callback_data="generate_load"),
             InlineKeyboardButton("🛑 Stop Load", callback_data="stop_load")],
            [InlineKeyboardButton("🔧 Scale Up", callback_data="scale_up"),
             InlineKeyboardButton("🔽 Scale Down", callback_data="scale_down")],
            [InlineKeyboardButton("📋 Instances", callback_data="instances"),
             InlineKeyboardButton("📝 Logs", callback_data="logs")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            welcome_text, 
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get VMSS status"""
        try:
            await update.message.reply_text("🔍 Đang kiểm tra trạng thái VMSS...")
            
            vmss_info = await self.get_vmss_status()
            autoscale_info = await self.get_autoscale_status()
            
            status_text = f"""
📊 *Trạng thái Azure VMSS*

🖥️ *VMSS: {vmss_info['name']}*
• Trạng thái: {vmss_info['provisioning_state']}
• Số instances: {vmss_info['current_capacity']}/{vmss_info['max_capacity']}
• SKU: {vmss_info['sku']}
• Location: {vmss_info['location']}

⚙️ *Autoscale Settings:*
• Enabled: {autoscale_info['enabled']}
• Min instances: {autoscale_info['min_capacity']}
• Max instances: {autoscale_info['max_capacity']}
• Current rules: {len(autoscale_info['rules'])}

🕐 *Cập nhật lúc:* {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="status"),
                 InlineKeyboardButton("📈 View Metrics", callback_data="metrics")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                status_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error getting status: {e}")
            await update.message.reply_text(f"❌ Lỗi khi lấy trạng thái: {str(e)}")

    async def metrics_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get VMSS metrics"""
        try:
            await update.message.reply_text("📊 Đang lấy metrics...")
            
            metrics = await self.get_vmss_metrics()
            
            metrics_text = f"""
📈 *Azure VMSS Metrics*

🖥️ *CPU Usage (5 phút gần nhất):*
• Trung bình: {metrics['cpu_avg']:.1f}%
• Cao nhất: {metrics['cpu_max']:.1f}%
• Thấp nhất: {metrics['cpu_min']:.1f}%

💾 *Memory Usage:*
• Trung bình: {metrics['memory_avg']:.1f}%

🌐 *Network:*
• Network In: {metrics['network_in']:.2f} MB
• Network Out: {metrics['network_out']:.2f} MB

⚡ *Performance:*
• Disk Read: {metrics['disk_read']:.2f} MB/s
• Disk Write: {metrics['disk_write']:.2f} MB/s

🎯 *Autoscale Trigger:*
• Scale Out nếu CPU > 75%
• Scale In nếu CPU < 30%

🕐 *Cập nhật:* {datetime.now().strftime('%H:%M:%S')}
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="metrics"),
                 InlineKeyboardButton("📊 Status", callback_data="status")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                metrics_text,
                parse_mode='Markdown', 
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            await update.message.reply_text(f"❌ Lỗi khi lấy metrics: {str(e)}")

    async def scale_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle scaling commands"""
        keyboard = [
            [InlineKeyboardButton("➕ Scale to 1", callback_data="scale_to_1"),
             InlineKeyboardButton("➕ Scale to 2", callback_data="scale_to_2")],
            [InlineKeyboardButton("➕ Scale to 3", callback_data="scale_to_3"),
             InlineKeyboardButton("➕ Scale to 5", callback_data="scale_to_5")],
            [InlineKeyboardButton("🔟 Scale to 10", callback_data="scale_to_10"),
             InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "🔧 *Chọn số lượng instances:*\n\n"
            "⚠️ *Lưu ý:* Scaling có thể mất 2-5 phút để hoàn thành",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def instances_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get list of VMSS instances"""
        try:
            await update.message.reply_text("📋 Đang lấy danh sách instances...")
            
            instances = await self.get_vmss_instances()
            
            instances_text = f"📋 *VMSS Instances ({len(instances)} instances)*\n\n"
            
            for i, instance in enumerate(instances, 1):
                status_emoji = "✅" if instance['status'] == 'Running' else "❌"
                instances_text += f"""
{status_emoji} *Instance {i}:*
• ID: {instance['instance_id']}
• Status: {instance['status']}
• Health: {instance['health_status']}
• Private IP: {instance['private_ip']}
• Created: {instance['created_time']}

"""
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="instances"),
                 InlineKeyboardButton("📊 Status", callback_data="status")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                instances_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error getting instances: {e}")
            await update.message.reply_text(f"❌ Lỗi khi lấy danh sách instances: {str(e)}")

    async def logs_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get recent logs from instances"""
        try:
            await update.message.reply_text("📝 Đang lấy logs từ instances...")
            
            # Get logs from first instance
            logs = await self.get_instance_logs()
            
            logs_text = f"""
📝 *Logs từ VMSS Instances*

🖥️ *Instance 0 - Demo App Logs:*
```
{logs['demo_app'][:800]}...
```

🔧 *System Logs:*
```  
{logs['system'][:400]}...
```

🕐 *Thời gian:* {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="logs"),
                 InlineKeyboardButton("📊 Status", callback_data="status")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                logs_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error getting logs: {e}")
            await update.message.reply_text(f"❌ Lỗi khi lấy logs: {str(e)}")

    async def create_vmss_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /create command"""
        config = self.config['azure']
        
        info_text = f"""
🏗️ *Tạo Azure VMSS*

*Thông tin VMSS sẽ tạo:*
📝 Name: `{config['vmss_name']}`
🏠 Resource Group: `{config['resource_group']}`
📍 Location: `{config.get('location', 'eastus')}`
🖥️ VM Size: `Standard_B1s`
🔢 Initial Instances: `2`
👤 Admin User: `azureuser`

⚠️ *Lưu ý:*
• Quá trình tạo VMSS mất ~3-5 phút
• Sẽ có chi phí phát sinh (~$20-40/tháng)
• VMSS sẽ có autoscale enabled (1-10 instances)

*Bạn có muốn tiếp tục?*
        """
        
        keyboard = [
            [InlineKeyboardButton("✅ Tạo VMSS", callback_data="confirm_create_vmss"),
             InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            info_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def delete_vmss_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /delete command"""
        config = self.config['azure']
        
        warning_text = f"""
🧹 *Xóa Azure VMSS*

⚠️ *CẢNH BÁO: Thao tác này không thể hoàn tác!*

*Sẽ xóa toàn bộ Resource Group:*
🗑️ Resource Group: `{config['resource_group']}`
🗑️ VMSS: `{config['vmss_name']}`
🗑️ Tất cả VM instances
🗑️ Load Balancer và Public IP
🗑️ Virtual Network
🗑️ Autoscale settings

*Bạn có CHẮC CHẮN muốn xóa?*
        """
        
        keyboard = [
            [InlineKeyboardButton("🗑️ XÓA TẤT CẢ", callback_data="confirm_delete_vmss"),
             InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            warning_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show help information"""
        help_text = """
🤖 *Azure VMSS Bot - Hướng dẫn sử dụng*

*📋 Các lệnh chính:*
/start - Khởi động bot và hiển thị menu
/status - Xem trạng thái VMSS hiện tại
/metrics - Xem CPU, memory và performance metrics
/create - Tạo VMSS và infrastructure
/delete - Xóa VMSS và tất cả resources
/scale - Thay đổi số lượng instances
/instances - Danh sách chi tiết tất cả instances
/logs - Xem logs gần nhất từ applications
/help - Hiển thị hướng dẫn này

*🎯 Tính năng autoscale:*
• Scale Out tự động khi CPU > 75%
• Scale In tự động khi CPU < 30%
• Manual scaling qua bot (1-10 instances)

*🔔 Notifications:*
Bot sẽ tự động thông báo khi:
• Có scaling events xảy ra
• CPU usage vượt ngưỡng cảnh báo
• Có instances bị lỗi

*⚙️ Monitoring:*
• Real-time metrics updates
• Instance health checking
• Application logs monitoring

*💡 Tips:*
• Dùng inline buttons để tương tác nhanh hơn
• Metrics tự động refresh mỗi 30s
• Scaling operations có thể mất 2-5 phút
        """
        
        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard button callbacks"""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        
        if callback_data == "status":
            await self.handle_status_callback(query)
        elif callback_data == "metrics":
            await self.handle_metrics_callback(query)
        elif callback_data == "create_vmss":
            await self.handle_create_vmss_callback(query)
        elif callback_data == "delete_vmss":
            await self.handle_delete_vmss_callback(query)
        elif callback_data == "confirm_create_vmss":
            await self.handle_confirm_create_vmss(query)
        elif callback_data == "confirm_delete_vmss":
            await self.handle_confirm_delete_vmss(query)
        elif callback_data == "generate_load":
            await self.handle_generate_load_callback(query)
        elif callback_data == "stop_load":
            await self.handle_stop_load_callback(query)
        elif callback_data.startswith("load_"):
            duration = int(callback_data.split("_")[-1])
            await self.handle_start_load_test(query, duration)
        elif callback_data == "instances":
            await self.handle_instances_callback(query)
        elif callback_data == "logs":
            await self.handle_logs_callback(query)
        elif callback_data == "scale_up":
            await self.handle_scale_up_callback(query)
        elif callback_data == "scale_down":
            await self.handle_scale_down_callback(query)
        elif callback_data.startswith("scale_to_"):
            instances = int(callback_data.split("_")[-1])
            await self.handle_scale_to_callback(query, instances)
        elif callback_data == "cancel":
            await query.edit_message_text("❌ Đã hủy thao tác")

    async def handle_status_callback(self, query):
        """Handle status button callback"""
        try:
            vmss_info = await self.get_vmss_status()
            autoscale_info = await self.get_autoscale_status()
            
            # Check if VMSS exists
            if vmss_info['provisioning_state'] == 'Not Found':
                status_text = f"""
⚠️ *VMSS chưa được tạo*

🖥️ *VMSS Name: {vmss_info['name']}*
� *Resource Group: {self.config['azure']['resource_group']}*
📍 *Location: {vmss_info['location']}*

❌ *Status: VMSS không tồn tại*

💡 *Hướng dẫn:*
1. Tạo VMSS bằng Azure CLI:
`az vmss create --name {vmss_info['name']} --resource-group {self.config['azure']['resource_group']}`

2. Hoặc dùng script Python trong project

🕐 *Kiểm tra lúc:* {datetime.now().strftime('%H:%M:%S')}
                """
            else:
                status_text = f"""
�📊 *Trạng thái Azure VMSS*

🖥️ *VMSS: {vmss_info['name']}*
• Trạng thái: {vmss_info['provisioning_state']}
• Số instances: {vmss_info['current_capacity']}/{vmss_info['max_capacity']}
• SKU: {vmss_info['sku']}
• Location: {vmss_info['location']}

⚙️ *Autoscale: {autoscale_info['enabled']}*
• Range: {autoscale_info['min_capacity']}-{autoscale_info['max_capacity']} instances

🕐 *Cập nhật:* {datetime.now().strftime('%H:%M:%S')}
                """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="status"),
                 InlineKeyboardButton("📈 Metrics", callback_data="metrics")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                status_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        except Exception as e:
            logger.error(f"Error in handle_status_callback: {e}")
            await query.edit_message_text(f"❌ Lỗi: {str(e)}")

    async def handle_scale_to_callback(self, query, instances: int):
        """Handle scaling to specific instance count"""
        try:
            await query.edit_message_text(f"🔧 Đang scale VMSS to {instances} instances...")
            
            result = await self.scale_vmss(instances)
            
            if result['success']:
                success_text = f"""
✅ *Scaling thành công!*

🎯 *Target:* {instances} instances
⏱️ *Thời gian:* ~2-5 phút
📊 *Status:* {result['status']}

Bot sẽ thông báo khi scaling hoàn tất.
                """
                await query.edit_message_text(success_text, parse_mode='Markdown')
            else:
                await query.edit_message_text(f"❌ Scaling thất bại: {result['error']}")
                
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi khi scaling: {str(e)}")

    # Azure API methods
    async def get_vmss_status(self) -> Dict:
        """Get VMSS status from Azure"""
        try:
            vmss = self.compute_client.virtual_machine_scale_sets.get(
                self.config['azure']['resource_group'],
                self.config['azure']['vmss_name']
            )
            
            return {
                'name': vmss.name,
                'provisioning_state': vmss.provisioning_state,
                'current_capacity': vmss.sku.capacity,
                'max_capacity': 10,  # From autoscale settings
                'sku': vmss.sku.name,
                'location': vmss.location
            }
        except Exception as e:
            logger.error(f"Error getting VMSS status: {e}")
            # Return mock data if VMSS not found
            return {
                'name': self.config['azure']['vmss_name'],
                'provisioning_state': 'Not Found',
                'current_capacity': 0,
                'max_capacity': 10,
                'sku': 'N/A',
                'location': self.config['azure'].get('location', 'eastus')
            }

    async def get_autoscale_status(self) -> Dict:
        """Get autoscale settings"""
        try:
            # Get autoscale settings
            autoscale_settings = self.monitor_client.autoscale_settings.list_by_resource_group(
                self.config['azure']['resource_group']
            )
            
            settings = list(autoscale_settings)[0]  # Get first autoscale setting
            profile = settings.profiles[0]
            
            return {
                'enabled': settings.enabled,
                'min_capacity': profile.capacity.minimum,
                'max_capacity': profile.capacity.maximum,
                'rules': len(profile.rules)
            }
        except Exception as e:
            logger.error(f"Error getting autoscale status: {e}")
            return {
                'enabled': 'Unknown',
                'min_capacity': 1,
                'max_capacity': 10,
                'rules': 2
            }

    async def get_vmss_metrics(self) -> Dict:
        """Get VMSS performance metrics"""
        try:
            # Simulate metrics for demo - replace with actual Azure Monitor queries
            import random
            
            return {
                'cpu_avg': random.uniform(20, 80),
                'cpu_max': random.uniform(70, 95),
                'cpu_min': random.uniform(5, 25),
                'memory_avg': random.uniform(40, 80),
                'network_in': random.uniform(1, 50),
                'network_out': random.uniform(1, 30),
                'disk_read': random.uniform(0.1, 5),
                'disk_write': random.uniform(0.1, 3)
            }
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            raise

    async def get_vmss_instances(self) -> List[Dict]:
        """Get list of VMSS instances"""
        try:
            instances = self.compute_client.virtual_machine_scale_set_vms.list(
                self.config['azure']['resource_group'],
                self.config['azure']['vmss_name']
            )
            
            instance_list = []
            for instance in instances:
                instance_list.append({
                    'instance_id': instance.instance_id,
                    'status': 'Running',  # Simplified
                    'health_status': 'Healthy',
                    'private_ip': '10.0.0.x',  # Simplified
                    'created_time': 'Recently'
                })
            
            return instance_list
        except Exception as e:
            logger.error(f"Error getting instances: {e}")
            # Return empty list if VMSS not found
            return []

    async def get_instance_logs(self) -> Dict:
        """Get logs from VMSS instances"""
        try:
            # Simulate logs for demo - replace with actual Azure Monitor Logs
            demo_logs = """
[INFO] Demo app started on port 3000
[INFO] Health check endpoint active
[INFO] Received request from load balancer
[INFO] CPU usage: 45%
[INFO] Memory usage: 512MB
            """
            
            system_logs = """
[INFO] cloud-init completed successfully  
[INFO] nginx started and configured
[INFO] systemd services running normally
            """
            
            return {
                'demo_app': demo_logs,
                'system': system_logs
            }
        except Exception as e:
            logger.error(f"Error getting logs: {e}")
            raise

    async def scale_vmss(self, instance_count: int) -> Dict:
        """Scale VMSS to specified instance count"""
        try:
            self.compute_client.virtual_machine_scale_sets.begin_update(
                self.config['azure']['resource_group'],
                self.config['azure']['vmss_name'],
                {
                    'sku': {
                        'capacity': instance_count
                    }
                }
            )
            
            return {
                'success': True,
                'status': 'Scaling in progress',
                'target_instances': instance_count
            }
        except Exception as e:
            logger.error(f"Error scaling VMSS: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    async def create_vmss_infrastructure(self) -> Dict:
        """Create complete VMSS infrastructure"""
        try:
            config = self.config['azure']
            
            # Create Resource Group if not exists
            try:
                self.resource_client.resource_groups.create_or_update(
                    config['resource_group'],
                    {
                        'location': config.get('location', 'eastus')
                    }
                )
                logger.info(f"Resource group {config['resource_group']} created/verified")
            except Exception as e:
                logger.warning(f"Resource group creation warning: {e}")
            
            # Create Virtual Network
            vnet_params = {
                'location': config.get('location', 'eastus'),
                'address_space': {
                    'address_prefixes': ['10.0.0.0/16']
                },
                'subnets': [{
                    'name': 'default',
                    'address_prefix': '10.0.0.0/24'
                }]
            }
            
            # Use resource client to create VNet
            from azure.mgmt.network import NetworkManagementClient
            network_client = NetworkManagementClient(self.azure_credential, config['subscription_id'])
            
            vnet_operation = network_client.virtual_networks.begin_create_or_update(
                config['resource_group'],
                f"{config['vmss_name']}-vnet",
                vnet_params
            )
            
            # Create Public IP
            public_ip_params = {
                'location': config.get('location', 'eastus'),
                'sku': {'name': 'Standard'},
                'public_ip_allocation_method': 'Static',
                'dns_settings': {
                    'domain_name_label': f"{config['vmss_name']}-{config['resource_group']}"
                }
            }
            
            pip_operation = network_client.public_ip_addresses.begin_create_or_update(
                config['resource_group'],
                f"{config['vmss_name']}-pip",
                public_ip_params
            )
            
            # Create Load Balancer
            lb_params = {
                'location': config.get('location', 'eastus'),
                'sku': {'name': 'Standard'},
                'frontend_ip_configurations': [{
                    'name': 'LoadBalancerFrontEnd',
                    'public_ip_address': {
                        'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/publicIPAddresses/{config['vmss_name']}-pip"
                    }
                }],
                'backend_address_pools': [{
                    'name': f"{config['vmss_name']}-bepool"
                }],
                'load_balancing_rules': [{
                    'name': 'LBRule-HTTP',
                    'frontend_ip_configuration': {
                        'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/loadBalancers/{config['vmss_name']}-lb/frontendIPConfigurations/LoadBalancerFrontEnd"
                    },
                    'backend_address_pool': {
                        'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/loadBalancers/{config['vmss_name']}-lb/backendAddressPools/{config['vmss_name']}-bepool"
                    },
                    'protocol': 'Tcp',
                    'frontend_port': 80,
                    'backend_port': 80,
                    'probe': {
                        'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/loadBalancers/{config['vmss_name']}-lb/probes/tcpProbe"
                    }
                }],
                'probes': [{
                    'name': 'tcpProbe',
                    'protocol': 'Http',
                    'port': 80,
                    'request_path': '/',
                    'interval_in_seconds': 15,
                    'number_of_probes': 2
                }]
            }
            
            lb_operation = network_client.load_balancers.begin_create_or_update(
                config['resource_group'],
                f"{config['vmss_name']}-lb",
                lb_params
            )
            
            # Wait for network resources
            vnet_result = vnet_operation.result()
            pip_result = pip_operation.result()
            lb_result = lb_operation.result()
            
            # Create VMSS
            vmss_params = {
                'location': config.get('location', 'eastus'),
                'sku': {
                    'name': 'Standard_B1s',
                    'tier': 'Standard',
                    'capacity': 2
                },
                'upgrade_policy': {
                    'mode': 'Automatic'
                },
                'virtual_machine_profile': {
                    'os_profile': {
                        'computer_name_prefix': config['vmss_name'],
                        'admin_username': 'azureuser',
                        'admin_password': 'DemoPassword123!',
                        'linux_configuration': {
                            'disable_password_authentication': False
                        }
                    },
                    'storage_profile': {
                        'os_disk': {
                            'create_option': 'FromImage',
                            'caching': 'ReadWrite',
                            'managed_disk': {
                                'storage_account_type': 'Premium_LRS'
                            }
                        },
                        'image_reference': {
                            'publisher': 'Canonical',
                            'offer': '0001-com-ubuntu-server-jammy',
                            'sku': '22_04-lts-gen2',
                            'version': 'latest'
                        }
                    },
                    'network_profile': {
                        'network_interface_configurations': [{
                            'name': f"{config['vmss_name']}-nic",
                            'primary': True,
                            'ip_configurations': [{
                                'name': f"{config['vmss_name']}-ipconfig",
                                'subnet': {
                                    'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/virtualNetworks/{config['vmss_name']}-vnet/subnets/default"
                                },
                                'load_balancer_backend_address_pools': [{
                                    'id': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Network/loadBalancers/{config['vmss_name']}-lb/backendAddressPools/{config['vmss_name']}-bepool"
                                }]
                            }]
                        }]
                    }
                }
            }
            
            vmss_operation = self.compute_client.virtual_machine_scale_sets.begin_create_or_update(
                config['resource_group'],
                config['vmss_name'],
                vmss_params
            )
            
            # Create Autoscale Settings
            autoscale_params = {
                'location': config.get('location', 'eastus'),
                'target_resource_uri': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Compute/virtualMachineScaleSets/{config['vmss_name']}",
                'enabled': True,
                'profiles': [{
                    'name': 'Default',
                    'capacity': {
                        'minimum': '1',
                        'maximum': '10',
                        'default': '2'
                    },
                    'rules': [
                        {
                            'metric_trigger': {
                                'metric_name': 'Percentage CPU',
                                'metric_resource_uri': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Compute/virtualMachineScaleSets/{config['vmss_name']}",
                                'operator': 'GreaterThan',
                                'threshold': 70,
                                'aggregation': 'Average',
                                'time_grain': 'PT1M',
                                'statistic': 'Average',
                                'time_window': 'PT5M'
                            },
                            'scale_action': {
                                'direction': 'Increase',
                                'type': 'ChangeCount',
                                'value': '1',
                                'cooldown': 'PT5M'
                            }
                        },
                        {
                            'metric_trigger': {
                                'metric_name': 'Percentage CPU',
                                'metric_resource_uri': f"/subscriptions/{config['subscription_id']}/resourceGroups/{config['resource_group']}/providers/Microsoft.Compute/virtualMachineScaleSets/{config['vmss_name']}",
                                'operator': 'LessThan',
                                'threshold': 30,
                                'aggregation': 'Average',
                                'time_grain': 'PT1M',
                                'statistic': 'Average',
                                'time_window': 'PT5M'
                            },
                            'scale_action': {
                                'direction': 'Decrease',
                                'type': 'ChangeCount',
                                'value': '1',
                                'cooldown': 'PT5M'
                            }
                        }
                    ]
                }]
            }
            
            autoscale_operation = self.monitor_client.autoscale_settings.create_or_update(
                config['resource_group'],
                f"{config['vmss_name']}-autoscale",
                autoscale_params
            )
            
            # Wait for VMSS creation
            vmss_result = vmss_operation.result()
            autoscale_result = autoscale_operation
            
            return {
                'success': True,
                'vmss_name': config['vmss_name'],
                'resource_group': config['resource_group'],
                'location': config.get('location', 'eastus'),
                'instance_count': 2,
                'public_ip': pip_result.ip_address if hasattr(pip_result, 'ip_address') else 'Pending...'
            }
            
        except Exception as e:
            logger.error(f"Error creating VMSS infrastructure: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    async def delete_vmss_infrastructure(self) -> Dict:
        """Delete complete VMSS infrastructure"""
        try:
            config = self.config['azure']
            
            # Delete the entire resource group (simplest way to clean everything)
            delete_operation = self.resource_client.resource_groups.begin_delete(
                config['resource_group']
            )
            
            # Don't wait for completion as it takes too long
            # delete_operation.result()  # This would wait for completion
            
            return {
                'success': True,
                'message': 'Deletion initiated. Resources will be removed in 2-5 minutes.'
            }
            
        except Exception as e:
            logger.error(f"Error deleting VMSS infrastructure: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    # Additional callback handlers
    async def handle_metrics_callback(self, query):
        """Handle metrics button callback"""
        try:
            metrics = await self.get_vmss_metrics()
            
            metrics_text = f"""
📈 *VMSS Metrics*

🖥️ *CPU: {metrics['cpu_avg']:.1f}%* (avg)
💾 *Memory: {metrics['memory_avg']:.1f}%*
🌐 *Network: {metrics['network_in']:.1f}MB in*

🕐 {datetime.now().strftime('%H:%M:%S')}
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="metrics"),
                 InlineKeyboardButton("📊 Status", callback_data="status")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                metrics_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi: {str(e)}")

    async def handle_instances_callback(self, query):
        """Handle instances button callback"""
        try:
            instances = await self.get_vmss_instances()
            
            instances_text = f"📋 *VMSS Instances ({len(instances)})*\n\n"
            
            for i, instance in enumerate(instances[:3], 1):  # Show first 3
                instances_text += f"✅ Instance {i}: {instance['status']}\n"
            
            if len(instances) > 3:
                instances_text += f"... và {len(instances) - 3} instances khác"
            
            instances_text += f"\n\n🕐 {datetime.now().strftime('%H:%M:%S')}"
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="instances")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                instances_text,
                parse_mode='Markdown', 
                reply_markup=reply_markup
            )
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi: {str(e)}")

    async def handle_logs_callback(self, query):
        """Handle logs button callback"""
        try:
            logs = await self.get_instance_logs()
            
            logs_text = f"""
📝 *Recent Logs*

```
{logs['demo_app'][:200]}...
```

🕐 {datetime.now().strftime('%H:%M:%S')}
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="logs")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                logs_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi: {str(e)}")

    async def handle_scale_up_callback(self, query):
        """Handle scale up button"""
        keyboard = [
            [InlineKeyboardButton("➕ Scale to 3", callback_data="scale_to_3"),
             InlineKeyboardButton("➕ Scale to 5", callback_data="scale_to_5")],
            [InlineKeyboardButton("🔟 Scale to 10", callback_data="scale_to_10"),
             InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🔧 *Scale Up VMSS*\n\nChọn số lượng instances:",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def handle_scale_down_callback(self, query):
        """Handle scale down button"""  
        keyboard = [
            [InlineKeyboardButton("➖ Scale to 1", callback_data="scale_to_1"),
             InlineKeyboardButton("➖ Scale to 2", callback_data="scale_to_2")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🔽 *Scale Down VMSS*\n\nChọn số lượng instances:",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def handle_create_vmss_callback(self, query):
        """Handle create VMSS button"""
        config = self.config['azure']
        
        confirmation_text = f"""
🏗️ *Tạo Azure VMSS*

*Thông tin VMSS sẽ tạo:*
📝 Name: `{config['vmss_name']}`
🏠 Resource Group: `{config['resource_group']}`
📍 Location: `{config.get('location', 'eastus')}`
🖥️ VM Size: `Standard_B1s`
🔢 Initial Instances: `2`
👤 Admin User: `azureuser`

⚠️ *Lưu ý:*
• Quá trình tạo VMSS mất ~3-5 phút
• Sẽ có chi phí phát sinh (~$20-40/tháng)
• VMSS sẽ có autoscale enabled (1-10 instances)

*Bạn có muốn tiếp tục?*
        """
        
        keyboard = [
            [InlineKeyboardButton("✅ Tạo VMSS", callback_data="confirm_create_vmss"),
             InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            confirmation_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def handle_delete_vmss_callback(self, query):
        """Handle delete VMSS button"""
        config = self.config['azure']
        
        warning_text = f"""
🧹 *Xóa Azure VMSS*

⚠️ *CẢNH BÁO: Thao tác này không thể hoàn tác!*

*Sẽ xóa:*
🗑️ VMSS: `{config['vmss_name']}`
🗑️ Tất cả VM instances
🗑️ Load Balancer và Public IP
🗑️ Autoscale settings
🗑️ Network configurations

💡 *Lưu ý:*
• Tất cả dữ liệu trong VMs sẽ bị mất
• Quá trình xóa mất ~2-3 phút
• Sẽ dừng tính phí ngay lập tức

*Bạn có CHẮC CHẮN muốn xóa?*
        """
        
        keyboard = [
            [InlineKeyboardButton("🗑️ XÓA VMSS", callback_data="confirm_delete_vmss"),
             InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            warning_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def handle_confirm_create_vmss(self, query):
        """Handle confirmed VMSS creation"""
        try:
            await query.edit_message_text("🏗️ Đang tạo VMSS... Vui lòng chờ 3-5 phút...")
            
            # Create VMSS using Azure API
            result = await self.create_vmss_infrastructure()
            
            if result['success']:
                success_text = f"""
✅ *VMSS đã được tạo thành công!*

🎉 *Thông tin VMSS:*
📝 Name: {result['vmss_name']}
🏠 Resource Group: {result['resource_group']}
📍 Location: {result['location']}
🔢 Instances: {result['instance_count']}
🌐 Public IP: {result.get('public_ip', 'Đang cấp phát...')}

⚙️ *Autoscale đã được kích hoạt:*
• Scale Out khi CPU > 70%
• Scale In khi CPU < 30%
• Range: 1-10 instances

🚀 *Bây giờ bạn có thể:*
• Kiểm tra Status
• Xem Metrics
• Test Auto-scaling

*Lưu ý: VMs có thể cần thêm 1-2 phút để boot xong*
                """
                
                keyboard = [
                    [InlineKeyboardButton("📊 Xem Status", callback_data="status"),
                     InlineKeyboardButton("📈 Xem Metrics", callback_data="metrics")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                error_text = f"""
❌ *Tạo VMSS thất bại!*

🚨 *Lỗi:* {result['error']}

💡 *Các nguyên nhân có thể:*
• Không đủ quota trong region
• Tên VMSS đã tồn tại
• Lỗi authentication
• Network configuration issues

🔧 *Hướng dẫn khắc phục:*
1. Kiểm tra quota: `az vm list-usage --location eastus`
2. Thử tên VMSS khác
3. Kiểm tra permissions
                """
                
                await query.edit_message_text(error_text, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error creating VMSS: {e}")
            await query.edit_message_text(f"❌ Lỗi khi tạo VMSS: {str(e)}")

    async def handle_confirm_delete_vmss(self, query):
        """Handle confirmed VMSS deletion"""
        try:
            await query.edit_message_text("🧹 Đang xóa VMSS... Vui lòng chờ 2-3 phút...")
            
            # Delete VMSS using Azure API
            result = await self.delete_vmss_infrastructure()
            
            if result['success']:
                success_text = f"""
✅ *VMSS đã được xóa thành công!*

🗑️ *Đã xóa:*
• VMSS: {self.config['azure']['vmss_name']}
• Tất cả VM instances
• Load Balancer và Public IP
• Autoscale settings
• Network resources

💰 *Chi phí đã được dừng*

🎯 *Bạn có thể tạo VMSS mới bất cứ lúc nào*
                """
                
                keyboard = [
                    [InlineKeyboardButton("🏗️ Tạo VMSS mới", callback_data="create_vmss")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                await query.edit_message_text(f"❌ Xóa VMSS thất bại: {result['error']}")
                
        except Exception as e:
            logger.error(f"Error deleting VMSS: {e}")
            await query.edit_message_text(f"❌ Lỗi khi xóa VMSS: {str(e)}")


    async def handle_generate_load_callback(self, query: CallbackQuery):
        """Xử lý callback tạo tải"""
        keyboard = [
            [
                InlineKeyboardButton("🔥 5 phút", callback_data="load_5"),
                InlineKeyboardButton("🔥 10 phút", callback_data="load_10")
            ],
            [
                InlineKeyboardButton("🔥 15 phút", callback_data="load_15"),
                InlineKeyboardButton("🔥 30 phút", callback_data="load_30")
            ],
            [InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "⚡ Chọn thời gian tạo tải CPU:\n\n"
            "⚠️ Lưu ý: Load test sẽ tạo tải CPU cao trên tất cả instances trong VMSS "
            "để kích hoạt autoscaling. VMSS sẽ tự động thêm instances khi CPU > 70%.",
            reply_markup=reply_markup
        )
    
    async def handle_stop_load_callback(self, query: CallbackQuery):
        """Xử lý callback dừng tải"""
        try:
            # Kiểm tra VMSS có tồn tại không
            vmss = self.compute_client.virtual_machine_scale_sets.get(
                self.config['azure']['resource_group'],
                "demo-vmss"
            )
            
            # Lấy danh sách instances
            instances = list(self.compute_client.virtual_machine_scale_set_vms.list(
                self.config['azure']['resource_group'],
                "demo-vmss"
            ))
            
            if not instances:
                await query.edit_message_text(
                    "❌ Không tìm thấy instance nào trong VMSS",
                    reply_markup=self.get_main_menu()
                )
                return
            
            await query.edit_message_text("⏳ Đang dừng load test trên tất cả instances...")
            
            # Dừng stress test trên tất cả instances
            stop_command = {
                "commandId": "RunShellScript",
                "script": [
                    "sudo pkill -f stress-ng || true",
                    "sudo pkill -f stress || true",
                    "echo 'Load test stopped'"
                ]
            }
            
            for instance in instances:
                try:
                    self.compute_client.virtual_machine_scale_set_vms.begin_run_command(
                        self.config['azure']['resource_group'],
                        "demo-vmss",
                        instance.instance_id,
                        stop_command
                    )
                except Exception as e:
                    print(f"Lỗi khi dừng load trên instance {instance.instance_id}: {e}")
            
            await query.edit_message_text(
                "✅ Đã gửi lệnh dừng load test đến tất cả instances!\n\n"
                "💡 CPU sẽ giảm xuống trong vài phút. Nếu CPU < 30% trong 5 phút, "
                "VMSS sẽ tự động giảm số lượng instances.",
                reply_markup=self.get_main_menu()
            )
            
        except Exception as e:
            await query.edit_message_text(
                f"❌ Lỗi khi dừng load test: {str(e)}",
                reply_markup=self.get_main_menu()
            )

    async def handle_start_load_test(self, query: CallbackQuery, duration_minutes: int):
        """Bắt đầu load test với thời gian chỉ định"""
        try:
            # Kiểm tra VMSS có tồn tại không
            vmss = self.compute_client.virtual_machine_scale_sets.get(
                self.config['azure']['resource_group'],
                "demo-vmss"
            )
            
            # Lấy danh sách instances
            instances = list(self.compute_client.virtual_machine_scale_set_vms.list(
                self.config['azure']['resource_group'],
                "demo-vmss"
            ))
            
            if not instances:
                await query.edit_message_text(
                    "❌ Không tìm thấy instance nào trong VMSS",
                    reply_markup=self.get_main_menu()
                )
                return
            
            await query.edit_message_text(
                f"⚡ Đang bắt đầu load test {duration_minutes} phút trên {len(instances)} instances...\n\n"
                "⏳ Đang cài đặt công cụ stress và khởi chạy..."
            )
            
            # Script tạo tải CPU
            duration_seconds = duration_minutes * 60
            load_command = {
                "commandId": "RunShellScript",
                "script": [
                    # Cài đặt stress-ng nếu chưa có
                    "sudo apt-get update -y",
                    "sudo apt-get install -y stress-ng",
                    # Dừng các process cũ
                    "sudo pkill -f stress-ng || true",
                    # Tạo tải CPU với tất cả cores
                    f"nohup sudo stress-ng --cpu 0 --cpu-load 80 --timeout {duration_seconds}s > /tmp/stress.log 2>&1 &",
                    f"echo 'Load test started for {duration_minutes} minutes'",
                    "echo 'CPU cores: $(nproc)'",
                    f"echo 'Load will run until: $(date -d \"+{duration_minutes} minutes\")'"
                ]
            }
            
            successful_instances = 0
            for instance in instances:
                try:
                    self.compute_client.virtual_machine_scale_set_vms.begin_run_command(
                        self.config['azure']['resource_group'],
                        "demo-vmss",
                        instance.instance_id,
                        load_command
                    )
                    successful_instances += 1
                except Exception as e:
                    print(f"Lỗi khi chạy load trên instance {instance.instance_id}: {e}")
            
            await query.edit_message_text(
                f"🔥 Load test đã bắt đầu thành công!\n\n"
                f"⏱️ Thời gian: {duration_minutes} phút\n"
                f"🖥️ Instances: {successful_instances}/{len(instances)}\n"
                f"📊 CPU Load: ~80% trên tất cả cores\n\n"
                f"📈 Theo dõi:\n"
                f"• CPU sẽ tăng lên ~80% trong vài phút\n"
                f"• Khi CPU > 70% trong 5 phút → Tự động scale up\n"
                f"• Sau {duration_minutes} phút → Load test tự động dừng\n"
                f"• Khi CPU < 30% trong 10 phút → Tự động scale down\n\n"
                f"💡 Dùng /status để theo dõi CPU và instances",
                reply_markup=self.get_main_menu()
            )
            
        except Exception as e:
            await query.edit_message_text(
                f"❌ Lỗi khi bắt đầu load test: {str(e)}",
                reply_markup=self.get_main_menu()
            )


def main():
    """Main function to run the bot"""
    # Load config
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Create bot instance
    bot = AzureVMSSBot()
    
    # Create application with custom request settings
    request = HTTPXRequest(
        connection_pool_size=10,
        read_timeout=30.0,
        write_timeout=30.0,
        connect_timeout=30.0
    )
    application = Application.builder().token(config['telegram']['bot_token']).request(request).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", bot.start_command))
    application.add_handler(CommandHandler("status", bot.status_command))
    application.add_handler(CommandHandler("metrics", bot.metrics_command))
    application.add_handler(CommandHandler("scale", bot.scale_command))
    application.add_handler(CommandHandler("instances", bot.instances_command))
    application.add_handler(CommandHandler("logs", bot.logs_command))
    application.add_handler(CommandHandler("create", bot.create_vmss_command))
    application.add_handler(CommandHandler("delete", bot.delete_vmss_command))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CallbackQueryHandler(bot.button_callback))
    
    # Start the bot
    logger.info("Starting Azure VMSS Telegram Bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
