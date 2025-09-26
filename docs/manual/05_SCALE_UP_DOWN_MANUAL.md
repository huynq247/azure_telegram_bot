# Manual Azure Portal - 5. SCALE UP/DOWN VMSS

## 📋 Tổng quan
Hướng dẫn cách thực hiện scale up/down Azure VMSS bằng tay qua Azure Portal, bao gồm manual scaling và autoscale configuration.

## 📊 Nguyên lý hoạt động VMSS Scaling

### Scaling Types
1. **Scale Out/In (Horizontal)**: Thêm/bớt số lượng VM instances
2. **Scale Up/Down (Vertical)**: Thay đổi VM size (CPU, RAM, disk)
3. **Automatic Scaling**: Dựa trên metrics và rules
4. **Manual Scaling**: Thay đổi thủ công capacity

### Scaling Architecture
```
Metrics Collection → Scale Rules Evaluation → Scale Decision → Scale Action → Health Check
```

### Azure Autoscale Components
- **Autoscale Settings**: Configuration cho scaling behavior
- **Profiles**: Different scaling rules for different conditions
- **Rules**: Metric-based conditions trigger scaling
- **Notifications**: Alerts khi scaling occurs
- **History**: Log của scaling activities

### Scaling Constraints
- **Instance Limits**: Min/Max number của instances
- **Cool-down Periods**: Time between scaling operations
- **Resource Quotas**: Subscription và region limits
- **VM Size Constraints**: Available sizes in region

## 🔧 Manual Scaling Operations

### **Bước 1: Manual Scale Out/In (Horizontal)**

1. **Navigate to VMSS Scaling**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Scaling
   ```

2. **Manual Scale Configuration**:
   ```
   Current configuration:
   - Autoscale: Disabled/Enabled
   - Instance count: Current number (e.g., 2)
   - Instance limits: Min/Max if autoscale enabled
   ```

3. **Change Instance Count**:
   ```
   Option 1 - Override autoscale:
   ✅ Override the autoscale setting
   Manual instance count: [Enter desired number, e.g., 5]
   Click: Save
   
   Option 2 - Disable autoscale:
   Configure autoscale: Manual scale
   Instance count: [Enter desired number]
   Click: Save
   ```

4. **Monitor Scaling Progress**:
   ```
   Portal > VMSS > Instances
   
   Watch for:
   - New instances appearing in "Creating" state
   - Instance count increasing
   - Provisioning state changes
   - Load balancer backend pool updates
   
   Typical timeline:
   - 1-2 minutes: Instance creation starts
   - 3-5 minutes: OS installation completes
   - 5-8 minutes: Application startup (if configured)
   - 8-10 minutes: Health probe success
   ```

### **Bước 2: Manual Scale Up/Down (Vertical)**

⚠️ **Important**: VMSS không hỗ trợ trực tiếp vertical scaling. Phải recreate với new VM size.

1. **Change VMSS VM Size**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Size
   
   Current size: Standard_B1s (1 vCPU, 1 GB RAM)
   
   Available sizes:
   - Standard_B1ms: 1 vCPU, 2 GB RAM
   - Standard_B2s: 2 vCPU, 4 GB RAM  
   - Standard_D2s_v3: 2 vCPU, 8 GB RAM
   - Standard_F2s_v2: 2 vCPU, 4 GB RAM (compute optimized)
   ```

2. **Select New Size**:
   ```
   Click on desired VM size
   Review specifications:
   - vCPUs: Number of virtual CPUs
   - RAM: Memory amount
   - Temp storage: Local SSD storage
   - Max data disks: Number of attachable disks
   - Expected network bandwidth
   
   Click: Resize
   ```

3. **Update Policy Selection**:
   ```
   Upgrade policy options:
   
   Manual:
   - Instances keep old size until manually upgraded
   - You control update timing
   - Zero downtime possible với rolling updates
   
   Rolling:  
   - Automatic rolling updates
   - Configurable batch size và pause time
   - Some downtime possible
   
   Automatic:
   - All instances updated immediately
   - Fastest but highest impact
   - Significant downtime likely
   ```

