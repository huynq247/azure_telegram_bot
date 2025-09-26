# Manual Azure Portal - 1. TẠO DEMO INFRASTRUCTURE

## 📋 Tổng quan
Hướng dẫn tạo complete Azure VMSS infrastructure bằng tay qua Azure Portal thay vì sử dụng automation bot.

## 🏗️ Nguyên lý hoạt động Azure

### Azure Resource Manager (ARM)
- **Declarative Model**: Bạn khai báo "muốn gì" thay vì "làm thế nào"
- **Resource Groups**: Container logic để nhóm các resources liên quan
- **Dependencies**: Azure tự động resolve dependencies giữa resources
- **Idempotent**: Có thể run nhiều lần mà không tạo duplicate

### Azure Compute Services
- **Virtual Machine Scale Sets (VMSS)**: Managed set of identical VMs
- **Auto-scaling**: Tự động thêm/bớt VMs dựa trên metrics
- **Load Balancer**: Phân phối traffic đều qua các instances

## 🔧 Thao tác Manual trên Azure Portal

### **Bước 1: Tạo Resource Group**

1. **Đăng nhập Azure Portal**: https://portal.azure.com
   
2. **Tạo Resource Group**:
   ```
   Portal > Resource groups > + Create
   
   Settings:
   - Subscription: Chọn subscription của bạn
   - Resource group name: demo-vmss-{timestamp}
   - Region: East US (hoặc region gần nhất)
   
   Click: Review + create > Create
   ```

### **Bước 2: Tạo Virtual Network**

1. **Navigate to Networking**:
   ```
   Portal > Virtual networks > + Create
   ```

2. **Basic Configuration**:
   ```
   Resource group: demo-vmss-{timestamp}
   Name: demo-vmss-vnet
   Region: East US
   ```

3. **IP Addresses Tab**:
   ```
   IPv4 address space: 10.0.0.0/16
   
   Subnet:
   - Name: default
   - Address range: 10.0.0.0/24
   ```

4. **Security Tab**:
   ```
   BastionHost: Disabled
   DDoS Protection: Basic
   Firewall: Disabled
   ```

5. **Review + create > Create**

### **Bước 3: Tạo Public IP cho Load Balancer**

1. **Create Public IP**:
   ```
   Portal > Public IP addresses > + Create
   
   Settings:
   - Name: demo-vmss-pip
   - SKU: Standard
   - Assignment: Static
   - DNS name label: demo-vmss-{unique-string}
   - Resource group: demo-vmss-{timestamp}
   ```

### **Bước 4: Tạo Load Balancer**

1. **Create Load Balancer**:
   ```
   Portal > Load balancers > + Create
   ```

2. **Basics Tab**:
   ```
   Resource group: demo-vmss-{timestamp}
   Name: demo-vmss-lb
   Region: East US
   SKU: Standard
   Type: Public
   Tier: Regional
   ```

3. **Frontend IP configuration**:
   ```
   Name: LoadBalancerFrontEnd
   IP type: IP address
   Public IP address: demo-vmss-pip (đã tạo ở bước 3)
   ```

4. **Backend pools**:
   ```
   Name: demo-vmss-bepool
   Virtual network: demo-vmss-vnet
   Backend Pool Configuration: IP address
   IP version: IPv4
   ```

5. **Inbound rules** (Load balancing rules):
   ```
   Name: LBRule-HTTP
   IP Version: IPv4
   Frontend IP address: LoadBalancerFrontEnd
   Protocol: TCP
   Port: 80
   Backend port: 80
   Backend pool: demo-vmss-bepool
   Health probe: Create new
   ```

6. **Health probe** (khi tạo rule ở trên):
   ```
   Name: tcpProbe
   Protocol: HTTP
   Port: 80
   Path: /
   Interval: 15 seconds
   Unhealthy threshold: 2
   ```

### **Bước 5: Tạo Virtual Machine Scale Set**

1. **Create VMSS**:
   ```
   Portal > Virtual machine scale sets > + Create
   ```

