"""
Pytest configuration and fixtures
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
import os
import sys

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    with patch('redis.Redis') as mock_redis_class:
        mock_redis = Mock()
        mock_redis_class.return_value = mock_redis
        yield mock_redis

@pytest.fixture
def mock_database():
    """Mock database session"""
    with patch('database.get_db') as mock_get_db:
        mock_db = Mock()
        mock_get_db.return_value.__next__.return_value = mock_db
        yield mock_db

@pytest.fixture
def sample_option_data():
    """Sample option data for testing"""
    return {
        'symbol': 'NIFTY25OCT22000CE',
        'underlying': 'NIFTY',
        'strike': 22000,
        'option_type': 'CE',
        'expiry': '31-OCT-2024',
        'last_price': 45.2,
        'change': 2.1,
        'change_percent': 5.2,
        'volume': 1000,
        'open_interest': 50000,
        'implied_volatility': 28.5,
        'timestamp': '2024-01-01T10:00:00'
    }

@pytest.fixture
def sample_future_data():
    """Sample future data for testing"""
    return {
        'symbol': 'NIFTY24OCTFUT',
        'underlying': 'NIFTY',
        'last_price': 22050,
        'change': 15.2,
        'change_percent': 0.69,
        'volume': 5000,
        'open_interest': 100000,
        'expiry': '31-OCT-2024',
        'timestamp': '2024-01-01T10:00:00'
    }

@pytest.fixture
def sample_signal_data():
    """Sample signal data for testing"""
    return {
        'timestamp': '2024-01-01T10:00:00',
        'instrument': {
            'symbol': 'NIFTY25OCT22000CE',
            'type': 'OPTION',
            'underlying': 'NIFTY',
            'expiry': '31-OCT-2024',
            'strike': 22000,
            'option_type': 'CE'
        },
        'action': 'BUY',
        'entry_price': 45.2,
        'predicted_profit_percent': 8.5,
        'confidence': 0.75,
        'target_percent': 12.0,
        'stop_loss_percent': 6.0,
        'reason_tags': ['OI_SURGE', 'PRICE_MOMENTUM'],
        'model_version': 'v1.0.0',
        'risk_score': 0.4,
        'backtest_expectancy': 0.1
    }