4. **Monitor Resize Process**:
   ```
   Portal > VMSS > Instances
   
   Instance states during resize:
   - Updating: Instance being resized
   - Starting: New size starting up
   - Running: Resize completed successfully
   
   If manual upgrade policy:
   Select instances > Upgrade to latest model
   ```

## 🤖 Autoscale Configuration

### **Bước 3: Enable Autoscale**

1. **Create Autoscale Setting**:
   ```
   Portal > VMSS > Scaling
   
   Configure autoscale: Custom autoscale
   Autoscale setting name: demo-vmss-autoscale
   Resource group: demo-vmss-{timestamp}
   ```

2. **Default Scale Condition**:
   ```
   Scale mode: Scale based on a metric
   
   Instance limits:
   - Minimum: 1 (never scale below)
   - Maximum: 10 (never scale above)  
   - Default: 2 (target when no metrics)
   ```

### **Bước 4: Configure Scale-Out Rules**

1. **Add Scale-Out Rule**:
   ```
   Rules section > + Add a rule
   
   Scale rule configuration:
   
   Metric source: Current resource (demo-vmss)
   Metric namespace: Virtual Machine Host
   Metric name: Percentage CPU
   Dimension filters: None (applies to all instances)
   
   Time aggregation: Average
   Operator: Greater than
   Threshold: 70 (percent)
   Duration: 5 (minutes)
   
   Action:
   Operation: Increase count by
   Instance count: 2 (add 2 instances)
   Cool down: 5 (minutes)
   ```

2. **Advanced Scale-Out Options**:
   ```
   Multiple metric rule (AND logic):
   Rule 1: CPU > 70% for 5 minutes
   AND
   Rule 2: Memory > 80% for 5 minutes
   
   Scale action: Add 1 instance
   ```

3. **Network-based Scaling**:
   ```
   Metric name: Network In Total
   Operator: Greater than  
   Threshold: 1000000000 (1GB in bytes)
   Duration: 10 minutes
   
   Action: Increase count by 1
   Cool down: 10 minutes
   ```

### **Bước 5: Configure Scale-In Rules**

1. **Add Scale-In Rule**:
   ```
   + Add a rule
   
   Scale rule configuration:
   
   Metric source: Current resource (demo-vmss)
   Metric namespace: Virtual Machine Host  
   Metric name: Percentage CPU
   
   Time aggregation: Average
   Operator: Less than
   Threshold: 30 (percent)
   Duration: 10 (minutes) - longer than scale-out
   
   Action:
   Operation: Decrease count by
   Instance count: 1 (remove 1 instance at a time)
   Cool down: 10 (minutes)
   ```

2. **Safe Scale-In Configuration**:
   ```
   Scale-in policy: Default
   - Balanced across zones and fault domains
   - Delete newest instances first
   - Honor scale-in protection
   
   Alternative policies:
   - OldestVM: Remove oldest instances
   - NewestVM: Remove newest instances
   ```

### **Bước 6: Advanced Autoscale Features**

1. **Multiple Profiles**:
   ```
   + Add a scale condition
   
   Profile types:
   
   Recurring profile:
   - Weekday business hours: High capacity
   - Weekend/night: Low capacity
   - Different scaling rules per time period
   
   Fixed date profile:
   - Special events: Black Friday, product launches
   - Maintenance windows: Reduced capacity
   - Holiday periods: Custom scaling
   ```

2. **Example Business Hours Profile**:
   ```
   Profile name: Business Hours
   
   Schedule:
   - Recurrence: Repeat every week
   - Days: Monday, Tuesday, Wednesday, Thursday, Friday
   - Start time: 08:00
   - End time: 18:00
   - Time zone: (UTC-05:00) Eastern Time
   
   Instance limits:
   - Minimum: 3
   - Maximum: 15
   - Default: 5
   
   Scale rules: More aggressive (lower thresholds)
   ```

