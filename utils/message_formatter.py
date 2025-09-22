"""Message formatting utilities for Telegram bot"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from models.vmss_models import VMSSStatus, VMSSMetrics, VMSSInstance


class MessageFormatter:
    """Utility class for formatting messages sent to Telegram"""
    
    @staticmethod
    def format_vmss_status(vmss_status: VMSSStatus, metrics: VMSSMetrics) -> str:
        """Format VMSS status and metrics into a readable message"""
        
        # Status emoji based on provisioning state
        status_emoji = {
            'Succeeded': '✅',
            'Failed': '❌', 
            'Creating': '🔄',
            'Updating': '🔄',
            'Deleting': '🗑️',
            'Not Found': '❓'
        }.get(vmss_status.provisioning_state, '❓')
        
        # Format message
        message = f"""
📊 *VMSS Status Report*

🏷️ *VMSS Info:*
• Name: {MessageFormatter._escape_markdown(vmss_status.name)}
• Status: {status_emoji} {MessageFormatter._escape_markdown(vmss_status.provisioning_state)}
• Location: {MessageFormatter._escape_markdown(vmss_status.location)}
• SKU: {MessageFormatter._escape_markdown(vmss_status.sku)}

🖥️ *Instances:*
• Current: {vmss_status.current_capacity}/{vmss_status.max_capacity}
• Running: {vmss_status.running_instances}
• Healthy: {len([i for i in vmss_status.instances if i.provisioning_state == 'Succeeded'])}

📈 *Current Metrics:*
• CPU: {metrics.cpu_percentage:.1f}% {metrics.cpu_status}
• Memory: {f'{metrics.memory_percentage:.1f}%' if metrics.memory_percentage else 'N/A'}
• Network In: {MessageFormatter._format_bytes(metrics.network_in) if metrics.network_in else 'N/A'}
• Network Out: {MessageFormatter._format_bytes(metrics.network_out) if metrics.network_out else 'N/A'}

⏰ *Last Update:* {metrics.timestamp.strftime('%H:%M:%S')}
        """
        
        return message.strip()
    
    @staticmethod
    def format_detailed_metrics(
        metrics: VMSSMetrics, 
        cpu_trend: List[Dict], 
        autoscale_status: Dict[str, Any]
    ) -> str:
        """Format detailed metrics with trends and autoscale info"""
        
        # CPU trend analysis
        if cpu_trend and len(cpu_trend) >= 2:
            latest_cpu = cpu_trend[-1]['cpu_percentage']
            previous_cpu = cpu_trend[-2]['cpu_percentage']
            trend_direction = "📈" if latest_cpu > previous_cpu else "📉" if latest_cpu < previous_cpu else "➡️"
        else:
            trend_direction = "➡️"
        
        message = f"""
📈 *Detailed Metrics Report*

💻 *Current Performance:*
• CPU Usage: {metrics.cpu_percentage:.1f}% {metrics.cpu_status}
• Memory Usage: {f'{metrics.memory_percentage:.1f}%' if metrics.memory_percentage else 'N/A'}
• Trend: {trend_direction}

🌐 *Network Activity:*
• Inbound: {MessageFormatter._format_bytes(metrics.network_in) if metrics.network_in else 'N/A'}
• Outbound: {MessageFormatter._format_bytes(metrics.network_out) if metrics.network_out else 'N/A'}

⚖️ *Autoscale Configuration:*
• Status: {'✅ Enabled' if autoscale_status.get('enabled') else '❌ Disabled'}
• Min Instances: {autoscale_status.get('min_instances', 'N/A')}
• Max Instances: {autoscale_status.get('max_instances', 'N/A')}
• Scale Up Threshold: {autoscale_status.get('scale_up_threshold', 'N/A')}%
• Scale Down Threshold: {autoscale_status.get('scale_down_threshold', 'N/A')}%

