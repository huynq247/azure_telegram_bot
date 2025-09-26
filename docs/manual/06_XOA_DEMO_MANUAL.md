# Manual Azure Portal - 6. XÓA DEMO INFRASTRUCTURE

## 📋 Tổng quan
Hướng dẫn cách xóa complete Azure VMSS demo infrastructure bằng tay qua Azure Portal một cách an toàn và hiệu quả.

## 🗑️ Nguyên lý hoạt động Azure Resource Deletion

### Resource Dependencies
Azure resources có complex dependencies. Thứ tự xóa quan trọng để tránh errors:
```
Applications/Services → Load Balancer → VMSS → Network Resources → Storage → Resource Group
```

### Deletion Types
1. **Soft Delete**: Resource marked for deletion, có thể recover
2. **Hard Delete**: Permanent deletion, không thể undo
3. **Force Delete**: Bypass dependency checks (dangerous)
4. **Cascade Delete**: Delete dependent resources automatically

### Protection Mechanisms
- **Resource Locks**: Prevent accidental deletion
- **Delete Protection**: Extra confirmation required
- **Backup Retention**: Automatic backups before deletion
- **Activity Logging**: Record all deletion activities

### Cost Implications
- **Immediate**: Stop compute charges upon VM deletion
- **Storage**: OS disks may persist and continue charging
- **Network**: Static IPs continue charging if not deleted
- **Snapshots**: Automatic snapshots may be created

## 🔧 Thao tác Manual Deletion

### **Bước 1: Pre-Deletion Assessment**

1. **Resource Inventory**:
   ```
   Portal > Resource groups > demo-vmss-{timestamp}
   
   Typical resources to review:
   ✅ Virtual machine scale set (demo-vmss)
   ✅ Load balancer (demo-vmss-lb)
   ✅ Public IP address (demo-vmss-pip)
   ✅ Virtual network (demo-vmss-vnet)
   ✅ Network security group (demo-vmss-nsg)
   ✅ Storage account (for diagnostics)
   ✅ Log Analytics workspace (if created)
   ✅ Autoscale settings
   ✅ Alert rules
   ```

2. **Check Resource Dependencies**:
   ```
   For each resource, check:
   - What depends on this resource?
   - What resources does this depend on?
   - Are there any locks applied?
   - Are there active connections/traffic?
   ```

3. **Backup Critical Data** (if any):
   ```
   Before deletion, backup:
   - Application data
   - Configuration files
   - Custom certificates
   - Log files
   - Database exports
   - Custom images or snapshots
   ```

### **Bước 2: Stop Active Services**

1. **Stop Load Balancer Traffic**:
   ```
   Portal > Load balancers > demo-vmss-lb
   
   Option 1 - Remove from DNS (if using custom domain):
   - Update DNS records to point away from load balancer
   - Wait for DNS propagation (5-30 minutes)
   
   Option 2 - Disable health probes:
   Left menu > Health probes > tcpProbe > Delete
   This will mark all backends as unhealthy
   ```

2. **Scale Down VMSS** (Optional - saves time):
   ```
   Portal > Virtual machine scale sets > demo-vmss
   Left menu > Scaling
   
   Configure autoscale: Manual scale
   Instance count: 0
   Click: Save
   
   Wait for all instances to be deleted (2-5 minutes)
   ```

3. **Disable Autoscale**:
   ```
   Portal > VMSS > Scaling
   Configure autoscale: Manual scale
   Click: Save
   
   This prevents new instances from being created during deletion
   ```

### **Bước 3: Delete in Proper Order**

#### **A. Delete Application-Level Resources**

1. **Delete Alert Rules**:
   ```
   Portal > Monitor > Alerts > Alert rules
   
   Filter by resource group: demo-vmss-{timestamp}
   
   For each alert rule:
   - Select alert rule
   - Click: Delete
   - Confirm deletion
   ```

2. **Delete Autoscale Settings**:
   ```
   Portal > Monitor > Autoscale
   
   Find: demo-vmss-autoscale
   Select > Delete > Confirm
   ```

