"""
Tests for NSE data fetcher
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
from data_fetcher import NSEDataFetcher, OptionData, FutureData

class TestNSEDataFetcher:
    """Test cases for NSEDataFetcher"""
    
    @pytest.fixture
    def fetcher(self):
        return NSEDataFetcher()
    
    @pytest.mark.asyncio
    async def test_get_option_chain_success(self, fetcher):
        """Test successful option chain fetch"""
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
        """Test option chain fetch failure"""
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
        assert ce_option.change_percent == 15.5
        assert ce_option.volume == 1000
        assert ce_option.open_interest == 50000
        assert ce_option.implied_volatility == 25.5
        
        # Check PE option
        pe_option = next(opt for opt in options if opt.option_type == "PE")
        assert pe_option.symbol == "NIFTY31-OCT-202422000PE"
        assert pe_option.strike == 22000
        assert pe_option.last_price == 12.8
        assert pe_option.change_percent == -8.3
        assert pe_option.volume == 800
        assert pe_option.open_interest == 30000
        assert pe_option.implied_volatility == 24.8
    
    def test_parse_futures_data(self, fetcher):
        """Test futures data parsing"""
        data = {
            "data": [
                {
                    "symbol": "NIFTY25OCT24",
                    "lastPrice": 22050.5,
                    "change": 125.3,
                    "pChange": 0.57,
                    "totalTradedVolume": 50000,
                    "openInterest": 100000,
                    "expiryDate": "31-OCT-2024",
                    "underlying": "NIFTY"
                }
            ]
        }
        
        futures = fetcher._parse_futures_data(data)
        
        assert len(futures) == 1
        future = futures[0]
        assert future.symbol == "NIFTY25OCT24"
        assert future.last_price == 22050.5
        assert future.change == 125.3
        assert future.change_percent == 0.57
        assert future.volume == 50000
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
            timestamp=None
        )
        
        spot_price = 22050
        greeks = fetcher.calculate_greeks(option_data, spot_price)
        
        assert 'delta' in greeks
        assert 'gamma' in greeks
        assert 'theta' in greeks
        assert 'vega' in greeks
        assert isinstance(greeks['delta'], float)
        assert isinstance(greeks['gamma'], float)
        assert isinstance(greeks['theta'], float)
        assert isinstance(greeks['vega'], float)
    
    def test_time_to_expiry(self, fetcher):
        """Test time to expiry calculation"""
        # Test valid date
        expiry = "31-OCT-2024"
        time_to_expiry = fetcher._time_to_expiry(expiry)
        assert time_to_expiry >= 0
        
        # Test invalid date
        invalid_expiry = "invalid-date"
        time_to_expiry = fetcher._time_to_expiry(invalid_expiry)
        assert time_to_expiry == 0
        
        # Test empty date
        empty_expiry = ""
        time_to_expiry = fetcher._time_to_expiry(empty_expiry)
        assert time_to_expiry == 0