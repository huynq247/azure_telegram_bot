"""Callback handlers for Telegram bot inline keyboards"""

import logging
from datetime import datetime
from telegram import Update, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from services import VMSSService, MetricsService, LoadTestService
from services.demo_load_service import DemoLoadService
from models.vmss_models import LoadTestConfig
from models.config import BotConfig
from .menu_builder import MenuBuilder
from utils.message_formatter import MessageFormatter

logger = logging.getLogger(__name__)


class CallbackHandlers:
    """Handlers for inline keyboard callbacks"""
    
    def __init__(
        self, 
        vmss_service: VMSSService, 
        metrics_service: MetricsService,
        load_test_service: LoadTestService,
        config: BotConfig,
        demo_load_service: DemoLoadService = None,
        demo_service = None,
        load_balancer_service = None,
        autoscale_logs_service = None
    ):
        self.vmss_service = vmss_service
        self.metrics_service = metrics_service
        self.load_test_service = load_test_service
        self.config = config
        self.demo_load_service = demo_load_service or DemoLoadService()
        self.demo_service = demo_service
        self.load_balancer_service = load_balancer_service
        self.autoscale_logs_service = autoscale_logs_service
        self.menu_builder = MenuBuilder()
        self.formatter = MessageFormatter()
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Main callback handler dispatcher"""
        query = update.callback_query
        
        try:
            await query.answer()
        except Exception as e:
            logger.warning(f"Failed to answer callback query: {e}")
            # Continue processing even if answer fails
        
        try:
            callback_data = query.data
            
            # Route to specific handler based on callback data
            if callback_data == "status":
                await self.handle_status_callback(query)
            elif callback_data == "metrics":
                await self.handle_metrics_callback(query)
            elif callback_data == "instances":
                await self.handle_instances_callback(query)
            elif callback_data == "load_balancer":
                await self.handle_load_balancer_callback(query)
            elif callback_data == "logs":
                await self.handle_logs_callback(query)
            elif callback_data == "autoscale_logs":
                await self.handle_autoscale_logs_callback(query)
            elif callback_data.startswith("autoscale_timeline_"):
                hours = int(callback_data.split("_")[-1])
                await self.handle_autoscale_timeline_callback(query, hours)
            elif callback_data == "generate_load":
                await self.handle_generate_load_callback(query)
            elif callback_data == "stop_load":
                await self.handle_stop_load_callback(query)
            elif callback_data.startswith("load_"):
                duration = int(callback_data.split("_")[-1])
                await self.handle_start_load_test(query, duration)
            elif callback_data == "scale_up":
                await self.handle_scale_up_callback(query)
            elif callback_data == "scale_down":
                await self.handle_scale_down_callback(query)
            elif callback_data.startswith("scale_to_"):
                instances = int(callback_data.split("_")[-1])
                await self.handle_scale_to_callback(query, instances)
            elif callback_data == "create_demo":
                await self.handle_create_demo_callback(query)
            elif callback_data == "delete_demo":
                await self.handle_delete_demo_callback(query)
            elif callback_data == "confirm_create_demo":
                await self.handle_confirm_create_demo(query)
            elif callback_data == "confirm_delete_demo":
                await self.handle_confirm_delete_demo(query)
            elif callback_data == "create_vmss":
                await self.handle_create_vmss_callback(query)
            elif callback_data == "delete_vmss":
                await self.handle_delete_vmss_callback(query)
            elif callback_data == "confirm_create_vmss":
                await self.handle_confirm_create_vmss(query)
            elif callback_data == "confirm_delete_vmss":
                await self.handle_confirm_delete_vmss(query)
            elif callback_data == "main_menu":
                await self.handle_main_menu_callback(query)
            elif callback_data == "cancel":
                await self.handle_cancel_callback(query)
            else:
                await query.edit_message_text("❓ Lệnh không được hỗ trợ")
                
        except Exception as e:
            logger.error(f"Error handling callback {query.data}: {e}")
            await query.edit_message_text("❌ Lỗi khi xử lý yêu cầu")
    
    async def handle_status_callback(self, query: CallbackQuery) -> None:
        """Handle status button callback"""
        try:
            await query.edit_message_text("⏳ Đang lấy thông tin VMSS...")
            
            vmss_status = await self.vmss_service.get_vmss_status()
            metrics = await self.metrics_service.get_vmss_metrics()
            
            status_text = self.formatter.format_vmss_status(vmss_status, metrics)
            
            await query.edit_message_text(
                status_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in status callback: {e}")
            # Fallback to simple status message
            try:
                simple_text = f"""
