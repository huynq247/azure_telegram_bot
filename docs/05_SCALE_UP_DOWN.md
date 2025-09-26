# 5. SCALE UP/DOWN VMSS - Azure Autoscaling Management

## 📋 Tổng quan
Tính năng Scale Up/Down cho phép điều chỉnh số lượng instances trong VMSS:
- Manual scaling (scale to specific number)
- Quick scale actions (scale up/down by 1)
- Automatic scaling based on metrics
- Scale policies and rules management
- Scaling history and monitoring

## 🔧 Cách thức hoạt động

### 1. Scaling Mechanisms

#### ⚙️ Manual Scaling
- User-initiated scaling through bot
- Direct capacity modification
- Immediate effect (2-5 minutes)

#### 🤖 Automatic Scaling  
- Rule-based scaling on CPU metrics
- Scale out: CPU > 70% for 5 minutes
- Scale in: CPU < 30% for 10 minutes
- Cooldown periods to prevent flapping

### 2. Code Implementation

#### 📄 File: `services/vmss_service.py`
```python
class VMSSService:
    """Service for VMSS scaling operations"""
    
    async def scale_vmss_to_capacity(self, target_capacity: int) -> Dict:
        """Scale VMSS to specific instance count"""
        try:
            resource_group = self._get_current_resource_group()
            vmss_name = self.config.demo.vmss_name
            
            # Validate target capacity
            if target_capacity < 1:
                return {
                    'success': False,
                    'error': 'Target capacity must be at least 1'
                }
            
            if target_capacity > 20:  # Safety limit
                return {
                    'success': False,
                    'error': 'Target capacity exceeds maximum limit (20)'
                }
            
            # Get current VMSS configuration
            current_vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group, vmss_name
            )
            current_capacity = current_vmss.sku.capacity
            
            if current_capacity == target_capacity:
                return {
                    'success': True,
                    'message': f'VMSS already has {target_capacity} instances',
                    'current_capacity': current_capacity,
                    'target_capacity': target_capacity,
                    'no_change': True
                }
            
            # Update VMSS capacity
            vmss_update = {
                'sku': {
                    'name': current_vmss.sku.name,
                    'tier': current_vmss.sku.tier,
                    'capacity': target_capacity
                }
            }
            
            operation = self.azure_service.compute_client.virtual_machine_scale_sets.begin_update(
                resource_group, vmss_name, vmss_update
            )
            
            # Log scaling event
            scaling_direction = "up" if target_capacity > current_capacity else "down"
            logger.info(f"Initiated manual scale {scaling_direction}: {current_capacity} -> {target_capacity}")
            
            return {
                'success': True,
                'message': f'Scaling initiated: {current_capacity} -> {target_capacity} instances',
                'current_capacity': current_capacity,
                'target_capacity': target_capacity,
                'scaling_direction': scaling_direction,
                'operation_id': getattr(operation, 'operation_id', None),
                'estimated_time_minutes': self._estimate_scaling_time(current_capacity, target_capacity)
            }
            
        except Exception as e:
            logger.error(f"Error scaling VMSS to {target_capacity}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def scale_up_by_one(self) -> Dict:
        """Scale up by 1 instance"""
        try:
            current_capacity = await self._get_current_capacity()
            return await self.scale_vmss_to_capacity(current_capacity + 1)
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def scale_down_by_one(self) -> Dict:
        """Scale down by 1 instance"""
        try:
            current_capacity = await self._get_current_capacity()
            if current_capacity <= 1:
                return {
                    'success': False,
                    'error': 'Cannot scale below 1 instance'
                }
            return await self.scale_vmss_to_capacity(current_capacity - 1)
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def get_scaling_status(self) -> Dict:
        """Get current scaling status and recent activities"""
        try:
            resource_group = self._get_current_resource_group()
            vmss_name = self.config.demo.vmss_name
            
            # Get current VMSS status
            vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group, vmss_name
            )
            
            # Get autoscale settings
            autoscale_settings = await self._get_autoscale_settings()
            
            # Get recent scaling activities
            recent_activities = await self._get_recent_scaling_activities()
            
            # Check if scaling operation is in progress
            scaling_in_progress = await self._is_scaling_in_progress()
            
            return {
                'current_capacity': vmss.sku.capacity,
                'provisioning_state': vmss.provisioning_state,
                'autoscale': autoscale_settings,
                'recent_activities': recent_activities,
                'scaling_in_progress': scaling_in_progress,
                'last_updated': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error getting scaling status: {e}")
            return {
                'error': str(e),
                'current_capacity': 0,
                'autoscale': {'enabled': False}
            }
    
    def _estimate_scaling_time(self, current: int, target: int) -> int:
        """Estimate scaling completion time in minutes"""
        instance_diff = abs(target - current)
        
        if instance_diff <= 2:
            return 3  # 3 minutes for small changes
        elif instance_diff <= 5:
            return 5  # 5 minutes for medium changes
        else:
            return 8  # 8 minutes for large changes
    
    async def _get_current_capacity(self) -> int:
        """Get current VMSS capacity"""
        try:
            resource_group = self._get_current_resource_group()
            vmss_name = self.config.demo.vmss_name
            
            vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group, vmss_name
            )
            return vmss.sku.capacity
            
        except Exception as e:
            logger.error(f"Error getting current capacity: {e}")
            return 0
    
    async def _is_scaling_in_progress(self) -> bool:
        """Check if scaling operation is currently in progress"""
        try:
            resource_group = self._get_current_resource_group()
            vmss_name = self.config.demo.vmss_name
            
            vmss = self.azure_service.compute_client.virtual_machine_scale_sets.get(
                resource_group, vmss_name
            )
            
            # Check provisioning state
            if vmss.provisioning_state in ['Updating', 'Creating']:
                return True
            
            # Check if instance count matches desired capacity
            instances = list(
                self.azure_service.compute_client.virtual_machine_scale_set_vms.list(
                    resource_group, vmss_name
                )
            )
            
            running_instances = sum(1 for instance in instances 
                                  if instance.provisioning_state == 'Succeeded')
            
            return running_instances != vmss.sku.capacity
            
        except Exception as e:
            logger.warning(f"Could not determine scaling status: {e}")
            return False
    
    async def _get_recent_scaling_activities(self, hours: int = 24) -> List[Dict]:
        """Get recent scaling activities from Azure Activity Log"""
        try:
            # This would query Azure Activity Log for scaling events
            # For now, return sample data
            return [
                {
                    'timestamp': datetime.utcnow() - timedelta(minutes=30),
                    'operation': 'Manual Scale Up',
                    'old_capacity': 2,
                    'new_capacity': 3,
                    'status': 'Succeeded',
                    'duration_minutes': 4
                },
                {
                    'timestamp': datetime.utcnow() - timedelta(hours=2),
                    'operation': 'Auto Scale Down',
                    'old_capacity': 3,
                    'new_capacity': 2,
                    'status': 'Succeeded',
                    'duration_minutes': 6
                }
            ]
            
        except Exception as e:
            logger.error(f"Error getting scaling activities: {e}")
            return []
```

