# Azure VMSS Bot - 7. LOAD BALANCER MANAGEMENT

## 📋 Tổng quan
Hướng dẫn sử dụng Telegram bot để quản lý Azure Load Balancer trong VMSS infrastructure, bao gồm monitoring, configuration và troubleshooting.

## 🏗️ Nguyên lý hoạt động Load Balancer

### Azure Load Balancer Architecture
- **Frontend IP Configuration**: Public/Private IP endpoints nhận traffic
- **Backend Pool**: Tập hợp các VMs/instances xử lý requests
- **Load Balancing Rules**: Định nghĩa cách distribute traffic
- **Health Probes**: Kiểm tra health của backend instances
- **Inbound NAT Rules**: Direct port mapping cho specific instances

### Load Balancing Methods
```
Distribution Algorithms:
1. Hash-based (5-tuple): Source IP, Source Port, Destination IP, Destination Port, Protocol
2. Source IP affinity (Session persistence): Same client → same backend
3. Round Robin: Even distribution across healthy backends
```

### Health Probe Types
```
TCP Probe: Kiểm tra port connectivity
HTTP Probe: HTTP GET request với expected response code
HTTPS Probe: HTTPS GET request với SSL validation
```

## 🤖 Bot Implementation

### Load Balancer Service Class

```python
# services/load_balancer_service.py
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.network.models import *
from typing import Dict, List, Optional
import logging

class LoadBalancerService:
    def __init__(self, credential, subscription_id: str):
        self.network_client = NetworkManagementClient(credential, subscription_id)
        self.logger = logging.getLogger(__name__)
        
    async def get_load_balancer_info(self, resource_group: str, lb_name: str) -> Dict:
        """Get comprehensive load balancer information"""
        try:
            lb = self.network_client.load_balancers.get(resource_group, lb_name)
            
            # Get backend pool health
            backend_health = await self._get_backend_pool_health(
                resource_group, lb_name
            )
            
            # Get load balancer metrics
            metrics = await self._get_load_balancer_metrics(
                resource_group, lb_name
            )
            
            return {
                'name': lb.name,
                'resource_group': resource_group,
                'location': lb.location,
                'sku': lb.sku.name if lb.sku else 'Basic',
                'tier': lb.sku.tier if lb.sku else 'Regional',
                'provisioning_state': lb.provisioning_state,
                'frontend_ips': self._extract_frontend_ips(lb),
                'backend_pools': self._extract_backend_pools(lb),
                'load_balancing_rules': self._extract_lb_rules(lb),
                'health_probes': self._extract_health_probes(lb),
                'inbound_nat_rules': self._extract_nat_rules(lb),
                'backend_health': backend_health,
                'metrics': metrics,
                'tags': lb.tags or {}
            }
            
        except Exception as e:
            self.logger.error(f"Error getting load balancer info: {str(e)}")
            raise
    
    def _extract_frontend_ips(self, lb) -> List[Dict]:
        """Extract frontend IP configurations"""
        frontend_ips = []
        
        for frontend in lb.frontend_ip_configurations or []:
            ip_info = {
                'name': frontend.name,
                'provisioning_state': frontend.provisioning_state,
                'private_ip_allocation': frontend.private_ip_allocation_method,
                'availability_zone': frontend.zones or []
            }
            
            if frontend.public_ip_address:
                # Get public IP details
                public_ip = self._get_public_ip_details(frontend.public_ip_address.id)
                ip_info.update({
                    'type': 'Public',
                    'ip_address': public_ip.get('ip_address'),
                    'dns_name': public_ip.get('dns_name'),
                    'allocation_method': public_ip.get('allocation_method')
                })
            elif frontend.private_ip_address:
                ip_info.update({
                    'type': 'Private',
                    'ip_address': frontend.private_ip_address,
                    'subnet_id': frontend.subnet.id if frontend.subnet else None
                })
            
            frontend_ips.append(ip_info)
        
        return frontend_ips
    
    def _extract_backend_pools(self, lb) -> List[Dict]:
        """Extract backend pool configurations"""
        backend_pools = []
        
        for pool in lb.backend_address_pools or []:
            pool_info = {
                'name': pool.name,
                'provisioning_state': pool.provisioning_state,
                'backend_addresses': [],
                'load_balancer_backend_addresses': []
            }
            
            # Extract backend IP configurations (for VMSS)
            if pool.backend_ip_configurations:
                for backend_ip in pool.backend_ip_configurations:
                    pool_info['backend_addresses'].append({
                        'id': backend_ip.id,
                        'name': backend_ip.name if hasattr(backend_ip, 'name') else 'Unknown'
                    })
            
            # Extract load balancer backend addresses (for individual VMs)
            if hasattr(pool, 'load_balancer_backend_addresses'):
                for backend_addr in pool.load_balancer_backend_addresses or []:
                    pool_info['load_balancer_backend_addresses'].append({
                        'name': backend_addr.name,
                        'ip_address': backend_addr.ip_address,
                        'virtual_network': backend_addr.virtual_network.id if backend_addr.virtual_network else None
                    })
            
            backend_pools.append(pool_info)
        
        return backend_pools
    
    def _extract_lb_rules(self, lb) -> List[Dict]:
        """Extract load balancing rules"""
        rules = []
        
        for rule in lb.load_balancing_rules or []:
            rule_info = {
                'name': rule.name,
                'provisioning_state': rule.provisioning_state,
                'protocol': rule.protocol,
                'frontend_port': rule.frontend_port,
                'backend_port': rule.backend_port,
                'enable_floating_ip': rule.enable_floating_ip,
                'idle_timeout_minutes': rule.idle_timeout_in_minutes,
                'load_distribution': rule.load_distribution,
                'disable_outbound_snat': rule.disable_outbound_snat,
                'frontend_ip_configuration': rule.frontend_ip_configuration.id.split('/')[-1] if rule.frontend_ip_configuration else None,
                'backend_address_pool': rule.backend_address_pool.id.split('/')[-1] if rule.backend_address_pool else None,
                'probe': rule.probe.id.split('/')[-1] if rule.probe else None
            }
            rules.append(rule_info)
        
        return rules
    
    def _extract_health_probes(self, lb) -> List[Dict]:
        """Extract health probe configurations"""
        probes = []
        
        for probe in lb.probes or []:
            probe_info = {
                'name': probe.name,
                'provisioning_state': probe.provisioning_state,
                'protocol': probe.protocol,
                'port': probe.port,
                'interval_seconds': probe.interval_in_seconds,
                'number_of_probes': probe.number_of_probes,
                'probe_threshold': probe.probe_threshold
            }
            
            if probe.protocol.lower() in ['http', 'https']:
                probe_info.update({
                    'request_path': probe.request_path,
                    'expected_status_codes': getattr(probe, 'expected_status_codes', [])
                })
            
            probes.append(probe_info)
        
        return probes
    
    def _extract_nat_rules(self, lb) -> List[Dict]:
        """Extract inbound NAT rules"""
        nat_rules = []
        
        for rule in lb.inbound_nat_rules or []:
            rule_info = {
                'name': rule.name,
                'provisioning_state': rule.provisioning_state,
                'protocol': rule.protocol,
                'frontend_port': rule.frontend_port,
                'backend_port': rule.backend_port,
                'enable_floating_ip': rule.enable_floating_ip,
                'idle_timeout_minutes': rule.idle_timeout_in_minutes,
                'enable_tcp_reset': rule.enable_tcp_reset,
                'frontend_ip_configuration': rule.frontend_ip_configuration.id.split('/')[-1] if rule.frontend_ip_configuration else None,
                'backend_ip_configuration': rule.backend_ip_configuration.id if rule.backend_ip_configuration else None
            }
            nat_rules.append(rule_info)
        
        return nat_rules
    
    async def _get_backend_pool_health(self, resource_group: str, lb_name: str) -> Dict:
        """Get backend pool health status"""
        try:
            # Get load balancer backend health
            backend_health = self.network_client.load_balancers.list_backend_health(
                resource_group, lb_name
            )
            
            health_info = {
                'overall_status': 'Healthy',
                'backend_pools': []
            }
            
            unhealthy_count = 0
            total_backends = 0
            
            if hasattr(backend_health, 'backend_address_pools'):
                for pool in backend_health.backend_address_pools:
                    pool_health = {
                        'name': pool.backend_address_pool.id.split('/')[-1],
                        'backends': []
                    }
                    
                    if hasattr(pool, 'backend_addresses'):
                        for backend in pool.backend_addresses:
                            total_backends += 1
                            backend_info = {
                                'ip_address': backend.ip_address,
                                'network_interface_id': backend.network_interface_ip_configuration.id if backend.network_interface_ip_configuration else None,
                                'health_state': backend.health
                            }
                            
                            if backend.health != 'Up':
                                unhealthy_count += 1
                            
                            pool_health['backends'].append(backend_info)
                    
                    health_info['backend_pools'].append(pool_health)
            
            # Determine overall health status
            if total_backends == 0:
                health_info['overall_status'] = 'No Backends'
            elif unhealthy_count == total_backends:
                health_info['overall_status'] = 'All Unhealthy'
            elif unhealthy_count > 0:
                health_info['overall_status'] = 'Partially Healthy'
            
            health_info['healthy_backends'] = total_backends - unhealthy_count
            health_info['total_backends'] = total_backends
            
            return health_info
            
        except Exception as e:
            self.logger.warning(f"Could not get backend health: {str(e)}")
            return {'overall_status': 'Unknown', 'backend_pools': []}
    
    async def _get_load_balancer_metrics(self, resource_group: str, lb_name: str) -> Dict:
        """Get load balancer performance metrics"""
        try:
            from services.metrics_service import MetricsService
            metrics_service = MetricsService(self.network_client._config.credential, 
                                           self.network_client._config.subscription_id)
            
            # Define load balancer metrics to collect
            lb_metrics = [
                'ByteCount',
                'PacketCount', 
                'SYNCount',
                'VipAvailability',
                'DipAvailability',
                'SNATConnectionCount',
                'AllocatedSnatPorts',
                'UsedSnatPorts'
            ]
            
            metrics_data = {}
            resource_id = f"/subscriptions/{self.network_client._config.subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.Network/loadBalancers/{lb_name}"
            
            for metric_name in lb_metrics:
                try:
                    metric_result = await metrics_service.get_metrics(
                        resource_id=resource_id,
                        metric_names=[metric_name],
                        timespan='PT1H',  # Last 1 hour
                        interval='PT5M',  # 5-minute intervals
                        aggregation='Average'
                    )
                    
                    if metric_result.get('metrics'):
                        latest_value = metric_result['metrics'][0].get('latest_value')
                        metrics_data[metric_name] = {
                            'current_value': latest_value,
                            'unit': metric_result['metrics'][0].get('unit', ''),
                            'timestamp': metric_result['metrics'][0].get('latest_timestamp')
                        }
                
                except Exception as metric_error:
                    self.logger.warning(f"Could not get metric {metric_name}: {str(metric_error)}")
                    continue
            
            return metrics_data
            
        except Exception as e:
            self.logger.warning(f"Could not get load balancer metrics: {str(e)}")
            return {}
    
    def _get_public_ip_details(self, public_ip_id: str) -> Dict:
        """Get public IP address details"""
        try:
            # Parse public IP resource info from ID
            parts = public_ip_id.split('/')
            resource_group = parts[4]
            public_ip_name = parts[-1]
            
            public_ip = self.network_client.public_ip_addresses.get(
                resource_group, public_ip_name
            )
            
            return {
                'ip_address': public_ip.ip_address,
                'dns_name': public_ip.dns_settings.fqdn if public_ip.dns_settings else None,
                'allocation_method': public_ip.public_ip_allocation_method,
                'version': public_ip.public_ip_address_version,
                'sku': public_ip.sku.name if public_ip.sku else 'Basic'
            }
            
        except Exception as e:
            self.logger.warning(f"Could not get public IP details: {str(e)}")
            return {}
    
    async def test_backend_connectivity(self, resource_group: str, lb_name: str, 
                                      backend_ip: str, port: int) -> Dict:
        """Test connectivity to specific backend"""
        try:
            # This would typically use Network Watcher connectivity check
            # For demo purposes, we'll simulate the test
            
            import socket
            import time
            
            start_time = time.time()
            
            try:
                # Attempt TCP connection
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)  # 5 second timeout
                result = sock.connect_ex((backend_ip, port))
                sock.close()
                
                end_time = time.time()
                response_time = round((end_time - start_time) * 1000, 2)  # milliseconds
                
                if result == 0:
                    return {
                        'status': 'Success',
                        'response_time_ms': response_time,
                        'error': None
                    }
                else:
                    return {
                        'status': 'Failed',
                        'response_time_ms': response_time,
                        'error': f'Connection failed (error code: {result})'
                    }
                    
            except socket.timeout:
                return {
                    'status': 'Failed',
                    'response_time_ms': 5000,
                    'error': 'Connection timeout'
                }
            except Exception as e:
                return {
                    'status': 'Failed', 
                    'response_time_ms': None,
                    'error': str(e)
                }
                
        except Exception as e:
            self.logger.error(f"Error testing backend connectivity: {str(e)}")
            return {
                'status': 'Error',
                'response_time_ms': None,
                'error': str(e)
            }
    
    async def get_load_balancer_troubleshooting_info(self, resource_group: str, 
                                                   lb_name: str) -> Dict:
        """Get comprehensive troubleshooting information"""
        try:
            lb_info = await self.get_load_balancer_info(resource_group, lb_name)
            
            troubleshooting_info = {
                'load_balancer': lb_info,
                'health_checks': [],
                'connectivity_tests': [],
                'recommendations': []
            }
            
            # Health check analysis
            backend_health = lb_info.get('backend_health', {})
            if backend_health.get('overall_status') != 'Healthy':
                troubleshooting_info['recommendations'].append(
                    "⚠️ Backend health issues detected. Check health probe configuration and backend services."
                )
            
            # SNAT port usage analysis
            metrics = lb_info.get('metrics', {})
            snat_usage = metrics.get('UsedSnatPorts', {})
            if snat_usage.get('current_value', 0) > 50000:  # High SNAT usage
                troubleshooting_info['recommendations'].append(
                    "🔶 High SNAT port usage detected. Consider using outbound rules or multiple frontend IPs."
                )
            
            # Connectivity tests for each backend
            for pool in lb_info.get('backend_pools', []):
                for backend in pool.get('backend_addresses', []):
                    # Test connectivity to common ports
                    for port in [80, 443, 8080]:
                        if 'ip_address' in backend:
                            connectivity_result = await self.test_backend_connectivity(
                                resource_group, lb_name, backend['ip_address'], port
                            )
                            
                            troubleshooting_info['connectivity_tests'].append({
                                'backend_ip': backend['ip_address'],
                                'port': port,
                                'result': connectivity_result
                            })
            
            return troubleshooting_info
            
        except Exception as e:
            self.logger.error(f"Error getting troubleshooting info: {str(e)}")
            raise
```

