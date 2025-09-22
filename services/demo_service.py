"""Demo management service for creating/deleting VMSS infrastructure"""

import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime

# Simplified imports - use ARM templates instead of complex models
from azure.core.exceptions import ResourceExistsError

from models.config import BotConfig
from .azure_service import AzureService

logger = logging.getLogger(__name__)


class DemoService:
    """Service for demo infrastructure management"""
    
    def __init__(self, azure_service: AzureService, config: BotConfig):
        self.azure_service = azure_service
        self.config = config
    
    async def create_demo_infrastructure(self, resource_group_name: str) -> Dict[str, Any]:
        """Create complete demo infrastructure"""
        try:
            # Create resource group
            logger.info(f"Creating resource group: {resource_group_name}")
            await self._create_resource_group(resource_group_name)
            
            # Create VMSS
            logger.info(f"Creating VMSS in resource group: {resource_group_name}")
            vmss_result = await self._create_vmss(resource_group_name)
            
            return {
                'success': True,
                'resource_group': resource_group_name,
                'vmss_name': self.config.azure.vmss_name,
                'message': 'Demo infrastructure created successfully'
            }
            
        except Exception as e:
            logger.error(f"Error creating demo infrastructure: {e}")
            return {
                'success': False,
                'message': f'Failed to create demo: {str(e)}'
            }
    
    async def delete_demo_infrastructure(self, resource_group_name: str) -> Dict[str, Any]:
        """Delete complete demo infrastructure"""
        try:
            logger.info(f"Deleting resource group: {resource_group_name}")
            
            # Delete entire resource group (includes all resources)
            poller = self.azure_service.resource_client.resource_groups.begin_delete(
                resource_group_name
            )
            
            return {
                'success': True,
                'message': f'Demo infrastructure deletion started for {resource_group_name}',
                'poller': poller
            }
            
        except Exception as e:
            logger.error(f"Error deleting demo infrastructure: {e}")
            return {
                'success': False,
                'message': f'Failed to delete demo: {str(e)}'
            }
    
    async def _create_resource_group(self, name: str) -> None:
        """Create resource group"""
        try:
            resource_group = {
                'location': self.config.azure.location,
                'tags': {
                    'purpose': 'demo',
                    'created_by': 'telegram_bot',
                    'created_at': datetime.utcnow().isoformat()
                }
            }
            
            self.azure_service.resource_client.resource_groups.create_or_update(
                name,
                resource_group
            )
            
            logger.info(f"Resource group {name} created successfully")
            
        except ResourceExistsError:
            logger.info(f"Resource group {name} already exists")
        except Exception as e:
            logger.error(f"Error creating resource group {name}: {e}")
            raise
    
    async def _create_vmss(self, resource_group_name: str) -> Dict[str, Any]:
        """Create Virtual Machine Scale Set using ARM template"""
        try:
            # Use ARM template deployment instead of complex SDK models
            import os
            import json
            
            # Get template file path
            current_dir = os.path.dirname(os.path.abspath(__file__))
            template_path = os.path.join(os.path.dirname(current_dir), 'demo-vmss-template.json')
            
            # Read ARM template
            if os.path.exists(template_path):
                with open(template_path, 'r') as f:
                    template = json.load(f)
                
                # Template parameters
                parameters = {
                    'vmssName': {'value': self.config.azure.vmss_name},
                    'vmSku': {'value': self.config.demo.vm_size},
                    'instanceCount': {'value': self.config.demo.instance_count_default},
                    'adminUsername': {'value': 'azureuser'},
                    'adminPassword': {'value': 'Demo@Password123!'}
                }
                
                # Deploy template
                deployment_name = f'demo-deployment-{datetime.now().strftime("%Y%m%d%H%M%S")}'
                
                logger.info(f"Starting ARM template deployment: {deployment_name}")
                
                deployment_properties = {
                    'mode': 'Incremental',
                    'template': template,
                    'parameters': parameters
                }
                
                # Start deployment (async)
                poller = self.azure_service.resource_client.deployments.begin_create_or_update(
                    resource_group_name,
                    deployment_name,
                    {'properties': deployment_properties}
                )
                
                logger.info(f"ARM template deployment started: {deployment_name}")
                
                return {
                    'success': True,
                    'message': 'VMSS creation started via ARM template',
                    'deployment_name': deployment_name,
                    'poller': poller
                }
            else:
                raise FileNotFoundError(f"ARM template not found: {template_path}")
            
        except Exception as e:
            logger.error(f"Error creating VMSS via ARM template: {e}")
            raise
    
    def get_latest_demo_resource_group(self) -> Optional[str]:
        """Get the latest demo resource group"""
        try:
            resource_groups = list(
                self.azure_service.resource_client.resource_groups.list()
            )
            
            demo_groups = [
                rg.name for rg in resource_groups 
                if rg.name.startswith(self.config.azure.resource_group_prefix)
            ]
            
            if demo_groups:
                return sorted(demo_groups)[-1]
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting latest demo resource group: {e}")
            return None
