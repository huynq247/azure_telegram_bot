"""Load testing service"""

import logging
from typing import List, Dict, Any
from datetime import datetime

from azure.core.exceptions import ResourceNotFoundError

from models.vmss_models import LoadTestConfig, VMSSInstance
from models.config import AzureConfig
from .azure_service import AzureService
from .vmss_service import VMSSService

logger = logging.getLogger(__name__)


class LoadTestService:
    """Service for managing load tests on VMSS instances"""
    
    def __init__(self, azure_service: AzureService, vmss_service: VMSSService, config: AzureConfig):
        self.azure_service = azure_service
        self.vmss_service = vmss_service
        self.config = config
    
    async def start_load_test(self, load_config: LoadTestConfig) -> Dict[str, Any]:
        """Start load test on VMSS instances"""
        try:
            # Check if VMSS exists
            if not self.vmss_service.vmss_exists():
                return {
                    'success': False,
                    'error': 'VMSS not found'
                }
            
            # Get instances
            instances = await self.vmss_service.get_instance_details()
            running_instances = [i for i in instances if i.is_running]
            
            if not running_instances:
                return {
                    'success': False,
                    'error': 'No running instances found'
                }
            
            # Generate load command script
            load_script = self._generate_load_script(load_config)
            
            # Execute on all instances
            successful_instances = 0
            failed_instances = []
            
            for instance in running_instances:
                try:
                    await self._execute_load_command(instance, load_script)
                    successful_instances += 1
                    logger.info(f"Started load test on instance {instance.instance_id}")
                except Exception as e:
                    logger.error(f"Failed to start load on instance {instance.instance_id}: {e}")
                    failed_instances.append(instance.instance_id)
            
            return {
                'success': successful_instances > 0,
                'total_instances': len(running_instances),
                'successful_instances': successful_instances,
                'failed_instances': failed_instances,
                'load_config': load_config,
                'start_time': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error starting load test: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def stop_load_test(self) -> Dict[str, Any]:
        """Stop all running load tests"""
        try:
            # Check if VMSS exists
            if not self.vmss_service.vmss_exists():
                return {
                    'success': False,
                    'error': 'VMSS not found'
                }
            
            # Get instances
            instances = await self.vmss_service.get_instance_details()
            running_instances = [i for i in instances if i.is_running]
            
            if not running_instances:
                return {
                    'success': False,
                    'error': 'No running instances found'
                }
            
            # Generate stop command script
            stop_script = self._generate_stop_script()
            
            # Execute on all instances
            successful_instances = 0
            failed_instances = []
            
            for instance in running_instances:
                try:
                    await self._execute_load_command(instance, stop_script)
                    successful_instances += 1
                    logger.info(f"Stopped load test on instance {instance.instance_id}")
                except Exception as e:
                    logger.error(f"Failed to stop load on instance {instance.instance_id}: {e}")
                    failed_instances.append(instance.instance_id)
            
            return {
                'success': successful_instances > 0,
                'total_instances': len(running_instances),
                'successful_instances': successful_instances,
                'failed_instances': failed_instances,
                'stop_time': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error stopping load test: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _generate_load_script(self, load_config: LoadTestConfig) -> Dict[str, Any]:
        """Generate script for load testing"""
        script_lines = [
            # Update package manager and install stress-ng
            "sudo apt-get update -y",
            "sudo apt-get install -y stress-ng htop",
            
            # Kill any existing stress processes
            "sudo pkill -f stress-ng || true",
            "sudo pkill -f stress || true",
            
            # Start stress test with specified parameters
            f"nohup sudo stress-ng --cpu 0 --cpu-load {load_config.cpu_load_percentage} "
            f"--timeout {load_config.duration_seconds}s > /tmp/stress.log 2>&1 &",
            
            # Log information
            f"echo 'Load test started for {load_config.duration_minutes} minutes'",
            "echo \"CPU cores: $(nproc)\"",
            f"echo \"Load will run until: $(date -d '+{load_config.duration_minutes} minutes')\"",
            "echo 'Check /tmp/stress.log for stress-ng output'"
        ]
        
        return {
            "commandId": "RunShellScript",
            "script": script_lines
        }
    
    def _generate_stop_script(self) -> Dict[str, Any]:
        """Generate script for stopping load tests"""
        script_lines = [
            # Kill all stress processes
            "sudo pkill -f stress-ng || true",
            "sudo pkill -f stress || true",
            
            # Clean up
            "sudo rm -f /tmp/stress.log || true",
            
            # Confirm stop
            "echo 'Load test stopped'",
            "echo 'All stress processes terminated'"
        ]
        
        return {
            "commandId": "RunShellScript", 
            "script": script_lines
        }
    
    async def _execute_load_command(self, instance: VMSSInstance, command_script: Dict[str, Any]) -> None:
        """Execute command on specific instance"""
        try:
            # Get current resource group for dynamic support
            resource_groups = list(self.azure_service.resource_client.resource_groups.list())
            demo_groups = [
                rg.name for rg in resource_groups 
                if rg.name.startswith(self.config.resource_group_prefix)
            ]
            resource_group = sorted(demo_groups)[-1] if demo_groups else self.config.resource_group_prefix
            
            poller = self.azure_service.compute_client.virtual_machine_scale_set_vms.begin_run_command(
                resource_group,
                self.config.vmss_name,
                instance.instance_id,
                command_script
            )
            
            # Don't wait for completion as it may take time
            logger.info(f"Command sent to instance {instance.instance_id}")
            
        except Exception as e:
            logger.error(f"Failed to execute command on instance {instance.instance_id}: {e}")
            raise
    
    async def get_load_test_status(self) -> Dict[str, Any]:
        """Get current load test status from instances"""
        try:
            instances = await self.vmss_service.get_instance_details()
            running_instances = [i for i in instances if i.is_running]
            
            if not running_instances:
                return {
                    'active_tests': 0,
                    'total_instances': 0,
                    'status': 'No running instances'
                }
            
            # Check for active stress processes (simplified)
            # In a real implementation, you'd run a command to check for stress processes
            
            return {
                'active_tests': 0,  # Would need to implement actual checking
                'total_instances': len(running_instances),
                'status': 'Status check not implemented'
            }
            
        except Exception as e:
            logger.error(f"Error getting load test status: {e}")
            return {
                'active_tests': 0,
                'total_instances': 0,
                'status': f'Error: {str(e)}'
            }