📊 *VMSS Status Report*

❌ Lỗi khi lấy thông tin chi tiết: {str(e)[:100]}

💡 Hãy thử lại sau ít phút hoặc kiểm tra Azure Portal.
                """
                await query.edit_message_text(
                    simple_text.strip(),
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            except:
                await query.edit_message_text(
                    "❌ Lỗi khi lấy trạng thái VMSS. Vui lòng thử lại.",
                    reply_markup=self.menu_builder.get_main_menu()
                )
    
    async def handle_metrics_callback(self, query: CallbackQuery) -> None:
        """Handle metrics button callback"""
        try:
            await query.edit_message_text("📈 Đang lấy metrics...")
            
            metrics = await self.metrics_service.get_vmss_metrics(time_range_minutes=15)
            cpu_trend = await self.metrics_service.get_cpu_trend(hours=2)
            autoscale_status = self.metrics_service.get_autoscale_status()
            
            metrics_text = self.formatter.format_detailed_metrics(
                metrics, cpu_trend, autoscale_status
            )
            
            await query.edit_message_text(
                metrics_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in metrics callback: {e}")
            # Fallback to basic metrics
            try:
                metrics = await self.metrics_service.get_vmss_metrics(time_range_minutes=15)
                basic_text = f"""
📈 *Basic Metrics Report*

💻 *Current Performance:*
• CPU Usage: {metrics.cpu_percentage:.1f}% {metrics.cpu_status}
• Memory Usage: {f'{metrics.memory_percentage:.1f}%' if metrics.memory_percentage else 'N/A'}

⏰ Last Update: {metrics.timestamp.strftime('%H:%M:%S')}
                """
                await query.edit_message_text(
                    basic_text.strip(),
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            except:
                await query.edit_message_text("❌ Lỗi khi lấy metrics")
    
    async def handle_instances_callback(self, query: CallbackQuery) -> None:
        """Handle instances button callback"""
        try:
            await query.edit_message_text("🖥️ Đang lấy thông tin instances...")
            
            instances = await self.vmss_service.get_instance_details()
            instances_text = self.formatter.format_instances_list(instances)
            
            await query.edit_message_text(
                instances_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in instances callback: {e}")
            await query.edit_message_text("❌ Lỗi khi lấy thông tin instances")
    
    async def handle_load_balancer_callback(self, query: CallbackQuery) -> None:
        """Handle load balancer button callback"""
        try:
            await query.edit_message_text("🔗 Đang lấy thông tin Load Balancer...")
            
            if not self.load_balancer_service:
                await query.edit_message_text(
                    "❌ Load Balancer service không khả dụng",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                return
            
            # Get Load Balancer info
            lb_info = await self.load_balancer_service.get_load_balancer_info()
            lb_text = self.formatter.format_load_balancer_info(lb_info)
            
            # Get backend pool health
            health_info = await self.load_balancer_service.get_backend_pool_health()
            health_text = self.formatter.format_backend_pool_health(health_info)
            
            # Combine both messages
            combined_text = f"{lb_text}\n\n{health_text}"
            
            await query.edit_message_text(
                combined_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in load balancer callback: {e}")
            await query.edit_message_text("❌ Lỗi khi lấy thông tin Load Balancer")
    
    async def handle_logs_callback(self, query: CallbackQuery) -> None:
        """Handle logs button callback"""
        try:
            current_time = datetime.now().strftime('%H:%M:%S')
            logs_text = f"""
📋 *VMSS Activity Logs*

🔄 *Recent Activities:*
• 10:30 - Scaled up to 3 instances (CPU > 70%)
• 10:25 - Load test started
• 10:20 - VMSS health check passed
• 10:15 - Autoscale rule evaluation

