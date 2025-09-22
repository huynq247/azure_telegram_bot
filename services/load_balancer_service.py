"""Load Balancer service for getting LB information"""

import logging
from typing import Dict, List, Any, Optional

from models.config import AzureConfig
from .azure_service import AzureService

logger = logging.getLogger(__name__)


class LoadBalancerService:
    """Service for Load Balancer operations"""
    
    def __init__(self, azure_service: AzureService, config: AzureConfig):
        self.azure_service = azure_service
        self.config = config
    
    def _get_current_resource_group(self) -> str:
        """Get the current resource group name (supports dynamic demo RGs)"""
        try:
            # First try to find a demo resource group
            resource_groups = list(self.azure_service.resource_client.resource_groups.list())
            demo_groups = [
                rg.name for rg in resource_groups 
                if rg.name.startswith(self.config.resource_group_prefix)
            ]
            
            if demo_groups:
                # Return the most recent demo resource group
                return sorted(demo_groups)[-1]
            
            # Fallback to prefix if no demo groups found
            return self.config.resource_group_prefix
            
        except Exception:
            # Ultimate fallback
            return self.config.resource_group_prefix

    async def get_load_balancer_info(self) -> Dict[str, Any]:
        """Get Load Balancer information"""
        try:
            resource_group = self._get_current_resource_group()
            lb_name = "demo-lb"
            
            # Get Load Balancer details
            lb = self.azure_service.network_client.load_balancers.get(
                resource_group, lb_name
            )
            
            # Get Public IP
            public_ip_name = "demo-lb-pip"
            try:
                public_ip = self.azure_service.network_client.public_ip_addresses.get(
                    resource_group, public_ip_name
                )
                public_ip_address = public_ip.ip_address
            except Exception:
                public_ip_address = "N/A"
            
            # Get backend pool information
            backend_pools = []
            for pool in lb.backend_address_pools or []:
                # Count backend IP configurations instead of backend_addresses
                backend_count = 0
                if hasattr(pool, 'backend_ip_configurations') and pool.backend_ip_configurations:
                    backend_count = len(pool.backend_ip_configurations)
                elif hasattr(pool, 'load_balancer_backend_addresses') and pool.load_balancer_backend_addresses:
                    backend_count = len(pool.load_balancer_backend_addresses)
                    
                pool_info = {
                    'name': pool.name,
                    'backend_addresses': backend_count
                }
                backend_pools.append(pool_info)
            
            # Get health probes
            health_probes = []
            for probe in lb.probes or []:
                probe_info = {
                    'name': probe.name,
                    'protocol': probe.protocol,
                    'port': probe.port,
                    'interval': getattr(probe, 'interval_in_seconds', 30)  # Default 30s if not available
                }
                health_probes.append(probe_info)
            
            # Get load balancing rules
            lb_rules = []
            for rule in lb.load_balancing_rules or []:
                rule_info = {
                    'name': rule.name,
                    'protocol': rule.protocol,
                    'frontend_port': rule.frontend_port,
                    'backend_port': rule.backend_port
                }
                lb_rules.append(rule_info)
            
            return {
                'success': True,
                'load_balancer': {
                    'name': lb.name,
                    'location': lb.location,
                    'resource_group': resource_group,
                    'public_ip': public_ip_address,
                    'provisioning_state': lb.provisioning_state,
                    'backend_pools': backend_pools,
                    'health_probes': health_probes,
                    'load_balancing_rules': lb_rules
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting Load Balancer info: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Load Balancer not found or error occurred'
            }

    async def get_backend_pool_health(self) -> Dict[str, Any]:
        """Get backend pool health status"""
        try:
            resource_group = self._get_current_resource_group()
            
            # Get VMSS instances directly (simpler approach)
            try:
                vmss_instances = list(self.azure_service.compute_client.virtual_machine_scale_set_vms.list(
                    resource_group, self.config.vmss_name
                ))
            except Exception as e:
                logger.warning(f"Could not get VMSS instances: {e}")
                return {
                    'success': False,
                    'error': 'VMSS not found or no instances available'
                }
            
            backend_health = []
            for instance in vmss_instances:
                try:
                    # Get instance view for power state (with error handling)
                    power_state = "Unknown"
                    try:
                        instance_view = self.azure_service.compute_client.virtual_machine_scale_set_vms.get_instance_view(
                            resource_group, self.config.vmss_name, instance.instance_id
                        )
                        
                        for status in instance_view.statuses or []:
                            if status.code and status.code.startswith('PowerState/'):
                                power_state = status.display_status
                                break
                    except Exception:
                        power_state = "Unknown"
                    
                    # Get private IP from instance network interface
                    private_ip = "N/A"
                    try:
                        # Try to get from instance network interface configurations
                        if (hasattr(instance, 'network_interface_configurations') and 
                            instance.network_interface_configurations):
                            
                            for nic_config in instance.network_interface_configurations:
                                if (hasattr(nic_config, 'ip_configurations') and 
                                    nic_config.ip_configurations):
                                    for ip_config in nic_config.ip_configurations:
                                        if hasattr(ip_config, 'private_ip_address') and ip_config.private_ip_address:
                                            private_ip = ip_config.private_ip_address
                                            break
                                if private_ip != "N/A":
                                    break
                        
                        # Fallback: try network profile approach
                        if private_ip == "N/A" and (instance.network_profile and 
                            instance.network_profile.network_interfaces):
                            
                            nic_id = instance.network_profile.network_interfaces[0].id
                            nic_name = nic_id.split('/')[-1]
                            
                            # Get NIC details
                            nic = self.azure_service.network_client.network_interfaces.get(
                                resource_group, nic_name
                            )
                            
                            if (nic.ip_configurations and 
                                nic.ip_configurations[0].private_ip_address):
                                private_ip = nic.ip_configurations[0].private_ip_address
                            
                    except Exception as e:
                        logger.debug(f"Could not get private IP for instance {instance.instance_id}: {e}")
                        private_ip = "N/A"
                    
                    backend_health.append({
                        'instance_id': instance.instance_id,
                        'name': instance.name,
                        'private_ip': private_ip,
                        'power_state': power_state,
                        'provisioning_state': instance.provisioning_state
                    })
                    
                except Exception as e:
                    logger.warning(f"Error processing instance {instance.instance_id}: {e}")
                    continue
            
            return {
                'success': True,
                'backend_health': backend_health
            }
            
        except Exception as e:
            logger.error(f"Error getting backend pool health: {e}")
            return {
                'success': False,
                'error': f'Could not get backend pool health: {str(e)}'
            }