2. **Basics Tab**:
   ```
   Resource group: demo-vmss-{timestamp}
   Scale set name: demo-vmss
   Region: East US
   Availability zone: Zones 1,2,3
   Orchestration mode: Uniform
   Security type: Standard
   
   Image: Ubuntu Server 22.04 LTS - x64 Gen2
   VM architecture: x64
   Size: Standard_B1s (1 vcpu, 1 GiB memory)
   ```

3. **Administrator account**:
   ```
   Authentication type: Password
   Username: azureuser
   Password: YourSecurePassword123!
   Confirm password: YourSecurePassword123!
   ```

4. **Networking Tab**:
   ```
   Virtual network: demo-vmss-vnet
   Subnet: default (10.0.0.0/24)
   Public IP: None
   NIC network security group: Basic
   Public inbound ports: None
   
   Load balancing:
   ✅ Use a load balancer
   Load balancing options: Azure load balancer
   Select a load balancer: demo-vmss-lb
   Select a backend pool: demo-vmss-bepool
   ```

5. **Scaling Tab**:
   ```
   Initial instance count: 2
   Scaling policy: Manual
   Scale-in policy: Default
   ```

6. **Management Tab**:
   ```
   Monitoring:
   ✅ Enable OS guest diagnostics
   Diagnostics storage account: Create new
   
   System assigned managed identity: Off
   Login with Azure AD: Off
   Auto-shutdown: Off
   ```

7. **Advanced Tab**:
   ```
   Spreading algorithm: Max spreading
   
   Custom data (Cloud-init script):
   ```
   ```bash
   #cloud-config
   package_upgrade: true
   packages:
     - nginx
     - nodejs
     - npm
     - stress-ng
   
   write_files:
     - path: /var/www/html/index.html
       content: |
         <!DOCTYPE html>
         <html>
         <head><title>Demo VMSS Instance</title></head>
         <body>
           <h1>Azure VMSS Demo Application</h1>
           <p>Instance ID: $(curl -H Metadata:true "http://169.254.169.254/metadata/instance/compute/name?api-version=2021-02-01&format=text")</p>
           <p>Timestamp: $(date)</p>
         </body>
         </html>
       permissions: '0644'
   
   runcmd:
     - systemctl enable nginx
     - systemctl start nginx
     - echo "Demo VMSS instance ready" > /var/log/demo-setup.log
   ```

8. **Review + create > Create**

### **Bước 6: Tạo Autoscale Settings**

1. **Navigate to VMSS**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   ```

2. **Configure Scaling**:
   ```
   Left menu > Scaling
   
   Enable autoscale: ✅ Custom autoscale
   
   Autoscale setting name: demo-vmss-autoscale
   Resource group: demo-vmss-{timestamp}
   ```

3. **Scale Condition - Default**:
   ```
   Scale mode: Scale based on a metric
   
   Instance limits:
   - Minimum: 1
   - Maximum: 10  
   - Default: 2
   ```

4. **Rules - Scale Out**:
   ```
   + Add a rule
   
   Metric source: Current resource (demo-vmss)
   Metric namespace: Virtual Machine Host
   Metric name: Percentage CPU
   Dimension: Instance (No dimension)
   Operator: Greater than
   Metric threshold: 70
   Duration (minutes): 5
   Time grain statistic: Average
   
   Action:
   - Operation: Increase count by
   - Instance count: 1
   - Cool down (minutes): 5
   ```

5. **Rules - Scale In**:
   ```
   + Add a rule
   
   Metric source: Current resource (demo-vmss)
   Metric namespace: Virtual Machine Host  
   Metric name: Percentage CPU
   Dimension: Instance (No dimension)
   Operator: Less than
   Metric threshold: 30
   Duration (minutes): 10
   Time grain statistic: Average
   
   Action:
   - Operation: Decrease count by
   - Instance count: 1
   - Cool down (minutes): 10
   ```

6. **Save** the autoscale settings

### **Bước 7: Verify Deployment**

1. **Check Resource Group**:
   ```
   Portal > Resource groups > demo-vmss-{timestamp}
   
   Verify resources:
   ✅ Virtual machine scale set
   ✅ Load balancer
   ✅ Public IP address
   ✅ Virtual network
   ✅ Network security group
   ✅ Storage account (for diagnostics)
   ```

2. **Test Load Balancer**:
   ```
   Go to: Public IP address > demo-vmss-pip
   Copy: IP address
   Open browser: http://{public-ip}
   
   Expected: Demo application page
   ```

3. **Check VMSS Instances**:
   ```
   Portal > Virtual machine scale sets > demo-vmss > Instances
   
   Status: Should show 2 running instances
   Health state: Should be Healthy
   ```

## 🔍 Troubleshooting Common Issues

### **1. VMSS Instances Not Healthy**
```
Possible causes:
- Health probe configuration incorrect
- Application not running on port 80
- NSG blocking traffic
- VM startup script failed