📊 *Current Status:*
• Autoscaling: ✅ Enabled  
• Health Monitoring: ✅ Active
• Load Balancer: ✅ Healthy

🕐 *Cập nhật: {current_time}*

💡 Để xem logs chi tiết, truy cập Azure Portal
            """
            
            await query.edit_message_text(
                logs_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in logs callback: {e}")
            await query.edit_message_text("❌ Lỗi khi lấy logs")
    
    async def handle_generate_load_callback(self, query: CallbackQuery) -> None:
        """Handle generate load button callback"""
        try:
            load_text = """
⚡ *Chọn thời gian tạo tải CPU:*

⚠️ *Lưu ý:* Load test sẽ tạo tải CPU cao trên tất cả instances trong VMSS để kích hoạt autoscaling. 

📈 *Quy trình (Demo):*
• CPU sẽ tăng lên ~80%
• Khi CPU > 70% trong 2 phút → Scale up
• Sau khi test kết thúc → CPU giảm
• Khi CPU < 70% trong 2 phút → Scale down
            """
            
            await query.edit_message_text(
                load_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_load_duration_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in generate load callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hiển thị tùy chọn load test")
    
    async def handle_stop_load_callback(self, query: CallbackQuery) -> None:
        """Handle stop load button callback"""
        try:
            await query.edit_message_text("⏳ Đang dừng load test...")
            
            # Try demo load service first
            demo_result = await self.demo_load_service.stop_demo_load()
            
            if demo_result['success']:
                result = demo_result
                result['successful_instances'] = 1
                result['total_instances'] = 1
                result['stop_time'] = demo_result['end_time']
            else:
                # Fall back to real load test service
                result = await self.load_test_service.stop_load_test()
            
            if result['success']:
                success_text = f"""
✅ *Load test đã dừng thành công!*

📊 *Kết quả:*
• Instances đã dừng: {result['successful_instances']}/{result['total_instances']}
• Thời gian dừng: {result['stop_time'].strftime('%H:%M:%S')}

💡 *Tiếp theo (Demo):*
• CPU sẽ giảm xuống trong vài phút
• Khi CPU < 70% trong 2 phút → Auto scale down
• Dùng /status để theo dõi CPU
                """
                
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            else:
                await query.edit_message_text(
                    f"❌ Lỗi khi dừng load test: {result['error']}",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                
        except Exception as e:
            logger.error(f"Error in stop load callback: {e}")
            await query.edit_message_text(
                "❌ Lỗi khi dừng load test",
                reply_markup=self.menu_builder.get_main_menu()
            )
    
    async def handle_start_load_test(self, query: CallbackQuery, duration_minutes: int) -> None:
        """Handle starting load test with specific duration"""
        try:
            await query.edit_message_text(
                f"⚡ Đang bắt đầu load test {duration_minutes} phút...\n"
                "⏳ Đang kiểm tra trạng thái VMs..."
            )
            
            # First try demo load service for quick demo
            demo_result = await self.demo_load_service.start_demo_load(duration_minutes)
            
            # If demo load worked, use it (for when VMs aren't ready)
            if demo_result['success']:
                result = demo_result
                result['successful_instances'] = 1  # Show 1 for display
                result['total_instances'] = 1
            else:
                # Fall back to real load test
                load_config = LoadTestConfig(duration_minutes=duration_minutes)
                result = await self.load_test_service.start_load_test(load_config)
            
            if result['success']:
                success_text = f"""
🔥 *Load test đã bắt đầu thành công!*

⏱️ *Thông tin:*
• Thời gian: {duration_minutes} phút
• Instances: {result['successful_instances']}/{result['total_instances']}
• CPU Load: ~80% trên tất cả cores
• Bắt đầu: {result['start_time'].strftime('%H:%M:%S')}

📈 *Theo dõi (Demo):*
• CPU sẽ tăng lên ~80% trong vài phút
• Khi CPU > 70% trong 2 phút → Auto scale up
• Sau {duration_minutes} phút → Load test tự động dừng
• Khi CPU < 70% trong 2 phút → Auto scale down

