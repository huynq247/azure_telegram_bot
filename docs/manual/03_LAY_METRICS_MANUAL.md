# Manual Azure Portal - 3. LẤY METRICS

## 📋 Tổng quan  
Hướng dẫn cách xem, phân tích và sử dụng metrics của Azure VMSS infrastructure bằng tay qua Azure Portal thay vì automation bot.

## 📊 Nguyên lý hoạt động Azure Metrics

### Azure Monitor Metrics Architecture
- **Platform Metrics**: Tự động thu thập từ Azure resources (CPU, Memory, Network)
- **Guest OS Metrics**: Thu thập từ OS bên trong VM (requires diagnostic extension)
- **Application Metrics**: Custom metrics từ applications (Application Insights)
- **Custom Metrics**: User-defined metrics via API/SDK

### Metrics Data Pipeline
```
Azure Resources → Metrics Store → Azure Monitor → Portal/API/Alerts
```

### Metrics Aggregation
- **Time Grain**: Interval thu thập (1m, 5m, 15m, 1h, 6h, 12h, 1d)
- **Aggregation Types**: Average, Maximum, Minimum, Total, Count
- **Retention**: 93 days cho platform metrics

### Key Metric Categories
1. **Compute Metrics**: CPU, Memory, Disk I/O
2. **Network Metrics**: Bandwidth, Packets, Connections  
3. **Storage Metrics**: IOPS, Throughput, Latency
4. **Application Metrics**: Response time, Request rate, Errors
5. **Autoscale Metrics**: Scale actions, Evaluations

## 🔧 Thao tác Manual trên Azure Portal

### **Bước 1: Xem VMSS Platform Metrics**

1. **Navigate to VMSS Metrics**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Metrics
   ```

2. **Add Basic Compute Metrics**:
   ```
   + Add metric:
   
   Metric 1:
   - Metric Namespace: Virtual Machine Host
   - Metric: Percentage CPU
   - Aggregation: Average
   - Split by: Instance (to see per-VM data)
   
   Metric 2:
   - Metric Namespace: Virtual Machine Host  
   - Metric: Available Memory Bytes
   - Aggregation: Average
   - Split by: Instance
   
   Metric 3:
   - Metric Namespace: Virtual Machine Host
   - Metric: OS Disk Read Bytes/sec
   - Aggregation: Average
   ```

3. **Configure Time Range**:
   ```
   Time range options:
   - Last 30 minutes (real-time monitoring)
   - Last 4 hours (recent trends)
   - Last 24 hours (daily patterns)
   - Last 7 days (weekly patterns)
   - Custom range
   
   Granularity:
   - 1 minute (for detailed analysis)
   - 5 minutes (balanced view)
   - 1 hour (long-term trends)
   ```

4. **Chart Customization**:
   ```
   Chart options:
   - Line chart (trends over time)
   - Area chart (volume visualization)
   - Bar chart (comparisons)
   - Scatter chart (correlations)
   
   Chart settings:
   - Y-axis: Auto/Custom range
   - Legend: Show/Hide instance names
   - Colors: Auto/Custom
   ```

### **Bước 2: Xem Load Balancer Metrics**

1. **Navigate to Load Balancer**:
   ```
   Portal > Load balancers > demo-vmss-lb
   Left menu > Metrics
   ```

2. **Add Load Balancer Metrics**:
   ```
   Key metrics to monitor:
   
   Availability Metrics:
   - Data Path Availability (should be close to 100%)
   - Health Probe Status (healthy vs unhealthy backends)
   
   Traffic Metrics:
   - Byte Count (inbound/outbound traffic)
   - Packet Count (packet rate)
   - SYN Count (new connections)
   
   Connection Metrics:
   - SNAT Connection Count (outbound connections)
   - SNAT Port Usage (SNAT exhaustion risk)
   ```

3. **Health Probe Analysis**:
   ```
   Metric: Health Probe Status
   Dimensions:
   - BackendIPAddress: Individual instance health
   - BackendPort: Service port health (80, 443)
   - ProtocolType: HTTP/TCP probe health
   
   Healthy values: > 0 (up), 0 (down)
   ```

### **Bước 3: Xem Network Metrics**

1. **VMSS Network Metrics**:
   ```
   Portal > Virtual machine scale sets > demo-vmss > Metrics
   
   Network Metrics:
   - Network In Total (bytes received)
   - Network Out Total (bytes sent)  
   - Network In (bytes/sec rate)
   - Network Out (bytes/sec rate)
   - Inbound Flows (active connections)
   - Outbound Flows (outbound connections)
   ```

2. **Per-Instance Network Analysis**:
   ```
   Split by: Instance
   
   This shows:
   - Which instances handle more traffic
   - Network load distribution
   - Potential bottlenecks
   - Connection patterns
   ```

### **Bước 4: Enable Guest OS Metrics (Advanced)**

1. **Install Diagnostic Extension**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Extensions and applications > + Add
   
   Extension: Azure Diagnostics (Windows) / LinuxDiagnostic (Linux)
   
   Configuration:
   - Performance counters: CPU, Memory, Disk, Network
   - Storage account: For metric storage
   - Sampling rate: 60 seconds (default)
   ```

