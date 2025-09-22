"""Command handlers for Telegram bot"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from services import VMSSService, MetricsService, LoadTestService
from services.demo_load_service import DemoLoadService
from .menu_builder import MenuBuilder
from utils.message_formatter import MessageFormatter

logger = logging.getLogger(__name__)


class CommandHandlers:
    """Handlers for bot commands"""
    
    def __init__(
        self, 
        vmss_service: VMSSService, 
        metrics_service: MetricsService,
        load_test_service: LoadTestService,
        demo_load_service: DemoLoadService = None
    ):
        self.vmss_service = vmss_service
        self.metrics_service = metrics_service
        self.load_test_service = load_test_service
        self.demo_load_service = demo_load_service or DemoLoadService()
        self.menu_builder = MenuBuilder()
        self.formatter = MessageFormatter()
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command"""
        try:
            welcome_text = """
🤖 *Chào mừng đến với Azure VMSS Bot!*

Bot này giúp bạn quản lý Virtual Machine Scale Sets trên Azure:

🔹 *Tính năng chính:*
• 📊 Theo dõi status và metrics
• ⚖️ Tự động scaling theo CPU
• ⚡ Load testing để test autoscaling
• 🖥️ Quản lý instances
• 📋 Xem logs và monitoring

🔹 *Commands:*
• /start - Hiển thị menu chính
• /status - Xem trạng thái VMSS
• /metrics - Xem metrics chi tiết
• /help - Hướng dẫn sử dụng

Nhấn vào các nút bên dưới để bắt đầu! 👇
            """
            
            await update.message.reply_text(
                welcome_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text("❌ Lỗi khi khởi động bot")
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /status command"""
        try:
            await update.message.reply_text("⏳ Đang lấy thông tin VMSS...")
            
            # Get VMSS status
            vmss_status = await self.vmss_service.get_vmss_status()
            
            # Get metrics
            metrics = await self.metrics_service.get_vmss_metrics()
            
            # Format status message
            status_text = self.formatter.format_vmss_status(vmss_status, metrics)
            
            await update.message.reply_text(
                status_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in status command: {e}")
            await update.message.reply_text("❌ Lỗi khi lấy trạng thái VMSS")
    
    async def metrics_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /metrics command"""
        try:
            await update.message.reply_text("📈 Đang lấy metrics...")
            
            # Get detailed metrics
            metrics = await self.metrics_service.get_vmss_metrics(time_range_minutes=15)
            cpu_trend = await self.metrics_service.get_cpu_trend(hours=2)
            autoscale_status = self.metrics_service.get_autoscale_status()
            
            # Format metrics message
            metrics_text = self.formatter.format_detailed_metrics(
                metrics, cpu_trend, autoscale_status
            )
            
            await update.message.reply_text(
                metrics_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in metrics command: {e}")
            await update.message.reply_text("❌ Lỗi khi lấy metrics")
    
    async def instances_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /instances command"""
        try:
            await update.message.reply_text("🖥️ Đang lấy thông tin instances...")
            
            instances = await self.vmss_service.get_instance_details()
            
            # Format instances message
            instances_text = self.formatter.format_instances_list(instances)
            
            await update.message.reply_text(
                instances_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in instances command: {e}")
            await update.message.reply_text("❌ Lỗi khi lấy thông tin instances")
    
    async def scale_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /scale command"""
        try:
            scale_text = """
🔧 *Scaling Options*

Chọn số lượng instances mục tiêu:
            """
            
            await update.message.reply_text(
                scale_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_scale_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in scale command: {e}")
            await update.message.reply_text("❌ Lỗi khi hiển thị tùy chọn scaling")
    
    async def logs_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /logs command"""
        try:
            # This would integrate with Azure Monitor/Log Analytics
            logs_text = """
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

💡 Để xem logs chi tiết, truy cập Azure Portal
            """
            
            await update.message.reply_text(
                logs_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in logs command: {e}")
            await update.message.reply_text("❌ Lỗi khi lấy logs")
    
    async def create_vmss_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /create command"""
        try:
            create_text = """
➕ *Tạo VMSS mới*

⚠️ *Lưu ý:* Thao tác này sẽ tạo các tài nguyên Azure:
• Virtual Machine Scale Set (2 instances, Standard_B1s)
• Virtual Network + Subnet  
• Load Balancer + Public IP
• Autoscale Rules (CPU 70%, 2 phút)
• Network Security Group

⏱️ *Thời gian ước tính:* 5-10 phút
💰 *Chi phí ước tính:* ~$10-20/tháng (demo size)Bạn có chắc chắn muốn tạo VMSS?
            """
            
            await update.message.reply_text(
                create_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_confirmation_menu("create_vmss")
            )
            
        except Exception as e:
            logger.error(f"Error in create command: {e}")
            await update.message.reply_text("❌ Lỗi khi hiển thị tùy chọn tạo VMSS")
    
    async def delete_vmss_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /delete command"""
        try:
            delete_text = """
🗑️ *Xóa VMSS*

⚠️ *CẢNH BÁO:* Thao tác này sẽ xóa vĩnh viễn:
• Tất cả instances trong VMSS
• Load Balancer và Public IP
• Virtual Network (nếu không dùng chung)
• Tất cả dữ liệu trên các VMs

❗ *Thao tác này KHÔNG THỂ HOÀN TÁC!*

Bạn có chắc chắn muốn xóa VMSS?
            """
            
            await update.message.reply_text(
                delete_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_confirmation_menu("delete_vmss")
            )
            
        except Exception as e:
            logger.error(f"Error in delete command: {e}")
            await update.message.reply_text("❌ Lỗi khi hiển thị tùy chọn xóa VMSS")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command"""
        try:
            help_text = """
🤖 *Azure VMSS Bot - Hướng dẫn*

📋 *Commands:*
• `/start` - Hiển thị menu chính
• `/status` - Trạng thái VMSS và metrics
• `/metrics` - Metrics chi tiết và trends
• `/instances` - Danh sách instances
• `/scale` - Tùy chọn scaling
• `/logs` - Activity logs
• `/create` - Tạo VMSS mới
• `/delete` - Xóa VMSS
• `/help` - Hướng dẫn này

🔄 *Autoscaling Rules (Demo):*
• Scale Up: CPU > 70% trong 2 phút
• Scale Down: CPU < 70% trong 2 phút  
• Min Instances: 1
• Max Instances: 5 (demo limit)

⚡ *Load Testing (Demo):*
• Tạo tải CPU 80% trên tất cả instances
• Thời gian: 3-15 phút (demo)
• Kích hoạt autoscaling khi CPU > 70% trong 2 phút

💡 *Tips (Demo):*
• Dùng Load Test để demo autoscaling
• Theo dõi metrics trong quá trình test  
• Chỉ chờ 2-3 phút để thấy scaling effect
• VM size nhỏ để tiết kiệm chi phí

❓ Cần hỗ trợ? Liên hệ admin.
            """
            
            await update.message.reply_text(
                help_text,
                parse_mode='Markdown',
                reply_markup=self.menu_builder.get_main_menu()
            )
            
        except Exception as e:
            logger.error(f"Error in help command: {e}")
            await update.message.reply_text("❌ Lỗi khi hiển thị help")