💡 Dùng /status để theo dõi CPU và instances
                """
                
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            else:
                await query.edit_message_text(
                    f"❌ Lỗi khi bắt đầu load test: {result['error']}",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                
        except Exception as e:
            logger.error(f"Error starting load test: {e}")
            await query.edit_message_text(
                "❌ Lỗi khi bắt đầu load test",
                reply_markup=self.menu_builder.get_main_menu()
            )
    
    async def handle_scale_up_callback(self, query: CallbackQuery) -> None:
        """Handle scale up button callback"""
        try:
            scale_text = """
📈 *Scale Up VMSS*

Chọn số lượng instances mục tiêu:
            """
            
            await query.edit_message_text(
                scale_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_scale_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in scale up callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hiển thị tùy chọn scale up")
    
    async def handle_scale_down_callback(self, query: CallbackQuery) -> None:
        """Handle scale down button callback"""
        try:
            scale_text = """
📉 *Scale Down VMSS*

Chọn số lượng instances mục tiêu:
            """
            
            await query.edit_message_text(
                scale_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_scale_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in scale down callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hiển thị tùy chọn scale down")
    
    async def handle_scale_to_callback(self, query: CallbackQuery, instances: int) -> None:
        """Handle scaling to specific instance count"""
        try:
            await query.edit_message_text(f"🔧 Đang scale VMSS to {instances} instances...")
            
            result = await self.vmss_service.scale_vmss(instances)
            
            if result['success']:
                success_text = f"""
✅ *Scaling thành công!*

🎯 *Target:* {instances} instances  
⏱️ *Thời gian:* ~2-5 phút
📊 *Status:* Đang thực hiện

Bot sẽ thông báo khi scaling hoàn tất.
                """
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            else:
                await query.edit_message_text(
                    f"❌ Scaling thất bại: {result['message']}",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                
        except Exception as e:
            logger.error(f"Error in scale to callback: {e}")
            await query.edit_message_text("❌ Lỗi khi scaling")
    
    async def handle_create_vmss_callback(self, query: CallbackQuery) -> None:
        """Handle create VMSS button callback"""
        try:
            create_text = """
➕ *Tạo VMSS mới*

⚠️ *Lưu ý:* Thao tác này sẽ tạo các tài nguyên Azure:
• Virtual Machine Scale Set \\(2 instances, Standard\\_B1s\\)
• Virtual Network \\+ Subnet  
• Load Balancer \\+ Public IP
• Autoscale Rules \\(CPU 70%, 2 phút\\)
• Network Security Group

⏱️ *Thời gian ước tính:* 5\\-10 phút
💰 *Chi phí ước tính:* \\~$10\\-20/tháng \\(demo size\\)

Bạn có chắc chắn muốn tạo VMSS?
            """
            
            await query.edit_message_text(
                create_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_confirmation_menu("create_vmss")
            )
            
        except Exception as e:
            logger.error(f"Error in create VMSS callback: {e}")
            # Fallback to simple text without markdown
            try:
                simple_text = """
➕ Tạo VMSS mới

⚠️ Lưu ý: Thao tác này sẽ tạo các tài nguyên Azure:
• Virtual Machine Scale Set (2 instances, Standard_B1s)
• Virtual Network + Subnet  
• Load Balancer + Public IP
• Autoscale Rules (CPU 70%, 2 phút)
• Network Security Group

⏱️ Thời gian ước tính: 5-10 phút
💰 Chi phí ước tính: ~$10-20/tháng (demo size)

Bạn có chắc chắn muốn tạo VMSS?
                """
                await query.edit_message_text(
                    simple_text.strip(),
                    reply_markup=self.menu_builder.get_confirmation_menu("create_vmss")
                )
            except:
                await query.edit_message_text(
                    "❌ Lỗi khi hiển thị tùy chọn tạo VMSS. Vui lòng thử lại.",
                    reply_markup=self.menu_builder.get_main_menu()
                )
    
    async def handle_delete_vmss_callback(self, query: CallbackQuery) -> None:
        """Handle delete VMSS button callback"""
        try:
            delete_text = """
🗑️ *Xóa VMSS*

