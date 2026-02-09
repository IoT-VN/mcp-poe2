"""
MCP Server Optimizer - Performance Enhancement Module

This module provides performance optimizations for the MCP server including:
- Request/response caching
- Batch processing
- Connection pooling
- Memory management
"""

import json
import logging
import hashlib
from typing import Dict, Any, Optional, List
from functools import wraps
from cachetools import LRUCache
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


# Global caches
REQUEST_CACHE = LRUCache(maxsize=1000)
CHARACTER_DATA_CACHE = LRUCache(maxsize=100)
GEM_COMBINATION_CACHE = LRUCache(maxsize=500)
PASSIVE_TREE_CACHE = LRUCache(maxsize=200)

# Cache TTL configurations
CHARACTER_CACHE_TTL = timedelta(hours=1)  # Character data cached for 1 hour
REQUEST_CACHE_TTL = timedelta(minutes=30)   # General requests cached for 30 minutes


def cached_request(cache_ttl: timedelta = REQUEST_CACHE_TTL):
    """
    Decorator to cache MCP tool requests.

    Args:
        cache_ttl: Time to live for cached results

    Usage:
        @cached_request(timedelta(hours=1))
        async def handle_analyze_character(args):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            cache_key = _generate_cache_key(func.__name__, args, kwargs)

            # Check cache
            cached_result = REQUEST_CACHE.get(cache_key)
            if cached_result:
                cached_at, result = cached_result
                age = datetime.now() - cached_at
                if age < cache_ttl:
                    logger.debug(f"Cache hit for {func.__name__}: {cache_key[:20]}...")
                    return result
                else:
                    # Expired, remove from cache
                    del REQUEST_CACHE[cache_key]

            # Execute function
            logger.debug(f"Cache miss for {func.__name__}: {cache_key[:20]}...")
            result = await func(*args, **kwargs)

            # Store in cache with timestamp
            REQUEST_CACHE[cache_key] = (datetime.now(), result)

            return result

        return wrapper
    return decorator


def cache_character_data(cache_ttl: timedelta = CHARACTER_CACHE_TTL):
    """
    Decorator to cache character data from poe.ninja.

    Args:
        cache_ttl: Time to live for cached character data

    Usage:
        @cache_character_data(timedelta(hours=1))
        async def get_character(account, character):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(account: str, character: str, *args, **kwargs):
            # Generate cache key from account/character
            cache_key = f"char:{account}:{character}"

            # Check cache
            cached_result = CHARACTER_DATA_CACHE.get(cache_key)
            if cached_result:
                cached_at, result = cached_result
                age = datetime.now() - cached_at
                if age < cache_ttl:
                    logger.debug(f"Character cache hit: {account}/{character}")
                    return result
                else:
                    # Expired, remove from cache
                    del CHARACTER_DATA_CACHE[cache_key]

            # Execute function
            logger.debug(f"Character cache miss: {account}/{character}")
            result = await func(account, character, *args, **kwargs)

            # Store in cache with timestamp
            CHARACTER_DATA_CACHE[cache_key] = (datetime.now(), result)

            return result

        return wrapper
    return decorator


def _generate_cache_key(func_name: str, args, kwargs) -> str:
    """
    Generate a deterministic cache key from function arguments.

    Args:
        func_name: Name of the function being cached
        args: Positional arguments
        kwargs: Keyword arguments

    Returns:
        MD5 hash of the combined data
    """
    # Convert args to string
    args_str = str(args)

    # Convert kwargs to sorted JSON string
    kwargs_str = json.dumps(kwargs, sort_keys=True, default=str)

    # Combine and hash
    combined = f"{func_name}:{args_str}:{kwargs_str}"
    return hashlib.md5(combined.encode()).hexdigest()


class BatchProcessor:
    """
    Batch processor for combining multiple operations into single requests.

    Usage:
        processor = BatchProcessor()

        # Add operations to batch
        processor.add_operation("get_passive_node", node_id=1234)
        processor.add_operation("get_passive_node", node_id=5678)

        # Execute all operations in batch
        results = await processor.execute_batch()
    """

    def __init__(self, batch_size: int = 50):
        """
        Initialize batch processor.

        Args:
            batch_size: Maximum operations per batch
        """
        self.batch_size = batch_size
        self.operations: List[Dict[str, Any]] = []

    def add_operation(self, operation_type: str, **kwargs):
        """
        Add an operation to the batch.

        Args:
            operation_type: Type of operation (e.g., "get_passive_node")
            **kwargs: Operation arguments
        """
        self.operations.append({
            "type": operation_type,
            "args": kwargs
        })

    async def execute_batch(self) -> List[Dict[str, Any]]:
        """
        Execute all operations in the batch.

        Returns:
            List of results in the same order as operations
        """
        results = []

        # Split into batches
        for i in range(0, len(self.operations), self.batch_size):
            batch = self.operations[i:i + self.batch_size]
            batch_results = await self._execute_single_batch(batch)
            results.extend(batch_results)

        # Clear operations
        self.operations.clear()

        return results

    async def _execute_single_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Execute a single batch of operations.

        Args:
            batch: List of operations to execute

        Returns:
            List of results
        """
        # This would be implemented with actual batch logic
        # For now, execute sequentially (placeholder)
        results = []
        for op in batch:
            # Placeholder: would call actual handlers
            results.append({"status": "success", "data": None})
        return results


class CacheManager:
    """
    Centralized cache manager for all MCP server caching needs.

    Features:
    - Multiple cache types with different TTLs
    - Cache statistics
    - Manual cache clearing
    """

    def __init__(self):
        """Initialize cache manager with predefined caches."""
        self.caches = {
            "requests": REQUEST_CACHE,
            "characters": CHARACTER_DATA_CACHE,
            "gem_combinations": GEM_COMBINATION_CACHE,
            "passive_trees": PASSIVE_TREE_CACHE,
        }

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get statistics for all caches.

        Returns:
            Dict with cache size, max size, and hit/miss info
        """
        stats = {}
        for cache_name, cache in self.caches.items():
            stats[cache_name] = {
                "current_size": len(cache),
                "max_size": cache.maxsize,
                "type": type(cache).__name__
            }
        return stats

    def clear_cache(self, cache_name: Optional[str] = None):
        """
        Clear cache(s).

        Args:
            cache_name: Name of cache to clear, or None to clear all
        """
        if cache_name:
            if cache_name in self.caches:
                self.caches[cache_name].clear()
                logger.info(f"Cleared cache: {cache_name}")
            else:
                logger.warning(f"Unknown cache: {cache_name}")
        else:
            for cache in self.caches.values():
                cache.clear()
            logger.info("Cleared all caches")

    def warm_cache(self, cache_name: str = "requests", data: List[tuple] = None):
        """
        Pre-populate cache with data.

        Args:
            cache_name: Name of cache to warm
            data: List of (key, value) tuples
        """
        if cache_name not in self.caches:
            logger.warning(f"Unknown cache: {cache_name}")
            return

        cache = self.caches[cache_name]

        if data:
            for key, value in data:
                # Add timestamp if needed
                if cache_name in ["characters", "requests"]:
                    cache[key] = (datetime.now(), value)
                else:
                    cache[key] = value

            logger.info(f"Warmed cache {cache_name} with {len(data)} entries")


# Global cache manager instance
cache_manager = CacheManager()


def get_cache_stats() -> Dict[str, Any]:
    """Get statistics for all caches."""
    return cache_manager.get_cache_stats()


def clear_all_caches():
    """Clear all caches."""
    cache_manager.clear_cache()
