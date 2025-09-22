"""VMSS related data models"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class VMSSInstance:
    """Represents a single VMSS instance"""
    instance_id: str
    name: str
    provisioning_state: str
    power_state: Optional[str] = None
    private_ip: Optional[str] = None
    public_ip: Optional[str] = None
    
    @property
    def is_running(self) -> bool:
        """Check if instance is running"""
        return (self.power_state == "VM running" or 
                ('running' in (self.power_state or '').lower()))


@dataclass
class VMSSStatus:
    """Represents VMSS status information"""
    name: str
    provisioning_state: str
    current_capacity: int
    max_capacity: int
    sku: str
    location: str
    instances: List[VMSSInstance]
    created_time: Optional[datetime] = None
    
    @property
    def running_instances(self) -> int:
        """Count of running instances"""
        return len([i for i in self.instances if i.is_running])
    
    @property
    def is_healthy(self) -> bool:
        """Check if VMSS is in healthy state"""
        return self.provisioning_state == "Succeeded"


@dataclass
class VMSSMetrics:
    """Represents VMSS metrics data"""
    cpu_percentage: float
    memory_percentage: Optional[float] = None
    network_in: Optional[float] = None
    network_out: Optional[float] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()
    
    @property
    def cpu_status(self) -> str:
        """Get CPU status description"""
        if self.cpu_percentage >= 80:
            return "🔴 Cao"
        elif self.cpu_percentage >= 50:
            return "🟡 Trung bình"
        else:
            return "🟢 Thấp"


@dataclass
class LoadTestConfig:
    """Configuration for load testing"""
    duration_minutes: int
    cpu_load_percentage: int = 80
    target_instances: Optional[List[str]] = None
    
    @property
    def duration_seconds(self) -> int:
        """Duration in seconds"""
        return self.duration_minutes * 60


@dataclass
class ScaleOperation:
    """Represents a scaling operation"""
    operation_type: str  # "scale_up", "scale_down", "scale_to"
    target_capacity: int
    current_capacity: int
    timestamp: datetime
    status: str = "pending"  # "pending", "in_progress", "completed", "failed"
    
    def __post_init__(self):
        if not hasattr(self, 'timestamp') or self.timestamp is None:
            self.timestamp = datetime.utcnow()
    
    @property
    def scale_direction(self) -> str:
        """Get scale direction"""
        if self.target_capacity > self.current_capacity:
            return "up"
        elif self.target_capacity < self.current_capacity:
            return "down"
        else:
            return "none"