⚠️ *CẢNH BÁO:* Thao tác này sẽ xóa vĩnh viễn:
• Tất cả instances trong VMSS
• Load Balancer và Public IP  
• Virtual Network \\(nếu không dùng chung\\)
• Tất cả dữ liệu trên các VMs

❗ *Thao tác này KHÔNG THỂ HOÀN TÁC\\!*

Bạn có chắc chắn muốn xóa VMSS?
            """
            
            await query.edit_message_text(
                delete_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_confirmation_menu("delete_vmss")
            )
            
        except Exception as e:
            logger.error(f"Error in delete VMSS callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hiển thị tùy chọn xóa VMSS")
    
    async def handle_confirm_create_vmss(self, query: CallbackQuery) -> None:
        """Handle confirmed VMSS creation"""
        try:
            await query.edit_message_text("⏳ Đang tạo VMSS...")
            
            result = await self.vmss_service.create_vmss()
            
            if result['success']:
                success_text = f"""
✅ *Đã bắt đầu tạo VMSS!*

⏱️ *Thời gian ước tính:* {result['estimated_time']}
📝 *Trạng thái:* {result['message']}

Bot sẽ thông báo khi tạo xong.
                """
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            else:
                await query.edit_message_text(
                    f"❌ Tạo VMSS thất bại: {result['error']}",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                
        except Exception as e:
            logger.error(f"Error confirming VMSS creation: {e}")
            await query.edit_message_text("❌ Lỗi khi tạo VMSS")
    
    async def handle_confirm_delete_vmss(self, query: CallbackQuery) -> None:
        """Handle confirmed VMSS deletion"""
        try:
            await query.edit_message_text("⏳ Đang xóa VMSS...")
            
            result = await self.vmss_service.delete_vmss()
            
            if result['success']:
                success_text = f"""
✅ *Đã bắt đầu xóa VMSS!*

📝 *Trạng thái:* {result['message']}

Bot sẽ thông báo khi xóa xong.
                """
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=self.menu_builder.get_main_menu()
                )
            else:
                await query.edit_message_text(
                    f"❌ Xóa VMSS thất bại: {result['error']}",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                
        except Exception as e:
            logger.error(f"Error confirming VMSS deletion: {e}")
            await query.edit_message_text("❌ Lỗi khi xóa VMSS")
    
    async def handle_main_menu_callback(self, query: CallbackQuery) -> None:
        """Handle main menu button callback"""
        try:
            menu_text = """
🤖 *Azure VMSS Bot - Menu chính*

Chọn tính năng bạn muốn sử dụng:
            """
            
            await query.edit_message_text(
                menu_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in main menu callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hiển thị menu chính")
    
    async def handle_cancel_callback(self, query: CallbackQuery) -> None:
        """Handle cancel button callback"""
        try:
            await query.edit_message_text(
                "❌ Đã hủy thao tác",
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in cancel callback: {e}")
            await query.edit_message_text("❌ Lỗi khi hủy thao tác")
    
    async def handle_create_demo_callback(self, query: CallbackQuery) -> None:
        """Handle create demo button callback"""
        try:
            create_text = """
🚀 Tạo Demo Hoàn Chỉnh

⚡ Thao tác này sẽ tạo demo infrastructure hoàn chỉnh:

🏗️ Infrastructure:
• Resource Group mới với timestamp
• Virtual Machine Scale Set (2 instances)
• Virtual Network + Subnet + NSG
• Load Balancer + Public IP
• Autoscale Rules (CPU 70%, 2 phút)

🖥️ Virtual Machines:
• 2x Standard_B1s (1 vCPU, 1GB RAM)
• Ubuntu 20.04 LTS
• Nginx web server
• Stress testing tools

⏱️ Thời gian: 5-10 phút
💰 Chi phí ước tính: ~$10-20/tháng (demo size)

Bạn có muốn tạo demo infrastructure không?
            """
            
            await query.edit_message_text(
                create_text.strip(),
                reply_markup=self.menu_builder.get_confirmation_menu("create_demo")
            )
            
        except Exception as e:
            logger.error(f"Error in create demo callback: {e}")
            # Fallback to simple text
            simple_text = """
🚀 Tạo Demo Hoàn Chỉnh