3. **Fixed Date Profile Example**:
   ```
   Profile name: Holiday Sale
   
   Schedule:
   - Start: 2024-11-29 00:00 (Black Friday)
   - End: 2024-12-02 23:59 (Cyber Monday)
   - Time zone: UTC
   
   Instance limits:
   - Minimum: 10 (always high capacity)
   - Maximum: 50 (expect high load)
   - Default: 15
   ```

### **Bước 7: Notifications và Webhooks**

1. **Email Notifications**:
   ```
   Notifications tab > + Add notification
   
   Email:
   ✅ Email subscription owners
   ✅ Email subscription contributors  
   ✅ Email subscription readers
   Additional emails: admin@company.com, ops@company.com
   ```

2. **Webhook Notifications**:
   ```
   Webhooks section > + Add webhook
   
   Service URI: https://your-webhook-endpoint.com/autoscale
   
   Webhook payload example:
   ```
   ```json
   {
     "schemaId": "Microsoft.Insights/autoscaleNotifications",
     "data": {
       "resourceName": "demo-vmss",
       "resourceGroupName": "demo-vmss-20241126",
       "resourceRegion": "East US",
       "subscriptionId": "xxx-xxx-xxx",
       "timestamp": "2024-11-26T10:00:00Z",
       "status": "Activated",
       "operation": "Scale Out",
       "context": {
         "oldCapacity": "2",
         "newCapacity": "4"
       }
     }
   }
   ```

## 📊 Monitoring Scaling Operations

### **Bước 8: View Scaling History**

1. **Autoscale Run History**:
   ```
   Portal > VMSS > Scaling
   Click on autoscale setting name > Run history
   
   History entries show:
   - Timestamp: When scaling occurred
   - Status: Succeeded/Failed/InProgress
   - Reason: Why scaling was triggered
   - Details: Metric values và thresholds
   - Old/New capacity: Instance count changes
   - Duration: Time taken for scaling
   ```

2. **Activity Log Analysis**:
   ```
   Portal > VMSS > Activity log
   
   Filter for scaling operations:
   - Microsoft.Insights/AutoscaleSettings/Scaleup/Action
   - Microsoft.Insights/AutoscaleSettings/Scaledown/Action
   - Microsoft.Compute/virtualMachineScaleSets/scale/action
   ```

3. **Metrics Analysis**:
   ```
   Portal > VMSS > Metrics
   
   Key metrics for scaling analysis:
   - Percentage CPU (trigger metric)
   - Instance Count (scaling result)
   - Network metrics (if used for scaling)
   - Custom application metrics
   
   Time correlation:
   - Compare CPU spikes with scaling events
   - Verify scaling timing meets requirements
   - Check for scaling thrashing (too frequent)
   ```

### **Bước 9: Scaling Performance Optimization**

1. **Rule Tuning**:
   ```
   Common optimizations:
   
   Thresholds:
   - Scale-out: 70% CPU (aggressive) vs 80% (conservative)
   - Scale-in: 30% CPU (aggressive) vs 20% (conservative)
   
   Duration:
   - Scale-out: 5 minutes (responsive) vs 10 minutes (stable)
   - Scale-in: 10 minutes (prevent thrashing) vs 15 minutes (very stable)
   
   Cool-down periods:
   - Scale-out: 5 minutes (fast response)
   - Scale-in: 10-15 minutes (prevent oscillation)
   ```

2. **Instance Count Strategy**:
   ```
   Scale increment sizing:
   
   Small increments (1-2 instances):
   ✅ Fine-grained control
   ✅ Cost-effective
   ❌ Slower response to large spikes
   
   Large increments (3-5 instances):
   ✅ Faster response to traffic spikes
   ❌ Higher cost
   ❌ Potential over-provisioning
   ```

3. **Multi-Metric Scaling**:
   ```
   CPU + Memory rule:
   IF (CPU > 70% AND Memory > 80%) FOR 5 minutes
   THEN Scale out by 2 instances
   
   This prevents:
   - False positives from temporary CPU spikes
   - Scaling when only one resource is constrained
   - Over-reactive scaling
   ```

