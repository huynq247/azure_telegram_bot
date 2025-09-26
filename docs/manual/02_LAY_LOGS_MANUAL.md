# Manual Azure Portal - 2. LẤY LOGS HOẠT ĐỘNG

## 📋 Tổng quan
Hướng dẫn cách lấy và phân tích logs của Azure VMSS infrastructure bằng tay qua Azure Portal thay vì sử dụng automation bot.

## 🔍 Nguyên lý hoạt động Azure Logging

### Azure Monitor Architecture
- **Activity Log**: Ghi lại tất cả operations ở subscription/resource level
- **Resource Logs**: Logs cụ thể từ từng Azure service
- **Metrics**: Numerical data points về performance
- **Log Analytics Workspace**: Central repository cho logs
- **Application Insights**: Application-level telemetry

### Log Data Flow
```
Azure Resources → Diagnostic Settings → Log Analytics → Queries/Alerts
```

### Log Categories
1. **Administrative Logs**: CRUD operations trên resources
2. **Security Logs**: Authentication, authorization events  
3. **Service Health**: Azure platform issues
4. **Alert Logs**: Fired alerts và notifications
5. **Autoscale Logs**: Scaling decisions và actions
6. **Resource Health**: Health status changes

## 🔧 Thao tác Manual trên Azure Portal

### **Bước 1: Xem Activity Log của Subscription**

1. **Navigate to Activity Log**:
   ```
   Portal > Monitor > Activity log
   ```

2. **Filter by Resource Group**:
   ```
   Time range: Last 24 hours
   Resource group: demo-vmss-{timestamp}
   Resource type: All
   Operation: All
   Status: All
   ```

3. **Common Operations to Look For**:
   ```
   ✅ Create or Update Virtual Machine Scale Set
   ✅ Create Load Balancer
   ✅ Create Public IP Address
   ✅ Create Virtual Network
   ✅ Microsoft.Insights/autoscalesettings/write
   ✅ Microsoft.Compute/virtualMachineScaleSets/scale/action
   ```

4. **View Operation Details**:
   ```
   Click on any operation → JSON tab
   
   Key fields:
   - operationName: What action was performed
   - resourceId: Which resource was affected
   - status: Succeeded/Failed/Started
   - submissionTimestamp: When operation was initiated
   - caller: Who/what initiated the operation
   ```

### **Bước 2: Xem Resource-Specific Logs**

#### **A. VMSS Activity Logs**

1. **Navigate to VMSS**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   ```

2. **View Activity Log**:
   ```
   Left menu > Activity log
   
   Recent operations:
   - Scale operations (manual/auto)
   - Configuration changes
   - Health state changes
   - Instance lifecycle events
   ```

3. **Key Operations to Monitor**:
   ```
   - Microsoft.Compute/virtualMachineScaleSets/write
   - Microsoft.Compute/virtualMachineScaleSets/scale/action
   - Microsoft.Compute/virtualMachineScaleSets/manualUpgrade/action
   - Microsoft.Compute/virtualMachineScaleSets/virtualmachines/write
   ```

#### **B. Load Balancer Logs**

1. **Navigate to Load Balancer**:
   ```
   Portal > Load balancers > demo-vmss-lb
   ```

2. **View Activity Log**:
   ```
   Left menu > Activity log
   
   Focus on:
   - Backend pool membership changes
   - Health probe configuration updates
   - Load balancing rule modifications
   ```

#### **C. Autoscale Logs**

1. **Navigate to VMSS**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   ```

2. **View Autoscale History**:
   ```
   Left menu > Scaling
   Click on: Autoscale setting name (demo-vmss-autoscale)
   
   Tabs available:
   - Run history: Past scaling actions
   - Notify: Notification settings
   - Webhook: Webhook configurations
   ```

3. **Run History Details**:
   ```
   Each entry shows:
   - Timestamp: When scaling occurred
   - Status: Successful/Failed/InProgress
   - Old Capacity: Previous instance count
   - New Capacity: New instance count
   - Reason: Why scaling was triggered
   - Duration: How long scaling took
   ```

### **Bước 3: Tạo Log Analytics Workspace (cho Advanced Logging)**

1. **Create Log Analytics Workspace**:
   ```
   Portal > Log Analytics workspaces > + Create
   
   Settings:
   - Resource group: demo-vmss-{timestamp}
   - Name: demo-vmss-logs
   - Region: East US
   - Pricing tier: Pay-as-you-go
   ```

