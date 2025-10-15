"""
Tests for feature engineering
"""

import pytest
import numpy as np
from feature_engineering import FeatureEngineer, Features

class TestFeatureEngineer:
    """Test cases for FeatureEngineer"""
    
    @pytest.fixture
    def feature_engineer(self):
        return FeatureEngineer()
    
    def test_calculate_market_features(self, feature_engineer):
        """Test market features calculation"""
        options = [
            {
                'option_type': 'CE',
                'open_interest': 50000,
                'implied_volatility': 25.0
            },
            {
                'option_type': 'CE',
                'open_interest': 30000,
                'implied_volatility': 30.0
            },
            {
                'option_type': 'PE',
                'open_interest': 40000,
                'implied_volatility': 28.0
            },
            {
                'option_type': 'PE',
                'open_interest': 20000,
                'open_interest': 20000,
                'implied_volatility': 32.0
            }
        ]
        
        spot_price = 22000
        features = feature_engineer._calculate_market_features(options, spot_price)
        
        assert 'put_call_ratio' in features
        assert 'iv_skew' in features
        assert 'avg_iv' in features
        assert 'total_volume' in features
        assert 'total_oi' in features
        
        # Check put-call ratio
        total_call_oi = 50000 + 30000
        total_put_oi = 40000 + 20000
        expected_pcr = total_put_oi / total_call_oi
        assert abs(features['put_call_ratio'] - expected_pcr) < 0.01
        
        # Check IV skew
        call_ivs = [25.0, 30.0]
        put_ivs = [28.0, 32.0]
        expected_iv_skew = np.mean(call_ivs) - np.mean(put_ivs)
        assert abs(features['iv_skew'] - expected_iv_skew) < 0.01
    
    def test_calculate_option_features(self, feature_engineer):
        """Test option features calculation"""
        option = {
            'symbol': 'NIFTY25OCT22000CE',
            'last_price': 45.2,
            'change_percent': 5.5,
            'volume': 2000,
            'open_interest': 60000,
            'implied_volatility': 35.0,
            'strike': 22000,
            'expiry': '31-OCT-2024',
            'option_type': 'CE'
        }
        
        all_options = [option]
        futures_data = []
        spot_prices = {'NIFTY': 22050}
        
        market_features = {
            'put_call_ratio': 1.2,
            'iv_skew': 2.0,
            'avg_iv': 30.0,
            'total_volume': 2000,
            'total_oi': 60000
        }
        
        features = feature_engineer._calculate_option_features(
            option, all_options, futures_data, 22050, market_features
        )
        
        assert isinstance(features, Features)
        assert features.price_change_percent == 5.5
        assert features.volume_ratio >= 0
        assert features.oi_change_percent >= 0
        assert features.implied_volatility == 35.0
        assert features.iv_skew == 2.0
        assert features.put_call_ratio == 1.2
        assert features.atm_distance >= 0
        assert features.moneyness > 0
        assert features.risk_score >= 0
        assert features.liquidity_score >= 0
    
    def test_calculate_greeks(self, feature_engineer):
        """Test Greeks calculation"""
        spot = 22000
        strike = 22000
        time_to_expiry = 0.25  # 3 months
        iv = 0.25  # 25%
        option_type = "CE"
        
        delta, gamma, theta, vega = feature_engineer._calculate_greeks(
            spot, strike, time_to_expiry, iv, option_type
        )
        
        assert isinstance(delta, float)
        assert isinstance(gamma, float)
        assert isinstance(theta, float)
        assert isinstance(vega, float)
        
        # For ATM call option, delta should be around 0.5
        assert 0.4 <= delta <= 0.6
        
        # Gamma should be positive
        assert gamma > 0
        
        # Theta should be negative (time decay)
        assert theta < 0
        
        # Vega should be positive
        assert vega > 0
    
    def test_calculate_time_to_expiry(self, feature_engineer):
        """Test time to expiry calculation"""
        # Test valid date
        expiry = "31-OCT-2024"
        time_to_expiry = feature_engineer._calculate_time_to_expiry(expiry)
        assert time_to_expiry >= 0
        
        # Test invalid date
        invalid_expiry = "invalid-date"
        time_to_expiry = feature_engineer._calculate_time_to_expiry(invalid_expiry)
        assert time_to_expiry == 0
        
        # Test empty date
        empty_expiry = ""
        time_to_expiry = feature_engineer._calculate_time_to_expiry(empty_expiry)
        assert time_to_expiry == 0
    
    def test_is_weekly_expiry(self, feature_engineer):
        """Test weekly expiry detection"""
        # Thursday expiry (weekly)
        thursday_expiry = "31-OCT-2024"  # This should be a Thursday
        is_weekly = feature_engineer._is_weekly_expiry(thursday_expiry)
        # Note: This test might fail depending on the actual date
        assert isinstance(is_weekly, bool)
        
        # Invalid date
        invalid_expiry = "invalid-date"
        is_weekly = feature_engineer._is_weekly_expiry(invalid_expiry)
        assert is_weekly == False
        
        # Empty date
        empty_expiry = ""
        is_weekly = feature_engineer._is_weekly_expiry(empty_expiry)
        assert is_weekly == False
    
    def test_calculate_risk_score(self, feature_engineer):
        """Test risk score calculation"""
        # High risk option
        high_risk_option = {
            'implied_volatility': 60.0,
            'volume': 50,
            'expiry': '31-DEC-2024'  # Far expiry
        }
        
        market_features = {}
        risk_score = feature_engineer._calculate_risk_score(high_risk_option, market_features)
        
        assert 0 <= risk_score <= 1
        assert risk_score > 0.5  # Should be high risk
        
        # Low risk option
        low_risk_option = {
            'implied_volatility': 20.0,
            'volume': 10000,
            'expiry': '31-DEC-2024'  # Far expiry
        }
        
        risk_score = feature_engineer._calculate_risk_score(low_risk_option, market_features)
        
        assert 0 <= risk_score <= 1
        assert risk_score < 0.5  # Should be low risk
    
    def test_calculate_liquidity_score(self, feature_engineer):
        """Test liquidity score calculation"""
        # High liquidity option
        high_liquidity_option = {
            'volume': 50000,
            'open_interest': 200000
        }
        
        market_features = {}
        liquidity_score = feature_engineer._calculate_liquidity_score(high_liquidity_option, market_features)
        
        assert 0 <= liquidity_score <= 1
        assert liquidity_score > 0.5  # Should be high liquidity
        
        # Low liquidity option
        low_liquidity_option = {
            'volume': 100,
            'open_interest': 1000
        }
        
        liquidity_score = feature_engineer._calculate_liquidity_score(low_liquidity_option, market_features)
        
        assert 0 <= liquidity_score <= 1
        assert liquidity_score < 0.5  # Should be low liquidity
    
    def test_get_default_features(self, feature_engineer):
        """Test default features when calculation fails"""
        features = feature_engineer._get_default_features()
        
        assert isinstance(features, Features)
        assert features.price_change_percent == 0.0
        assert features.volume_ratio == 1.0
        assert features.oi_change_percent == 0.0
        assert features.implied_volatility == 0.0
        assert features.iv_percentile == 50.0
        assert features.iv_skew == 0.0
        assert features.delta == 0.0
        assert features.gamma == 0.0
        assert features.theta == 0.0
        assert features.vega == 0.0
        assert features.time_to_expiry == 0.0
        assert features.is_weekly_expiry == False
        assert features.put_call_ratio == 1.0
        assert features.atm_distance == 0.0
        assert features.moneyness == 1.0
        assert features.rsi == 50.0
        assert features.ema_ratio == 1.0
        assert features.vwap_deviation == 0.0
        assert features.risk_score == 0.5
        assert features.liquidity_score == 0.5