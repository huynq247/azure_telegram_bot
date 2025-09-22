"""Main application entry point for Azure VMSS Telegram Bot"""

import os
import sys
import asyncio
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from telegram import Update

# Import our modules
from models import BotConfig
from services import AzureService, VMSSService, MetricsService, LoadTestService, DemoService, LoadBalancerService
from services.demo_load_service import DemoLoadService
from services.autoscale_logs_service import AutoscaleLogsService
from handlers import CommandHandlers, CallbackHandlers
from utils import setup_logger

# Setup logging
logger = setup_logger(
    name='azure_vmss_bot',
    log_file='logs/bot.log'
)


class AzureVMSSBot:
    """Main bot application class"""
    
    def __init__(self, config_path: str = 'config.json'):
        """Initialize the bot with configuration"""
        self.config_path = config_path
        self.config: BotConfig = None
        self.azure_service: AzureService = None
        self.vmss_service: VMSSService = None
        self.metrics_service: MetricsService = None
        self.load_test_service: LoadTestService = None
        self.demo_load_service: DemoLoadService = None
        self.demo_service: DemoService = None
        self.autoscale_logs_service: AutoscaleLogsService = None
        self.command_handlers: CommandHandlers = None
        self.callback_handlers: CallbackHandlers = None
        self.application: Application = None
    
    def initialize(self) -> None:
        """Initialize all bot components"""
        try:
            logger.info("Initializing Azure VMSS Bot...")
            
            # Load configuration
            self._load_config()
            
            # Initialize Azure services
            self._initialize_azure_services()
            
            # Initialize handlers
            self._initialize_handlers()
            
            # Create Telegram application
            self._create_application()
            
            logger.info("Bot initialization completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            raise
    
    def _load_config(self) -> None:
        """Load bot configuration from file"""
        try:
            config_file = Path(self.config_path)
            if not config_file.exists():
                raise FileNotFoundError(f"Config file not found: {self.config_path}")
            
            self.config = BotConfig.load_from_file(self.config_path)
            logger.info("Configuration loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def _initialize_azure_services(self) -> None:
        """Initialize Azure service clients"""
        try:
            # Create Azure service
            self.azure_service = AzureService(self.config.azure)
            
            # Test Azure connection
            if not self.azure_service.test_connection():
                logger.warning("Azure connection test failed, but continuing...")
            
            # Create business logic services
            self.demo_load_service = DemoLoadService()
            self.demo_service = DemoService(self.azure_service, self.config)
            self.vmss_service = VMSSService(self.azure_service, self.config.azure)
            self.metrics_service = MetricsService(self.azure_service, self.config, self.demo_load_service)
            self.load_balancer_service = LoadBalancerService(self.azure_service, self.config.azure)
            self.autoscale_logs_service = AutoscaleLogsService(self.azure_service, self.config)
            self.load_test_service = LoadTestService(
                self.azure_service, 
                self.vmss_service, 
                self.config.azure
            )
            
            logger.info("Azure services initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Azure services: {e}")
            raise
    
    def _initialize_handlers(self) -> None:
        """Initialize command and callback handlers"""
        try:
            self.command_handlers = CommandHandlers(
                self.vmss_service,
                self.metrics_service,
                self.load_test_service,
                self.demo_load_service
            )
            
            self.callback_handlers = CallbackHandlers(
                self.vmss_service,
                self.metrics_service,
                self.load_test_service,
                self.config,
                self.demo_load_service,
                self.demo_service,
                self.load_balancer_service,
                self.autoscale_logs_service
            )
            
            logger.info("Handlers initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize handlers: {e}")
            raise
    
    def _create_application(self) -> None:
        """Create Telegram application and register handlers"""
        try:
            # Create application
            self.application = Application.builder().token(
                self.config.telegram.bot_token
            ).build()
            
            # Register command handlers
            self.application.add_handler(
                CommandHandler("start", self.command_handlers.start_command)
            )
            self.application.add_handler(
                CommandHandler("status", self.command_handlers.status_command)
            )
            self.application.add_handler(
                CommandHandler("metrics", self.command_handlers.metrics_command)
            )
            self.application.add_handler(
                CommandHandler("instances", self.command_handlers.instances_command)
            )
            self.application.add_handler(
                CommandHandler("scale", self.command_handlers.scale_command)
            )
            self.application.add_handler(
                CommandHandler("logs", self.command_handlers.logs_command)
            )
            self.application.add_handler(
                CommandHandler("create", self.command_handlers.create_vmss_command)
            )
            self.application.add_handler(
                CommandHandler("delete", self.command_handlers.delete_vmss_command)
            )
            self.application.add_handler(
                CommandHandler("help", self.command_handlers.help_command)
            )
            
            # Register callback handler
            self.application.add_handler(
                CallbackQueryHandler(self.callback_handlers.handle_callback)
            )
            
            logger.info("Telegram application created and handlers registered")
            
        except Exception as e:
            logger.error(f"Failed to create Telegram application: {e}")
            raise
    
    def run(self) -> None:
        """Run the bot"""
        try:
            logger.info("Starting Azure VMSS Telegram Bot...")
            
            # Initialize if not already done
            if not self.application:
                self.initialize()
            
            # Start polling
            self.application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )
            
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot crashed: {e}")
            raise
        finally:
            self.cleanup()
    
    def cleanup(self) -> None:
        """Cleanup resources"""
        try:
            if self.azure_service:
                self.azure_service.close_clients()
                logger.info("Azure clients closed")
            
            logger.info("Bot cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


def main():
    """Main function"""
    try:
        # Change to script directory
        script_dir = Path(__file__).parent
        os.chdir(script_dir)
        
        # Create bot instance
        bot = AzureVMSSBot()
        
        # Run the bot
        bot.run()
        
    except Exception as e:
        logger.error(f"Application failed to start: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
