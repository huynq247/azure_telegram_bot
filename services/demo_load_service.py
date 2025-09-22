"""Demo load service - simulates load for quick demo when VMs aren't ready"""

import logging
import asyncio
from typing import Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class DemoLoadService:
    """Simplified load service for demo purposes"""
    
    def __init__(self):
        self.load_active = False
        self.load_start_time = None
        self.load_duration_minutes = 0
    
    async def start_demo_load(self, duration_minutes: int = 3) -> Dict[str, Any]:
        """Start demo load test (simulated for quick demo)"""
        try:
            self.load_active = True
            self.load_start_time = datetime.utcnow()
            self.load_duration_minutes = duration_minutes
            
            logger.info(f"Started demo load test for {duration_minutes} minutes")
            
            # Schedule automatic stop
            asyncio.create_task(self._auto_stop_load())
            
            return {
                'success': True,
                'message': f'🔥 Demo load started for {duration_minutes} minutes',
                'start_time': self.load_start_time,
                'duration': duration_minutes,
                'note': '⚠️ VM instances are still initializing. Using demo mode.'
            }
            
        except Exception as e:
            logger.error(f"Error starting demo load: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _auto_stop_load(self):
        """Automatically stop load after duration"""
        await asyncio.sleep(self.load_duration_minutes * 60)
        if self.load_active:
            await self.stop_demo_load()
    
    async def stop_demo_load(self) -> Dict[str, Any]:
        """Stop demo load test"""
        try:
            if not self.load_active:
                return {
                    'success': False,
                    'message': 'No active load test to stop'
                }
            
            self.load_active = False
            end_time = datetime.utcnow()
            duration = (end_time - self.load_start_time).total_seconds() / 60
            
            logger.info(f"Stopped demo load test after {duration:.1f} minutes")
            
            return {
                'success': True,
                'message': f'✅ Demo load stopped after {duration:.1f} minutes',
                'end_time': end_time,
                'actual_duration': duration
            }
            
        except Exception as e:
            logger.error(f"Error stopping demo load: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_simulated_cpu(self) -> float:
        """Get simulated CPU percentage for demo"""
        if not self.load_active:
            return 5.0  # Low baseline
        
        # Simulate ramping up CPU
        elapsed_minutes = (datetime.utcnow() - self.load_start_time).total_seconds() / 60
        
        if elapsed_minutes < 0.5:  # First 30 seconds
            return 15.0 + (elapsed_minutes * 120)  # Ramp from 15% to 75%
        elif elapsed_minutes < self.load_duration_minutes:  # During load
            return 75.0 + (elapsed_minutes * 2)  # Stay around 75-85%
        else:  # After load ends
            return max(5.0, 80.0 - (elapsed_minutes * 20))  # Cool down
    
    def is_load_active(self) -> bool:
        """Check if load test is currently active"""
        if not self.load_active:
            return False
        
        if self.load_start_time:
            elapsed = datetime.utcnow() - self.load_start_time
            if elapsed > timedelta(minutes=self.load_duration_minutes + 1):
                self.load_active = False
                return False
        
        return True
    
    def get_load_status(self) -> Dict[str, Any]:
        """Get current load test status"""
        if not self.load_active:
            return {
                'active': False,
                'message': 'No active load test',
                'simulated_cpu': self.get_simulated_cpu()
            }
        
        elapsed_minutes = (datetime.utcnow() - self.load_start_time).total_seconds() / 60
        remaining_minutes = max(0, self.load_duration_minutes - elapsed_minutes)
        
        return {
            'active': True,
            'elapsed_minutes': elapsed_minutes,
            'remaining_minutes': remaining_minutes,
            'simulated_cpu': self.get_simulated_cpu(),
            'message': f'🔥 Load active - {remaining_minutes:.1f} min remaining'
        }
