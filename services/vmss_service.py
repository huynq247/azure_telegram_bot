"""VMSS management service"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from azure.mgmt.compute.models import (
    VirtualMachineScaleSet,
    VirtualMachineScaleSetVM,
    Sku
)
from azure.core.exceptions import ResourceNotFoundError

from models.vmss_models import VMSSStatus, VMSSInstance, ScaleOperation
from models.config import AzureConfig
from .azure_service import AzureService

logger = logging.getLogger(__name__)


class VMSSService:
    """Service for VMSS operations"""
    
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

    async def get_vmss_status(self) -> VMSSStatus:
        """Get current VMSS status"""
        try:
            # Get VMSS details
            resource_group = self._get_current_resource_group()
            vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group,
                self.config.vmss_name
            )
            
            # Get instances
            instances = await self._get_instances()
            
            return VMSSStatus(
                name=vmss.name,
                location=vmss.location,
                sku=vmss.sku.name,
                current_capacity=vmss.sku.capacity,  # Use actual VMSS capacity
                max_capacity=5,  # Demo max capacity from autoscale
                provisioning_state=vmss.provisioning_state,
                instances=instances
            )
            
        except ResourceNotFoundError:
            return VMSSStatus(
                name=self.config.vmss_name,
                location=self.config.location,
                sku="N/A",
                current_capacity=0,
                max_capacity=0,
                provisioning_state="NotFound",
                instances=[]
            )
        except Exception as e:
            logger.error(f"Error getting VMSS status: {e}")
            raise

    async def _get_instances(self) -> List[VMSSInstance]:
        """Get list of VMSS instances"""
        try:
            resource_group = self._get_current_resource_group()
            instances_list = list(
                self.azure_service.compute_client.virtual_machine_scale_set_vms.list(
                    resource_group,
                    self.config.vmss_name
                )
            )
            
            instances = []
            for vm in instances_list:
                # Get instance view for power state
                try:
                    instance_view = self.azure_service.compute_client.virtual_machine_scale_set_vms.get_instance_view(
                        resource_group,
                        self.config.vmss_name,
                        vm.instance_id
                    )
                except Exception as e:
                    logger.warning(f"Could not get instance view for {vm.instance_id}: {e}")
                    instance_view = None
                
                power_state = None
                if instance_view and instance_view.statuses:
                    for status in instance_view.statuses:
                        if status.code and status.code.startswith("PowerState"):
                            power_state = status.code.split("/")[1]
                            break
                
                instances.append(VMSSInstance(
                    instance_id=vm.instance_id,
                    name=vm.name,
                    provisioning_state=vm.provisioning_state,
                    power_state=power_state or "unknown"
                ))
            
            return instances
            
        except Exception as e:
            logger.error(f"Error getting VMSS instances: {e}")
            return []

    async def scale_vmss(self, target_instances: int) -> Dict[str, Any]:
        """Scale VMSS to target number of instances"""
        try:
            # Get current status
            current_status = await self.get_vmss_status()
            
            if target_instances < 1:
                return {
                    'success': False,
                    'message': 'Target instances must be at least 1'
                }
            
            if target_instances > 10:
                return {
                    'success': False,
                    'message': 'Target instances cannot exceed 10'
                }
            
            if target_instances == current_status.current_capacity:
                return {
                    'success': True,
                    'message': f'VMSS already has {target_instances} instances'
                }
            
            # Update VMSS capacity
            resource_group = self._get_current_resource_group()
            vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group,
                self.config.vmss_name
            )
            
            vmss.sku.capacity = target_instances
            
            poller = self.azure_service.compute_client.virtual_machine_scale_sets.begin_create_or_update(
                resource_group,
                self.config.vmss_name,
                vmss
            )
            
            scale_operation = ScaleOperation(
                operation_type="scale_to",
                target_capacity=target_instances,
                current_capacity=current_status.current_capacity,
                timestamp=datetime.utcnow(),
                status="in_progress"
            )
            
            return {
                'success': True,
                'message': f'Scaling VMSS from {current_status.current_capacity} to {target_instances} instances',
                'operation': scale_operation,
                'poller': poller
            }
            
        except Exception as e:
            logger.error(f"Error scaling VMSS: {e}")
            return {
                'success': False,
                'message': f'Failed to scale VMSS: {str(e)}'
            }

    async def scale_up(self, increment: int = 1) -> Dict[str, Any]:
        """Scale up VMSS by specified number of instances"""
        try:
            current_status = await self.get_vmss_status()
            new_capacity = current_status.current_capacity + increment
            
            return await self.scale_vmss(new_capacity)
            
        except Exception as e:
            logger.error(f"Error scaling up VMSS: {e}")
            return {
                'success': False,
                'message': f'Failed to scale up VMSS: {str(e)}'
            }

    async def scale_down(self, decrement: int = 1) -> Dict[str, Any]:
        """Scale down VMSS by specified number of instances"""
        try:
            current_status = await self.get_vmss_status()
            new_capacity = max(1, current_status.current_capacity - decrement)
            
            return await self.scale_vmss(new_capacity)
            
        except Exception as e:
            logger.error(f"Error scaling down VMSS: {e}")
            return {
                'success': False,
                'message': f'Failed to scale down VMSS: {str(e)}'
            }

    async def delete_vmss(self) -> Dict[str, Any]:
        """Delete VMSS and related resources"""
        try:
            # Delete VMSS
            resource_group = self._get_current_resource_group()
            poller = self.azure_service.compute_client.virtual_machine_scale_sets.begin_delete(
                resource_group,
                self.config.vmss_name
            )
            
            logger.info("Started VMSS deletion")
            
            return {
                'success': True,
                'message': 'VMSS deletion started',
                'poller': poller
            }
            
        except ResourceNotFoundError:
            return {
                'success': True,
                'message': 'VMSS not found (already deleted)'
            }
        except Exception as e:
            logger.error(f"Error deleting VMSS: {e}")
            return {
                'success': False,
                'message': f'Failed to delete VMSS: {str(e)}'
            }

    async def get_instance_details(self) -> List[VMSSInstance]:
        """Get detailed information about all instances"""
        return await self._get_instances()
    
    def vmss_exists(self) -> bool:
        """Check if VMSS exists"""
        try:
            resource_group = self._get_current_resource_group()
            self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group,
                self.config.vmss_name
            )
            return True
        except ResourceNotFoundError:
            return False
        except Exception as e:
            logger.error(f"Error checking VMSS existence: {e}")
            return False