2. **Configure Diagnostic Settings**:
   ```
   Settings to enable:
   
   Performance Counters (Linux):
   - Processor(*)\\% Processor Time
   - Memory(*)\\% Used Memory  
   - Logical Disk(*)\\% Used Space
   - Network Interface(*)\\Bytes Received/sec
   - Network Interface(*)\\Bytes Sent/sec
   
   Collection frequency: 60 seconds
   ```

3. **View Guest OS Metrics**:
   ```
   Portal > VMSS > Metrics
   Metric Namespace: Guest (classic) or azure.vm.linux.guestmetrics
   
   Available metrics:
   - Memory\\PercentUsedMemory
   - Processor\\PercentProcessorTime  
   - LogicalDisk\\PercentUsedSpace
   - NetworkInterface\\BytesTransmitted
   ```

### **Bước 5: Create Custom Dashboards**

1. **Create New Dashboard**:
   ```
   Portal > Dashboard > + New dashboard
   Name: "VMSS Monitoring Dashboard"
   ```

2. **Add VMSS Metrics Tiles**:
   ```
   + Add tile > Metrics chart
   
   Tile 1: VMSS CPU Utilization
   - Resource: demo-vmss
   - Metric: Percentage CPU
   - Time range: Last 4 hours
   - Chart type: Line chart
   - Split by: Instance
   
   Tile 2: Instance Count Over Time  
   - Resource: demo-vmss
   - Metric: Instance Count (if available) or use Activity Log
   - Time range: Last 24 hours
   
   Tile 3: Load Balancer Health
   - Resource: demo-vmss-lb
   - Metric: Health Probe Status
   - Split by: BackendIPAddress
   
   Tile 4: Network Traffic
   - Resource: demo-vmss
   - Metric: Network In Total, Network Out Total
   - Time range: Last 4 hours
   ```

3. **Add Autoscale Information**:
   ```
   + Add tile > Markdown
   
   Content:
   ## Autoscale Configuration
   - **Scale Out**: CPU > 70% for 5 minutes
   - **Scale In**: CPU < 30% for 10 minutes  
   - **Min Instances**: 1
   - **Max Instances**: 10
   - **Current Policy**: Auto
   ```

### **Bước 6: Set Up Metric Alerts**

1. **CPU Usage Alert**:
   ```
   Portal > Monitor > Alerts > + New alert rule
   
   Scope: demo-vmss
   
   Condition:
   - Signal: Percentage CPU
   - Threshold: Static
   - Operator: Greater than
   - Aggregation type: Average
   - Threshold value: 80
   - Unit: Percent
   - Granularity: 5 minutes
   - Frequency: 1 minute
   ```

2. **Low Memory Alert** (if guest metrics enabled):
   ```
   Condition:
   - Signal: Available Memory Bytes
   - Operator: Less than  
   - Threshold: 1GB (1073741824 bytes)
   - Aggregation: Average
   - Period: 15 minutes
   ```

3. **Load Balancer Health Alert**:
   ```
   Scope: demo-vmss-lb
   
   Condition:
   - Signal: Health Probe Status
   - Operator: Less than
   - Threshold: 1 (indicates all backends down)
   - Aggregation: Average
   - Period: 5 minutes
   ```

### **Bước 7: Analyze Metrics Data**

1. **Performance Analysis**:
   ```
   Key questions to investigate:
   
   CPU Patterns:
   - What are peak usage hours?
   - Are there regular spikes?
   - Is CPU consistently high/low?
   - How does CPU correlate with scaling events?
   
   Memory Trends:
   - Is memory usage growing over time?
   - Are there memory leaks?
   - How much memory headroom exists?
   
   Network Behavior:
   - Is network bandwidth sufficient?
   - Are there traffic spikes?
   - How balanced is load across instances?
   ```

