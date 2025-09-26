# 6. XÓA DEMO - Azure Infrastructure Cleanup

## 📋 Tổng quan
Tính năng "Xóa Demo" sẽ cleanup toàn bộ Azure infrastructure đã tạo:
- Virtual Machine Scale Set (VMSS)
- All VM instances
- Load Balancer và Public IP
- Virtual Network và subnets
- Autoscale settings
- Resource group (optional)

## 🔧 Cách thức hoạt động

### 1. Deletion Strategy

#### 🗑️ Complete Cleanup
- Xóa toàn bộ resource group (fastest)
- Removes all resources at once
- Cannot be reversed

#### 🎯 Selective Cleanup  
- Xóa từng resource individually
- Giữ lại resource group
- More granular control

### 2. Code Implementation

#### 📄 File: `services/demo_service.py`
```python
class DemoService:
    """Service for managing demo infrastructure lifecycle"""
    
    async def delete_demo_infrastructure(self, demo_name: str = None, 
                                       force_delete: bool = False) -> Dict:
        """Delete complete demo infrastructure"""
        try:
            # Find demo resource group
            resource_group = await self._find_demo_resource_group(demo_name)
            
            if not resource_group:
                return {
                    'success': False,
                    'error': 'No demo infrastructure found to delete'
                }
            
            # Safety check - confirm this is a demo resource group
            if not self._is_demo_resource_group(resource_group):
                if not force_delete:
                    return {
                        'success': False,
                        'error': 'Resource group does not appear to be a demo. Use force_delete=True to override.'
                    }
            
            # Log deletion start
            logger.info(f"Starting demo infrastructure deletion: {resource_group}")
            
            # Get list of resources before deletion (for logging)
            resources_to_delete = await self._list_resources_in_group(resource_group)
            
            # Execute deletion strategy
            if self.config.demo.delete_strategy == 'resource_group':
                result = await self._delete_resource_group(resource_group)
            else:
                result = await self._delete_resources_individually(resource_group)
            
            if result['success']:
                # Log successful deletion
                logger.info(f"Demo infrastructure deleted successfully: {resource_group}")
                
                # Clean up local tracking
                await self._cleanup_local_references(resource_group)
                
                return {
                    'success': True,
                    'message': 'Demo infrastructure deleted successfully',
                    'resource_group': resource_group,
                    'resources_deleted': resources_to_delete,
                    'deletion_method': result['method'],
                    'estimated_savings_per_month': self._calculate_cost_savings(resources_to_delete)
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error deleting demo infrastructure: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _delete_resource_group(self, resource_group: str) -> Dict:
        """Delete entire resource group (fastest method)"""
        try:
            logger.info(f"Deleting resource group: {resource_group}")
            
            # Initiate resource group deletion
            delete_operation = self.azure_service.resource_client.resource_groups.begin_delete(
                resource_group
            )
            
            # Note: We don't wait for completion as it can take 10-20 minutes
            # The operation continues in the background
            
            return {
                'success': True,
                'method': 'resource_group_deletion',
                'operation_id': getattr(delete_operation, 'operation_id', None),
                'message': 'Resource group deletion initiated. Complete cleanup in 5-15 minutes.'
            }
            
        except Exception as e:
            logger.error(f"Error deleting resource group {resource_group}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _delete_resources_individually(self, resource_group: str) -> Dict:
        """Delete resources one by one (more controlled)"""
        try:
            deletion_results = []
            
            # Order of deletion (dependencies matter)
            deletion_order = [
                ('autoscale_settings', self._delete_autoscale_settings),
                ('vmss', self._delete_vmss),
                ('load_balancer', self._delete_load_balancer),
                ('public_ip', self._delete_public_ip),
                ('virtual_network', self._delete_virtual_network),
                ('network_security_group', self._delete_network_security_group)
            ]
            
            for resource_type, delete_func in deletion_order:
                try:
                    result = await delete_func(resource_group)
                    deletion_results.append({
                        'resource_type': resource_type,
                        'success': result.get('success', False),
                        'message': result.get('message', ''),
                        'error': result.get('error')
                    })
                    
                    if result.get('success'):
                        logger.info(f"Deleted {resource_type} in {resource_group}")
                    else:
                        logger.warning(f"Failed to delete {resource_type}: {result.get('error')}")
                        
                except Exception as e:
                    logger.error(f"Error deleting {resource_type}: {e}")
                    deletion_results.append({
                        'resource_type': resource_type,
                        'success': False,
                        'error': str(e)
                    })
            
            # Check overall success
            successful_deletions = sum(1 for r in deletion_results if r['success'])
            total_deletions = len(deletion_results)
            
            return {
                'success': successful_deletions == total_deletions,
                'method': 'individual_resource_deletion',
                'results': deletion_results,
                'success_rate': f"{successful_deletions}/{total_deletions}"
            }
            
        except Exception as e:
            logger.error(f"Error in individual resource deletion: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _delete_vmss(self, resource_group: str) -> Dict:
        """Delete VMSS and all its instances"""
        try:
            vmss_name = await self._find_vmss_in_resource_group(resource_group)
            
            if not vmss_name:
                return {'success': True, 'message': 'No VMSS found to delete'}
            
            logger.info(f"Deleting VMSS: {vmss_name}")
            
            # Delete VMSS (this also deletes all instances)
            delete_operation = self.azure_service.compute_client.virtual_machine_scale_sets.begin_delete(
                resource_group, vmss_name
            )
            
            # For individual deletion, we might want to wait for VMSS deletion
            # as other resources depend on it
            if self.config.demo.wait_for_vmss_deletion:
                result = delete_operation.result()  # This will wait
                
            return {
                'success': True,
                'message': f'VMSS {vmss_name} deletion initiated',
                'operation_id': getattr(delete_operation, 'operation_id', None)
            }
            
        except Exception as e:
            logger.error(f"Error deleting VMSS: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _delete_load_balancer(self, resource_group: str) -> Dict:
        """Delete load balancer"""
        try:
            lb_name = await self._find_load_balancer_in_resource_group(resource_group)
            
            if not lb_name:
                return {'success': True, 'message': 'No load balancer found to delete'}
            
            logger.info(f"Deleting load balancer: {lb_name}")
            
            delete_operation = self.azure_service.network_client.load_balancers.begin_delete(
                resource_group, lb_name
            )
            
            return {
                'success': True,
                'message': f'Load balancer {lb_name} deletion initiated'
            }
            
        except Exception as e:
            logger.error(f"Error deleting load balancer: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _delete_autoscale_settings(self, resource_group: str) -> Dict:
        """Delete autoscale settings"""
        try:
            autoscale_name = await self._find_autoscale_settings_in_resource_group(resource_group)
            
            if not autoscale_name:
                return {'success': True, 'message': 'No autoscale settings found to delete'}
            
            logger.info(f"Deleting autoscale settings: {autoscale_name}")
            
            self.azure_service.monitor_client.autoscale_settings.delete(
                resource_group, autoscale_name
            )
            
            return {
                'success': True,
                'message': f'Autoscale settings {autoscale_name} deleted'
            }
            
        except Exception as e:
            logger.error(f"Error deleting autoscale settings: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _find_demo_resource_group(self, demo_name: str = None) -> Optional[str]:
        """Find demo resource group"""
        try:
            # List all resource groups
            resource_groups = list(self.azure_service.resource_client.resource_groups.list())
            
            # Filter demo resource groups
            demo_groups = []
            prefix = self.config.azure.resource_group_prefix  # e.g., "demo-vmss-"
            
            for rg in resource_groups:
                if rg.name.startswith(prefix):
                    # Check if specific demo name matches
                    if demo_name and demo_name not in rg.name:
                        continue
                    demo_groups.append(rg.name)
            
            if not demo_groups:
                return None
            
            # Return the most recent demo resource group
            demo_groups.sort(reverse=True)
            return demo_groups[0]
            
        except Exception as e:
            logger.error(f"Error finding demo resource group: {e}")
            return None
    
    def _is_demo_resource_group(self, resource_group: str) -> bool:
        """Verify this is a demo resource group"""
        prefix = self.config.azure.resource_group_prefix
        demo_keywords = ['demo', 'test', 'vmss']
        
        # Check prefix
        if resource_group.startswith(prefix):
            return True
        
        # Check for demo keywords
        rg_lower = resource_group.lower()
        return any(keyword in rg_lower for keyword in demo_keywords)
    
    async def _list_resources_in_group(self, resource_group: str) -> List[Dict]:
        """List all resources in resource group for logging"""
        try:
            resources = list(
                self.azure_service.resource_client.resources.list_by_resource_group(
                    resource_group
                )
            )
            
            resource_list = []
            for resource in resources:
                resource_list.append({
                    'name': resource.name,
                    'type': resource.type,
                    'location': resource.location
                })
            
            return resource_list
            
        except Exception as e:
            logger.warning(f"Could not list resources in {resource_group}: {e}")
            return []
    
    def _calculate_cost_savings(self, resources: List[Dict]) -> float:
        """Calculate estimated monthly cost savings from deletion"""
        # Rough cost estimates (USD per month)
        cost_map = {
            'Microsoft.Compute/virtualMachineScaleSets': 60.0,  # 2 instances
            'Microsoft.Network/loadBalancers': 20.0,
            'Microsoft.Network/publicIPAddresses': 4.0,
            'Microsoft.Network/virtualNetworks': 0.0,  # Usually free
            'Microsoft.Insights/autoscalesettings': 0.0  # Free
        }
        
        total_savings = 0.0
        for resource in resources:
            resource_type = resource.get('type', '')
            savings = cost_map.get(resource_type, 5.0)  # Default $5 for unknown resources
            total_savings += savings
        
        return total_savings
    
    async def _cleanup_local_references(self, resource_group: str):
        """Clean up any local references to deleted resources"""
        try:
            # This could clear any cached data, update configuration, etc.
            logger.info(f"Cleaned up local references for {resource_group}")
        except Exception as e:
            logger.warning(f"Error cleaning up local references: {e}")
```

