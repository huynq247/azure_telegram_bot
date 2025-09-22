"""Autoscale logs and timeline service"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from azure.mgmt.monitor.models import EventData

from .azure_service import AzureService
from models.config import BotConfig

logger = logging.getLogger(__name__)


class AutoscaleLogsService:
    """Service for retrieving autoscale logs and timeline"""
    
    def __init__(self, azure_service: AzureService, config: BotConfig):
        self.azure_service = azure_service
        self.config = config
        self.resource_group = self._get_current_resource_group()
        self.vmss_name = config.azure.vmss_name
        
    def _get_current_resource_group(self) -> str:
        """Get the current resource group name (supports dynamic demo RGs)"""
        try:
            # First try to find a demo resource group
            resource_groups = list(self.azure_service.resource_client.resource_groups.list())
            
            for rg in resource_groups:
                if rg.name.startswith(self.config.azure.resource_group_prefix):
                    return rg.name
            
            # Fallback to config
            return f"{self.config.azure.resource_group_prefix}-default"
            
        except Exception as e:
            logger.error(f"Error getting resource group: {e}")
            return f"{self.config.azure.resource_group_prefix}-default"
    
    def get_autoscale_timeline(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """Get autoscale events timeline"""
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours_back)
            
            # Build filter for autoscale events
            filter_query = (
                f"eventTimestamp ge '{start_time.isoformat()}Z' and "
                f"eventTimestamp le '{end_time.isoformat()}Z' and "
                f"resourceGroupName eq '{self.resource_group}'"
            )
            
            # Get activity logs
            activity_logs = self.azure_service.monitor_client.activity_logs.list(
                filter=filter_query
            )
            
            # Filter and process autoscale events
            autoscale_events = []
            for event in activity_logs:
                if self._is_autoscale_event(event):
                    processed_event = self._process_autoscale_event(event)
                    if processed_event:
                        autoscale_events.append(processed_event)
            
            # Sort by timestamp (newest first)
            autoscale_events.sort(key=lambda x: x['timestamp'], reverse=True)
            
            return autoscale_events
            
        except Exception as e:
            logger.error(f"Error getting autoscale timeline: {e}")
            return []
    
    def _is_autoscale_event(self, event: EventData) -> bool:
        """Check if event is related to autoscaling"""
        if not event.operation_name or not event.operation_name.value:
            return False
            
        operation = event.operation_name.value.lower()
        
        autoscale_operations = [
            'microsoft.insights/autoscalesettings/scaleup/action',
            'microsoft.insights/autoscalesettings/scaledown/action',
            'microsoft.insights/autoscalesettings/scaleupresult/action',
            'microsoft.insights/autoscalesettings/scaledownresult/action'
        ]
        
        return any(op in operation for op in autoscale_operations)
    
    def _process_autoscale_event(self, event: EventData) -> Optional[Dict[str, Any]]:
        """Process and format autoscale event"""
        try:
            if not event.operation_name or not event.operation_name.value:
                return None
                
            operation = event.operation_name.value.lower()
            
            # Determine event type
            if 'scaleup' in operation and 'result' not in operation:
                event_type = 'scale_up_started'
                icon = '📈'
                action = 'Scale Up Started'
            elif 'scaledown' in operation and 'result' not in operation:
                event_type = 'scale_down_started'
                icon = '📉'
                action = 'Scale Down Started'
            elif 'scaleupresult' in operation:
                event_type = 'scale_up_completed'
                icon = '✅'
                action = 'Scale Up Completed'
            elif 'scaledownresult' in operation:
                event_type = 'scale_down_completed'
                icon = '✅'
                action = 'Scale Down Completed'
            else:
                return None
            
            # Extract instance count changes from description
            from_count, to_count = self._extract_instance_counts(event.description)
            
            return {
                'timestamp': event.event_timestamp,
                'event_type': event_type,
                'icon': icon,
                'action': action,
                'status': event.status.value if event.status else 'Unknown',
                'from_instances': from_count,
                'to_instances': to_count,
                'description': event.description,
                'correlation_id': getattr(event, 'correlation_id', None),
                'operation_id': getattr(event, 'operation_id', None),
                'resource_uri': getattr(event, 'resource_uri', getattr(event, 'resource_id', None))
            }
            
        except Exception as e:
            logger.error(f"Error processing autoscale event: {e}")
            return None
    
    def _extract_instance_counts(self, description: str) -> tuple:
        """Extract from/to instance counts from event description"""
        try:
            if not description:
                return None, None
                
            # Look for pattern: "from X instances count to Y instances count"
            import re
            pattern = r'from (\d+) instances count to (\d+) instances count'
            match = re.search(pattern, description)
            
            if match:
                return int(match.group(1)), int(match.group(2))
            
            return None, None
            
        except Exception:
            return None, None
    
    def get_autoscale_summary(self, hours_back: int = 24) -> Dict[str, Any]:
        """Get autoscale activity summary"""
        try:
            events = self.get_autoscale_timeline(hours_back)
            
            if not events:
                return {
                    'total_events': 0,
                    'scale_ups': 0,
                    'scale_downs': 0,
                    'last_activity': None,
                    'current_status': 'No activity'
                }
            
            # Count events
            scale_ups = len([e for e in events if 'up' in e['event_type']])
            scale_downs = len([e for e in events if 'down' in e['event_type']])
            
            # Get last activity
            last_event = events[0] if events else None
            
            return {
                'total_events': len(events),
                'scale_ups': scale_ups,
                'scale_downs': scale_downs,
                'last_activity': last_event,
                'current_status': 'Active' if events else 'Inactive',
                'time_range': f"Last {hours_back} hours"
            }
            
        except Exception as e:
            logger.error(f"Error getting autoscale summary: {e}")
            return {
                'total_events': 0,
                'error': str(e)
            }
    
    def get_current_autoscale_config(self) -> Dict[str, Any]:
        """Get current autoscale configuration"""
        try:
            autoscale_name = self.config.demo.autoscale_name
            
            autoscale_settings = self.azure_service.monitor_client.autoscale_settings.get(
                resource_group_name=self.resource_group,
                autoscale_setting_name=autoscale_name
            )
            
            # Extract configuration
            profile = autoscale_settings.profiles[0] if autoscale_settings.profiles else None
            
            if profile:
                # Get scale rules
                scale_up_rule = None
                scale_down_rule = None
                
                for rule in profile.rules:
                    if rule.scale_action.direction.lower() == 'increase':
                        scale_up_rule = rule
                    elif rule.scale_action.direction.lower() == 'decrease':
                        scale_down_rule = rule
                
                return {
                    'enabled': autoscale_settings.enabled,
                    'min_instances': int(profile.capacity.minimum),
                    'max_instances': int(profile.capacity.maximum),
                    'default_instances': int(profile.capacity.default),
                    'scale_up_threshold': scale_up_rule.metric_trigger.threshold if scale_up_rule else None,
                    'scale_down_threshold': scale_down_rule.metric_trigger.threshold if scale_down_rule else None,
                    'scale_up_cooldown': str(scale_up_rule.scale_action.cooldown) if scale_up_rule else None,
                    'scale_down_cooldown': str(scale_down_rule.scale_action.cooldown) if scale_down_rule else None,
                    'time_window': str(scale_up_rule.metric_trigger.time_window) if scale_up_rule else None
                }
            else:
                return {'enabled': False, 'error': 'No autoscale profile found'}
                
        except Exception as e:
            logger.error(f"Error getting autoscale config: {e}")
            return {'enabled': False, 'error': str(e)}