2. **Configure Diagnostic Settings cho VMSS**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Diagnostic settings > + Add diagnostic setting
   
   Name: vmss-diagnostics
   
   Logs categories:
   ✅ AutoscaleEvaluations
   ✅ AutoscaleScaleActions
   ✅ VMSSInstanceView
   
   Destination:
   ✅ Send to Log Analytics workspace
   Workspace: demo-vmss-logs
   ```

3. **Configure Diagnostic Settings cho Load Balancer**:
   ```
   Portal > Load balancers > demo-vmss-lb
   Left menu > Diagnostic settings > + Add diagnostic setting
   
   Name: lb-diagnostics
   
   Logs:
   ✅ LoadBalancerAlertEvent
   ✅ LoadBalancerProbeHealthStatus
   
   Metrics:
   ✅ AllMetrics
   
   Destination:
   ✅ Send to Log Analytics workspace
   Workspace: demo-vmss-logs
   ```

### **Bước 4: Query Logs trong Log Analytics**

1. **Open Log Analytics**:
   ```
   Portal > Log Analytics workspaces > demo-vmss-logs
   Left menu > Logs
   ```

2. **Query Autoscale Events**:
   ```kusto
   // Autoscale evaluation logs
   AutoscaleEvaluationsLog
   | where TimeGenerated > ago(24h)
   | where ResourceId contains "demo-vmss"
   | project TimeGenerated, CorrelationId, ProfileName, EvaluationResult, MetricData
   | order by TimeGenerated desc
   ```

3. **Query Scale Actions**:
   ```kusto
   // Scale actions performed
   AutoscaleScaleActionsLog  
   | where TimeGenerated > ago(24h)
   | where ResourceId contains "demo-vmss"
   | project TimeGenerated, CorrelationId, ScaleDirection, NewCapacity, LastCapacity, Reason
   | order by TimeGenerated desc
   ```

4. **Query Load Balancer Health**:
   ```kusto
   // Load balancer probe health
   AzureDiagnostics
   | where ResourceProvider == "MICROSOFT.NETWORK"
   | where Category == "LoadBalancerProbeHealthStatus"
   | where ResourceId contains "demo-vmss-lb"
   | project TimeGenerated, BackendIPAddress, BackendPort, InstanceName, ProbeResult_s
   | order by TimeGenerated desc
   ```

5. **Query Resource Operations**:
   ```kusto
   // All operations on demo resources
   AzureActivity
   | where TimeGenerated > ago(24h) 
   | where ResourceGroup == "demo-vmss-{timestamp}"
   | project TimeGenerated, OperationName, ActivityStatus, Caller, ResourceId
   | order by TimeGenerated desc
   ```

### **Bước 5: Set Up Alerts và Notifications**

1. **Create Alert Rule cho Failed Scaling**:
   ```
   Portal > Monitor > Alerts > + New alert rule
   
   Scope: demo-vmss
   Condition: Custom log search
   
   Search query:
   AutoscaleScaleActionsLog
   | where ResourceId contains "demo-vmss"
   | where OperationStatus == "Failed"
   
   Alert logic:
   - Based on: Number of results
   - Operator: Greater than  
   - Threshold: 0
   - Evaluation frequency: 5 minutes
   - Period: 15 minutes
   ```

2. **Create Action Group**:
   ```
   Actions tab > + Add action group
   
   Name: vmss-alerts
   Short name: vmss-alerts
   
   Actions:
   - Type: Email/SMS/Push/Voice
   - Name: Admin Alert
   - Email: your-email@domain.com
   ```

3. **Alert Details**:
   ```
   Alert rule name: VMSS Scaling Failed
   Description: Alert when VMSS autoscaling fails
   Severity: 2 - Warning
   Enable upon creation: Yes
   ```

### **Bước 6: Monitor Real-time với Metrics**

1. **VMSS Metrics**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Metrics
   
   Add metrics:
   - Percentage CPU
   - Network In Total
   - Network Out Total  
   - OS Disk Read Bytes/Sec
   - OS Disk Write Bytes/Sec
   ```

2. **Load Balancer Metrics**:
   ```
   Portal > Load balancers > demo-vmss-lb
   Left menu > Metrics
   
   Add metrics:
   - Data Path Availability
   - Health Probe Status
   - Byte Count
   - Packet Count
   - SNAT Connection Count
   ```

