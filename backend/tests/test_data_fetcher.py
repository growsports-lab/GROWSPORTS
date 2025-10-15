"""
Tests for data fetcher module
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from data_fetcher import NSEDataFetcher, OptionData, FutureData


class TestNSEDataFetcher:
    """Test cases for NSEDataFetcher"""
    
    @pytest.fixture
    def fetcher(self):
        return NSEDataFetcher()
    
    @pytest.mark.asyncio
    async def test_get_option_chain_success(self, fetcher):
        """Test successful option chain retrieval"""
        mock_data = {
            "records": {
                "data": [
                    {
                        "strikePrice": 22000,
                        "CE": {
                            "lastPrice": 45.2,
                            "change": 2.1,
                            "changeinOpenInterest": 15.5,
                            "totalTradedVolume": 1000,
                            "openInterest": 50000,
                            "impliedVolatility": 25.5,
                            "expiryDate": "31-OCT-2024"
                        },
                        "PE": {
                            "lastPrice": 12.8,
                            "change": -1.2,
                            "changeinOpenInterest": -8.3,
                            "totalTradedVolume": 800,
                            "openInterest": 30000,
                            "impliedVolatility": 24.8,
                            "expiryDate": "31-OCT-2024"
                        }
                    }
                ]
            }
        }
        
        with patch.object(fetcher, '_make_request', return_value=mock_data):
            result = await fetcher.get_option_chain("NIFTY")
            assert result == mock_data
    
    @pytest.mark.asyncio
    async def test_get_option_chain_failure(self, fetcher):
        """Test option chain retrieval failure"""
        with patch.object(fetcher, '_make_request', return_value={}):
            result = await fetcher.get_option_chain("NIFTY")
            assert result == {}
    
    def test_parse_option_chain(self, fetcher):
        """Test option chain parsing"""
        data = {
            "records": {
                "data": [
                    {
                        "strikePrice": 22000,
                        "CE": {
                            "lastPrice": 45.2,
                            "change": 2.1,
                            "changeinOpenInterest": 15.5,
                            "totalTradedVolume": 1000,
                            "openInterest": 50000,
                            "impliedVolatility": 25.5,
                            "expiryDate": "31-OCT-2024"
                        },
                        "PE": {
                            "lastPrice": 12.8,
                            "change": -1.2,
                            "changeinOpenInterest": -8.3,
                            "totalTradedVolume": 800,
                            "openInterest": 30000,
                            "impliedVolatility": 24.8,
                            "expiryDate": "31-OCT-2024"
                        }
                    }
                ]
            }
        }
        
        options = fetcher._parse_option_chain(data, "NIFTY")
        
        assert len(options) == 2  # One CE and one PE
        
        # Check CE option
        ce_option = next(opt for opt in options if opt.option_type == "CE")
        assert ce_option.symbol == "NIFTY31-OCT-202422000CE"
        assert ce_option.strike == 22000
        assert ce_option.last_price == 45.2
        assert ce_option.change == 2.1
        assert ce_option.volume == 1000
        assert ce_option.open_interest == 50000
        assert ce_option.implied_volatility == 25.5
        
        # Check PE option
        pe_option = next(opt for opt in options if opt.option_type == "PE")
        assert pe_option.symbol == "NIFTY31-OCT-202422000PE"
        assert pe_option.strike == 22000
        assert pe_option.last_price == 12.8
        assert pe_option.change == -1.2
        assert pe_option.volume == 800
        assert pe_option.open_interest == 30000
        assert pe_option.implied_volatility == 24.8
    
    def test_parse_futures_data(self, fetcher):
        """Test futures data parsing"""
        data = {
            "data": [
                {
                    "symbol": "NIFTY24OCTFUT",
                    "lastPrice": 22050.5,
                    "change": 15.2,
                    "pChange": 0.69,
                    "totalTradedVolume": 5000,
                    "openInterest": 100000,
                    "expiryDate": "31-OCT-2024",
                    "underlying": "NIFTY"
                }
            ]
        }
        
        futures = fetcher._parse_futures_data(data)
        
        assert len(futures) == 1
        future = futures[0]
        assert future.symbol == "NIFTY24OCTFUT"
        assert future.last_price == 22050.5
        assert future.change == 15.2
        assert future.change_percent == 0.69
        assert future.volume == 5000
        assert future.open_interest == 100000
        assert future.expiry == "31-OCT-2024"
        assert future.underlying == "NIFTY"
    
    def test_calculate_greeks(self, fetcher):
        """Test Greeks calculation"""
        option_data = OptionData(
            symbol="NIFTY25OCT22000CE",
            strike=22000,
            option_type="CE",
            expiry="31-OCT-2024",
            last_price=45.2,
            change=2.1,
            change_percent=15.5,
            volume=1000,
            open_interest=50000,
            implied_volatility=25.5,
            underlying="NIFTY",
            timestamp=datetime.now()
        )
        
        spot_price = 22050
        greeks = fetcher.calculate_greeks(option_data, spot_price)
        
        assert 'delta' in greeks
        assert 'gamma' in greeks
        assert 'theta' in greeks
        assert 'vega' in greeks
        
        # Delta should be positive for call option
        assert greeks['delta'] > 0
        assert greeks['delta'] <= 1
        
        # Gamma should be positive
        assert greeks['gamma'] > 0
        
        # Theta should be negative (time decay)
        assert greeks['theta'] < 0
        
        # Vega should be positive
        assert greeks['vega'] > 0
    
    def test_time_to_expiry(self, fetcher):
        """Test time to expiry calculation"""
        # Test with valid date
        expiry = "31-OCT-2024"
        time_to_expiry = fetcher._time_to_expiry(expiry)
        assert time_to_expiry > 0
        
        # Test with invalid date
        invalid_expiry = "invalid-date"
        time_to_expiry = fetcher._time_to_expiry(invalid_expiry)
        assert time_to_expiry == 0
        
        # Test with empty string
        time_to_expiry = fetcher._time_to_expiry("")
        assert time_to_expiry == 0
    
    @pytest.mark.asyncio
    async def test_fetch_and_cache_data(self, fetcher):
        """Test data fetching and caching"""
        mock_nifty_data = {"records": {"data": []}}
        mock_banknifty_data = {"records": {"data": []}}
        mock_futures_data = {"data": []}
        
        with patch.object(fetcher, 'get_option_chain') as mock_nifty, \
             patch.object(fetcher, 'get_option_chain') as mock_banknifty, \
             patch.object(fetcher, 'get_futures_data') as mock_futures, \
             patch.object(fetcher.redis_client, 'setex') as mock_setex:
            
            mock_nifty.return_value = mock_nifty_data
            mock_banknifty.return_value = mock_banknifty_data
            mock_futures.return_value = mock_futures_data
            
            await fetcher.fetch_and_cache_data()
            
            # Verify that data was cached
            mock_setex.assert_called_once()
            args = mock_setex.call_args
            assert args[0][0] == "fno_data"  # Key
            assert args[0][1] == 10  # TTL
    
    @pytest.mark.asyncio
    async def test_get_all_fno_data_cached(self, fetcher):
        """Test getting cached F&O data"""
        mock_cached_data = {
            "options": [],
            "futures": [],
            "timestamp": "2024-01-01T00:00:00"
        }
        
        with patch.object(fetcher.redis_client, 'get', return_value=mock_cached_data):
            result = await fetcher.get_all_fno_data()
            assert result == mock_cached_data
    
    @pytest.mark.asyncio
    async def test_get_all_fno_data_no_cache(self, fetcher):
        """Test getting F&O data when no cache exists"""
        with patch.object(fetcher.redis_client, 'get', return_value=None), \
             patch.object(fetcher, 'fetch_and_cache_data') as mock_fetch, \
             patch.object(fetcher.redis_client, 'get', return_value={"options": [], "futures": []}):
            
            result = await fetcher.get_all_fno_data()
            mock_fetch.assert_called_once()
            assert result == {"options": [], "futures": []}