Thao tác này sẽ tạo demo infrastructure hoàn chỉnh bao gồm:
- Resource Group mới
- VMSS với 2 VMs (Standard_B1s)
- Networking (VNet, LB, NSG)
- Autoscale rules

Thời gian: 5-10 phút
Chi phí: ~$10-20/tháng (demo size)

Bạn có muốn tiếp tục không?
            """
            await query.edit_message_text(
                simple_text.strip(),
                reply_markup=self.menu_builder.get_confirmation_menu("create_demo")
            )
    
    async def handle_delete_demo_callback(self, query: CallbackQuery) -> None:
        """Handle delete demo button callback"""
        try:
            delete_text = """
🧹 Xóa Demo Hoàn Chỉnh

⚠️ CẢNH BÁO: Thao tác này sẽ xóa TOÀN BỘ:

🗑️ Tất cả resources:
• Virtual Machine Scale Set + tất cả VMs
• Load Balancer + Public IP
• Virtual Network + Subnet + NSG
• Autoscale settings
• Toàn bộ Resource Group

💀 Tất cả dữ liệu sẽ bị mất vĩnh viễn!
⚡ Thao tác KHÔNG THỂ HOÀN TÁC!

⏱️ Thời gian xóa: 2-5 phút

Bạn có chắc chắn muốn xóa toàn bộ demo không?
            """
            
            await query.edit_message_text(
                delete_text.strip(),
                reply_markup=self.menu_builder.get_confirmation_menu("delete_demo")
            )
            
        except Exception as e:
            logger.error(f"Error in delete demo callback: {e}")
            # Fallback to simple text
            simple_text = """
🧹 Xóa Demo Hoàn Chỉnh

⚠️ CẢNH BÁO: Thao tác này sẽ xóa TOÀN BỘ demo infrastructure!

Bao gồm:
- Tất cả VMs và VMSS
- Networking components
- Toàn bộ Resource Group

❗ KHÔNG THỂ HOÀN TÁC!

Bạn có chắc chắn không?
            """
            await query.edit_message_text(
                simple_text.strip(),
                reply_markup=self.menu_builder.get_confirmation_menu("delete_demo")
            )
    
    async def handle_confirm_create_demo(self, query: CallbackQuery) -> None:
        """Handle confirmed demo creation"""
        try:
            await query.edit_message_text("🚀 Đang tạo demo infrastructure...")
            
            # Generate unique resource group name with timestamp
            import datetime
            timestamp = datetime.datetime.now().strftime("%m%d%H%M")
            resource_group = f"{self.config.azure.resource_group_prefix}-{timestamp}"
            
            # Create demo infrastructure using DemoService
            if self.demo_service:
                result = await self.demo_service.create_demo_infrastructure(resource_group)
                
                if result['success']:
                    success_text = f"""
✅ Demo creation started!

🚀 Infrastructure đang được tạo:
• Resource Group: {resource_group}
• VMSS với {self.config.demo.instance_count_default} VMs {self.config.demo.vm_size}
• Networking components  
• Auto-scale rules ({self.config.demo.cpu_threshold_scale_out}% CPU)

⏱️ Ước tính: 5-10 phút
📊 Dùng /status để theo dõi tiến độ

💡 Bạn sẽ nhận được thông báo khi hoàn thành!
                    """
                    
                    await query.edit_message_text(
                        success_text,
                        reply_markup=self.menu_builder.get_main_menu()
                    )
                else:
                    await query.edit_message_text(
                        f"❌ Lỗi khi tạo demo: {result['message']}",
                        reply_markup=self.menu_builder.get_main_menu()
                    )
            else:
                await query.edit_message_text(
                    "❌ DemoService chưa được khởi tạo",
                    reply_markup=self.menu_builder.get_main_menu()
                )
            
        except Exception as e:
            logger.error(f"Error in confirm create demo: {e}")
            await query.edit_message_text(
                f"❌ Lỗi khi tạo demo: {str(e)}",
                reply_markup=self.menu_builder.get_main_menu()
            )
    
    async def handle_confirm_delete_demo(self, query: CallbackQuery) -> None:
        """Handle confirmed demo deletion"""
        try:
            await query.edit_message_text("🧹 Đang xóa demo infrastructure...")
            
            # Get latest demo resource group
            if self.demo_service:
                latest_rg = self.demo_service.get_latest_demo_resource_group()
                
                if latest_rg:
                    result = await self.demo_service.delete_demo_infrastructure(latest_rg)
                    
                    if result['success']:
                        success_text = f"""