3. **Create Custom Dashboard**:
   ```
   Portal > Dashboard > + New dashboard
   
   Add tiles:
   - VMSS CPU utilization chart
   - VMSS instance count chart
   - Load balancer health probe status
   - Recent activity log
   - Autoscale run history
   ```

## 📊 Log Analysis Examples

### **1. Analyzing Scaling Patterns**

```kusto
// Scaling events over time
AutoscaleScaleActionsLog
| where TimeGenerated > ago(7d)
| where ResourceId contains "demo-vmss"
| summarize ScaleEvents = count() by bin(TimeGenerated, 1h), ScaleDirection
| render timechart
```

### **2. Performance Before Scaling**

```kusto
// CPU metrics before scale events
let scaleEvents = AutoscaleScaleActionsLog
    | where TimeGenerated > ago(24h)
    | where ResourceId contains "demo-vmss";
AzureMetrics
| where ResourceId contains "demo-vmss"
| where MetricName == "Percentage CPU"
| where TimeGenerated > ago(24h)
| join kind=inner (scaleEvents) on $left.TimeGenerated == $right.TimeGenerated
| project TimeGenerated, Average, ScaleDirection, NewCapacity
```

### **3. Health Check Failures**

```kusto
// Load balancer health probe failures
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.NETWORK"
| where Category == "LoadBalancerProbeHealthStatus"  
| where ProbeResult_s == "Down"
| summarize FailureCount = count() by BackendIPAddress, bin(TimeGenerated, 15m)
| render timechart
```

## 🚨 Common Log Patterns to Watch

### **Successful Autoscale**:
```json
{
  "operationName": "Microsoft.Insights/AutoscaleSettings/Scaleup/Action",
  "status": "Succeeded", 
  "subStatus": "Created",
  "resourceId": "/subscriptions/.../demo-vmss",
  "properties": {
    "oldCapacity": "2",
    "newCapacity": "3", 
    "activeAutoscaleProfile": "default",
    "targetResourceId": "/subscriptions/.../demo-vmss"
  }
}
```

### **Failed Scaling Operation**:
```json
{
  "operationName": "Microsoft.Compute/virtualMachineScaleSets/scale/action",
  "status": "Failed",
  "subStatus": "Conflict", 
  "resourceId": "/subscriptions/.../demo-vmss",
  "properties": {
    "statusMessage": "The request failed due to conflict with a concurrent request",
    "targetCapacity": "5"
  }
}
```

### **Health Probe Failure**:
```json
{
  "category": "LoadBalancerProbeHealthStatus",
  "resourceId": "/subscriptions/.../demo-vmss-lb", 
  "properties": {
    "backendIPAddress": "10.0.0.4",
    "backendPort": "80",
    "probeResult": "Down",
    "probeResultReason": "ProbeTimeout"
  }
}
```

## ⏱️ Log Retention và Storage

### **Default Retention Periods**:
```
- Activity Log: 90 days (free)
- Resource Logs: Depends on destination
- Log Analytics: 30 days (default), configurable up to 730 days
- Metrics: 93 days
```

### **Cost Optimization**:
```
1. Set appropriate retention periods
2. Use log sampling for high-volume logs
3. Archive old logs to cheaper storage
4. Configure data export to Storage Account
```

## 🔧 Troubleshooting Log Issues

### **No Logs Appearing**:
```
Check:
1. Diagnostic settings are configured
2. Correct permissions (Reader role minimum)
3. Resource is generating activities
4. Time range is appropriate
5. Filters are not too restrictive
```

### **Missing Autoscale Logs**:
```
Verify:
1. Autoscale is enabled and configured
2. Metrics are being collected
3. Thresholds are being hit
4. Diagnostic settings include autoscale categories
```

### **Incomplete Activity Log**:
```
Considerations:
1. Activity log has 90-day retention
2. Some operations may be delayed
3. Bulk operations might be summarized
4. Check subscription-level logs too
```

## 💡 Best Practices

1. **Enable diagnostic settings** immediately after resource creation
2. **Use consistent time ranges** when correlating logs
3. **Create saved queries** for common log analysis patterns
4. **Set up proactive alerts** instead of reactive monitoring
5. **Regular log reviews** to identify optimization opportunities
6. **Document log analysis procedures** for team knowledge sharing
