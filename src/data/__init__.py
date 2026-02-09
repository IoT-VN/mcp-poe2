"""
Data providers for PoE2 game data.
Single Source of Truth - Fresh game file extraction (OPTIMIZED).
"""

from .fresh_data_provider_optimized import FreshDataProvider, get_fresh_data_provider

__all__ = ['FreshDataProvider', 'get_fresh_data_provider']
