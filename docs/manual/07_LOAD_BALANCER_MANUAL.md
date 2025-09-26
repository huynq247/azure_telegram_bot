# Manual Azure Portal - 7. LOAD BALANCER MANAGEMENT

## 📋 Tổng quan
Hướng dẫn cách quản lý và monitor Azure Load Balancer bằng tay qua Azure Portal, bao gồm configuration, health monitoring, troubleshooting và performance optimization.

## 🔄 Nguyên lý hoạt động Azure Load Balancer

### Load Balancer Architecture
Azure Load Balancer hoạt động ở Layer 4 (Transport Layer) của OSI model và sử dụng các thành phần sau:

```
Internet/VNet Traffic → Frontend IP → Load Balancing Rules → Backend Pool → Health Probes → Target VMs
```

### Core Components

#### **1. Frontend IP Configuration**
- **Public IP**: Nhận traffic từ Internet
- **Private IP**: Nhận traffic từ VNet internal
- **Multiple IPs**: Support multiple services trên cùng load balancer
- **Zone Redundancy**: Distribute across availability zones

#### **2. Backend Address Pool**
- **Dynamic Membership**: VMs tự động add/remove via VMSS
- **Static Assignment**: Manually assign specific VMs
- **Cross-Region**: Support VMs từ multiple regions (Global LB)
- **Health-based**: Chỉ route traffic đến healthy instances

#### **3. Load Balancing Rules**
- **Port Mapping**: Frontend port → Backend port translation
- **Protocol Support**: TCP, UDP protocols
- **Distribution Algorithm**: 5-tuple hash (default), Source IP affinity
- **Session Persistence**: Sticky sessions configuration

#### **4. Health Probes**
- **TCP Probe**: Simple port connectivity check
- **HTTP/HTTPS Probe**: Application-level health validation
- **Custom Endpoints**: Specific health check URLs
- **Probe Frequency**: Configurable intervals và thresholds

#### **5. Inbound NAT Rules**
- **Direct Access**: Port forwarding to specific VMs
- **Management Access**: SSH/RDP access through load balancer
- **Port Range**: Multiple ports to single backend

### Load Balancing Algorithms

#### **Default Hash-based Distribution (5-tuple)**
```
Hash Input: 
- Source IP address
- Source port
- Destination IP address  
- Destination port
- Protocol type

Result: Consistent distribution across healthy backends
Use case: Most applications, good performance
```

#### **Source IP Affinity (2-tuple)**
```
Hash Input:
- Source IP address
- Destination IP address

Result: Same client always goes to same backend
Use case: Session-based applications, shopping carts
```

#### **Source IP and Protocol Affinity (3-tuple)**
```
Hash Input:
- Source IP address
- Destination IP address
- Protocol

Result: Protocol-aware session affinity
Use case: Mixed TCP/UDP applications
```

### Health Probe Logic

#### **Probe Decision Flow**
```
1. Send probe request to backend
2. Wait for response (within timeout)
3. Check response criteria:
   - TCP: Connection successful
   - HTTP: Status code 200 (configurable)
   - HTTPS: SSL handshake + status code
4. Update backend health state
5. Route traffic only to healthy backends
```

#### **Health State Transitions**
```
Unknown → Probing → Up (healthy)
Up → Down (unhealthy) after consecutive failures
Down → Up after consecutive successes
```

### Traffic Flow và Processing

#### **Inbound Traffic Processing**
```
1. Packet arrives at frontend IP
2. Load balancer applies distribution algorithm
3. Selects healthy backend from pool
4. Rewrites destination IP/port (if needed)
5. Forwards packet to selected backend
6. Maintains flow state for return traffic
```

#### **Return Traffic Optimization**
```
Direct Server Return (DSR):
- Backend responds directly to client
- Bypasses load balancer for return traffic
- Reduces load balancer bottleneck
- Requires special configuration
```

## 🔧 Thao tác Manual trên Azure Portal

### **Bước 1: Xem Load Balancer Overview**

1. **Navigate to Load Balancer**:
   ```
   Portal > Load balancers > demo-vmss-lb
   ```