### Bot Handler Integration

```python
# handlers/callback_handlers.py - Load Balancer handlers
async def handle_load_balancer_info(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle load balancer information request"""
    query = update.callback_query
    await query.answer()
    
    try:
        current_rg = self.vmss_service._get_current_resource_group()
        if not current_rg:
            await query.edit_message_text("❌ Không tìm thấy resource group hiện tại.")
            return
        
        # Find load balancer in resource group
        lb_name = await self._find_load_balancer_name(current_rg)
        if not lb_name:
            await query.edit_message_text("❌ Không tìm thấy Load Balancer trong resource group.")
            return
        
        await query.edit_message_text("🔄 Đang lấy thông tin Load Balancer...")
        
        # Get load balancer information
        lb_info = await self.load_balancer_service.get_load_balancer_info(current_rg, lb_name)
        
        # Format response message
        message = self._format_load_balancer_info(lb_info)
        
        # Create inline keyboard for additional actions
        keyboard = self._create_load_balancer_keyboard(current_rg, lb_name)
        
        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Error getting load balancer info: {str(e)}")
        await query.edit_message_text(f"❌ Lỗi khi lấy thông tin Load Balancer: {str(e)}")

def _format_load_balancer_info(self, lb_info: Dict) -> str:
    """Format load balancer information for display"""
    message = f"🔄 **Load Balancer Information**\n\n"
    message += f"**Tên:** {lb_info['name']}\n"
    message += f"**Trạng thái:** {lb_info['provisioning_state']}\n"
    message += f"**SKU:** {lb_info['sku']} ({lb_info['tier']})\n"
    message += f"**Vị trí:** {lb_info['location']}\n\n"
    
    # Frontend IP Configuration
    message += "**🌐 Frontend IPs:**\n"
    for frontend in lb_info['frontend_ips']:
        message += f"• {frontend['name']}: {frontend['ip_address']} ({frontend['type']})\n"
    
    # Backend Pool Status
    backend_health = lb_info.get('backend_health', {})
    message += f"\n**🎯 Backend Health:** {backend_health.get('overall_status', 'Unknown')}\n"
    
    if backend_health.get('total_backends', 0) > 0:
        healthy = backend_health.get('healthy_backends', 0)
        total = backend_health.get('total_backends', 0)
        message += f"• Healthy Backends: {healthy}/{total}\n"
    
    # Load Balancing Rules
    rules = lb_info.get('load_balancing_rules', [])
    if rules:
        message += f"\n**⚖️ Load Balancing Rules:**\n"
        for rule in rules[:3]:  # Show first 3 rules
            message += f"• {rule['name']}: {rule['protocol']} {rule['frontend_port']}→{rule['backend_port']}\n"
        
        if len(rules) > 3:
            message += f"• ... và {len(rules) - 3} rules khác\n"
    
    # Health Probes
    probes = lb_info.get('health_probes', [])
    if probes:
        message += f"\n**🏥 Health Probes:**\n"
        for probe in probes:
            message += f"• {probe['name']}: {probe['protocol']} port {probe['port']}\n"
            if probe['protocol'].lower() in ['http', 'https']:
                message += f"  Path: {probe.get('request_path', '/')}\n"
    
    # Performance Metrics
    metrics = lb_info.get('metrics', {})
    if metrics:
        message += f"\n**📊 Performance Metrics:**\n"
        
        if 'ByteCount' in metrics:
            byte_count = metrics['ByteCount']['current_value']
            message += f"• Data Transfer: {self._format_bytes(byte_count)}\n"
        
        if 'VipAvailability' in metrics:
            availability = metrics['VipAvailability']['current_value']
            message += f"• Availability: {availability:.2f}%\n"
        
        if 'SNATConnectionCount' in metrics:
            snat_count = metrics['SNATConnectionCount']['current_value']
            message += f"• SNAT Connections: {snat_count:,}\n"
    
    return message

def _create_load_balancer_keyboard(self, resource_group: str, lb_name: str) -> List[List[InlineKeyboardButton]]:
    """Create inline keyboard for load balancer actions"""
    keyboard = [
        [
            InlineKeyboardButton("🏥 Backend Health", callback_data=f"lb_health_{resource_group}_{lb_name}"),
            InlineKeyboardButton("📊 Metrics", callback_data=f"lb_metrics_{resource_group}_{lb_name}")
        ],
        [
            InlineKeyboardButton("🔧 Troubleshoot", callback_data=f"lb_troubleshoot_{resource_group}_{lb_name}"),
            InlineKeyboardButton("📋 Rules", callback_data=f"lb_rules_{resource_group}_{lb_name}")
        ],
        [
            InlineKeyboardButton("🔙 Quay lại", callback_data="main_menu")
        ]
    ]
    return keyboard

async def handle_load_balancer_health(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle backend health check request"""
    query = update.callback_query
    await query.answer()
    
    try:
        # Parse callback data
        parts = query.data.split('_')
        resource_group = parts[2]
        lb_name = parts[3]
        
        await query.edit_message_text("🔄 Đang kiểm tra health của backends...")
        
        lb_info = await self.load_balancer_service.get_load_balancer_info(resource_group, lb_name)
        backend_health = lb_info.get('backend_health', {})
        
        # Format health information
        message = f"🏥 **Backend Pool Health Status**\n\n"
        message += f"**Overall Status:** {backend_health.get('overall_status', 'Unknown')}\n"
        message += f"**Healthy Backends:** {backend_health.get('healthy_backends', 0)}/{backend_health.get('total_backends', 0)}\n\n"
        
        # Detail for each backend pool
        for pool in backend_health.get('backend_pools', []):
            message += f"**Pool: {pool['name']}**\n"
            
            if not pool.get('backends'):
                message += "• No backends configured\n\n"
                continue
            
            for backend in pool['backends']:
                health_icon = "✅" if backend['health_state'] == 'Up' else "❌"
                message += f"{health_icon} {backend['ip_address']} - {backend['health_state']}\n"
            
            message += "\n"
        
        # Create back button
        keyboard = [[InlineKeyboardButton("🔙 Quay lại LB Info", 
                                         callback_data=f"lb_info_{resource_group}_{lb_name}")]]
        
        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Error getting backend health: {str(e)}")
        await query.edit_message_text(f"❌ Lỗi khi kiểm tra backend health: {str(e)}")

async def handle_load_balancer_troubleshoot(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle load balancer troubleshooting"""
    query = update.callback_query
    await query.answer()
    
    try:
        parts = query.data.split('_')
        resource_group = parts[2]
        lb_name = parts[3]
        
        await query.edit_message_text("🔧 Đang phân tích và troubleshoot...")
        
        troubleshoot_info = await self.load_balancer_service.get_load_balancer_troubleshooting_info(
            resource_group, lb_name
        )
        
        message = f"🔧 **Load Balancer Troubleshooting**\n\n"
        
        # Health status summary
        lb_info = troubleshoot_info['load_balancer']
        backend_health = lb_info.get('backend_health', {})
        
        message += f"**Health Status:** {backend_health.get('overall_status', 'Unknown')}\n"
        
        # Recommendations
        recommendations = troubleshoot_info.get('recommendations', [])
        if recommendations:
            message += "\n**🔍 Recommendations:**\n"
            for rec in recommendations:
                message += f"{rec}\n"
        
        # Connectivity test results
        connectivity_tests = troubleshoot_info.get('connectivity_tests', [])
        if connectivity_tests:
            message += "\n**🌐 Connectivity Tests:**\n"
            failed_tests = [test for test in connectivity_tests if test['result']['status'] != 'Success']
            
            if failed_tests:
                message += f"❌ {len(failed_tests)} connectivity issues found:\n"
                for test in failed_tests[:5]:  # Show first 5 failed tests
                    message += f"• {test['backend_ip']}:{test['port']} - {test['result']['error']}\n"
            else:
                message += "✅ All connectivity tests passed\n"
        
        # Performance issues
        metrics = lb_info.get('metrics', {})
        snat_usage = metrics.get('UsedSnatPorts', {})
        if snat_usage.get('current_value', 0) > 50000:
            message += "\n⚠️ **Performance Issues:**\n"
            message += f"• High SNAT port usage: {snat_usage['current_value']:,} ports\n"
            message += "• Consider adding outbound rules or multiple frontend IPs\n"
        
        keyboard = [[InlineKeyboardButton("🔙 Quay lại LB Info", 
                                         callback_data=f"lb_info_{resource_group}_{lb_name}")]]
        
        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Error troubleshooting load balancer: {str(e)}")
        await query.edit_message_text(f"❌ Lỗi khi troubleshoot: {str(e)}")
```

