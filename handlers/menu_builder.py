"""Menu builder for Telegram inline keyboards"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import List, Tuple


class MenuBuilder:
    """Builder for Telegram inline keyboard menus"""
    
    @staticmethod
    def get_main_menu() -> InlineKeyboardMarkup:
        """Get main menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("📊 Status", callback_data="status"),
                InlineKeyboardButton("📈 Metrics", callback_data="metrics")
            ],
            [
                InlineKeyboardButton("🖥️ Instances", callback_data="instances"),
                InlineKeyboardButton("📈 Autoscale Logs", callback_data="autoscale_logs")
            ],
            [
                InlineKeyboardButton("🌐 Load Balancer", callback_data="load_balancer"),
                InlineKeyboardButton("📋 Logs", callback_data="logs")
            ],
            [
                InlineKeyboardButton("⚡ Generate Load", callback_data="generate_load"),
                InlineKeyboardButton("🛑 Stop Load", callback_data="stop_load")
            ],
            [
                InlineKeyboardButton("🔧 Scale Up", callback_data="scale_up"),
                InlineKeyboardButton("🔻 Scale Down", callback_data="scale_down")
            ],
            [
                InlineKeyboardButton("🚀 Tạo Demo", callback_data="create_demo"),
                InlineKeyboardButton("�� Xóa Demo", callback_data="delete_demo")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_load_duration_menu() -> InlineKeyboardMarkup:
        """Get load test duration selection menu"""
        keyboard = [
            [
                InlineKeyboardButton("🔥 3 phút", callback_data="load_3"),
                InlineKeyboardButton("🔥 5 phút", callback_data="load_5")
            ],
            [
                InlineKeyboardButton("🔥 10 phút", callback_data="load_10"),
                InlineKeyboardButton("🔥 15 phút", callback_data="load_15")
            ],
            [InlineKeyboardButton("❌ Hủy", callback_data="cancel")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod 
    def get_scale_menu() -> InlineKeyboardMarkup:
        """Get scaling options menu"""
        keyboard = [
            [
                InlineKeyboardButton("🔧 Scale to 2", callback_data="scale_to_2"),
                InlineKeyboardButton("🔧 Scale to 3", callback_data="scale_to_3")
            ],
            [
                InlineKeyboardButton("🔧 Scale to 4", callback_data="scale_to_4"),
                InlineKeyboardButton("🔧 Scale to 5", callback_data="scale_to_5")
            ],
            [InlineKeyboardButton("🔙 Quay lại", callback_data="main_menu")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_confirmation_menu(action: str) -> InlineKeyboardMarkup:
        """Get confirmation menu for destructive actions"""
        keyboard = [
            [
                InlineKeyboardButton("✅ Xác nhận", callback_data=f"confirm_{action}"),
                InlineKeyboardButton("❌ Hủy", callback_data="cancel")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_back_menu() -> InlineKeyboardMarkup:
        """Get back to main menu button"""
        keyboard = [[InlineKeyboardButton("🔙 Quay lại", callback_data="main_menu")]]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_cancel_menu() -> InlineKeyboardMarkup:
        """Get cancel button"""
        keyboard = [[InlineKeyboardButton("❌ Hủy", callback_data="cancel")]]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def build_custom_keyboard(buttons: List[Tuple[str, str]], rows: int = 2) -> InlineKeyboardMarkup:
        """Build a custom keyboard with specified buttons arranged in rows"""
        keyboard = []
        current_row = []
        
        for i, (text, callback_data) in enumerate(buttons):
            current_row.append(InlineKeyboardButton(text, callback_data=callback_data))
            
            # If we've reached the desired row length or it's the last button
            if len(current_row) == rows or i == len(buttons) - 1:
                keyboard.append(current_row)
                current_row = []
        
        return InlineKeyboardMarkup(keyboard)