2. **Overview Information**:
   ```
   Basic Details:
   - Name: demo-vmss-lb
   - Resource group: demo-vmss-{timestamp}
   - Location: East US
   - SKU: Standard/Basic
   - Type: Public/Internal
   - Subscription: Your subscription
   
   Key Metrics (at-a-glance):
   - Data path availability: 99.99%
   - Health probe status: 2/2 healthy  
   - Byte count: 1.2 GB (last hour)
   - Packet count: 2.5M (last hour)
   ```

3. **Quick Health Check**:
   ```
   Overview page shows:
   ✅ Frontend IP configurations: Active
   ✅ Backend pools: 2 healthy instances
   ✅ Health probes: All passing
   ✅ Load balancing rules: 2 active rules
   ```

### **Bước 2: Monitor Backend Pool Health**

1. **Backend Pool Status**:
   ```
   Portal > Load balancer > Backend pools
   
   Pool Information:
   - Pool name: demo-vmss-bepool
   - Associated with: demo-vmss
   - Backend targets: Network IP configurations
   - Health status: Healthy/Unhealthy count
   ```

2. **Individual Backend Health**:
   ```
   Click on backend pool name
   
   Backend Address Details:
   - IP Address: 10.0.0.4, 10.0.0.5
   - Network Interface: demo-vmss-nic-0, demo-vmss-nic-1
   - Virtual Machine: demo-vmss_0, demo-vmss_1
   - Health Probe Status: Up/Down
   - Last Probe Time: Timestamp
   ```

3. **Health Probe Configuration**:
   ```
   Portal > Load balancer > Health probes
   
   Probe Settings:
   - Name: tcpProbe/httpProbe
   - Protocol: TCP/HTTP/HTTPS
   - Port: 80, 443, 8080, etc.
   - Interval: 15 seconds (default)
   - Unhealthy threshold: 2 consecutive failures
   - Used by: Load balancing rules list
   ```

### **Bước 3: Analyze Load Balancing Rules**

1. **View Active Rules**:
   ```
   Portal > Load balancer > Load balancing rules
   
   Rule Configuration:
   - Name: LBRule-HTTP
   - Frontend IP: LoadBalancerFrontEnd
   - Protocol: TCP
   - Frontend Port: 80
   - Backend Pool: demo-vmss-bepool  
   - Backend Port: 80
   - Session persistence: None
   - Idle timeout: 4 minutes
   - Floating IP: Disabled
   - Health probe: tcpProbe
   ```

2. **Rule Performance Analysis**:
   ```
   For each rule, check:
   - Is traffic being distributed evenly?
   - Are all backends receiving requests?
   - Is session persistence working correctly?
   - Are there any failed connections?
   ```

3. **Create Additional Rules** (if needed):
   ```
   + Add load balancing rule
   
   HTTPS Rule Example:
   - Name: LBRule-HTTPS
   - Frontend IP: LoadBalancerFrontEnd  
   - Protocol: TCP
   - Frontend Port: 443
   - Backend Port: 443
   - Backend Pool: demo-vmss-bepool
   - Health Probe: httpsProbe (create if needed)
   - Session persistence: Client IP (if needed)
   ```

### **Bước 4: Performance Monitoring**

1. **Access Metrics Dashboard**:
   ```
   Portal > Load balancer > Metrics
   
   Key Metrics to Monitor:
   
   Availability Metrics:
   - Data Path Availability: Should be > 99.9%
   - Health Probe Status: Healthy backend count
   
   Traffic Metrics:
   - Byte Count: Total data transferred
   - Packet Count: Total packets processed
   - SYN Count: New connection attempts
   
   Performance Metrics:
   - SNAT Connection Count: Outbound connections
   - Allocated SNAT Ports: SNAT port usage
   - Used SNAT Ports: Current SNAT utilization
   ```

2. **Create Performance Dashboard**:
   ```
   + Add metric chart
   
   Chart 1: Data Path Availability
   - Metric: Data Path Availability
   - Aggregation: Average
   - Time range: Last 24 hours
   - Chart type: Line chart
   - Threshold line: 99.9% (SLA baseline)
   
   Chart 2: Backend Health
   - Metric: Health Probe Status
   - Split by: Backend IP Address
   - Aggregation: Average
   - Shows individual backend health over time
   
   Chart 3: Traffic Volume
   - Metric: Byte Count
   - Aggregation: Total
   - Time grain: 5 minutes
   - Shows traffic patterns
   
   Chart 4: Connection Rate
   - Metric: SYN Count  
   - Aggregation: Total
   - Shows new connection patterns
   ```

