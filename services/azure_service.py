"""Azure client management service"""

import logging
from typing import Optional
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.monitor import MonitorManagementClient

from models.config import AzureConfig

logger = logging.getLogger(__name__)


class AzureService:
    """Service for managing Azure client connections"""
    
    def __init__(self, config: AzureConfig):
        self.config = config
        self._credential: Optional[DefaultAzureCredential] = None
        self._compute_client: Optional[ComputeManagementClient] = None
        self._network_client: Optional[NetworkManagementClient] = None
        self._resource_client: Optional[ResourceManagementClient] = None
        self._monitor_client: Optional[MonitorManagementClient] = None
    
    @property
    def credential(self) -> DefaultAzureCredential:
        """Get Azure credential with lazy initialization"""
        if self._credential is None:
            try:
                # Try DefaultAzureCredential first (works with Azure CLI, Managed Identity, etc.)
                self._credential = DefaultAzureCredential()
                logger.info("Using DefaultAzureCredential")
            except Exception as e:
                logger.warning(f"DefaultAzureCredential failed: {e}")
                # Fallback to ClientSecretCredential
                self._credential = ClientSecretCredential(
                    tenant_id=self.config.tenant_id,
                    client_id=self.config.client_id,
                    client_secret=self.config.client_secret
                )
                logger.info("Using ClientSecretCredential")
        return self._credential
    
    @property
    def compute_client(self) -> ComputeManagementClient:
        """Get Compute Management client with lazy initialization"""
        if self._compute_client is None:
            self._compute_client = ComputeManagementClient(
                credential=self.credential,
                subscription_id=self.config.subscription_id
            )
        return self._compute_client
    
    @property
    def network_client(self) -> NetworkManagementClient:
        """Get Network Management client with lazy initialization"""
        if self._network_client is None:
            self._network_client = NetworkManagementClient(
                credential=self.credential,
                subscription_id=self.config.subscription_id
            )
        return self._network_client
    
    @property
    def resource_client(self) -> ResourceManagementClient:
        """Get Resource Management client with lazy initialization"""
        if self._resource_client is None:
            self._resource_client = ResourceManagementClient(
                credential=self.credential,
                subscription_id=self.config.subscription_id
            )
        return self._resource_client
    
    @property
    def monitor_client(self) -> MonitorManagementClient:
        """Get Monitor Management client with lazy initialization"""
        if self._monitor_client is None:
            self._monitor_client = MonitorManagementClient(
                credential=self.credential,
                subscription_id=self.config.subscription_id
            )
        return self._monitor_client
    
    def test_connection(self) -> bool:
        """Test Azure connection"""
        try:
            # Try to list resource groups to test connection
            list(self.resource_client.resource_groups.list())
            logger.info("Azure connection test successful")
            return True
        except Exception as e:
            logger.error(f"Azure connection test failed: {e}")
            return False
    
    def close_clients(self) -> None:
        """Close all client connections"""
        clients = [
            self._compute_client,
            self._network_client, 
            self._resource_client,
            self._monitor_client
        ]
        
        for client in clients:
            if client and hasattr(client, 'close'):
                try:
                    client.close()
                except Exception as e:
                    logger.warning(f"Error closing client: {e}")
        
        # Reset all clients
        self._compute_client = None
        self._network_client = None
        self._resource_client = None
        self._monitor_client = None
        self._credential = None
