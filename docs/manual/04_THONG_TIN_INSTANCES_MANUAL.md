# Manual Azure Portal - 4. THÔNG TIN CÁC INSTANCES

## 📋 Tổng quan
Hướng dẫn cách xem và quản lý thông tin chi tiết của từng VM instance trong Azure VMSS bằng tay qua Azure Portal thay vì automation bot.

## 🏗️ Nguyên lý hoạt động VMSS Instances

### Virtual Machine Scale Set Architecture
- **Uniform Orchestration**: Tất cả VMs có cùng configuration và image
- **Instance ID**: Unique identifier cho mỗi VM instance (0, 1, 2, ...)
- **Instance View**: Real-time status và health của từng instance
- **Instance Lifecycle**: Creating → Running → Updating → Deleting states
- **Fault Domains**: Instances spread across physical hardware để high availability

### Instance States
```
Lifecycle States:
- Creating: Instance đang được tạo
- Running: Instance đang hoạt động bình thường  
- Starting: Instance đang khởi động
- Stopping: Instance đang shutdown
- Stopped (Deallocated): Instance stopped và không charge compute
- Updating: Instance đang update configuration
- Deleting: Instance đang bị xóa
```

### Health Status
```
Provisioning States:
- Succeeded: Instance provisioned thành công
- Failed: Instance provisioning failed
- Updating: Instance đang update
- Creating: Instance đang được tạo

Power States:  
- VM running: Instance đang chạy
- VM stopped: Instance stopped nhưng vẫn allocated
- VM deallocated: Instance stopped và deallocated (không charge)
```

## 🔧 Thao tác Manual trên Azure Portal

### **Bước 1: Xem Danh sách Instances**