📊 *CPU Trend (Last 2 hours):*
"""
        
        # Add CPU trend data
        if cpu_trend:
            for i, point in enumerate(cpu_trend[-6:]):  # Last 6 data points
                time_str = point['timestamp'].strftime('%H:%M')
                cpu_val = point['cpu_percentage']
                message += f"• {time_str}: {cpu_val:.1f}%\n"
        else:
            message += "• No trend data available\n"
        
        message += f"\n⏰ *Last Update:* {metrics.timestamp.strftime('%H:%M:%S')}"
        
        return message.strip()
    
    @staticmethod
    def format_instances_list(instances: List[VMSSInstance]) -> str:
        """Format list of VMSS instances"""
        
        if not instances:
            return """
🖥️ *VMSS Instances*

❓ No instances found or VMSS does not exist.
            """.strip()
        
        message = f"""
🖥️ *VMSS Instances ({len(instances)} total)*

"""
        
        for i, instance in enumerate(instances, 1):
            # Fix power state - if power_state contains "running", consider it running
            actual_power_state = instance.power_state or 'Unknown'
            is_actually_running = 'running' in actual_power_state.lower()
            
            # Status emoji
            status_emoji = {
                'VM running': '🟢',
                'VM deallocated': '🔴', 
                'VM stopped': '⏸️'
            }.get(instance.power_state, '🟢' if is_actually_running else '❓')
            
            # Provisioning state emoji  
            prov_emoji = {
                'Succeeded': '✅',
                'Failed': '❌',
                'Creating': '🔄',
                'Updating': '🔄'
            }.get(instance.provisioning_state, '❓')
            
            message += f"""
*Instance {i}: {instance.name}*
• ID: `{instance.instance_id}`
• Power: {status_emoji} {actual_power_state}
• Provisioning: {prov_emoji} {instance.provisioning_state}
• Private IP: {instance.private_ip or 'N/A'}

"""
        
        # Summary - fix running count logic
        running_count = len([i for i in instances if i.is_running or ('running' in (i.power_state or '').lower())])
        max_capacity = 5  # VMSS max capacity from demo config
        message += f"""
📊 *Summary:*
• Running: {running_count}/{max_capacity}
• Healthy: {len([i for i in instances if i.provisioning_state == 'Succeeded'])}/{max_capacity}
        """
        
        return message.strip()
    
    @staticmethod
    def format_load_test_result(result: Dict[str, Any]) -> str:
        """Format load test result message"""
        
        if result['success']:
            message = f"""
🔥 *Load Test Started Successfully*

📊 *Test Configuration:*
• Duration: {result['load_config'].duration_minutes} minutes
• CPU Target: {result['load_config'].cpu_load_percentage}%
• Start Time: {result['start_time'].strftime('%H:%M:%S')}

🖥️ *Instance Status:*
• Total Instances: {result['total_instances']}
• Successful: {result['successful_instances']}
• Failed: {len(result['failed_instances'])}

📈 *Expected Behavior:*
• CPU will rise to ~{result['load_config'].cpu_load_percentage}%
• If CPU > 70% for 5min → Scale up
• After {result['load_config'].duration_minutes}min → Auto stop
• If CPU < 30% for 10min → Scale down

💡 Use /status to monitor progress
            """
        else:
            message = f"""
❌ *Load Test Failed*

Error: {result['error']}

Please check VMSS status and try again.
            """
        
        return message.strip()
    
    @staticmethod
    def format_scale_result(result: Dict[str, Any], target_instances: int) -> str:
        """Format scaling operation result message"""
        
        if result['success']:
            operation = result.get('operation')
            message = f"""
✅ *Scaling Operation Started*

🎯 *Target:* {target_instances} instances
📊 *Status:* {result['status']}
⏱️ *Estimated Time:* 2-5 minutes

The bot will notify when scaling is complete.
            """
        else:
            message = f"""
❌ *Scaling Operation Failed*

Error: {result['error']}