3. **Set Performance Alerts**:
   ```
   Portal > Load balancer > Alerts > + New alert rule
   
   Critical Alert - Availability:
   Condition: Data Path Availability < 99%
   Evaluation: 5 minutes
   Action: Email/SMS notification
   
   Warning Alert - Backend Health:
   Condition: Health Probe Status < 1 (all backends down)
   Evaluation: 2 minutes  
   Action: Immediate notification
   
   Info Alert - High Traffic:
   Condition: Byte Count > 10 GB per hour
   Evaluation: 1 hour
   Action: Email notification for capacity planning
   ```

### **Bước 5: Troubleshooting Issues**

#### **A. Backend Health Issues**

1. **Diagnose Unhealthy Backends**:
   ```
   Symptoms: Health probe status shows "Down"
   
   Investigation Steps:
   1. Check backend pool status
   2. Verify health probe configuration
   3. Test connectivity to backend manually
   4. Check application health on backend VM
   5. Review NSG rules and firewall settings
   ```

2. **Test Backend Connectivity**:
   ```
   Portal > Virtual machines > demo-vmss_0
   Left menu > Connect > Bastion/SSH
   
   Manual health check:
   ```
   ```bash
   # Test if application is running
   curl localhost:80
   
   # Check if port is listening
   netstat -tlnp | grep :80
   
   # Test from load balancer perspective
   curl -I http://10.0.0.4:80
   
   # Check service status
   systemctl status nginx
   systemctl status apache2
   ```

3. **Fix Common Health Probe Issues**:
   ```
   Issue: HTTP probe returning 404
   Solution: Update probe path to valid endpoint
   
   Issue: TCP probe timing out
   Solution: Check if service is listening on correct port
   
   Issue: Intermittent failures
   Solution: Increase probe interval or decrease threshold
   ```

#### **B. Performance Issues**

1. **High Latency Diagnosis**:
   ```
   Symptoms: Slow response times
   
   Check:
   - Backend VM CPU/Memory utilization
   - Network bandwidth utilization
   - Application response times
   - Database performance (if applicable)
   
   Portal paths:
   - VM Metrics: Portal > Virtual machines > Metrics
   - Network Metrics: Portal > Load balancer > Metrics
   - Application Insights: If configured
   ```

2. **Uneven Load Distribution**:
   ```
   Symptoms: Some backends overloaded, others idle
   
   Possible causes:
   - Session affinity enabled inappropriately
   - Application-level stickiness
   - Unhealthy backends reducing pool size
   - Client connection patterns
   
   Solutions:
   - Review load distribution algorithm
   - Check session persistence settings
   - Monitor backend health consistency
   - Analyze client IP distribution
   ```

3. **SNAT Port Exhaustion**:
   ```
   Symptoms: Connection failures, 502 errors
   
   Detection:
   Portal > Load balancer > Metrics > Used SNAT Ports
   
   Warning threshold: > 50,000 ports
   Critical threshold: > 60,000 ports
   
   Solutions:
   1. Add more frontend IPs to increase SNAT port pool
   2. Configure outbound rules for better port management
   3. Use multiple load balancers
   4. Implement connection pooling in applications
   ```

#### **C. Connectivity Issues**

1. **Frontend Connectivity Problems**:
   ```
   Symptoms: Cannot reach load balancer from Internet
   
   Check:
   - Public IP address assignment
   - DNS resolution (if using domain name)
   - NSG rules allowing inbound traffic
   - Azure Firewall rules (if applicable)
   - DDoS protection settings
   
   Test:
   ```
   ```bash
   # Test public IP connectivity
   ping {public-ip}
   telnet {public-ip} 80
   
   # Test from different locations
   curl -I http://{public-ip}
   curl -I http://{dns-name}
   ```

