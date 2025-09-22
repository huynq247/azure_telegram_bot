"""Configuration models for the bot"""

import json
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class AzureConfig:
    """Azure configuration settings"""
    subscription_id: str
    tenant_id: str
    client_id: str
    client_secret: str
    resource_group_prefix: str
    location: str = "eastus"
    vmss_name: str = "demo-vmss"


@dataclass 
class DemoConfig:
    """Demo configuration settings"""
    vm_size: str = "Standard_B1s"
    instance_count_min: int = 1
    instance_count_max: int = 5
    instance_count_default: int = 2
    cpu_threshold_scale_out: int = 70
    cpu_threshold_scale_in: int = 50
    scale_duration_minutes: int = 5
    template_file: str = "demo-vmss-template.json"
    autoscale_name: str = "demo-autoscale"

@dataclass
class TelegramConfig:
    """Telegram bot configuration settings"""
    bot_token: str
    chat_id: str


@dataclass
class BotConfig:
    """Main bot configuration"""
    azure: AzureConfig
    telegram: TelegramConfig
    demo: DemoConfig
    
    @classmethod
    def load_from_file(cls, config_path: str) -> 'BotConfig':
        """Load configuration from JSON file"""
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            data = json.load(f)
        
        azure_config = AzureConfig(**data['azure'])
        telegram_config = TelegramConfig(**data['telegram'])
        demo_config = DemoConfig(**data.get('demo', {}))
        
        return cls(azure=azure_config, telegram=telegram_config, demo=demo_config)
    
    def save_to_file(self, config_path: str) -> None:
        """Save configuration to JSON file"""
        data = {
            'azure': {
                'subscription_id': self.azure.subscription_id,
                'tenant_id': self.azure.tenant_id,
                'client_id': self.azure.client_id,
                'client_secret': self.azure.client_secret,
                'resource_group_prefix': self.azure.resource_group_prefix,
                'location': self.azure.location,
                'vmss_name': self.azure.vmss_name
            },
            'telegram': {
                'bot_token': self.telegram.bot_token,
                'chat_id': self.telegram.chat_id
            }
        }
        
        with open(config_path, 'w') as f:
            json.dump(data, f, indent=2)