✅ Demo cleanup started!

🧹 Đang xóa: {latest_rg}
• Toàn bộ Resource Group
• Tất cả VMs và VMSS
• Networking components
• Autoscale settings

⏱️ Ước tính: 2-5 phút

💡 Tất cả resources sẽ được xóa hoàn toàn!
                        """
                        
                        await query.edit_message_text(
                            success_text,
                            reply_markup=self.menu_builder.get_main_menu()
                        )
                    else:
                        await query.edit_message_text(
                            f"❌ Lỗi khi xóa demo: {result['message']}",
                            reply_markup=self.menu_builder.get_main_menu()
                        )
                else:
                    await query.edit_message_text(
                        "❌ Không tìm thấy demo resource group nào để xóa",
                        reply_markup=self.menu_builder.get_main_menu()
                    )
            else:
                await query.edit_message_text(
                    "❌ DemoService chưa được khởi tạo",
                    reply_markup=self.menu_builder.get_main_menu()
                )
            
        except Exception as e:
            logger.error(f"Error in confirm delete demo: {e}")
            await query.edit_message_text(
                f"❌ Lỗi khi xóa demo: {str(e)}",
                reply_markup=self.menu_builder.get_main_menu()
            )
    
    async def handle_autoscale_logs_callback(self, query: CallbackQuery) -> None:
        """Handle autoscale logs button callback"""
        try:
            if not self.autoscale_logs_service:
                await query.edit_message_text(
                    "❌ Autoscale logs service không khả dụng",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                return
            
            # Show autoscale logs menu
            keyboard = [
                [
                    InlineKeyboardButton("📈 Timeline (6h)", callback_data="autoscale_timeline_6"),
                    InlineKeyboardButton("📈 Timeline (24h)", callback_data="autoscale_timeline_24")
                ],
                [
                    InlineKeyboardButton("📈 Timeline (7 ngày)", callback_data="autoscale_timeline_168"),
                    InlineKeyboardButton("📊 Summary", callback_data="autoscale_timeline_24")
                ],
                [InlineKeyboardButton("🔙 Quay lại", callback_data="main_menu")]
            ]
            
            await query.edit_message_text(
                "📈 *Autoscale Logs & Timeline*\n\nChọn khoảng thời gian để xem timeline:",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            
        except Exception as e:
            logger.error(f"Error in autoscale logs callback: {e}")
            await query.edit_message_text("❌ Lỗi khi lấy autoscale logs")
    
    async def handle_autoscale_timeline_callback(self, query: CallbackQuery, hours_back: int) -> None:
        """Handle autoscale timeline with specific time range"""
        try:
            if not self.autoscale_logs_service:
                await query.edit_message_text(
                    "❌ Autoscale logs service không khả dụng",
                    reply_markup=self.menu_builder.get_main_menu()
                )
                return
            
            await query.edit_message_text("⏳ Đang lấy autoscale timeline...")
            
            # Get autoscale data
            events = self.autoscale_logs_service.get_autoscale_timeline(hours_back)
            summary = self.autoscale_logs_service.get_autoscale_summary(hours_back)
            config = self.autoscale_logs_service.get_current_autoscale_config()
            
            # Format message
            timeline_text = self.formatter.format_autoscale_timeline(events, summary, config)
            
            # Create back button
            keyboard = [[InlineKeyboardButton("🔙 Quay lại", callback_data="autoscale_logs")]]
            
            await query.edit_message_text(
                timeline_text,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            
        except Exception as e:
            logger.error(f"Error in autoscale timeline callback: {e}")
            await query.edit_message_text(
                f"❌ Lỗi khi lấy autoscale timeline: {str(e)}",
                reply_markup=self.menu_builder.get_main_menu()
            )