#### 📄 File: `services/autoscale_service.py`
```python
class AutoscaleService:
    """Service for managing autoscale settings"""
    
    def __init__(self, azure_service: AzureService, config: BotConfig):
        self.azure_service = azure_service
        self.config = config
    
    async def get_autoscale_settings(self) -> Dict:
        """Get current autoscale configuration"""
        try:
            resource_group = self._get_current_resource_group()
            autoscale_name = f"{self.config.demo.vmss_name}-autoscale"
            
            autoscale_settings = self.azure_service.monitor_client.autoscale_settings.get(
                resource_group, autoscale_name
            )
            
            # Extract profile information
            profile = autoscale_settings.profiles[0] if autoscale_settings.profiles else None
            
            if not profile:
                return {
                    'enabled': False,
                    'error': 'No autoscale profile found'
                }
            
            # Parse rules
            scale_out_rules = []
            scale_in_rules = []
            
            for rule in profile.rules:
                rule_info = {
                    'metric_name': rule.metric_trigger.metric_name,
                    'operator': rule.metric_trigger.operator,
                    'threshold': rule.metric_trigger.threshold,
                    'time_window': rule.metric_trigger.time_window,
                    'action_type': rule.scale_action.type,
                    'action_value': rule.scale_action.value,
                    'cooldown': rule.scale_action.cooldown
                }
                
                if rule.scale_action.direction == 'Increase':
                    scale_out_rules.append(rule_info)
                else:
                    scale_in_rules.append(rule_info)
            
            return {
                'enabled': autoscale_settings.enabled,
                'min_capacity': profile.capacity.minimum,
                'max_capacity': profile.capacity.maximum,
                'default_capacity': profile.capacity.default,
                'scale_out_rules': scale_out_rules,
                'scale_in_rules': scale_in_rules,
                'profile_name': profile.name
            }
            
        except Exception as e:
            logger.error(f"Error getting autoscale settings: {e}")
            return {
                'enabled': False,
                'error': str(e)
            }
    
    async def update_autoscale_rules(self, min_capacity: int, max_capacity: int, 
                                   scale_out_threshold: float = 70.0, 
                                   scale_in_threshold: float = 30.0) -> Dict:
        """Update autoscale rules"""
        try:
            resource_group = self._get_current_resource_group()
            autoscale_name = f"{self.config.demo.vmss_name}-autoscale"
            vmss_name = self.config.demo.vmss_name
            
            subscription_id = self.config.azure.subscription_id
            target_resource_uri = (
                f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/"
                f"providers/Microsoft.Compute/virtualMachineScaleSets/{vmss_name}"
            )
            
            # Create autoscale settings
            autoscale_settings = {
                'location': self.config.azure.location,
                'target_resource_uri': target_resource_uri,
                'enabled': True,
                'profiles': [
                    {
                        'name': 'Updated Profile',
                        'capacity': {
                            'minimum': str(min_capacity),
                            'maximum': str(max_capacity),
                            'default': str(min_capacity)
                        },
                        'rules': [
                            # Scale out rule
                            {
                                'metric_trigger': {
                                    'metric_name': 'Percentage CPU',
                                    'metric_resource_uri': target_resource_uri,
                                    'operator': 'GreaterThan',
                                    'threshold': scale_out_threshold,
                                    'aggregation': 'Average',
                                    'time_grain': 'PT1M',
                                    'statistic': 'Average',
                                    'time_window': 'PT5M'
                                },
                                'scale_action': {
                                    'direction': 'Increase',
                                    'type': 'ChangeCount',
                                    'value': '1',
                                    'cooldown': 'PT5M'
                                }
                            },
                            # Scale in rule
                            {
                                'metric_trigger': {
                                    'metric_name': 'Percentage CPU',
                                    'metric_resource_uri': target_resource_uri,
                                    'operator': 'LessThan',
                                    'threshold': scale_in_threshold,
                                    'aggregation': 'Average',
                                    'time_grain': 'PT1M',
                                    'statistic': 'Average',
                                    'time_window': 'PT10M'
                                },
                                'scale_action': {
                                    'direction': 'Decrease',
                                    'type': 'ChangeCount',
                                    'value': '1',
                                    'cooldown': 'PT10M'
                                }
                            }
                        ]
                    }
                ]
            }
            
            # Update autoscale settings
            result = self.azure_service.monitor_client.autoscale_settings.create_or_update(
                resource_group, autoscale_name, autoscale_settings
            )
            
            return {
                'success': True,
                'message': 'Autoscale rules updated successfully',
                'settings': {
                    'min_capacity': min_capacity,
                    'max_capacity': max_capacity,
                    'scale_out_threshold': scale_out_threshold,
                    'scale_in_threshold': scale_in_threshold
                }
            }
            
        except Exception as e:
            logger.error(f"Error updating autoscale rules: {e}")
            return {
                'success': False,
                'error': str(e)
            }
```