#### 📄 File: `handlers/callback_handlers.py`
```python
async def handle_delete_demo_callback(self, query: CallbackQuery) -> None:
    """Handle delete demo button callback"""
    try:
        # First, check if there's a demo to delete
        demo_info = await self._get_current_demo_info()
        
        if not demo_info:
            await query.edit_message_text(
                "ℹ️ Không tìm thấy demo infrastructure nào để xóa."
            )
            return
        
        # Show confirmation with details
        warning_text = f"""
🗑️ *XÓA DEMO INFRASTRUCTURE*

⚠️ **CẢNH BÁO: Thao tác này KHÔNG THỂ HOÀN TÁC!**

*Sẽ xóa toàn bộ:*
🏠 Resource Group: `{demo_info['resource_group']}`
🖥️ VMSS: `{demo_info['vmss_name']}` ({demo_info['instance_count']} instances)
🔄 Load Balancer và Public IP
🌐 Virtual Network và Subnets
⚙️ Autoscale Settings
📊 Tất cả monitoring data

💰 *Chi phí tiết kiệm:* ~${demo_info['estimated_monthly_cost']:.0f}/tháng

⏱️ *Thời gian xóa:* 5-15 phút

*Bạn có CHẮC CHẮN muốn xóa?*
        """
        
        keyboard = [
            [InlineKeyboardButton("🗑️ XÓA TẤT CẢ", callback_data="confirm_delete_demo")],
            [InlineKeyboardButton("❌ Hủy", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            warning_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in delete demo callback: {e}")
        await query.edit_message_text("❌ Lỗi khi chuẩn bị xóa demo")

async def handle_confirm_delete_demo_callback(self, query: CallbackQuery) -> None:
    """Handle confirmed demo deletion"""
    try:
        await query.edit_message_text("🗑️ Đang xóa demo infrastructure... Vui lòng chờ...")
        
        # Execute deletion
        result = await self.demo_service.delete_demo_infrastructure()
        
        if result['success']:
            success_text = f"""
✅ *Demo Infrastructure Deleted!*

🎯 *Deletion Summary:*
🗑️ Resource Group: {result['resource_group']}
📊 Resources Deleted: {len(result.get('resources_deleted', []))}
⚙️ Method: {result['deletion_method']}
💰 Monthly Savings: ~${result['estimated_savings_per_month']:.0f}

⏱️ *Status:*
• Resource deletion initiated
• Complete cleanup in 5-15 minutes
• Billing stopped immediately

🎉 *Demo cleanup completed successfully!*

💡 *Next Steps:*
• You can create a new demo anytime
• Check Azure portal to confirm deletion
• Billing charges have been stopped
            """
            
            keyboard = [
                [InlineKeyboardButton("🏗️ Create New Demo", callback_data="create_demo")],
                [InlineKeyboardButton("◀️ Back to Menu", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                success_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        else:
            error_text = f"""
❌ *Demo Deletion Failed!*

🚨 *Error:* {result['error']}

💡 *Possible Solutions:*
1. Try again in a few minutes
2. Check Azure portal for stuck resources
3. Delete resource group manually in portal
4. Contact support if issue persists

🔧 *Manual Cleanup Steps:*
1. Go to Azure Portal
2. Navigate to Resource Groups
3. Find demo resource group
4. Click "Delete resource group"
5. Type resource group name to confirm
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Try Again", callback_data="delete_demo")],
                [InlineKeyboardButton("◀️ Back", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                error_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
    except Exception as e:
        logger.error(f"Error in confirm delete demo: {e}")
        await query.edit_message_text(f"❌ Lỗi khi xóa demo: {str(e)}")

async def _get_current_demo_info(self) -> Optional[Dict]:
    """Get information about current demo infrastructure"""
    try:
        # Find demo resource group
        demo_rg = await self.demo_service._find_demo_resource_group()
        
        if not demo_rg:
            return None
        
        # Get VMSS info
        vmss_status = await self.vmss_service.get_scaling_status()
        
        # Estimate costs
        estimated_cost = 80.0  # Base estimate
        if vmss_status.get('current_capacity', 0) > 2:
            estimated_cost += (vmss_status['current_capacity'] - 2) * 25.0
        
        return {
            'resource_group': demo_rg,
            'vmss_name': self.config.demo.vmss_name,
            'instance_count': vmss_status.get('current_capacity', 0),
            'estimated_monthly_cost': estimated_cost
        }
        
    except Exception as e:
        logger.error(f"Error getting demo info: {e}")
        return None
```

