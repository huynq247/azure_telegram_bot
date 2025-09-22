"""Models package for Azure VMSS Telegram Bot"""

from .config import BotConfig
from .vmss_models import VMSSStatus, VMSSMetrics, VMSSInstance

__all__ = ['BotConfig', 'VMSSStatus', 'VMSSMetrics', 'VMSSInstance']
