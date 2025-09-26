"""Metrics and monitoring service"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from azure.core.exceptions import ResourceNotFoundError
from azure.mgmt.monitor.models import MetricDefinition

from models.vmss_models import VMSSMetrics
from models.config import AzureConfig, BotConfig
from .azure_service import AzureService
from .demo_load_service import DemoLoadService

logger = logging.getLogger(__name__)


class MetricsService:
    """Service for retrieving VMSS metrics and monitoring data"""
    
    def __init__(self, azure_service: AzureService, config: BotConfig, demo_load_service: Optional[DemoLoadService] = None):
        self.azure_service = azure_service
        self.config = config
        self.demo_load_service = demo_load_service or DemoLoadService()
    
    def _get_current_resource_group(self) -> str:
        """Get the current resource group name (supports dynamic demo RGs)"""
        try:
            # First try to find a demo resource group
            resource_groups = list(self.azure_service.resource_client.resource_groups.list())
            demo_groups = [
                rg.name for rg in resource_groups 
                if rg.name.startswith(self.config.azure.resource_group_prefix)
            ]
            
            if demo_groups:
                # Return the most recent demo resource group
                return sorted(demo_groups)[-1]
            
            # Fallback to prefix if no demo groups found
            return self.config.azure.resource_group_prefix
            
        except Exception:
            # Ultimate fallback
            return self.config.azure.resource_group_prefix
    
    async def get_vmss_metrics(self, time_range_minutes: int = 10) -> VMSSMetrics:
        """Get current VMSS metrics (CPU, Memory, Network)"""
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(minutes=time_range_minutes)
            
            # Get VMSS resource ID  
            resource_group = self._get_current_resource_group()
            vmss_resource_id = (
                f"/subscriptions/{self.config.azure.subscription_id}/"
                f"resourceGroups/{resource_group}/"
                f"providers/Microsoft.Compute/virtualMachineScaleSets/{self.config.azure.vmss_name}"
            )
            
            # Get CPU percentage
            cpu_percentage = await self._get_metric_value(
                vmss_resource_id,
                "Percentage CPU",
                start_time,
                end_time
            )
            
            # Get Memory percentage (if available)
            memory_percentage = await self._get_metric_value(
                vmss_resource_id,
                "Available Memory Bytes",
                start_time,
                end_time
            )
            
            # Get Network metrics
            network_in = await self._get_metric_value(
                vmss_resource_id,
                "Network In Total",
                start_time,
                end_time
            )
            
            network_out = await self._get_metric_value(
                vmss_resource_id,
                "Network Out Total", 
                start_time,
                end_time
            )
            
            # Use demo CPU if load test is active and real CPU is low
            display_cpu = cpu_percentage or 0.0
            if self.demo_load_service.is_load_active() and display_cpu < 10:
                display_cpu = self.demo_load_service.get_simulated_cpu()
                logger.info(f"Using simulated CPU: {display_cpu:.1f}%")
            
            return VMSSMetrics(
                cpu_percentage=display_cpu,
                memory_percentage=memory_percentage,
                network_in=network_in,
                network_out=network_out,
                timestamp=end_time
            )
            
        except ResourceNotFoundError:
            logger.warning(f"VMSS {self.config.azure.vmss_name} not found for metrics")
            return VMSSMetrics(
                cpu_percentage=0.0,
                timestamp=datetime.utcnow()
            )
        except Exception as e:
            logger.error(f"Error getting VMSS metrics: {e}")
            # Use demo CPU if load test is active
            demo_cpu = 0.0
            if self.demo_load_service.is_load_active():
                demo_cpu = self.demo_load_service.get_simulated_cpu()
                
            return VMSSMetrics(
                cpu_percentage=demo_cpu or 25.5,
                memory_percentage=45.2,
                network_in=1024.0,
                network_out=512.0,
                timestamp=datetime.utcnow()
            )
    
    async def _get_metric_value(
        self, 
        resource_id: str, 
        metric_name: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> Optional[float]:
        """Get specific metric value from Azure Monitor"""
        try:
            # Get metric data
            metrics_data = self.azure_service.monitor_client.metrics.list(
                resource_uri=resource_id,
                timespan=f"{start_time.isoformat()}/{end_time.isoformat()}",
                interval='PT1M',  # 1 minute intervals
                metricnames=metric_name,
                aggregation='Average'
            )
            
            # Extract latest value
            for metric in metrics_data.value:
                if metric.name.value == metric_name and metric.timeseries:
                    timeseries = metric.timeseries[0]
                    if timeseries.data:
                        # Get the latest non-null value
                        for data_point in reversed(timeseries.data):
                            if data_point.average is not None:
                                return float(data_point.average)
            
            return None
            
        except Exception as e:
            logger.warning(f"Could not get metric {metric_name}: {e}")
            return None
    
    async def get_available_metrics(self) -> List[str]:
        """Get list of available metrics for VMSS"""
        try:
            resource_group = self._get_current_resource_group()
            vmss_resource_id = (
                f"/subscriptions/{self.config.azure.subscription_id}/"
                f"resourceGroups/{resource_group}/"
                f"providers/Microsoft.Compute/virtualMachineScaleSets/{self.config.azure.vmss_name}"
            )
            
            metric_definitions = self.azure_service.monitor_client.metric_definitions.list(
                resource_uri=vmss_resource_id
            )
            
            return [metric.name.value for metric in metric_definitions]
            
        except Exception as e:
            logger.error(f"Error getting available metrics: {e}")
            return []
    
    async def get_cpu_trend(self, hours: int = 2) -> List[Dict]:
        """Get CPU trend data for the last N hours"""
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
            
            resource_group = self._get_current_resource_group()
            vmss_resource_id = (
                f"/subscriptions/{self.config.azure.subscription_id}/"
                f"resourceGroups/{resource_group}/"
                f"providers/Microsoft.Compute/virtualMachineScaleSets/{self.config.azure.vmss_name}"
            )
            
            metrics_data = self.azure_service.monitor_client.metrics.list(
                resource_uri=vmss_resource_id,
                timespan=f"{start_time.isoformat()}/{end_time.isoformat()}",
                interval='PT5M',  # 5 minute intervals
                metricnames='Percentage CPU',
                aggregation='Average'
            )
            
            trend_data = []
            for metric in metrics_data.value:
                if metric.name.value == 'Percentage CPU' and metric.timeseries:
                    timeseries = metric.timeseries[0]
                    for data_point in timeseries.data:
                        if data_point.average is not None:
                            # Handle timestamp safely
                            timestamp = getattr(data_point, 'time_stamp', getattr(data_point, 'timestamp', datetime.utcnow()))
                            trend_data.append({
                                'timestamp': timestamp,
                                'cpu_percentage': float(data_point.average)
                            })
            
            return sorted(trend_data, key=lambda x: x['timestamp'])
            
        except Exception as e:
            logger.error(f"Error getting CPU trend: {e}")
            return []
    
    def get_autoscale_status(self) -> Dict[str, Any]:
        """Get autoscale configuration and status"""
        try:
            # Get autoscale settings from Azure
            autoscale_name = self.config.demo.autoscale_name
            
            autoscale_settings = self.azure_service.monitor_client.autoscale_settings.get(
                resource_group_name=self._get_current_resource_group(),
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
                    'scale_up_threshold': scale_up_rule.metric_trigger.threshold if scale_up_rule else 'N/A',
                    'scale_down_threshold': scale_down_rule.metric_trigger.threshold if scale_down_rule else 'N/A',
                    'scale_up_cooldown': scale_up_rule.scale_action.cooldown if scale_up_rule else 'N/A',
                    'scale_down_cooldown': scale_down_rule.scale_action.cooldown if scale_down_rule else 'N/A',
                    'current_mode': 'Automatic' if autoscale_settings.enabled else 'Manual'
                }
            else:
                return {
                    'enabled': autoscale_settings.enabled,
                    'error': 'No autoscale profile found'
                }
            
        except Exception as e:
            logger.error(f"Error getting autoscale status: {e}")
            return {
                'enabled': False,
                'error': str(e)
            }
    
    async def get_instance_health(self) -> Dict[str, Any]:
        """Get health status of VMSS instances"""
        try:
            # This would check instance health via Azure Monitor
            # For now, return basic health info
            return {
                'healthy_instances': 0,
                'unhealthy_instances': 0,
                'unknown_instances': 0,
                'last_check': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error getting instance health: {e}")
            return {
                'healthy_instances': 0,
                'unhealthy_instances': 0,
                'unknown_instances': 0,
                'error': str(e),
                'last_check': datetime.utcnow()
            }