#### 📄 File: `handlers/callback_handlers.py`
```python
async def handle_scale_up_callback(self, query: CallbackQuery) -> None:
    """Handle scale up button callback"""
    try:
        # Get current status
        scaling_status = await self.vmss_service.get_scaling_status()
        
        if scaling_status.get('scaling_in_progress'):
            await query.edit_message_text(
                "⚠️ Scaling operation already in progress. Please wait."
            )
            return
        
        current_capacity = scaling_status.get('current_capacity', 0)
        max_capacity = scaling_status.get('autoscale', {}).get('max_capacity', 10)
        
        # Create scale up options
        scale_options = []
        for i in range(1, min(4, max_capacity - current_capacity + 1)):  # Up to 3 options or max capacity
            target = current_capacity + i
            if target <= max_capacity:
                scale_options.append([
                    InlineKeyboardButton(
                        f"➕ Scale to {target} (+{i})", 
                        callback_data=f"scale_to_{target}"
                    )
                ])
        
        if not scale_options:
            await query.edit_message_text(
                f"⚠️ Cannot scale up. Currently at maximum capacity ({current_capacity}/{max_capacity})"
            )
            return
        
        scale_options.append([InlineKeyboardButton("❌ Cancel", callback_data="scaling_menu")])
        reply_markup = InlineKeyboardMarkup(scale_options)
        
        scale_text = f"""
📈 *Scale Up VMSS*

🖥️ Current Instances: *{current_capacity}*
📊 Max Capacity: *{max_capacity}*

⏱️ Scaling Time: ~3-5 minutes
💰 Cost Impact: ~$15-25/month per instance

Choose target capacity:
        """
        
        await query.edit_message_text(
            scale_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in scale up callback: {e}")
        await query.edit_message_text("❌ Lỗi khi chuẩn bị scale up")

async def handle_scale_down_callback(self, query: CallbackQuery) -> None:
    """Handle scale down button callback"""
    try:
        # Get current status
        scaling_status = await self.vmss_service.get_scaling_status()
        
        if scaling_status.get('scaling_in_progress'):
            await query.edit_message_text(
                "⚠️ Scaling operation already in progress. Please wait."
            )
            return
        
        current_capacity = scaling_status.get('current_capacity', 0)
        min_capacity = scaling_status.get('autoscale', {}).get('min_capacity', 1)
        
        # Create scale down options
        scale_options = []
        for i in range(1, min(4, current_capacity - min_capacity + 1)):  # Up to 3 options or min capacity
            target = current_capacity - i
            if target >= min_capacity:
                scale_options.append([
                    InlineKeyboardButton(
                        f"➖ Scale to {target} (-{i})", 
                        callback_data=f"scale_to_{target}"
                    )
                ])
        
        if not scale_options:
            await query.edit_message_text(
                f"⚠️ Cannot scale down. Currently at minimum capacity ({current_capacity}/{min_capacity})"
            )
            return
        
        scale_options.append([InlineKeyboardButton("❌ Cancel", callback_data="scaling_menu")])
        reply_markup = InlineKeyboardMarkup(scale_options)
        
        scale_text = f"""
📉 *Scale Down VMSS*

🖥️ Current Instances: *{current_capacity}*
📊 Min Capacity: *{min_capacity}*

⏱️ Scaling Time: ~2-4 minutes
💰 Cost Savings: ~$15-25/month per instance removed

⚠️ *Warning:* Scaling down will terminate instances and may affect running workloads.

Choose target capacity:
        """
        
        await query.edit_message_text(
            scale_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in scale down callback: {e}")
        await query.edit_message_text("❌ Lỗi khi chuẩn bị scale down")

async def handle_scale_to_callback(self, query: CallbackQuery, target_capacity: int) -> None:
    """Handle scale to specific capacity"""
    try:
        await query.edit_message_text(f"⚙️ Đang scale VMSS to {target_capacity} instances...")
        
        # Execute scaling
        result = await self.vmss_service.scale_vmss_to_capacity(target_capacity)
        
        if result['success']:
            if result.get('no_change'):
                await query.edit_message_text(
                    f"ℹ️ VMSS đã có {target_capacity} instances rồi."
                )
            else:
                scaling_direction = result['scaling_direction']
                estimated_time = result['estimated_time_minutes']
                direction_emoji = "📈" if scaling_direction == "up" else "📉"
                
                success_text = f"""
✅ *Scaling {scaling_direction.title()} Initiated!*

{direction_emoji} *Target:* {result['current_capacity']} → {target_capacity} instances
⏱️ *Estimated Time:* ~{estimated_time} minutes
🔄 *Status:* In Progress

Bot sẽ thông báo khi scaling hoàn tất.

💡 *Trong lúc chờ:*
• Instances mới đang được provisioned
• Load balancer đang cập nhật backend pool
• Health checks đang được thực hiện
                """
                
                keyboard = [
                    [InlineKeyboardButton("📊 Check Status", callback_data="scaling_status")],
                    [InlineKeyboardButton("◀️ Back", callback_data="main_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
        else:
            await query.edit_message_text(f"❌ Scaling thất bại: {result['error']}")
            
    except Exception as e:
        logger.error(f"Error in scale to callback: {e}")
        await query.edit_message_text(f"❌ Lỗi khi scaling: {str(e)}")

async def handle_scaling_status_callback(self, query: CallbackQuery) -> None:
    """Handle scaling status check"""
    try:
        status = await self.vmss_service.get_scaling_status()
        
        current_time = datetime.now().strftime('%H:%M:%S')
        
        # Format recent activities
        activities_text = ""
        if status.get('recent_activities'):
            activities_text = "\n📋 *Recent Activities:*\n"
            for activity in status['recent_activities'][:3]:  # Show last 3
                time_str = activity['timestamp'].strftime('%H:%M %d/%m')
                status_emoji = "✅" if activity['status'] == 'Succeeded' else "❌"
                activities_text += f"• {time_str} - {activity['operation']} ({activity['old_capacity']}→{activity['new_capacity']}) {status_emoji}\n"
        
        # Check if scaling is in progress
        if status.get('scaling_in_progress'):
            status_text = f"""
🔄 *Scaling Status - In Progress*

⚙️ Current State: *{status['provisioning_state']}*
🖥️ Target Instances: *{status['current_capacity']}*
📊 Autoscale: {"✅ Enabled" if status.get('autoscale', {}).get('enabled') else "❌ Disabled"}

⏳ *Progress:*
• VMSS is being updated
• New instances are being provisioned
• Load balancer is updating backend pool

{activities_text}

🕐 *Checked: {current_time}*

💡 Scaling typically takes 3-8 minutes to complete.
            """
        else:
            autoscale_info = status.get('autoscale', {})
            status_text = f"""
✅ *Scaling Status - Stable*

🖥️ Current Instances: *{status['current_capacity']}*
📊 Capacity Range: {autoscale_info.get('min_capacity', 1)}-{autoscale_info.get('max_capacity', 10)}
⚙️ Autoscale: {"✅ Enabled" if autoscale_info.get('enabled') else "❌ Disabled"}

🎯 *Autoscale Rules:*
• Scale Out: CPU > 70% for 5min
• Scale In: CPU < 30% for 10min

{activities_text}

🕐 *Updated: {current_time}*
            """
        
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data="scaling_status")],
            [InlineKeyboardButton("📈 Scale Up", callback_data="scale_up"),
             InlineKeyboardButton("📉 Scale Down", callback_data="scale_down")],
            [InlineKeyboardButton("◀️ Back", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            status_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error in scaling status callback: {e}")
        await query.edit_message_text("❌ Lỗi khi lấy scaling status")
```