2. **Autoscale Effectiveness**:
   ```
   Analysis steps:
   
   1. Compare CPU metrics with scale events
   2. Check if scaling happens at right thresholds
   3. Verify scale timing (not too frequent/slow)
   4. Assess if capacity matches load
   
   Good indicators:
   - CPU stays within 30-70% range
   - Scaling events are not too frequent
   - Application performance is stable
   - Cost is optimized
   ```

3. **Cost Optimization Analysis**:
   ```
   Metrics to review:
   
   Utilization Metrics:
   - Average CPU < 50% = potential for smaller VMs
   - Memory usage < 50% = consider memory-optimized sizes
   - Low network usage = standard networking sufficient
   
   Scaling Patterns:
   - Frequent scale-up/down = adjust thresholds
   - Long periods at min instances = reduce min count
   - Never hitting max = reduce max count
   ```

## 📈 Advanced Metrics Analysis

### **Using Metrics Explorer Advanced Features**

1. **Filters và Splitting**:
   ```
   Filters example:
   - Instance: Specific VM instance
   - Location: Specific Azure region
   - Resource: Specific resource within VMSS
   
   Splitting example:
   - Split by Instance: See per-VM metrics
   - Split by Disk: See per-disk performance
   - Split by Network Interface: See per-NIC traffic
   ```

2. **Multiple Resource Comparison**:
   ```
   + Add resource to compare:
   - demo-vmss (current VMSS)  
   - demo-vmss-staging (staging environment)
   - production-vmss (production comparison)
   
   Compare same metrics across environments
   ```

3. **Metric Math và Calculations**:
   ```
   Available in some cases:
   - Rate calculations (per second values)
   - Percentage calculations
   - Ratio comparisons
   - Delta calculations
   ```

### **Export Metrics Data**

1. **Export to Excel**:
   ```
   Metrics chart > Share > Download to Excel
   
   Uses:
   - Offline analysis
   - Custom calculations
   - Historical reporting
   - Capacity planning
   ```

2. **Export to Power BI**:
   ```
   Metrics chart > Share > Pin to dashboard
   Then from dashboard > Export to Power BI
   
   Enables:
   - Advanced visualizations
   - Custom reports
   - Automated reporting
   - Business intelligence
   ```

## 🎯 Key Performance Indicators (KPIs)

### **VMSS Health KPIs**:
```
✅ CPU Utilization: 30-70% average
✅ Memory Usage: < 80% average  
✅ Disk IOPS: Within VM limits
✅ Network Throughput: < 80% of VM network limit
✅ Instance Count Stability: Minimal thrashing
```

### **Load Balancer KPIs**:
```
✅ Data Path Availability: > 99.9%
✅ Health Probe Success: > 95%
✅ Response Time: < 200ms average
✅ SNAT Port Usage: < 80%
✅ Failed Connections: < 1%
```

### **Autoscale KPIs**:
```
✅ Scale Decision Accuracy: > 90%
✅ Scale Response Time: < 10 minutes
✅ Capacity Utilization: 50-80% average
✅ Cost per Request: Decreasing or stable
✅ Application Performance: Stable during scaling
```

## 🚨 Alert Thresholds Recommendations

### **Critical Alerts (Severity 0-1)**:
```
- CPU > 90% for 15 minutes
- Memory > 95% for 10 minutes
- All health probes failing
- SNAT port exhaustion > 90%
- Disk space > 95%
```

### **Warning Alerts (Severity 2-3)**:
```
- CPU > 80% for 30 minutes
- Memory > 85% for 20 minutes  
- Health probe failures > 20%
- Network errors > 5%
- Autoscale failures
```

### **Informational Alerts (Severity 4)**:
```
- Scaling events (scale up/down)
- Configuration changes
- Planned maintenance
- Performance trends
```

## ⏱️ Metrics Retention và Performance

### **Data Retention**:
```
- 1-minute granularity: 30 days
- 5-minute granularity: 90 days  
- 1-hour granularity: 90 days
- 1-day granularity: 90 days
```

### **Query Performance Tips**:
```
1. Use appropriate time ranges (avoid querying months of 1-minute data)
2. Limit number of metrics in single chart (< 10)
3. Use filters to reduce data volume
4. Consider using aggregated views for long-term analysis
```

## 💡 Best Practices

1. **Start with key metrics**: CPU, Memory, Network before adding more
2. **Set realistic thresholds**: Based on actual usage patterns, not theoretical limits
3. **Use multiple time ranges**: Real-time (30m), short-term (4h), long-term (7d)
4. **Correlate metrics**: Don't look at single metrics in isolation
5. **Regular review**: Weekly metric review for optimization opportunities
6. **Document baselines**: Know what "normal" looks like for your workload
7. **Test alert thresholds**: Ensure alerts fire at appropriate times
