#!/usr/bin/env python3
"""
Test script for F&O Trading Signal System
Validates all components and generates sample data
"""

import asyncio
import sys
import os
import logging
from datetime import datetime, timedelta

# Add backend to path
sys.path.append('/workspace/backend')

from core.data_fetcher.nse_client import NSEDataManager
from core.feature_engineering.options_calculator import FeatureEngineer
from core.signal_engine.signal_generator import SignalGenerator
from core.backtesting.backtest_engine import BacktestEngine
from core.paper_trading.paper_trader import PaperTradingEngine
from models.database import db_manager, db_ops
from services.cache_service import fno_cache

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_nse_data_fetcher():
    """Test NSE data fetching"""
    logger.info("🔍 Testing NSE Data Fetcher...")
    
    try:
        manager = NSEDataManager()
        data = await manager.get_live_fno_data(['NIFTY'])
        
        if data and 'option_chains' in data:
            logger.info("✅ NSE Data Fetcher: SUCCESS")
            logger.info(f"   - Fetched data for {len(data['option_chains'])} symbols")
            logger.info(f"   - Total futures: {len(data.get('futures', []))}")
            return True
        else:
            logger.error("❌ NSE Data Fetcher: FAILED - No data returned")
            return False
    except Exception as e:
        logger.error(f"❌ NSE Data Fetcher: FAILED - {e}")
        return False

def test_feature_engineering():
    """Test feature engineering"""
    logger.info("🔍 Testing Feature Engineering...")
    
    try:
        engineer = FeatureEngineer()
        
        # Test option data
        option_data = {
            'strike_price': 22000,
            'option_type': 'CE',
            'last_price': 45.2,
            'expiry_date': '31-Oct-2024',
            'volume': 1500,
            'open_interest': 25000
        }
        
        features = engineer.engineer_features(option_data, 21950)
        
        if features and len(features) > 5:
            logger.info("✅ Feature Engineering: SUCCESS")
            logger.info(f"   - Generated {len(features)} features")
            logger.info(f"   - Sample features: {list(features.keys())[:5]}")
            return True
        else:
            logger.error("❌ Feature Engineering: FAILED - Insufficient features")
            return False
    except Exception as e:
        logger.error(f"❌ Feature Engineering: FAILED - {e}")
        return False

def test_signal_generation():
    """Test signal generation"""
    logger.info("🔍 Testing Signal Generation...")
    
    try:
        generator = SignalGenerator()
        
        # Mock features
        features = {
            'time_to_expiry_days': 15,
            'moneyness': 1.02,
            'implied_volatility': 0.25,
            'delta': 0.45,
            'gamma': 0.02,
            'theta': -2.5,
            'vega': 8.5,
            'volume_oi_ratio': 0.15,
            'oi_change_ratio': 0.3,
            'volume_surge_ratio': 2.5,
            'distance_from_atm': 0.02,
            'iv_percentile': 0.3,
            'bid_ask_spread_pct': 0.05,
            'last_price': 45.2
        }
        
        price_history = [40.5, 42.1, 43.8, 44.2, 45.2]
        
        instrument_info = {
            'symbol': 'NIFTY25OCT22000CE',
            'type': 'OPTION',
            'underlying': 'NIFTY',
            'expiry': '2025-10-31',
            'strike': 22000,
            'option_type': 'CE'
        }
        
        signal = generator.generate_signal(features, price_history, 21950, 22000, instrument_info)
        
        if signal:
            logger.info("✅ Signal Generation: SUCCESS")
            logger.info(f"   - Generated signal: {signal.action.value}")
            logger.info(f"   - Confidence: {signal.confidence:.2%}")
            logger.info(f"   - Predicted profit: {signal.predicted_profit_percent:.1f}%")
            return True
        else:
            logger.info("⚠️  Signal Generation: No signal generated (normal behavior)")
            return True
    except Exception as e:
        logger.error(f"❌ Signal Generation: FAILED - {e}")
        return False

async def test_backtesting():
    """Test backtesting engine"""
    logger.info("🔍 Testing Backtesting Engine...")
    
    try:
        engine = BacktestEngine(initial_capital=50000)
        
        start_date = datetime.now() - timedelta(days=2)
        end_date = datetime.now() - timedelta(days=1)
        
        results = await engine.run_backtest(
            strategy_name="Test Strategy",
            symbols=["NIFTY"],
            start_date=start_date,
            end_date=end_date
        )
        
        if results and 'metrics' in results:
            logger.info("✅ Backtesting Engine: SUCCESS")
            logger.info(f"   - Total trades: {results['metrics']['total_trades']}")
            logger.info(f"   - Win rate: {results['metrics']['win_rate']:.2%}")
            return True
        else:
            logger.error("❌ Backtesting Engine: FAILED - No results")
            return False
    except Exception as e:
        logger.error(f"❌ Backtesting Engine: FAILED - {e}")
        return False