2. **Backend Communication Issues**:
   ```
   Symptoms: Load balancer healthy but application errors
   
   Check:
   - Backend application logs
   - Database connectivity from backends
   - Inter-service communication
   - Outbound Internet connectivity (if needed)
   
   Test backend-to-backend communication:
   ```
   ```bash
   # From one backend to another
   curl http://10.0.0.5:80
   
   # Database connectivity
   telnet database-server 3306
   telnet database-server 1433
   
   # External service connectivity
   curl https://api.externalservice.com
   ```

### **Bước 6: Advanced Configuration**

#### **A. Configure Outbound Rules**

1. **Create Outbound Rule**:
   ```
   Portal > Load balancer > Outbound rules > + Add
   
   Basic Configuration:
   - Name: OutboundRule-Default
   - IP Version: IPv4
   - Frontend IP: Select from available IPs
   - Protocol: All/TCP/UDP
   - Backend Pool: demo-vmss-bepool
   
   Port Allocation:
   - Port allocation: Manual port allocation
   - Outbound ports per instance: 1024
   - Idle timeout: 4 minutes
   - Enable TCP Reset: Yes
   ```

2. **Multiple Frontend IPs for SNAT**:
   ```
   Portal > Load balancer > Frontend IP configuration > + Add
   
   Additional IP Configuration:
   - Name: LoadBalancerFrontEnd2
   - IP type: IP address
   - Public IP: Create new or select existing
   - Availability zone: Zone-redundant
   
   This increases SNAT port pool:
   - 1 Frontend IP: 64,000 SNAT ports
   - 2 Frontend IPs: 128,000 SNAT ports
   - etc.
   ```

#### **B. Configure Inbound NAT Rules**

1. **SSH Access Rule**:
   ```
   Portal > Load balancer > Inbound NAT rules > + Add
   
   SSH to Instance 0:
   - Name: SSH-Instance-0
   - Frontend IP: LoadBalancerFrontEnd
   - Protocol: TCP
   - Frontend Port: 2200
   - Target: demo-vmss_0
   - Backend Port: 22
   - Idle timeout: 4 minutes
   
   SSH to Instance 1:
   - Name: SSH-Instance-1
   - Frontend Port: 2201
   - Target: demo-vmss_1
   - Backend Port: 22
   ```

2. **Management Port Access**:
   ```
   RDP Access (Windows VMs):
   - Frontend Port: 3389
   - Backend Port: 3389
   - Protocol: TCP
   
   Custom Application Ports:
   - Frontend Port: 8080
   - Backend Port: 8080
   - For management interfaces
   ```

#### **C. Configure Session Persistence**

1. **Client IP Affinity**:
   ```
   Portal > Load balancer > Load balancing rules > LBRule-HTTP
   
   Session persistence options:
   
   None (Default):
   - No session stickiness
   - Best load distribution
   - Use for stateless applications
   
   Client IP (2-tuple):
   - Same client IP → same backend
   - Use for session-based apps
   - Good for shopping carts, user sessions
   
   Client IP and Protocol (3-tuple):
   - Same client IP + protocol → same backend
   - Use for complex applications
   - Handles TCP/UDP separately
   ```

### **Bước 7: Security Configuration**

1. **Network Security Groups**:
   ```
   Portal > Load balancer > Overview > Associated NSGs
   
   Required NSG Rules:
   
   Inbound Rules:
   - Allow HTTP: Source Any, Port 80, Protocol TCP
   - Allow HTTPS: Source Any, Port 443, Protocol TCP
   - Allow Health Probes: Source AzureLoadBalancer, Any Port
   
   Outbound Rules:
   - Allow Internet: For backend VMs to access external services
   - Allow VNet: For inter-subnet communication
   ```

2. **DDoS Protection**:
   ```
   Portal > Public IP addresses > demo-vmss-pip
   
   DDoS Protection:
   - Basic: Included automatically, basic mitigation
   - Standard: Advanced protection, cost extra
   
   Configuration:
   - DDoS protection plan: Select existing or create new
   - Mitigation policies: Automatic based on traffic patterns
   - Real-time monitoring: Available in portal
   ```

3. **SSL/TLS Termination**:
   ```
   Note: Standard Load Balancer doesn't terminate SSL
   
   Options for SSL:
   1. Application Gateway: Layer 7 with SSL termination
   2. Backend SSL: VMs handle SSL directly
   3. Azure Front Door: Global SSL termination
   
   For demo purposes, backends handle HTTP only
   ```