## 📊 Data Models

### Load Balancer Information Model

```python
# models/load_balancer_models.py
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime

@dataclass
class FrontendIP:
    name: str
    type: str  # Public/Private
    ip_address: Optional[str]
    allocation_method: str
    dns_name: Optional[str] = None
    availability_zones: List[str] = None
    provisioning_state: str = "Unknown"

@dataclass  
class BackendAddress:
    ip_address: str
    health_state: str  # Up/Down/Unknown
    network_interface_id: Optional[str] = None
    response_time_ms: Optional[float] = None

@dataclass
class BackendPool:
    name: str
    provisioning_state: str
    backends: List[BackendAddress]
    health_status: str  # Healthy/Unhealthy/PartiallyHealthy

@dataclass
class LoadBalancingRule:
    name: str
    protocol: str  # TCP/UDP
    frontend_port: int
    backend_port: int
    frontend_ip: str
    backend_pool: str
    health_probe: Optional[str]
    load_distribution: str = "Default"  # Default/SourceIP/SourceIPProtocol
    idle_timeout_minutes: int = 4
    enable_floating_ip: bool = False

@dataclass
class HealthProbe:
    name: str
    protocol: str  # TCP/HTTP/HTTPS
    port: int
    interval_seconds: int = 15
    timeout_seconds: int = 31
    unhealthy_threshold: int = 2
    request_path: Optional[str] = None  # For HTTP/HTTPS probes
    expected_status_codes: List[int] = None

@dataclass
class LoadBalancerMetrics:
    availability_percentage: Optional[float] = None
    throughput_mbps: Optional[float] = None
    packet_rate: Optional[float] = None
    connection_count: Optional[int] = None
    snat_port_usage: Optional[int] = None
    failed_requests: Optional[int] = None
    timestamp: Optional[datetime] = None

@dataclass  
class LoadBalancerInfo:
    name: str
    resource_group: str
    location: str
    sku: str  # Basic/Standard
    tier: str  # Regional/Global
    provisioning_state: str
    frontend_ips: List[FrontendIP]
    backend_pools: List[BackendPool]
    load_balancing_rules: List[LoadBalancingRule]
    health_probes: List[HealthProbe]
    metrics: Optional[LoadBalancerMetrics] = None
    tags: Dict[str, str] = None
    
    @property
    def is_healthy(self) -> bool:
        """Check if load balancer is overall healthy"""
        if not self.backend_pools:
            return False
            
        return all(pool.health_status in ['Healthy', 'PartiallyHealthy'] 
                  for pool in self.backend_pools)
    
    @property
    def total_backends(self) -> int:
        """Get total number of backend instances"""
        return sum(len(pool.backends) for pool in self.backend_pools)
    
    @property
    def healthy_backends(self) -> int:
        """Get number of healthy backend instances"""
        return sum(len([backend for backend in pool.backends 
                       if backend.health_state == 'Up']) 
                  for pool in self.backend_pools)
```