def test_paper_trading():
    """Test paper trading"""
    logger.info("🔍 Testing Paper Trading...")
    
    try:
        trader = PaperTradingEngine(initial_capital=25000)
        
        # Create portfolio
        portfolio_id = trader.create_portfolio()
        
        # Get portfolio
        portfolio = trader.get_portfolio(portfolio_id)
        
        if portfolio and portfolio.initial_capital == 25000:
            logger.info("✅ Paper Trading: SUCCESS")
            logger.info(f"   - Portfolio created: {portfolio_id}")
            logger.info(f"   - Initial capital: ₹{portfolio.initial_capital:,.0f}")
            return True
        else:
            logger.error("❌ Paper Trading: FAILED - Portfolio creation failed")
            return False
    except Exception as e:
        logger.error(f"❌ Paper Trading: FAILED - {e}")
        return False

def test_database():
    """Test database connectivity"""
    logger.info("🔍 Testing Database...")
    
    try:
        # Try to create tables (will skip if exist)
        db_manager.create_tables()
        
        # Test data insertion
        test_data = [{
            'symbol': 'NIFTY',
            'strike_price': 22000,
            'expiry_date': '31-Oct-2024',
            'option_type': 'CE',
            'last_price': 45.2,
            'volume': 100,
            'open_interest': 1000,
            'underlying_price': 21950
        }]
        
        db_ops.store_option_chain_data(test_data)
        
        logger.info("✅ Database: SUCCESS")
        logger.info("   - Tables created/verified")
        logger.info("   - Test data inserted")
        return True
    except Exception as e:
        logger.error(f"❌ Database: FAILED - {e}")
        logger.info("   - This is expected if PostgreSQL is not running")
        return False

def test_cache():
    """Test Redis cache"""
    logger.info("🔍 Testing Cache...")
    
    try:
        # Test basic cache operations
        test_data = {"test": "data", "timestamp": datetime.now().isoformat()}
        
        success = fno_cache.cache.set("test_key", test_data, 60)
        retrieved = fno_cache.cache.get("test_key")
        
        if success and retrieved and retrieved.get("test") == "data":
            logger.info("✅ Cache: SUCCESS")
            logger.info("   - Set and get operations working")
            return True
        else:
            logger.error("❌ Cache: FAILED - Set/get operations failed")
            return False
    except Exception as e:
        logger.error(f"❌ Cache: FAILED - {e}")
        logger.info("   - This is expected if Redis is not running")
        return False

async def run_all_tests():
    """Run all tests"""
    logger.info("🧪 Starting F&O Trading System Tests...")
    logger.info("=" * 50)
    
    results = []
    
    # Test components
    results.append(("NSE Data Fetcher", await test_nse_data_fetcher()))
    results.append(("Feature Engineering", test_feature_engineering()))
    results.append(("Signal Generation", test_signal_generation()))
    results.append(("Backtesting", await test_backtesting()))
    results.append(("Paper Trading", test_paper_trading()))
    results.append(("Database", test_database()))
    results.append(("Cache", test_cache()))
    
    # Print results
    logger.info("=" * 50)
    logger.info("📊 Test Results Summary:")
    logger.info("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name:20} {status}")
        if result:
            passed += 1
    
    logger.info("=" * 50)
    logger.info(f"📈 Overall: {passed}/{total} tests passed ({passed/total:.1%})")
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready for deployment.")
    elif passed >= total * 0.7:
        logger.info("⚠️  Most tests passed. Some services may not be running (Docker services).")
    else:
        logger.info("❌ Multiple test failures. Please check the configuration.")
    
    return passed, total

if __name__ == "__main__":
    print("🚀 F&O Trading Signal System - Component Tests")
    print("=" * 60)
    
    # Run tests
    passed, total = asyncio.run(run_all_tests())
    
    print("\n" + "=" * 60)
    print("🏁 Test execution completed!")
    
    if passed == total:
        sys.exit(0)
    else:
        sys.exit(1)