#### **B. Delete Load Balancer Resources**

1. **Delete Load Balancer**:
   ```
   Portal > Load balancers > demo-vmss-lb
   
   Overview page > Delete
   
   Confirmation required:
   - Type load balancer name: demo-vmss-lb
   - Click: Delete
   
   Note: This automatically removes:
   - Backend pools
   - Health probes  
   - Load balancing rules
   - Inbound NAT rules
   ```

2. **Verify Backend Pool Cleanup**:
   ```
   The load balancer deletion should automatically:
   - Remove VMSS instances from backend pool
   - Clean up network interface associations
   - Remove health probe configurations
   ```

#### **C. Delete VMSS**

1. **Delete Virtual Machine Scale Set**:
   ```
   Portal > Virtual machine scale sets > demo-vmss
   
   Overview page > Delete
   
   Delete options:
   ✅ Delete the virtual machine scale set
   ✅ Delete the instances (VMs will be deleted)
   ✅ Delete the OS disks (remove storage charges)
   ⚠️ Keep data disks (if you have important data)
   
   Confirmation:
   - Type VMSS name: demo-vmss
   - Click: Delete
   ```

2. **Monitor VMSS Deletion Progress**:
   ```
   Deletion process:
   1. Scale set marked for deletion
   2. Individual instances deleted
   3. OS disks deleted (if selected)
   4. Network interfaces cleaned up
   5. Scale set resource removed
   
   Timeline: 5-15 minutes depending on instance count
   ```

#### **D. Delete Network Resources**

1. **Delete Public IP Address**:
   ```
   Portal > Public IP addresses > demo-vmss-pip
   
   Overview > Delete
   Confirm: Yes
   
   Note: Static IPs continue charging until deleted
   ```

2. **Delete Network Security Group**:
   ```
   Portal > Network security groups > demo-vmss-nsg
   
   Overview > Delete
   Type NSG name to confirm
   Click: Delete
   ```

3. **Delete Virtual Network**:
   ```
   Portal > Virtual networks > demo-vmss-vnet
   
   Before deletion, verify:
   - No remaining subnets in use
   - No peering connections active
   - No VPN gateways attached
   
   Overview > Delete
   Type VNet name: demo-vmss-vnet
   Click: Delete
   ```

#### **E. Delete Supporting Resources**

1. **Delete Storage Account** (if created for diagnostics):
   ```
   Portal > Storage accounts > {diagnostics-storage-account}
   
   ⚠️ Warning: This deletes ALL data in storage account
   
   Before deletion:
   - Download any needed logs or data
   - Check for other applications using this storage
   
   Overview > Delete
   Type: delete
   Type storage account name
   Click: Delete
   ```

2. **Delete Log Analytics Workspace** (if created):
   ```
   Portal > Log Analytics workspaces > demo-vmss-logs
   
   Overview > Delete
   
   Soft delete options:
   - Immediate deletion (7 days soft delete)
   - Permanent deletion (immediate, cannot recover)
   
   Choose option and confirm
   ```

### **Bước 4: Delete Resource Group**

1. **Final Resource Group Cleanup**:
   ```
   Portal > Resource groups > demo-vmss-{timestamp}
   
   Before deletion, verify resource group is empty:
   - All resources should be deleted
   - Check for hidden or system resources
   - Verify no locks are applied
   ```

2. **Delete Resource Group**:
   ```
   Overview > Delete resource group
   
   Confirmation required:
   - Type resource group name: demo-vmss-{timestamp}
   - Click: Delete
   
   This ensures:
   - Any remaining resources are deleted
   - Complete cleanup of all associated resources
   - Final cost optimization
   ```

3. **Monitor Deletion Progress**:
   ```
   Deletion notification will appear in Azure portal
   
   Timeline: 
   - Small resource groups: 2-5 minutes
   - Large resource groups: 10-30 minutes
   - Complex dependencies: Up to 1 hour
   ```