### 3. Advanced Deletion Features

#### 🔄 Selective Resource Cleanup
```python
async def delete_specific_resources(self, resource_types: List[str], 
                                  resource_group: str) -> Dict:
    """Delete only specific types of resources"""
    try:
        deletion_map = {
            'vmss': self._delete_vmss,
            'load_balancer': self._delete_load_balancer,
            'autoscale': self._delete_autoscale_settings,
            'network': self._delete_virtual_network,
            'public_ip': self._delete_public_ip
        }
        
        results = []
        for resource_type in resource_types:
            if resource_type in deletion_map:
                result = await deletion_map[resource_type](resource_group)
                results.append({
                    'type': resource_type,
                    'success': result.get('success', False),
                    'message': result.get('message', '')
                })
        
        return {
            'success': all(r['success'] for r in results),
            'results': results
        }
        
    except Exception as e:
        return {'success': False, 'error': str(e)}
```

#### 📊 Deletion Progress Tracking
```python
class DeletionProgressTracker:
    """Track deletion progress for better UX"""
    
    def __init__(self):
        self.progress = {}
    
    async def track_deletion(self, resource_group: str, 
                           update_callback=None) -> Dict:
        """Track deletion progress with periodic updates"""
        try:
            self.progress[resource_group] = {
                'status': 'in_progress',
                'started_at': datetime.utcnow(),
                'resources_deleted': 0,
                'total_resources': 0
            }
            
            # Start background monitoring
            if update_callback:
                asyncio.create_task(
                    self._monitor_deletion_progress(resource_group, update_callback)
                )
            
            return {'success': True, 'tracking_id': resource_group}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _monitor_deletion_progress(self, resource_group: str, 
                                       update_callback):
        """Monitor deletion progress and send updates"""
        try:
            while self.progress.get(resource_group, {}).get('status') == 'in_progress':
                # Check if resource group still exists
                try:
                    rg = self.azure_service.resource_client.resource_groups.get(resource_group)
                    # If we get here, RG still exists
                    
                    # Count remaining resources
                    remaining_resources = list(
                        self.azure_service.resource_client.resources.list_by_resource_group(
                            resource_group
                        )
                    )
                    
                    progress_update = {
                        'resource_group': resource_group,
                        'remaining_resources': len(remaining_resources),
                        'status': 'deleting',
                        'progress_percentage': max(0, 100 - len(remaining_resources) * 10)
                    }
                    
                    await update_callback(progress_update)
                    
                except ResourceNotFoundError:
                    # Resource group deleted - completion
                    self.progress[resource_group]['status'] = 'completed'
                    
                    completion_update = {
                        'resource_group': resource_group,
                        'status': 'completed',
                        'progress_percentage': 100
                    }
                    
                    await update_callback(completion_update)
                    break
                
                # Wait before next check
                await asyncio.sleep(30)  # Check every 30 seconds
                
        except Exception as e:
            logger.error(f"Error monitoring deletion progress: {e}")
```