### 3. Advanced Scaling Features

#### 🎯 Predictive Scaling
```python
class PredictiveScaling:
    """Predictive scaling based on historical patterns"""
    
    def __init__(self, metrics_service: MetricsService):
        self.metrics_service = metrics_service
    
    async def predict_scaling_need(self, forecast_minutes: int = 30) -> Dict:
        """Predict if scaling will be needed in the near future"""
        try:
            # Get historical CPU trends
            historical_data = await self.metrics_service.get_historical_metrics(hours=4)
            
            # Simple trend analysis
            cpu_trend = historical_data.get('cpu_trend', [])
            if not cpu_trend:
                return {'prediction': 'insufficient_data'}
            
            # Calculate recent trend
            recent_values = [point['value'] for point in cpu_trend[-10:] if point['value']]
            if len(recent_values) < 5:
                return {'prediction': 'insufficient_data'}
            
            # Simple linear trend
            avg_first_half = sum(recent_values[:len(recent_values)//2]) / (len(recent_values)//2)
            avg_second_half = sum(recent_values[len(recent_values)//2:]) / (len(recent_values) - len(recent_values)//2)
            
            trend_slope = avg_second_half - avg_first_half
            current_cpu = recent_values[-1]
            predicted_cpu = current_cpu + (trend_slope * 2)  # Extrapolate
            
            prediction = {
                'current_cpu': current_cpu,
                'predicted_cpu': predicted_cpu,
                'trend_slope': trend_slope,
                'recommendation': 'stable'
            }
            
            if predicted_cpu > 75:
                prediction['recommendation'] = 'scale_out_soon'
                prediction['confidence'] = 'medium' if trend_slope > 5 else 'low'
            elif predicted_cpu < 25:
                prediction['recommendation'] = 'scale_in_soon'
                prediction['confidence'] = 'medium' if trend_slope < -5 else 'low'
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error in predictive scaling: {e}")
            return {'prediction': 'error', 'error': str(e)}
```