## 🔍 Alternative Deletion Methods

### **Method 1: Bulk Resource Deletion**

1. **Select Multiple Resources**:
   ```
   Portal > Resource groups > demo-vmss-{timestamp}
   
   Select resources (checkboxes):
   ✅ demo-vmss
   ✅ demo-vmss-lb  
   ✅ demo-vmss-pip
   ✅ demo-vmss-vnet
   
   Click: Delete
   ```

2. **Dependency Resolution**:
   ```
   Azure will:
   - Analyze dependencies
   - Show deletion order
   - Warn about potential issues
   - Require confirmation for each resource type
   ```

### **Method 2: PowerShell Automation**

1. **Connect to Azure**:
   ```powershell
   # Install Azure PowerShell module
   Install-Module -Name Az -Repository PSGallery -Force
   
   # Connect to Azure
   Connect-AzAccount
   
   # Set subscription context
   Set-AzContext -SubscriptionId "your-subscription-id"
   ```

2. **Delete Resources via PowerShell**:
   ```powershell
   # Define resource group
   $resourceGroupName = "demo-vmss-20241126"
   
   # Delete VMSS
   Remove-AzVmss -ResourceGroupName $resourceGroupName -VMScaleSetName "demo-vmss" -Force
   
   # Delete Load Balancer
   Remove-AzLoadBalancer -ResourceGroupName $resourceGroupName -Name "demo-vmss-lb" -Force
   
   # Delete Public IP
   Remove-AzPublicIpAddress -ResourceGroupName $resourceGroupName -Name "demo-vmss-pip" -Force
   
   # Delete Virtual Network
   Remove-AzVirtualNetwork -ResourceGroupName $resourceGroupName -Name "demo-vmss-vnet" -Force
   
   # Delete entire resource group
   Remove-AzResourceGroup -Name $resourceGroupName -Force
   ```

### **Method 3: Azure CLI**

```bash
# Login to Azure
az login

# Set subscription
az account set --subscription "your-subscription-id"

# Delete resource group and all resources
az group delete --name "demo-vmss-20241126" --yes --no-wait
```

## 🚨 Troubleshooting Deletion Issues

### **Common Deletion Errors**:

1. **Resource in Use Error**:
   ```
   Error: "Resource cannot be deleted because it is in use"
   
   Solutions:
   1. Identify what's using the resource
   2. Stop or disconnect dependent services
   3. Wait for graceful shutdown
   4. Use force delete (carefully)
   
   Example: Load balancer cannot be deleted while VMSS references it
   ```

2. **Dependency Conflict**:
   ```
   Error: "Cannot delete resource due to dependencies"
   
   Solutions:
   1. Delete in reverse dependency order
   2. Use Azure Resource Graph to map dependencies
   3. Delete child resources first
   4. Check for cross-resource group dependencies
   ```

3. **Resource Lock Error**:
   ```
   Error: "Cannot delete due to resource lock"
   
   Solutions:
   1. Remove resource locks first
   2. Check inherited locks from resource group/subscription
   3. Verify you have appropriate permissions
   
   Commands:
   Portal > Resource > Locks > Delete lock
   ```

4. **Permission Denied**:
   ```
   Error: "Insufficient permissions to delete resource"
   
   Required roles:
   - Contributor role (minimum)
   - Owner role (for locked resources)
   - Custom role with delete permissions
   
   Solutions:
   1. Contact subscription owner
   2. Request elevated permissions
   3. Use service principal with appropriate rights
   ```

### **Forced Deletion Scenarios**:

1. **Stuck Resources**:
   ```
   For resources stuck in "Deleting" state:
   
   PowerShell:
   Remove-AzResource -ResourceId "/subscriptions/.../resourceName" -Force
   
   CLI:
   az resource delete --ids "/subscriptions/.../resourceName" --force
   ```

2. **Emergency Cleanup**:
   ```
   When normal deletion fails:
   
   1. Try CLI/PowerShell instead of portal
   2. Delete individual components manually
   3. Contact Azure support for stuck resources
   4. Use force flags (understand risks)
   ```