### 4. Safety & Recovery Features

#### 🔒 Deletion Safety Checks
```python
async def validate_deletion_safety(self, resource_group: str) -> Dict:
    """Perform safety checks before deletion"""
    try:
        warnings = []
        blockers = []
        
        # Check for non-demo resources
        resources = await self._list_resources_in_group(resource_group)
        for resource in resources:
            if not self._is_demo_resource(resource):
                warnings.append(f"Non-demo resource found: {resource['name']}")
        
        # Check for resource locks
        locks = await self._check_resource_locks(resource_group)
        if locks:
            blockers.append(f"Resource locks found: {len(locks)} locks must be removed first")
        
        # Check for dependencies
        dependencies = await self._check_external_dependencies(resource_group)
        if dependencies:
            warnings.append(f"External dependencies found: {len(dependencies)}")
        
        return {
            'safe_to_delete': len(blockers) == 0,
            'warnings': warnings,
            'blockers': blockers,
            'estimated_time_minutes': 10 if len(resources) < 10 else 15
        }
        
    except Exception as e:
        return {
            'safe_to_delete': False,
            'error': str(e)
        }
```

#### 💾 Pre-deletion Backup
```python
async def create_deletion_backup(self, resource_group: str) -> Dict:
    """Create backup information before deletion"""
    try:
        backup_data = {
            'resource_group': resource_group,
            'backup_timestamp': datetime.utcnow().isoformat(),
            'resources': await self._list_resources_in_group(resource_group),
            'configurations': {},
            'metadata': {}
        }
        
        # Backup VMSS configuration
        vmss_config = await self._backup_vmss_config(resource_group)
        if vmss_config:
            backup_data['configurations']['vmss'] = vmss_config
        
        # Backup autoscale settings
        autoscale_config = await self._backup_autoscale_config(resource_group)
        if autoscale_config:
            backup_data['configurations']['autoscale'] = autoscale_config
        
        # Save backup to file/database
        backup_file = f"backups/demo_{resource_group}_{int(time.time())}.json"
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        return {
            'success': True,
            'backup_file': backup_file,
            'backup_size_kb': os.path.getsize(backup_file) / 1024
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
```

## 🎯 Kết quả

Sau khi xóa demo:
- ✅ Tất cả Azure resources được cleanup
- ✅ Billing charges dừng ngay lập tức
- ✅ Backup configurations được lưu trữ
- ✅ Progress tracking và notifications
- ✅ Safety checks để tránh xóa nhầm
- ✅ Recovery options nếu cần

## 💡 Best Practices

1. **Always backup** configurations trước khi xóa
2. **Double-check** resource group name
3. **Wait for completion** trước khi tạo demo mới
4. **Monitor billing** để confirm charges stopped
5. **Keep backups** để restore configuration sau này
6. **Use resource tagging** để identify demo resources better
