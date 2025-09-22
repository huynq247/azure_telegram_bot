import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List
from telegram import Bot
from azure.mgmt.monitor import MonitorManagementClient
from azure.identity import DefaultAzureCredential

logger = logging.getLogger(__name__)

class VMSSMonitor:
    """Background monitoring service for VMSS"""
    
    def __init__(self, config: Dict, bot: Bot):
        self.config = config
        self.bot = bot
        self.chat_id = config['telegram']['chat_id']
        self.azure_credential = DefaultAzureCredential()
        self.monitor_client = MonitorManagementClient(
            self.azure_credential,
            config['azure']['subscription_id']
        )
        self.last_notification_times = {}
        
    async def start_monitoring(self):
        """Start continuous monitoring loop"""
        logger.info("Starting VMSS monitoring service...")
        
        while True:
            try:
                await self.check_autoscale_events()
                await self.check_performance_alerts()
                await self.check_instance_health()
                
                # Wait for next check
                await asyncio.sleep(self.config['monitoring']['check_interval_seconds'])
                
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)  # Wait before retry

    async def check_autoscale_events(self):
        """Check for recent autoscale events"""
        try:
            if not self.config['features']['auto_scaling_alerts']:
                return
            
            # Get activity logs for autoscale events
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(minutes=5)
            
            # Simulate autoscale event detection
            # In production, query Azure Activity Log for autoscale events
            events = await self.get_recent_autoscale_events(start_time, end_time)
            
            for event in events:
                if await self.should_notify('autoscale', event['id']):
                    await self.send_autoscale_notification(event)
                    
        except Exception as e:
            logger.error(f"Error checking autoscale events: {e}")

    async def check_performance_alerts(self):
        """Check for performance threshold breaches"""
        try:
            if not self.config['features']['performance_monitoring']:
                return
                
            # Get current CPU metrics
            cpu_percentage = await self.get_current_cpu_usage()
            
            warning_threshold = self.config['monitoring']['cpu_threshold_warning']
            critical_threshold = self.config['monitoring']['cpu_threshold_critical']
            
            if cpu_percentage >= critical_threshold:
                if await self.should_notify('cpu_critical', 'high_cpu'):
                    await self.send_performance_alert('critical', cpu_percentage)
            elif cpu_percentage >= warning_threshold:
                if await self.should_notify('cpu_warning', 'high_cpu'):
                    await self.send_performance_alert('warning', cpu_percentage)
                    
        except Exception as e:
            logger.error(f"Error checking performance alerts: {e}")

    async def check_instance_health(self):
        """Check health status of VMSS instances"""
        try:
            if not self.config['features']['health_checks']:
                return
                
            unhealthy_instances = await self.get_unhealthy_instances()
            
            if unhealthy_instances:
                if await self.should_notify('health', 'unhealthy_instances'):
                    await self.send_health_alert(unhealthy_instances)
                    
        except Exception as e:
            logger.error(f"Error checking instance health: {e}")

    async def get_recent_autoscale_events(self, start_time: datetime, end_time: datetime) -> List[Dict]:
        """Get recent autoscale events from Azure Activity Log"""
        try:
            # Simulate autoscale events for demo
            # In production, query Azure Monitor Activity Log
            import random
            
            events = []
            if random.random() < 0.1:  # 10% chance of autoscale event
                action = random.choice(['Scale Out', 'Scale In'])
                events.append({
                    'id': f"autoscale_{datetime.utcnow().timestamp()}",
                    'action': action,
                    'reason': 'CPU threshold exceeded' if action == 'Scale Out' else 'CPU threshold decreased',
                    'old_capacity': random.randint(1, 5),
                    'new_capacity': random.randint(1, 10),
                    'timestamp': datetime.utcnow()
                })
            
            return events
        except Exception as e:
            logger.error(f"Error getting autoscale events: {e}")
            return []

    async def get_current_cpu_usage(self) -> float:
        """Get current average CPU usage across VMSS"""
        try:
            # Simulate CPU usage for demo
            # In production, query Azure Monitor metrics
            import random
            return random.uniform(20, 95)
        except Exception as e:
            logger.error(f"Error getting CPU usage: {e}")
            return 0.0

    async def get_unhealthy_instances(self) -> List[Dict]:
        """Get list of unhealthy VMSS instances"""
        try:
            # Simulate unhealthy instances for demo
            # In production, check instance health status
            import random
            
            if random.random() < 0.05:  # 5% chance of unhealthy instance
                return [{
                    'instance_id': '0',
                    'status': 'Unhealthy',
                    'reason': 'Application not responding'
                }]
            
            return []
        except Exception as e:
            logger.error(f"Error getting unhealthy instances: {e}")
            return []

    async def should_notify(self, notification_type: str, key: str) -> bool:
        """Check if we should send notification (avoid spam)"""
        notification_key = f"{notification_type}_{key}"
        now = datetime.utcnow()
        
        if notification_key in self.last_notification_times:
            last_time = self.last_notification_times[notification_key]
            # Don't notify more than once per 10 minutes for same event type
            if (now - last_time).seconds < 600:
                return False
        
        self.last_notification_times[notification_key] = now
        return True

    async def send_autoscale_notification(self, event: Dict):
        """Send notification for autoscale event"""
        try:
            emoji = "📈" if event['action'] == 'Scale Out' else "📉"
            
            message = f"""
🤖 *Azure VMSS Autoscale Alert*

{emoji} *Action:* {event['action']}
📊 *Capacity:* {event['old_capacity']} → {event['new_capacity']} instances
💡 *Reason:* {event['reason']}
🕐 *Time:* {event['timestamp'].strftime('%H:%M:%S %d/%m/%Y')}

VMSS: {self.config['azure']['vmss_name']}
Resource Group: {self.config['azure']['resource_group']}
            """
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info(f"Sent autoscale notification: {event['action']}")
            
        except Exception as e:
            logger.error(f"Error sending autoscale notification: {e}")

    async def send_performance_alert(self, severity: str, cpu_percentage: float):
        """Send performance alert notification"""
        try:
            if severity == 'critical':
                emoji = "🚨"
                color = "CRITICAL"
            else:
                emoji = "⚠️"
                color = "WARNING"
            
            message = f"""
{emoji} *Azure VMSS Performance Alert*

🔥 *Severity:* {color}
📊 *CPU Usage:* {cpu_percentage:.1f}%
🖥️ *VMSS:* {self.config['azure']['vmss_name']}
🕐 *Time:* {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}

*Recommendation:*
• CPU > 80%: Consider manual scaling if needed
• CPU > 90%: Check application performance
• Monitor for automatic scale-out events
            """
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info(f"Sent performance alert: {severity} - CPU {cpu_percentage:.1f}%")
            
        except Exception as e:
            logger.error(f"Error sending performance alert: {e}")

    async def send_health_alert(self, unhealthy_instances: List[Dict]):
        """Send instance health alert"""
        try:
            message = f"""
🏥 *Azure VMSS Health Alert*

❌ *Unhealthy Instances:* {len(unhealthy_instances)}
🖥️ *VMSS:* {self.config['azure']['vmss_name']}
🕐 *Time:* {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}

*Issues Detected:*
            """
            
            for instance in unhealthy_instances[:3]:  # Show max 3
                message += f"""
• Instance {instance['instance_id']}: {instance['reason']}"""
            
            if len(unhealthy_instances) > 3:
                message += f"\n... và {len(unhealthy_instances) - 3} instances khác"
            
            message += """

*Actions:*
• Check instance logs with /logs
• Consider manual intervention if needed
• Monitor for auto-healing
            """
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info(f"Sent health alert for {len(unhealthy_instances)} unhealthy instances")
            
        except Exception as e:
            logger.error(f"Error sending health alert: {e}")


# Background task runner
async def run_monitoring_service(config_path: str):
    """Run the monitoring service in background"""
    try:
        # Load config
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Create bot instance for notifications
        bot = Bot(token=config['telegram']['bot_token'])
        
        # Create and start monitor
        monitor = VMSSMonitor(config, bot)
        await monitor.start_monitoring()
        
    except Exception as e:
        logger.error(f"Failed to start monitoring service: {e}")


if __name__ == '__main__':
    import os
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    asyncio.run(run_monitoring_service(config_path))