## 📊 Performance Optimization

### **Optimization Strategies**

1. **Backend Pool Optimization**:
   ```
   Best Practices:
   - Maintain even number of backends per availability zone
   - Monitor individual backend performance
   - Remove consistently slow backends
   - Scale backend capacity based on load patterns
   ```

2. **Health Probe Optimization**:
   ```
   Optimal Settings:
   - HTTP probes for application-level health
   - Probe interval: 15-30 seconds (balance responsiveness vs overhead)
   - Unhealthy threshold: 2-3 failures
   - Custom health endpoints: /health, /status
   
   Avoid:
   - Too frequent probes (creates load)
   - Too sensitive thresholds (false positives)
   - Root path probes (may be cached)
   ```

3. **Load Distribution Optimization**:
   ```
   Algorithm Selection:
   - Default (5-tuple): Best for most scenarios
   - Source IP: Only if session persistence required
   - Monitor distribution metrics to verify effectiveness
   
   Session Persistence:
   - Avoid unless absolutely necessary
   - Can cause uneven load distribution
   - Consider application-level session management instead
   ```

## 💰 Cost Optimization

### **Load Balancer Costs**

1. **SKU Comparison**:
   ```
   Basic Load Balancer:
   - Cost: Free
   - Availability zones: No
   - SLA: None
   - Backend pool size: Up to 300 instances
   - Health probes: TCP, HTTP
   - Use case: Development, testing
   
   Standard Load Balancer:
   - Cost: ~$18.25/month (base) + data processing
   - Availability zones: Yes
   - SLA: 99.99%
   - Backend pool size: Up to 1000 instances  
   - Health probes: TCP, HTTP, HTTPS
   - Advanced features: Outbound rules, HA Ports
   - Use case: Production workloads
   ```

2. **Cost Optimization Tips**:
   ```
   Data Processing Costs:
   - $0.005 per GB processed (Standard LB)
   - Monitor data transfer volumes
   - Use internal load balancers when possible
   - Optimize application payload sizes
   
   Public IP Costs:
   - Static IP: ~$3.65/month
   - Use single IP for multiple services when possible
   - Delete unused public IPs
   
   Multi-region Considerations:
   - Data transfer between regions incurs charges
   - Use regional load balancers when possible
   ```

## 🎯 Monitoring và Alerting Best Practices

### **Key Metrics to Monitor**

1. **Availability Metrics**:
   ```
   Data Path Availability:
   - Target: > 99.9%
   - Alert threshold: < 99%
   - Critical threshold: < 95%
   
   Backend Health:
   - Monitor individual backend status
   - Alert when < 50% backends healthy
   - Critical when all backends unhealthy
   ```

2. **Performance Metrics**:
   ```
   Response Time:
   - Monitor application response times
   - Set baselines and trend analysis
   - Alert on significant deviations
   
   Throughput:
   - Monitor byte count trends
   - Identify traffic patterns
   - Plan capacity accordingly
   
   Connection Metrics:
   - SNAT port usage < 80%
   - Connection success rate > 99%
   - Failed connection alerts
   ```

3. **Alert Configuration**:
   ```
   Critical Alerts (Immediate Response):
   - All backends unhealthy
   - Data path availability < 95%
   - SNAT port exhaustion > 90%
   
   Warning Alerts (Investigation Required):
   - Backend health degraded
   - High latency trends
   - Unusual traffic patterns
   
   Info Alerts (Monitoring):
   - Traffic volume changes
   - Configuration changes
   - Planned maintenance
   ```

## 💡 Best Practices Summary

1. **Health Monitoring**: Regular health probe validation và backend performance monitoring
2. **Performance Tuning**: Optimize probe settings và load distribution algorithms  
3. **Security**: Proper NSG configuration và DDoS protection
4. **Scalability**: Plan for SNAT port limits và backend capacity
5. **Cost Management**: Choose appropriate SKU và monitor data transfer costs
6. **Documentation**: Document configuration changes và troubleshooting procedures
7. **Testing**: Regular DR testing và performance validation
8. **Automation**: Use Infrastructure as Code for consistent deployments