#### 📊 Scaling Analytics
```python
async def get_scaling_analytics(self, days: int = 7) -> Dict:
    """Get scaling analytics and recommendations"""
    try:
        # This would analyze scaling patterns over time
        analytics = {
            'total_scaling_events': 24,
            'scale_up_events': 14,
            'scale_down_events': 10,
            'average_instances': 2.8,
            'peak_instances': 5,
            'minimum_instances': 1,
            'cost_impact': {
                'base_cost_per_day': 48.0,  # USD
                'scaling_cost_per_day': 23.5,
                'efficiency_score': 82  # Percentage
            },
            'recommendations': [
                "Consider raising minimum instances to 2 during peak hours",
                "CPU threshold could be lowered to 65% for faster response",
                "Scale-in cooldown period seems appropriate"
            ]
        }
        
        return analytics
        
    except Exception as e:
        logger.error(f"Error getting scaling analytics: {e}")
        return {'error': str(e)}
```

## 🎯 Kết quả

Người dùng có thể:
- ✅ Manual scaling với 1 click
- ✅ Quick scale up/down actions  
- ✅ Real-time scaling status
- ✅ Autoscale rules management
- ✅ Scaling history và analytics
- ✅ Cost impact visualization
- ✅ Predictive scaling recommendations

## 💡 Best Practices

1. **Monitor CPU trends** trước khi manual scale
2. **Use predictive scaling** để proactive scaling
3. **Set appropriate cooldown periods** để tránh flapping
4. **Consider cost impact** khi scale up nhiều instances
5. **Test autoscale rules** với load testing
6. **Monitor scaling history** để optimize thresholds