## 🚨 Scaling Troubleshooting

### **Common Scaling Issues**:

1. **Scale Operations Failing**:
   ```
   Possible causes:
   - Insufficient quota in region
   - VM size not available
   - Network/subnet capacity issues
   - Resource locks preventing changes
   
   Diagnosis:
   1. Check Activity Log for detailed error messages
   2. Verify quotas: Portal > Subscriptions > Usage + quotas
   3. Try scaling to smaller increment
   4. Check for resource locks
   5. Verify VM size availability in region
   ```

2. **Autoscale Not Triggering**:
   ```
   Common issues:
   - Metrics not being collected
   - Thresholds not being reached
   - Rules configured incorrectly
   - Cool-down periods preventing scaling
   
   Troubleshooting:
   1. Check metrics are available in portal
   2. Verify rule configuration matches intent
   3. Check recent scaling history for cool-downs
   4. Test with manual threshold breach
   ```

3. **Scaling Thrashing**:
   ```
   Symptoms:
   - Frequent scale out/in cycles
   - Instance count oscillating
   - High scaling activity in run history
   
   Solutions:
   1. Increase cool-down periods
   2. Widen threshold gap (scale-out 70%, scale-in 30%)
   3. Increase duration requirements
   4. Add multiple metrics (AND logic)
   ```

4. **Slow Scaling Response**:
   ```
   Optimization strategies:
   - Reduce metric evaluation duration
   - Decrease cool-down periods (carefully)
   - Increase scale increment size
   - Pre-warm instances during predictable peaks
   - Use scheduled scaling for known patterns
   ```

## 📈 Scaling Best Practices

### **Planning và Strategy**:

1. **Capacity Planning**:
   ```
   Baseline requirements:
   - Minimum instances for availability
   - Maximum instances for cost control
   - Peak load estimations
   - Geographic distribution needs
   ```

2. **Metric Selection**:
   ```
   Primary metrics:
   - CPU utilization (most common)
   - Memory utilization (if memory-bound)
   - Network throughput (for network-intensive apps)
   - Application-specific metrics (queue length, response time)
   ```

3. **Testing Strategy**:
   ```
   Load testing scenarios:
   1. Gradual load increase (verify scale-out)
   2. Load decrease (verify scale-in)  
   3. Sudden traffic spikes (response time)
   4. Sustained high load (stability)
   5. Multiple scaling events (thrashing check)
   ```

### **Cost Optimization**:

1. **Right-sizing**:
   ```
   VM size selection:
   - Start with general-purpose sizes (B-series, D-series)
   - Monitor actual usage patterns
   - Consider specialized sizes if needed:
     * F-series: Compute-optimized
     * E-series: Memory-optimized
     * L-series: Storage-optimized
   ```

2. **Scaling Policies**:
   ```
   Conservative approach:
   - Higher scale-out thresholds (75-80% CPU)
   - Lower scale-in thresholds (20-25% CPU)
   - Longer evaluation periods
   - Smaller increment sizes
   
   Aggressive approach:
   - Lower scale-out thresholds (60-70% CPU)
   - Higher scale-in thresholds (30-40% CPU)
   - Shorter evaluation periods
   - Larger increment sizes
   ```

3. **Scheduling**:
   ```
   Use scheduled scaling for predictable patterns:
   - Business hours: Higher baseline capacity
   - Weekends: Reduced capacity
   - Maintenance windows: Minimum capacity
   - Special events: Pre-scaled capacity
   ```

## 💡 Advanced Scaling Techniques

1. **Predictive Scaling**: Use Azure ML để predict load và pre-scale
2. **Custom Metrics**: Scale based on application-specific metrics
3. **Cross-Region Scaling**: Scale across multiple Azure regions
4. **Hybrid Scaling**: Combine autoscale với manual overrides
5. **Integration**: Connect với CI/CD pipelines cho deployment scaling