Please check VMSS status and try again.
            """
        
        return message.strip()
    
    @staticmethod
    def _format_bytes(bytes_val: Optional[float]) -> str:
        """Format bytes into human readable format"""
        if bytes_val is None:
            return 'N/A'
        
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_val < 1024.0:
                return f"{bytes_val:.1f} {unit}"
            bytes_val /= 1024.0
        return f"{bytes_val:.1f} PB"
    
    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration in seconds to human readable format"""
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            return f"{seconds // 60}m {seconds % 60}s"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}h {minutes}m"
    
    @staticmethod
    def format_load_balancer_info(lb_info: Dict[str, Any]) -> str:
        """Format Load Balancer information"""
        
        if not lb_info['success']:
            return f"""
❌ *Load Balancer Information*

Error: {lb_info.get('message', 'Unknown error')}
            """.strip()
        
        lb = lb_info['load_balancer']
        
        # Status emoji
        status_emoji = {
            'Succeeded': '✅',
            'Failed': '❌', 
            'Creating': '🔄',
            'Updating': '🔄'
        }.get(lb['provisioning_state'], '❓')
        
        message = f"""
🔗 *Load Balancer Information*

🏷️ *Basic Info:*
• Name: {MessageFormatter._escape_markdown(lb['name'])}
• Status: {status_emoji} {MessageFormatter._escape_markdown(lb['provisioning_state'])}
• Location: {MessageFormatter._escape_markdown(lb['location'])}
• Resource Group: {MessageFormatter._escape_markdown(lb['resource_group'])}

🌐 *Network:*
• Public IP: `{lb['public_ip']}`
• Access URL: http://{lb['public_ip']}

🎯 *Backend Pools:*
"""
        
        for pool in lb['backend_pools']:
            message += f"• Pool: {pool['name']} ({pool['backend_addresses']} addresses)\n"
        
        message += "\n🏥 *Health Probes:*\n"
        for probe in lb['health_probes']:
            message += f"• {probe['name']}: {probe['protocol']}:{probe['port']} (every {probe['interval']}s)\n"
        
        message += "\n⚖️ *Load Balancing Rules:*\n"  
        for rule in lb['load_balancing_rules']:
            message += f"• {rule['name']}: {rule['protocol']} {rule['frontend_port']}→{rule['backend_port']}\n"
        
        return message.strip()
    
    @staticmethod
    def format_backend_pool_health(health_info: Dict[str, Any]) -> str:
        """Format backend pool health information"""
        
        if not health_info['success']:
            return f"""
❌ *Backend Pool Health*

Error: {health_info.get('error', 'Unknown error')}
            """.strip()
        
        backend_health = health_info['backend_health']
        
        if not backend_health:
            return """
🎯 *Backend Pool Health*

❓ No backend instances found.
            """.strip()
        
        message = f"""
🎯 *Backend Pool Health ({len(backend_health)} instances)*

"""
        
        for instance in backend_health:
            # Power state emoji
            power_emoji = {
                'VM running': '🟢',
                'VM deallocated': '🔴',
                'VM stopped': '⏸️'
            }.get(instance['power_state'], '❓')
            
            # Provisioning state emoji
            prov_emoji = {
                'Succeeded': '✅',
                'Failed': '❌',
                'Creating': '🔄',
                'Updating': '🔄'
            }.get(instance['provisioning_state'], '❓')
            
            message += f"""
*Instance {instance['instance_id']}:*
• Name: {MessageFormatter._escape_markdown(instance['name'])}
• Private IP: `{instance['private_ip']}`
• Power: {power_emoji} {instance['power_state']}
• Provisioning: {prov_emoji} {instance['provisioning_state']}

"""
        
        # Summary
        running_count = len([i for i in backend_health if 'running' in i['power_state'].lower()])
        healthy_count = len([i for i in backend_health if i['provisioning_state'] == 'Succeeded'])
        
        message += f"""
📊 *Health Summary:*
• Running: {running_count}/{len(backend_health)}
• Healthy: {healthy_count}/{len(backend_health)}
• Load Distribution: Automatic via Azure LB
        """
        
        return message.strip()

    @staticmethod
    def format_autoscale_timeline(events: List[Dict[str, Any]], summary: Dict[str, Any], config: Dict[str, Any]) -> str:
        """Format autoscale timeline and configuration"""
        message = f"""
📈 *Autoscale Timeline & Configuration*

⚙️ *Current Configuration:*
• Status: {'✅ Enabled' if config.get('enabled') else '❌ Disabled'}
• Capacity: {config.get('min_instances', 'N/A')}-{config.get('max_instances', 'N/A')} instances
• Scale Up: CPU > {config.get('scale_up_threshold', 'N/A')}%
• Scale Down: CPU < {config.get('scale_down_threshold', 'N/A')}%
• Time Window: {config.get('time_window', 'N/A')}
• Cooldown: {config.get('scale_up_cooldown', 'N/A')}

📊 *Activity Summary ({summary.get('time_range', 'Last 24h')}):*
• Total Events: {summary.get('total_events', 0)}
• Scale Ups: {summary.get('scale_ups', 0)} 📈
• Scale Downs: {summary.get('scale_downs', 0)} 📉
• Status: {summary.get('current_status', 'Unknown')}
        """
        
        if events:
            message += "\n\n🕐 *Recent Events:*\n"
            
            # Show last 10 events
            for event in events[:10]:
                timestamp = event['timestamp']
                if isinstance(timestamp, datetime):
                    time_str = timestamp.strftime('%m/%d %H:%M:%S')
                else:
                    time_str = str(timestamp)[:16]
                
                from_count = event.get('from_instances')
                to_count = event.get('to_instances')
                
                if from_count is not None and to_count is not None:
                    change_info = f" ({from_count}→{to_count})"
                else:
                    change_info = ""
                
                status_indicator = "✅" if event.get('status') == 'Succeeded' else "⚠️"
                
                message += f"• {time_str} {event['icon']} {event['action']}{change_info} {status_indicator}\n"
            
            if len(events) > 10:
                message += f"\n... và {len(events) - 10} sự kiện khác"
        else:
            message += "\n\n🔍 *No autoscale events found in the selected time range*"
        
        return message.strip()

    @staticmethod
    def format_autoscale_summary(summary: Dict[str, Any]) -> str:
        """Format autoscale activity summary"""
        if summary.get('error'):
            return f"❌ Error getting autoscale summary: {summary['error']}"
        
        last_activity = summary.get('last_activity')
        if last_activity:
            last_time = last_activity['timestamp'].strftime('%m/%d %H:%M:%S')
            last_action = f"{last_activity['icon']} {last_activity['action']}"
        else:
            last_time = "Never"
            last_action = "No activity"
        
        return f"""
📈 *Autoscale Activity Summary*

📊 *Statistics ({summary.get('time_range', 'Last 24h')}):*
• Total Events: {summary.get('total_events', 0)}
• Scale Ups: {summary.get('scale_ups', 0)} 📈
• Scale Downs: {summary.get('scale_downs', 0)} 📉
• Current Status: {summary.get('current_status', 'Unknown')}

🕐 *Last Activity:*
• Time: {last_time}
• Action: {last_action}
        """.strip()

    @staticmethod
    def _escape_markdown(text: str) -> str:
        """Escape special markdown characters"""
        if not text:
            return "N/A"
        # Escape markdown special characters
        special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
        escaped = str(text)
        for char in special_chars:
            escaped = escaped.replace(char, f'\\{char}')
        return escaped
    
    @staticmethod
    def format_error_message(error_msg: str, context: str = "") -> str:
        """Format error message with context"""
        message = "❌ *Error*\n\n"
        
        if context:
            message += f"*Context:* {context}\n"
        
        message += f"*Error:* {error_msg}\n\n"
        message += "💡 Please try again or contact support if the issue persists."
        
        return message
