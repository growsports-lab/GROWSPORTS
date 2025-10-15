"""
Pytest configuration and fixtures
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    mock_redis = Mock()
    mock_redis.get.return_value = None
    mock_redis.setex.return_value = True
    return mock_redis

@pytest.fixture
def mock_database():
    """Mock database session"""
    mock_db = Mock()
    mock_db.query.return_value.filter.return_value.all.return_value = []
    mock_db.query.return_value.filter.return_value.first.return_value = None
    mock_db.add.return_value = None
    mock_db.commit.return_value = None
    mock_db.close.return_value = None
    return mock_db

@pytest.fixture
def sample_option_data():
    """Sample option data for testing"""
    return {
        'symbol': 'NIFTY25OCT22000CE',
        'strike': 22000,
        'option_type': 'CE',
        'expiry': '31-OCT-2024',
        'last_price': 45.2,
        'change': 2.1,
        'change_percent': 5.5,
        'volume': 2000,
        'open_interest': 60000,
        'implied_volatility': 35.0,
        'underlying': 'NIFTY',
        'timestamp': '2024-01-15T09:30:00Z'
    }

@pytest.fixture
def sample_future_data():
    """Sample future data for testing"""
    return {
        'symbol': 'NIFTY25OCT24',
        'last_price': 22050.5,
        'change': 125.3,
        'change_percent': 0.57,
        'volume': 50000,
        'open_interest': 100000,
        'expiry': '31-OCT-2024',
        'underlying': 'NIFTY',
        'timestamp': '2024-01-15T09:30:00Z'
    }

@pytest.fixture
def sample_signal():
    """Sample signal for testing"""
    return {
        'timestamp': '2024-01-15T09:30:12.345Z',
        'instrument': {
            'symbol': 'NIFTY25OCT22000CE',
            'type': 'OPTION',
            'underlying': 'NIFTY',
            'expiry': '2024-10-31',
            'strike': 22000,
            'option_type': 'CE'
        },
        'action': 'BUY',
        'entry_price': 45.2,
        'predicted_profit_percent': 11.4,
        'confidence': 0.83,
        'target_percent': 12,
        'stop_loss_percent': 6,
        'reason_tags': ['IV_BREAKOUT', 'OI_SURGE', 'MOMENTUM_UP'],
        'model_version': 'v1.1.2',
        'risk_score': 0.58,
        'backtest_expectancy': 0.082
    }

@pytest.fixture
def sample_portfolio():
    """Sample portfolio data for testing"""
    return {
        'total_capital': 100000,
        'available_capital': 75000,
        'total_pnl': 5000,
        'total_pnl_percent': 5.0,
        'positions': [
            {
                'symbol': 'NIFTY25OCT22000CE',
                'action': 'BUY',
                'quantity': 100,
                'entry_price': 45.2,
                'current_price': 47.5,
                'unrealized_pnl': 230,
                'unrealized_pnl_percent': 5.09,
                'stop_loss': 42.5,
                'target_price': 50.0,
                'entry_time': '2024-01-15T09:30:00Z'
            }
        ],
        'total_trades': 25,
        'winning_trades': 15,
        'losing_trades': 10,
        'win_rate': 60.0
    }

@pytest.fixture
def sample_backtest_result():
    """Sample backtest result for testing"""
    return {
        'strategy_name': 'Momentum Strategy',
        'start_date': '2024-01-01',
        'end_date': '2024-12-31',
        'total_trades': 100,
        'winning_trades': 65,
        'losing_trades': 35,
        'win_rate': 65.0,
        'total_pnl': 15000,
        'total_pnl_percent': 15.0,
        'max_drawdown': 8.5,
        'sharpe_ratio': 1.8,
        'avg_profit_per_trade': 200,
        'avg_loss_per_trade': -150,
        'profit_factor': 1.5,
        'max_consecutive_wins': 8,
        'max_consecutive_losses': 4,
        'avg_holding_period': 2.5
    }