"""
Redis caching service for F&O trading system.
Provides high-performance caching for market data, signals, and computed features.
"""

import redis
import json
import pickle
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
import os
import asyncio
import aioredis
from dataclasses import asdict

logger = logging.getLogger(__name__)

class CacheService:
    """Redis caching service"""
    
    def __init__(self, redis_url: str = None, default_ttl: int = 300):
        """
        Initialize cache service
        
        Args:
            redis_url: Redis connection URL
            default_ttl: Default time-to-live in seconds (5 minutes)
        """
        if redis_url is None:
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self.client = None
        self.async_client = None
        
        # Cache key prefixes
        self.OPTION_CHAIN_PREFIX = "option_chain:"
        self.FUTURES_PREFIX = "futures:"
        self.SIGNALS_PREFIX = "signals:"
        self.FEATURES_PREFIX = "features:"
        self.MARKET_DATA_PREFIX = "market:"
        self.STATS_PREFIX = "stats:"
        
        # Initialize synchronous client
        try:
            self.client = redis.from_url(redis_url, decode_responses=False)
            self.client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.client = None
    
    async def init_async_client(self):
        """Initialize async Redis client"""
        try:
            self.async_client = await aioredis.from_url(self.redis_url)
            await self.async_client.ping()
            logger.info("Async Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to async Redis: {e}")
            self.async_client = None
    
    def _serialize_data(self, data: Any) -> bytes:
        """Serialize data for Redis storage"""
        try:
            if isinstance(data, (dict, list, str, int, float, bool)):
                return json.dumps(data, default=str).encode('utf-8')
            else:
                return pickle.dumps(data)
        except Exception as e:
            logger.error(f"Error serializing data: {e}")
            return pickle.dumps(data)
    
    def _deserialize_data(self, data: bytes) -> Any:
        """Deserialize data from Redis"""
        try:
            # Try JSON first (more efficient)
            return json.loads(data.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            try:
                # Fallback to pickle
                return pickle.loads(data)
            except Exception as e:
                logger.error(f"Error deserializing data: {e}")
                return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """
        Set cache value
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if None)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            serialized_data = self._serialize_data(value)
            result = self.client.setex(key, ttl, serialized_data)
            return bool(result)
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False
    
    def get(self, key: str) -> Any:
        """
        Get cache value
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/error
        """
        if not self.client:
            return None
        
        try:
            data = self.client.get(key)
            if data is None:
                return None
            return self._deserialize_data(data)
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete cache key"""
        if not self.client:
            return False
        
        try:
            result = self.client.delete(key)
            return bool(result)
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if cache key exists"""
        if not self.client:
            return False
        
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Error checking cache key {key}: {e}")
            return False
    
    def set_multiple(self, mapping: Dict[str, Any], ttl: int = None) -> bool:
        """Set multiple cache values"""
        if not self.client:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            pipe = self.client.pipeline()
            
            for key, value in mapping.items():
                serialized_data = self._serialize_data(value)
                pipe.setex(key, ttl, serialized_data)
            
            pipe.execute()
            return True
        except Exception as e:
            logger.error(f"Error setting multiple cache keys: {e}")
            return False
    
    def get_multiple(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple cache values"""
        if not self.client:
            return {}
        
        try:
            values = self.client.mget(keys)
            result = {}
            
            for key, value in zip(keys, values):
                if value is not None:
                    result[key] = self._deserialize_data(value)
            
            return result
        except Exception as e:
            logger.error(f"Error getting multiple cache keys: {e}")
            return {}
    
    def increment(self, key: str, amount: int = 1, ttl: int = None) -> Optional[int]:
        """Increment counter"""
        if not self.client:
            return None
        
        try:
            result = self.client.incr(key, amount)
            if ttl:
                self.client.expire(key, ttl)
            return result
        except Exception as e:
            logger.error(f"Error incrementing cache key {key}: {e}")
            return None
    
    def get_keys_by_pattern(self, pattern: str) -> List[str]:
        """Get keys matching pattern"""
        if not self.client:
            return []
        
        try:
            keys = self.client.keys(pattern)
            return [key.decode('utf-8') if isinstance(key, bytes) else key for key in keys]
        except Exception as e:
            logger.error(f"Error getting keys by pattern {pattern}: {e}")
            return []
    
    def flush_prefix(self, prefix: str) -> int:
        """Delete all keys with given prefix"""
        if not self.client:
            return 0
        
        try:
            keys = self.get_keys_by_pattern(f"{prefix}*")
            if keys:
                return self.client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error flushing prefix {prefix}: {e}")
            return 0

class FNOCacheManager:
    """High-level cache manager for F&O data"""
    
    def __init__(self, cache_service: CacheService):
        self.cache = cache_service
        
        # TTL configurations (in seconds)
        self.OPTION_CHAIN_TTL = 5  # 5 seconds for live data
        self.FUTURES_TTL = 5
        self.SIGNALS_TTL = 300  # 5 minutes
        self.FEATURES_TTL = 60  # 1 minute
        self.MARKET_DATA_TTL = 10  # 10 seconds
        self.STATS_TTL = 3600  # 1 hour
    
    def cache_option_chain(self, symbol: str, data: Dict) -> bool:
        """Cache option chain data"""
        key = f"{self.cache.OPTION_CHAIN_PREFIX}{symbol}"
        return self.cache.set(key, data, self.OPTION_CHAIN_TTL)
    
    def get_option_chain(self, symbol: str) -> Optional[Dict]:
        """Get cached option chain data"""
        key = f"{self.cache.OPTION_CHAIN_PREFIX}{symbol}"
        return self.cache.get(key)
    
    def cache_futures_data(self, data: List[Dict]) -> bool:
        """Cache futures data"""
        key = f"{self.cache.FUTURES_PREFIX}all"
        return self.cache.set(key, data, self.FUTURES_TTL)
    
    def get_futures_data(self) -> Optional[List[Dict]]:
        """Get cached futures data"""
        key = f"{self.cache.FUTURES_PREFIX}all"
        return self.cache.get(key)
    
    def cache_signal(self, signal_id: str, signal_data: Dict) -> bool:
        """Cache trading signal"""
        key = f"{self.cache.SIGNALS_PREFIX}{signal_id}"
        return self.cache.set(key, signal_data, self.SIGNALS_TTL)
    
    def get_signal(self, signal_id: str) -> Optional[Dict]:
        """Get cached trading signal"""
        key = f"{self.cache.SIGNALS_PREFIX}{signal_id}"
        return self.cache.get(key)
    
    def cache_active_signals(self, symbol: str, signals: List[Dict]) -> bool:
        """Cache active signals for a symbol"""
        key = f"{self.cache.SIGNALS_PREFIX}active:{symbol}"
        return self.cache.set(key, signals, self.SIGNALS_TTL)
    
    def get_active_signals(self, symbol: str) -> Optional[List[Dict]]:
        """Get cached active signals for a symbol"""
        key = f"{self.cache.SIGNALS_PREFIX}active:{symbol}"
        return self.cache.get(key)
    
    def cache_features(self, instrument_key: str, features: Dict) -> bool:
        """Cache computed features for an instrument"""
        key = f"{self.cache.FEATURES_PREFIX}{instrument_key}"
        return self.cache.set(key, features, self.FEATURES_TTL)
    
    def get_features(self, instrument_key: str) -> Optional[Dict]:
        """Get cached features for an instrument"""
        key = f"{self.cache.FEATURES_PREFIX}{instrument_key}"
        return self.cache.get(key)
    
    def cache_market_data(self, symbol: str, data: Dict) -> bool:
        """Cache market data for underlying"""
        key = f"{self.cache.MARKET_DATA_PREFIX}{symbol}"
        return self.cache.set(key, data, self.MARKET_DATA_TTL)
    
    def get_market_data(self, symbol: str) -> Optional[Dict]:
        """Get cached market data"""
        key = f"{self.cache.MARKET_DATA_PREFIX}{symbol}"
        return self.cache.get(key)
    
    def cache_statistics(self, stat_type: str, data: Dict) -> bool:
        """Cache computed statistics"""
        key = f"{self.cache.STATS_PREFIX}{stat_type}"
        return self.cache.set(key, data, self.STATS_TTL)
    
    def get_statistics(self, stat_type: str) -> Optional[Dict]:
        """Get cached statistics"""
        key = f"{self.cache.STATS_PREFIX}{stat_type}"
        return self.cache.get(key)
    
    def increment_api_call_count(self, endpoint: str) -> int:
        """Increment API call counter"""
        key = f"api_calls:{endpoint}:{datetime.now().strftime('%Y%m%d%H')}"
        return self.cache.increment(key, ttl=3600)  # 1 hour TTL
    
    def get_api_call_stats(self) -> Dict[str, int]:
        """Get API call statistics"""
        pattern = f"api_calls:*"
        keys = self.cache.get_keys_by_pattern(pattern)
        
        stats = {}
        if keys:
            values = self.cache.get_multiple(keys)
            for key, value in values.items():
                endpoint = key.split(':')[1] if ':' in key else key
                stats[endpoint] = stats.get(endpoint, 0) + (value or 0)
        
        return stats
    
    def cache_price_history(self, symbol: str, strike: float, option_type: str, 
                          prices: List[float], window_minutes: int = 60) -> bool:
        """Cache price history for technical analysis"""
        key = f"price_history:{symbol}:{strike}:{option_type}:{window_minutes}"
        return self.cache.set(key, prices, 300)  # 5 minutes TTL
    
    def get_price_history(self, symbol: str, strike: float, option_type: str,
                         window_minutes: int = 60) -> Optional[List[float]]:
        """Get cached price history"""
        key = f"price_history:{symbol}:{strike}:{option_type}:{window_minutes}"
        return self.cache.get(key)
    
    def update_price_history(self, symbol: str, strike: float, option_type: str,
                           new_price: float, max_length: int = 100) -> bool:
        """Update price history with new price"""
        key = f"price_history:{symbol}:{strike}:{option_type}:60"
        
        # Get existing history
        history = self.get_price_history(symbol, strike, option_type) or []
        
        # Add new price and maintain max length
        history.append(new_price)
        if len(history) > max_length:
            history = history[-max_length:]
        
        return self.cache_price_history(symbol, strike, option_type, history)
    
    def clear_expired_data(self):
        """Clear expired cache data"""
        try:
            # This is handled automatically by Redis TTL, but we can implement
            # custom cleanup logic here if needed
            logger.info("Cache cleanup completed")
        except Exception as e:
            logger.error(f"Error during cache cleanup: {e}")

class CacheDecorator:
    """Decorator for caching function results"""
    
    def __init__(self, cache_service: CacheService, ttl: int = 300, key_prefix: str = "func"):
        self.cache = cache_service
        self.ttl = ttl
        self.key_prefix = key_prefix
    
    def __call__(self, func):
        def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            key_parts = [self.key_prefix, func.__name__]
            
            # Add args to key
            for arg in args:
                if isinstance(arg, (str, int, float)):
                    key_parts.append(str(arg))
            
            # Add kwargs to key
            for k, v in sorted(kwargs.items()):
                if isinstance(v, (str, int, float)):
                    key_parts.append(f"{k}:{v}")
            
            cache_key = ":".join(key_parts)
            
            # Try to get from cache
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            self.cache.set(cache_key, result, self.ttl)
            
            return result
        
        return wrapper

# Global cache instances
cache_service = CacheService()
fno_cache = FNOCacheManager(cache_service)

# Decorator instances
cache_5min = CacheDecorator(cache_service, ttl=300)
cache_1min = CacheDecorator(cache_service, ttl=60)
cache_30sec = CacheDecorator(cache_service, ttl=30)

if __name__ == "__main__":
    # Test cache functionality
    logging.basicConfig(level=logging.INFO)
    
    print("Testing cache service...")
    
    # Test basic operations
    test_data = {"test": "data", "timestamp": datetime.now().isoformat()}
    
    # Set and get
    success = cache_service.set("test_key", test_data, 60)
    print(f"Set operation: {success}")
    
    retrieved_data = cache_service.get("test_key")
    print(f"Retrieved data: {retrieved_data}")
    
    # Test F&O cache manager
    print("\nTesting F&O cache manager...")
    
    option_data = {
        "symbol": "NIFTY",
        "options": [
            {"strike": 22000, "type": "CE", "price": 45.2},
            {"strike": 22000, "type": "PE", "price": 38.5}
        ]
    }
    
    fno_cache.cache_option_chain("NIFTY", option_data)
    cached_options = fno_cache.get_option_chain("NIFTY")
    print(f"Cached option chain: {cached_options}")
    
    # Test cache decorator
    @cache_1min
    def expensive_calculation(x, y):
        print(f"Performing expensive calculation: {x} + {y}")
        return x + y
    
    print("\nTesting cache decorator...")
    result1 = expensive_calculation(10, 20)  # Should execute function
    result2 = expensive_calculation(10, 20)  # Should use cache
    
    print(f"Results: {result1}, {result2}")
    print("Cache service test completed!")