Solutions:
1. Check health probe settings in Load Balancer
2. SSH to instance and check nginx status
3. Verify NSG rules allow port 80
4. Check VM extension/custom data logs
```

### **2. Autoscale Not Working**
```
Possible causes:
- Autoscale rules not configured correctly
- Insufficient CPU load to trigger
- Cool-down periods too long
- Metrics not being collected

Solutions:
1. Review autoscale rules and thresholds
2. Generate CPU load using stress tools
3. Check Activity Log for autoscale events
4. Verify diagnostic settings enabled
```

### **3. Load Balancer Not Distributing Traffic**
```
Possible causes:
- Backend pool empty or unhealthy
- Health probe failing
- Frontend IP not accessible
- NSG blocking traffic

Solutions:
1. Check backend pool membership
2. Test health probe endpoint manually
3. Verify public IP and DNS settings
4. Review NSG and firewall rules
```

## 💰 Cost Considerations

### **Estimated Monthly Costs (East US)**:
```
- Standard_B1s VMs (2 instances): ~$30
- Standard Load Balancer: ~$20
- Public IP (Static): ~$4
- Storage (diagnostics): ~$2
- Network egress: ~$5

Total: ~$61/month
```

### **Cost Optimization Tips**:
1. **Use Spot instances** for non-production workloads
2. **Set appropriate autoscale limits** to prevent runaway scaling  
3. **Enable auto-shutdown** for development environments
4. **Monitor usage** and adjust VM sizes accordingly
5. **Delete resources** when not needed

## ⏱️ Time Requirements

### **Manual Creation Time**:
```
- Resource Group: 1 minute
- Virtual Network: 3 minutes
- Public IP: 2 minutes
- Load Balancer: 5 minutes
- VMSS: 8-12 minutes
- Autoscale Settings: 3 minutes

Total: ~20-25 minutes (manual steps)
Additional: 5-10 minutes (deployment time)
```

## 📊 Verification Steps

### **1. Infrastructure Verification**:
```bash
# PowerShell commands to verify resources
Get-AzResourceGroup -Name "demo-vmss-*"
Get-AzVmss -ResourceGroupName "demo-vmss-*"
Get-AzLoadBalancer -ResourceGroupName "demo-vmss-*"
Get-AzPublicIpAddress -ResourceGroupName "demo-vmss-*"
```

### **2. Application Testing**:
```bash
# Test load balancer endpoint
curl http://{public-ip}

# Test multiple times to see load balancing
for i in {1..10}; do curl http://{public-ip}; done
```

### **3. Autoscale Testing**:
```bash
# Generate CPU load (SSH to instance)
sudo stress-ng --cpu 0 --cpu-load 80 --timeout 10m

# Monitor scaling in Azure Portal
Portal > VMSS > Instances (watch instance count increase)
```

## 💡 Best Practices

1. **Use consistent naming conventions**: `{project}-{environment}-{resource-type}`
2. **Tag all resources** for cost tracking and management
3. **Enable monitoring and diagnostics** from the start
4. **Test autoscale rules** in development environment first
5. **Document custom configurations** for future reference
6. **Set up alerts** for critical metrics and failures