## 🔄 Message Formatting

### Load Balancer Display Utilities

```python
# utils/load_balancer_formatter.py
from typing import Dict, List
from models.load_balancer_models import LoadBalancerInfo

class LoadBalancerFormatter:
    
    @staticmethod
    def format_load_balancer_summary(lb_info: LoadBalancerInfo) -> str:
        """Format load balancer summary for Telegram"""
        
        health_icon = "✅" if lb_info.is_healthy else "❌"
        
        message = f"{health_icon} **Load Balancer: {lb_info.name}**\n\n"
        message += f"**📍 Location:** {lb_info.location}\n"
        message += f"**⚙️ SKU:** {lb_info.sku} ({lb_info.tier})\n"
        message += f"**🔄 Status:** {lb_info.provisioning_state}\n\n"
        
        # Frontend IPs
        if lb_info.frontend_ips:
            message += "**🌐 Frontend IPs:**\n"
            for frontend_ip in lb_info.frontend_ips:
                ip_display = frontend_ip.ip_address or "Pending"
                message += f"• {frontend_ip.name}: `{ip_display}` ({frontend_ip.type})\n"
                if frontend_ip.dns_name:
                    message += f"  DNS: `{frontend_ip.dns_name}`\n"
        
        # Backend Health Summary
        message += f"\n**🎯 Backend Health:**\n"
        message += f"• Healthy: {lb_info.healthy_backends}/{lb_info.total_backends} instances\n"
        
        for pool in lb_info.backend_pools:
            pool_healthy = len([b for b in pool.backends if b.health_state == 'Up'])
            pool_total = len(pool.backends)
            status_icon = "✅" if pool_healthy == pool_total and pool_total > 0 else "⚠️" if pool_healthy > 0 else "❌"
            message += f"  {status_icon} {pool.name}: {pool_healthy}/{pool_total}\n"
        
        # Load Balancing Rules Summary
        if lb_info.load_balancing_rules:
            message += f"\n**⚖️ Load Balancing Rules:** {len(lb_info.load_balancing_rules)} rules\n"
            for rule in lb_info.load_balancing_rules[:2]:  # Show first 2 rules
                message += f"• {rule.protocol} {rule.frontend_port}→{rule.backend_port}\n"
            
            if len(lb_info.load_balancing_rules) > 2:
                message += f"• ... +{len(lb_info.load_balancing_rules) - 2} more rules\n"
        
        # Performance Metrics
        if lb_info.metrics:
            message += f"\n**📊 Performance:**\n"
            
            if lb_info.metrics.availability_percentage is not None:
                availability = lb_info.metrics.availability_percentage
                avail_icon = "✅" if availability > 99 else "⚠️" if availability > 95 else "❌"
                message += f"{avail_icon} Availability: {availability:.2f}%\n"
            
            if lb_info.metrics.throughput_mbps is not None:
                message += f"• Throughput: {lb_info.metrics.throughput_mbps:.2f} Mbps\n"
            
            if lb_info.metrics.connection_count is not None:
                message += f"• Active Connections: {lb_info.metrics.connection_count:,}\n"
        
        return message
    
    @staticmethod
    def format_backend_health_detail(lb_info: LoadBalancerInfo) -> str:
        """Format detailed backend health information"""
        
        message = f"🏥 **Backend Health Details**\n\n"
        message += f"**Load Balancer:** {lb_info.name}\n"
        message += f"**Overall Status:** {lb_info.healthy_backends}/{lb_info.total_backends} healthy\n\n"
        
        for pool in lb_info.backend_pools:
            message += f"**Backend Pool: {pool.name}**\n"
            message += f"Status: {pool.health_status}\n"
            
            if not pool.backends:
                message += "❓ No backends configured\n\n"
                continue
                
            # Group backends by health state
            healthy_backends = [b for b in pool.backends if b.health_state == 'Up']
            unhealthy_backends = [b for b in pool.backends if b.health_state != 'Up']
            
            if healthy_backends:
                message += f"✅ **Healthy ({len(healthy_backends)}):**\n"
                for backend in healthy_backends:
                    response_info = ""
                    if backend.response_time_ms:
                        response_info = f" ({backend.response_time_ms:.1f}ms)"
                    message += f"• `{backend.ip_address}`{response_info}\n"
            
            if unhealthy_backends:
                message += f"❌ **Unhealthy ({len(unhealthy_backends)}):**\n"
                for backend in unhealthy_backends:
                    message += f"• `{backend.ip_address}` - {backend.health_state}\n"
            
            message += "\n"
        
        return message
    
    @staticmethod
    def format_load_balancing_rules(lb_info: LoadBalancerInfo) -> str:
        """Format load balancing rules information"""
        
        message = f"⚖️ **Load Balancing Rules**\n\n"
        message += f"**Load Balancer:** {lb_info.name}\n"
        message += f"**Total Rules:** {len(lb_info.load_balancing_rules)}\n\n"
        
        for rule in lb_info.load_balancing_rules:
            message += f"**Rule: {rule.name}**\n"
            message += f"• Protocol: {rule.protocol}\n"
            message += f"• Port Mapping: {rule.frontend_port} → {rule.backend_port}\n"
            message += f"• Frontend IP: {rule.frontend_ip}\n"
            message += f"• Backend Pool: {rule.backend_pool}\n"
            
            if rule.health_probe:
                message += f"• Health Probe: {rule.health_probe}\n"
            
            message += f"• Load Distribution: {rule.load_distribution}\n"
            message += f"• Idle Timeout: {rule.idle_timeout_minutes} minutes\n"
            
            if rule.enable_floating_ip:
                message += "• Floating IP: Enabled\n"
            
            message += "\n"
        
        return message
    
    @staticmethod
    def format_troubleshooting_report(troubleshoot_info: Dict) -> str:
        """Format troubleshooting report"""
        
        lb_info = troubleshoot_info['load_balancer']
        message = f"🔧 **Troubleshooting Report**\n\n"
        message += f"**Load Balancer:** {lb_info['name']}\n"
        message += f"**Analysis Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        # Health Status
        backend_health = lb_info.get('backend_health', {})
        overall_status = backend_health.get('overall_status', 'Unknown')
        
        if overall_status == 'Healthy':
            message += "✅ **Overall Status:** Healthy\n"
        elif overall_status == 'Partially Healthy':
            message += "⚠️ **Overall Status:** Partially Healthy\n"
        else:
            message += "❌ **Overall Status:** Unhealthy\n"
        
        # Issues Found
        recommendations = troubleshoot_info.get('recommendations', [])
        if recommendations:
            message += "\n🚨 **Issues Detected:**\n"
            for i, rec in enumerate(recommendations, 1):
                message += f"{i}. {rec}\n"
        
        # Connectivity Tests
        connectivity_tests = troubleshoot_info.get('connectivity_tests', [])
        if connectivity_tests:
            failed_tests = [test for test in connectivity_tests 
                          if test['result']['status'] != 'Success']
            
            if failed_tests:
                message += f"\n🌐 **Connectivity Issues ({len(failed_tests)} failed):**\n"
                for test in failed_tests[:3]:  # Show first 3 failed tests
                    message += f"• {test['backend_ip']}:{test['port']} - {test['result']['error']}\n"
                
                if len(failed_tests) > 3:
                    message += f"• ... and {len(failed_tests) - 3} more failures\n"
            else:
                message += "\n✅ **Connectivity:** All tests passed\n"
        
        # Performance Analysis
        metrics = lb_info.get('metrics', {})
        if metrics:
            message += "\n📊 **Performance Analysis:**\n"
            
            # Availability check
            availability = metrics.get('VipAvailability', {}).get('current_value')
            if availability is not None:
                if availability < 99:
                    message += f"⚠️ Low availability: {availability:.2f}%\n"
                else:
                    message += f"✅ Good availability: {availability:.2f}%\n"
            
            # SNAT port usage
            snat_usage = metrics.get('UsedSnatPorts', {}).get('current_value', 0)
            if snat_usage > 50000:
                message += f"⚠️ High SNAT usage: {snat_usage:,} ports\n"
            elif snat_usage > 0:
                message += f"ℹ️ SNAT usage: {snat_usage:,} ports\n"
        
        # Recommendations
        if not recommendations:
            message += "\n✅ **Status:** No issues detected\n"
            message += "Load balancer appears to be functioning normally.\n"
        
        return message
    
    @staticmethod
    def format_bytes(bytes_value: float) -> str:
        """Format bytes value to human readable format"""
        if bytes_value is None:
            return "N/A"
            
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f}{unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f}PB"
```