## 💰 Cost Verification After Deletion

### **Bước 5: Verify Cost Cleanup**

1. **Check Billing Impact**:
   ```
   Portal > Cost Management + Billing > Cost analysis
   
   Filter by:
   - Resource group: demo-vmss-{timestamp}
   - Time range: Last 7 days
   
   Verify:
   - Compute charges stopped
   - Storage charges eliminated (if disks deleted)
   - Network charges reduced
   - No ongoing autoscale evaluations
   ```

2. **Hidden Cost Sources**:
   ```
   Check for remaining charges:
   - Orphaned disks (not deleted with VMSS)
   - Reserved IP addresses
   - Storage accounts with data
   - Log Analytics data retention
   - Application Insights data
   - Backup retention policies
   ```

3. **Cost Monitoring Setup**:
   ```
   Set up alerts for unexpected charges:
   Portal > Cost Management > Budgets
   
   Create budget alert:
   - Name: "Demo Cleanup Verification"
   - Amount: $5 (very low threshold)
   - Alert condition: Forecasted cost > 100%
   - Alert recipients: Your email
   ```

## 📊 Deletion Verification Checklist

### **Complete Deletion Verification**:

```
✅ Virtual Machine Scale Set deleted
✅ All VM instances terminated
✅ OS disks deleted (verify in Disks service)
✅ Data disks handled appropriately
✅ Load balancer deleted
✅ Public IP address deleted
✅ Virtual network deleted
✅ Network security group deleted
✅ Storage account deleted (if created)
✅ Log Analytics workspace deleted
✅ Autoscale settings deleted
✅ Alert rules deleted
✅ Resource group deleted
✅ Cost billing stopped
✅ No orphaned resources remain
```

### **Final Verification Steps**:

1. **Resource Group Check**:
   ```
   Portal > Resource groups
   Verify: demo-vmss-{timestamp} không còn xuất hiện
   ```

2. **Billing Verification**:
   ```
   Portal > Cost Management + Billing
   Check: No ongoing charges from deleted resources
   ```

3. **Quota Recovery**:
   ```
   Portal > Subscriptions > Usage + quotas
   Verify: vCPU quota available increased
   ```

## ⏱️ Deletion Timeline

### **Expected Deletion Times**:

```
Individual Resource Deletion:
- Alert rules: 1-2 minutes
- Autoscale settings: 1-2 minutes  
- Load balancer: 2-5 minutes
- VMSS (2 instances): 5-10 minutes
- VMSS (10+ instances): 10-20 minutes
- Public IP: 1-2 minutes
- Network security group: 1-3 minutes
- Virtual network: 2-5 minutes
- Storage account: 2-10 minutes
- Log Analytics: 5-15 minutes

Complete Resource Group: 15-45 minutes total
```

### **Factors Affecting Deletion Time**:

```
Faster deletion:
- Smaller VMSS instance count
- Standard storage (vs Premium)
- Simple network configuration
- No complex dependencies

Slower deletion:
- Large VMSS instance count
- Premium storage with snapshots
- Complex network topologies
- Cross-resource dependencies
- Active traffic during deletion
```

## 💡 Best Practices cho Resource Cleanup

1. **Plan Ahead**: Document deletion procedures before creating resources
2. **Use Consistent Naming**: Makes identification and cleanup easier
3. **Resource Tagging**: Tag resources for easy identification and bulk operations
4. **Regular Cleanup**: Don't let test resources accumulate
5. **Cost Monitoring**: Set up billing alerts to catch missed deletions
6. **Backup First**: Always backup critical data before deletion
7. **Test in Non-Prod**: Practice deletion procedures in development environments
8. **Document Dependencies**: Keep track of resource relationships
9. **Use Automation**: Consider Infrastructure as Code for reproducible cleanup
10. **Verify Thoroughly**: Always confirm complete deletion and cost impact