1. **Navigate to VMSS Instances**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Instances
   ```

2. **Instance Overview Table**:
   ```
   Columns displayed:
   - Name: Instance name (demo-vmss_0, demo-vmss_1, ...)
   - Instance ID: Numerical ID (0, 1, 2, ...)
   - Status: Current lifecycle state
   - Provisioning state: Success/Failed/Updating
   - Location: Azure region and availability zone
   - Fault domain: Physical separation for HA
   - Update domain: Logical separation for updates
   ```

3. **Filtering và Sorting**:
   ```
   Available filters:
   - Status: Running, Stopped, Starting, etc.
   - Provisioning state: Succeeded, Failed, Creating
   - Health state: Healthy, Unhealthy, Unknown
   - Location: Availability zones
   
   Sort options:  
   - Instance ID (ascending/descending)
   - Name (alphabetical)
   - Status (by state)
   - Creation time
   ```

### **Bước 2: Chi tiết từng Instance**

1. **Click vào Instance cụ thể**:
   ```
   Instances list > Click on instance name (e.g., demo-vmss_0)
   ```

2. **Overview Tab**:
   ```
   Basic Information:
   - Instance ID: 0
   - Computer name: demo-vmss000000
   - Status: Running
   - Provisioning state: Succeeded
   - Location: East US (Zone 1)
   
   Network Information:
   - Private IP address: 10.0.0.4
   - Public IP: None (behind load balancer)
   - Virtual network/subnet: demo-vmss-vnet/default
   - Network security group: demo-vmss-nsg
   
   Hardware Information:
   - Size: Standard_B1s
   - vCPUs: 1
   - RAM: 1 GiB  
   - OS disk type: Standard SSD
   - OS disk size: 30 GB
   ```

3. **Activity Log của Instance**:
   ```
   Left menu > Activity log
   
   Common operations:
   - Microsoft.Compute/virtualMachines/start/action
   - Microsoft.Compute/virtualMachines/restart/action
   - Microsoft.Compute/virtualMachines/deallocate/action
   - Microsoft.Compute/virtualMachines/extensions/write
   ```

4. **Metrics của Instance**:
   ```
   Left menu > Metrics
   
   Available metrics:
   - Percentage CPU
   - Available Memory Bytes  
   - OS Disk Read Bytes/sec
   - OS Disk Write Bytes/sec
   - Network In Total
   - Network Out Total
   - CPU Credits Remaining (for burstable VMs)
   ```

### **Bước 3: Network Configuration**

1. **Networking Tab**:
   ```
   Instance > Left menu > Networking
   
   Network Interface:
   - NIC name: demo-vmss-nic-0
   - Private IP: 10.0.0.4 (Dynamic)
   - Subnet: default (10.0.0.0/24)
   - NSG: demo-vmss-nsg
   
   Load Balancer Association:
   - Backend pool: demo-vmss-bepool
   - Load balancer: demo-vmss-lb
   - Health probe: tcpProbe (port 80)
   ```

2. **Security Rules**:
   ```
   Effective security rules applied:
   
   Inbound rules:
   - AllowVnetInBound: VNet traffic allowed
   - AllowAzureLoadBalancerInBound: LB health probes
   - AllowInternetInBound: HTTP (80), HTTPS (443)
   - DenyAllInBound: Default deny
   
   Outbound rules:
   - AllowVnetOutBound: VNet traffic
   - AllowInternetOutBound: Internet access
   - DenyAllOutBound: Default deny
   ```

3. **Network Topology**:
   ```
   Portal > Network Watcher > Topology
   
   Select:
   - Subscription: Your subscription
   - Resource group: demo-vmss-{timestamp}
   
   Shows visual network topology:
   - Virtual network
   - Subnets  
   - Load balancer
   - VMSS instances
   - Connections and dependencies
   ```

### **Bước 4: Storage và Disks**

1. **Disks Tab**:
   ```
   Instance > Left menu > Disks
   
   OS Disk:
   - Name: demo-vmss_0_OsDisk_1_xxxxx
   - Size: 30 GiB
   - Disk type: Standard SSD (Premium SSD, Standard HDD options)
   - Host caching: Read/Write
   - Encryption: Platform-managed keys
   
   Data Disks: (if attached)
   - Additional storage volumes
   - Can be attached/detached dynamically
   ```

2. **Boot Diagnostics**:
   ```
   Instance > Left menu > Boot diagnostics
   
   Information available:
   - Screenshot: Current console screenshot
   - Serial log: Boot sequence logs
   - Status: Boot success/failure
   
   Useful for troubleshooting:
   - Boot failures
   - Kernel panics  
   - Service startup issues
   - Performance problems during boot
   ```

### **Bước 5: Extensions và Applications**

1. **Extensions Tab**:
   ```
   Instance > Left menu > Extensions + applications
   
   Installed extensions:
   - Microsoft.Azure.Diagnostics: Monitoring agent
   - Microsoft.Azure.Security.Monitoring: Security agent
   - CustomScript: Custom deployment scripts
   
   Extension status:
   - Provisioning succeeded/failed
   - Version information
   - Last update time
   ```

2. **Run Command**:
   ```
   Instance > Left menu > Run command
   
   Available commands:
   - RunShellScript (Linux): Execute bash commands
   - RunPowerShellScript (Windows): Execute PowerShell
   - ifconfig: Network configuration
   - EnableRemotePS: Enable PowerShell remoting
   
   Example - Check application status:
   ```
   ```bash
   # Check nginx status
   systemctl status nginx
   
   # Check running processes
   ps aux | grep nginx
   
   # Check listening ports
   netstat -tlnp | grep :80
   
   # Check disk usage
   df -h
   
   # Check memory usage  
   free -m
   ```

3. **Serial Console** (if enabled):
   ```
   Instance > Left menu > Serial console
   
   Direct console access:
   - Troubleshoot boot issues
   - Network connectivity problems
   - Service configuration
   - Emergency access when SSH/RDP unavailable
   ```

### **Bước 6: Performance Monitoring**

1. **Insights** (Application Insights integration):
   ```
   Instance > Left menu > Insights
   
   Performance data:
   - CPU utilization trends
   - Memory usage patterns  
   - Disk I/O performance
   - Network throughput
   - Process-level details
   ```

2. **Alerts cho Instance**:
   ```
   Instance > Left menu > Alerts
   
   Instance-specific alerts:
   - High CPU usage
   - Low available memory
   - Disk space warnings
   - Service failures
   - Boot failures
   ```

### **Bước 7: Health và Diagnostics**

1. **Resource Health**:
   ```
   Instance > Left menu > Resource health
   
   Health status:
   - Available: Instance healthy và accessible
   - Unavailable: Instance có issues
   - Degraded: Instance partially functional
   - Unknown: Health status không xác định
   
   Health history:
   - Recent health events
   - Planned maintenance notifications
   - Service incidents impact
   ```

2. **Connection Troubleshoot**:
   ```
   Instance > Left menu > Connection troubleshoot
   
   Network connectivity tests:
   - Test outbound connectivity
   - Trace network path
   - Check NSG rules
   - Verify routing tables
   - Port connectivity tests
   ```

3. **Performance Diagnostics**:
   ```
   Instance > Left menu > Performance diagnostics
   
   Automated analysis:
   - Performance bottlenecks
   - Resource utilization issues
   - Configuration problems
   - Best practice recommendations
   ```

## 📊 Bulk Instance Operations

### **Multiple Instance Selection**:

1. **Bulk Actions trên VMSS**:
   ```
   Portal > VMSS > Instances
   
   Select multiple instances (checkboxes)
   
   Available bulk actions:
   - Start: Start stopped instances
   - Restart: Restart running instances  
   - Stop: Graceful shutdown
   - Delete: Remove instances from VMSS
   - Reimage: Reset to original image
   - Upgrade: Apply latest model
   ```

2. **Instance Updates**:
   ```
   Upgrade policy options:
   - Manual: You control when each instance updates
   - Rolling: Automatic rolling updates with constraints
   - Automatic: All instances update immediately
   ```

### **Custom Actions**:

1. **Run Commands trên Multiple Instances**:
   ```
   Select instances > Run command
   
   Example - Update application:
   ```
   ```bash
   # Update package lists
   sudo apt update
   
   # Restart application service
   sudo systemctl restart nginx
   
   # Check service status
   sudo systemctl status nginx
   
   # Update application code
   cd /var/www/html
   sudo git pull origin main
   ```

2. **Scale In Protection**:
   ```
   Protect specific instances from scale-in:
   
   Instance > Settings > Protection
   Enable: "Protect from scale-in"
   
   Use cases:
   - Instances handling critical processes
   - Debugging specific instances
   - Gradual instance updates
   ```

## 🔍 Instance Troubleshooting Guide

### **Common Issues và Solutions**:

1. **Instance Stuck in Creating State**:
   ```
   Possible causes:
   - Insufficient quota in region
   - Image not available
   - Network configuration issues
   - Extension failures
   
   Solutions:
   1. Check Activity Log for detailed errors
   2. Verify quotas: Portal > Subscriptions > Usage + quotas
   3. Try different VM size or region
   4. Review custom data/extensions
   ```

2. **Instance Unhealthy in Load Balancer**:
   ```
   Diagnosis steps:
   1. Check health probe configuration
   2. Test application endpoint directly
   3. Review NSG rules
   4. Check application logs
   5. Verify service is running
   
   Example health check:
   ```
   ```bash
   # SSH to instance
   ssh azureuser@{instance-private-ip}
   
   # Check if web service is running
   curl localhost:80
   
   # Check nginx status
   sudo systemctl status nginx
   
   # Check listening ports
   sudo netstat -tlnp | grep :80
   ```

3. **High CPU Usage**:
   ```
   Investigation steps:
   1. Identify top processes: top, htop
   2. Check for runaway processes
   3. Review application performance
   4. Consider CPU optimization
   5. Scale out if needed
   
   Commands:
   ```
   ```bash
   # Check CPU usage
   top -n 1
   
   # Check system load
   uptime
   
   # Check process CPU usage
   ps aux --sort=-%cpu | head -10
   
   # Check I/O wait
   iostat -x 1 5
   ```

4. **Memory Issues**:
   ```
   Memory analysis:
   ```
   ```bash
   # Check memory usage
   free -m
   
   # Check memory-intensive processes  
   ps aux --sort=-%mem | head -10
   
   # Check for memory leaks
   cat /proc/meminfo
   
   # Check swap usage
   swapon -s
   ```

## 📈 Instance Performance Analysis

### **Key Metrics per Instance**:

1. **CPU Metrics**:
   ```
   - Percentage CPU: Overall CPU utilization
   - CPU Credits (Burstable VMs): Available burst capacity
   - CPU Load Average: System load over time
   ```

2. **Memory Metrics**:
   ```
   - Available Memory Bytes: Free memory available
   - Memory Utilization %: Used memory percentage
   - Committed Memory: Memory committed to processes
   ```

3. **Disk Metrics**:
   ```
   - OS Disk Read/Write Bytes/sec: Disk I/O throughput
   - OS Disk Read/Write Operations/sec: IOPS performance
   - OS Disk Queue Length: Disk queue depth
   ```

4. **Network Metrics**:
   ```
   - Network In/Out Total: Total bytes transferred
   - Network In/Out (rate): Current transfer rate
   - Packet count: Network packet statistics
   ```

### **Performance Baselines**:

1. **Healthy Instance Indicators**:
   ```
   ✅ CPU < 80% average
   ✅ Memory < 85% used
   ✅ Disk I/O < VM limits
   ✅ Network utilization appropriate for load
   ✅ Boot time < 5 minutes
   ✅ Health probe success > 95%
   ```

2. **Performance Optimization**:
   ```
   CPU Optimization:
   - Identify CPU-intensive processes
   - Optimize application code
   - Consider CPU-optimized VM sizes
   - Scale out instead of up when possible
   
   Memory Optimization:
   - Monitor for memory leaks
   - Optimize application memory usage
   - Consider memory-optimized VM sizes
   - Use memory caching efficiently
   
   Disk Optimization:
   - Use Premium SSD for better IOPS
   - Optimize disk queue lengths
   - Consider disk striping for throughput
   - Monitor disk space usage
   ```

## 💡 Best Practices

1. **Regular Health Monitoring**: Check instance health daily
2. **Automated Alerts**: Set up alerts for critical metrics
3. **Documentation**: Document instance configurations và customizations
4. **Performance Baselines**: Establish normal performance ranges
5. **Update Management**: Keep instances updated với security patches
6. **Backup Strategy**: Implement regular backup of critical data
7. **Security**: Regular security scanning và compliance checks
8. **Cost Optimization**: Monitor và optimize instance sizes based on usage