## 📱 Telegram Integration

### Main Menu Integration

```python
# handlers/menu_builder.py - Add Load Balancer option
def build_main_menu(self) -> InlineKeyboardMarkup:
    """Build main menu with all available options"""
    keyboard = [
        [
            InlineKeyboardButton("🚀 Tạo Demo", callback_data="create_demo"),
            InlineKeyboardButton("📊 Lấy Metrics", callback_data="get_metrics")
        ],
        [
            InlineKeyboardButton("📋 Logs Hoạt động", callback_data="get_logs"),
            InlineKeyboardButton("🔍 Thông tin Instances", callback_data="get_instances")
        ],
        [
            InlineKeyboardButton("📈 Scale Up/Down", callback_data="scale_vmss"),
            InlineKeyboardButton("🔄 Load Balancer", callback_data="load_balancer_info")  # New option
        ],
        [
            InlineKeyboardButton("🗑️ Xóa Demo", callback_data="delete_demo"),
            InlineKeyboardButton("ℹ️ Trợ giúp", callback_data="help")
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)
```

## 🔍 Error Handling

### Load Balancer Specific Error Handling

```python
# services/load_balancer_service.py - Error handling
class LoadBalancerServiceError(Exception):
    """Load balancer service specific errors"""
    pass

class LoadBalancerNotFoundError(LoadBalancerServiceError):
    """Load balancer not found error"""
    pass

class BackendHealthCheckError(LoadBalancerServiceError):
    """Backend health check error"""
    pass

# Enhanced error handling in service methods
async def get_load_balancer_info(self, resource_group: str, lb_name: str) -> Dict:
    """Get load balancer info with comprehensive error handling"""
    try:
        lb = self.network_client.load_balancers.get(resource_group, lb_name)
        # ... existing code ...
        
    except ResourceNotFoundError:
        raise LoadBalancerNotFoundError(f"Load balancer '{lb_name}' not found in resource group '{resource_group}'")
    
    except ClientAuthenticationError:
        raise LoadBalancerServiceError("Authentication failed. Please check Azure credentials.")
    
    except HttpResponseError as e:
        if e.status_code == 403:
            raise LoadBalancerServiceError("Insufficient permissions to access load balancer information.")
        elif e.status_code == 429:
            raise LoadBalancerServiceError("Rate limit exceeded. Please try again later.")
        else:
            raise LoadBalancerServiceError(f"Azure API error: {e.message}")
    
    except Exception as e:
        self.logger.error(f"Unexpected error getting load balancer info: {str(e)}")
        raise LoadBalancerServiceError(f"Unexpected error: {str(e)}")
```

## 💡 Usage Examples

### Bot Commands for Load Balancer

```
Người dùng: /start
Bot: [Hiển thị main menu với option "🔄 Load Balancer"]

Người dùng: Click "🔄 Load Balancer"
Bot: [Hiển thị thông tin tổng quan Load Balancer với các action buttons]

Người dùng: Click "🏥 Backend Health" 
Bot: [Hiển thị chi tiết health status của từng backend instance]

Người dùng: Click "🔧 Troubleshoot"
Bot: [Chạy comprehensive troubleshooting và hiển thị report với recommendations]

Người dùng: Click "📊 Metrics"
Bot: [Hiển thị performance metrics và availability statistics]
```

Với implementation này, bot có thể:

1. **Monitor Load Balancer Health** - Real-time backend health checking
2. **Performance Analysis** - Throughput, availability, connection metrics
3. **Troubleshooting** - Automated issue detection và recommendations  
4. **Configuration Review** - Rules, probes, frontend/backend configurations
5. **Connectivity Testing** - Test connections to individual backends
6. **Alert Integration** - Proactive notifications for health issues

Load Balancer management trở thành một phần integral của VMSS monitoring và management workflow.
