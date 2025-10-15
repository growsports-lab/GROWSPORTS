"""
Tests for signal generation engine
"""

import pytest
from unittest.mock import Mock, patch
from signal_engine import SignalEngine, SignalResult
from feature_engineering import Features

class TestSignalEngine:
    """Test cases for SignalEngine"""
    
    @pytest.fixture
    def signal_engine(self):
        return SignalEngine()
    
    def test_rule_based_signal_buy(self, signal_engine):
        """Test rule-based buy signal generation"""
        option = {
            'symbol': 'NIFTY25OCT22000CE',
            'last_price': 45.2,
            'change_percent': 5.5,
            'volume': 2000,
            'open_interest': 60000,
            'implied_volatility': 35.0
        }
        
        features = Features(
            price_change_percent=5.5,
            volume_ratio=2.0,
            oi_change_percent=25.0,
            implied_volatility=35.0,
            iv_percentile=75.0,
            iv_skew=2.0,
            delta=0.6,
            gamma=0.02,
            theta=-0.5,
            vega=15.0,
            time_to_expiry=0.25,
            is_weekly_expiry=False,
            put_call_ratio=1.2,
            atm_distance=0.02,
            moneyness=1.0,
            rsi=65.0,
            ema_ratio=1.05,
            vwap_deviation=0.03,
            risk_score=0.4,
            liquidity_score=0.8
        )
        
        spot_prices = {'NIFTY': 22050}
        
        signal = signal_engine._rule_based_signal(option, features)
        
        assert signal is not None
        assert signal.action == "BUY"
        assert signal.symbol == "NIFTY25OCT22000CE"
        assert signal.entry_price == 45.2
        assert signal.confidence > 0.3
        assert "OI_SURGE" in signal.reason_tags
        assert "PRICE_MOMENTUM" in signal.reason_tags
    
    def test_rule_based_signal_sell(self, signal_engine):
        """Test rule-based sell signal generation"""
        option = {
            'symbol': 'NIFTY25OCT22000PE',
            'last_price': 12.8,
            'change_percent': -3.2,
            'volume': 1500,
            'open_interest': 40000,
            'implied_volatility': 28.0
        }
        
        features = Features(
            price_change_percent=-3.2,
            volume_ratio=1.5,
            oi_change_percent=-15.0,
            implied_volatility=28.0,
            iv_percentile=60.0,
            iv_skew=-1.0,
            delta=-0.4,
            gamma=0.015,
            theta=-0.3,
            vega=12.0,
            time_to_expiry=0.25,
            is_weekly_expiry=False,
            put_call_ratio=0.8,
            atm_distance=0.02,
            moneyness=1.0,
            rsi=75.0,
            ema_ratio=0.98,
            vwap_deviation=-0.02,
            risk_score=0.3,
            liquidity_score=0.7
        )
        
        spot_prices = {'NIFTY': 22050}
        
        signal = signal_engine._rule_based_signal(option, features)
        
        assert signal is not None
        assert signal.action == "SELL"
        assert signal.symbol == "NIFTY25OCT22000PE"
        assert signal.entry_price == 12.8
        assert signal.confidence > 0.2
        assert "OVERBOUGHT" in signal.reason_tags
    
    def test_rule_based_signal_no_signal(self, signal_engine):
        """Test rule-based signal with low confidence"""
        option = {
            'symbol': 'NIFTY25OCT22000CE',
            'last_price': 45.2,
            'change_percent': 0.5,
            'volume': 100,
            'open_interest': 5000,
            'implied_volatility': 20.0
        }
        
        features = Features(
            price_change_percent=0.5,
            volume_ratio=0.5,
            oi_change_percent=2.0,
            implied_volatility=20.0,
            iv_percentile=30.0,
            iv_skew=0.0,
            delta=0.5,
            gamma=0.01,
            theta=-0.2,
            vega=8.0,
            time_to_expiry=0.25,
            is_weekly_expiry=False,
            put_call_ratio=1.0,
            atm_distance=0.02,
            moneyness=1.0,
            rsi=50.0,
            ema_ratio=1.0,
            vwap_deviation=0.0,
            risk_score=0.5,
            liquidity_score=0.3
        )
        
        spot_prices = {'NIFTY': 22050}
        
        signal = signal_engine._rule_based_signal(option, features)
        
        assert signal is None  # Low confidence should return None
    
    def test_prepare_feature_vector(self, signal_engine):
        """Test feature vector preparation"""
        features = Features(
            price_change_percent=5.5,
            volume_ratio=2.0,
            oi_change_percent=25.0,
            implied_volatility=35.0,
            iv_percentile=75.0,
            iv_skew=2.0,
            delta=0.6,
            gamma=0.02,
            theta=-0.5,
            vega=15.0,
            time_to_expiry=0.25,
            is_weekly_expiry=False,
            put_call_ratio=1.2,
            atm_distance=0.02,
            moneyness=1.0,
            rsi=65.0,
            ema_ratio=1.05,
            vwap_deviation=0.03,
            risk_score=0.4,
            liquidity_score=0.8
        )
        
        feature_vector = signal_engine._prepare_feature_vector(features)
        
        assert len(feature_vector) == 20
        assert feature_vector[0] == 5.5  # price_change_percent
        assert feature_vector[1] == 2.0  # volume_ratio
        assert feature_vector[2] == 25.0  # oi_change_percent
        assert feature_vector[3] == 35.0  # implied_volatility
        assert feature_vector[4] == 75.0  # iv_percentile
        assert feature_vector[5] == 2.0  # iv_skew
        assert feature_vector[6] == 0.6  # delta
        assert feature_vector[7] == 0.02  # gamma
        assert feature_vector[8] == -0.5  # theta
        assert feature_vector[9] == 15.0  # vega
        assert feature_vector[10] == 0.25  # time_to_expiry
        assert feature_vector[11] == 0.0  # is_weekly_expiry (False)
        assert feature_vector[12] == 1.2  # put_call_ratio
        assert feature_vector[13] == 0.02  # atm_distance
        assert feature_vector[14] == 1.0  # moneyness
        assert feature_vector[15] == 65.0  # rsi
        assert feature_vector[16] == 1.05  # ema_ratio
        assert feature_vector[17] == 0.03  # vwap_deviation
        assert feature_vector[18] == 0.4  # risk_score
        assert feature_vector[19] == 0.8  # liquidity_score
    
    def test_filter_and_rank_signals(self, signal_engine):
        """Test signal filtering and ranking"""
        signals = [
            SignalResult(
                symbol="SYMBOL1",
                action="BUY",
                entry_price=100.0,
                predicted_profit_percent=5.0,
                confidence=0.9,
                target_percent=7.0,
                stop_loss_percent=3.0,
                reason_tags=["HIGH_CONFIDENCE"],
                risk_score=0.3,
                model_version="v1.0",
                backtest_expectancy=0.1
            ),
            SignalResult(
                symbol="SYMBOL2",
                action="SELL",
                entry_price=200.0,
                predicted_profit_percent=3.0,
                confidence=0.5,  # Low confidence
                target_percent=4.0,
                stop_loss_percent=2.0,
                reason_tags=["LOW_CONFIDENCE"],
                risk_score=0.9,  # High risk
                model_version="v1.0",
                backtest_expectancy=0.05
            ),
            SignalResult(
                symbol="SYMBOL3",
                action="BUY",
                entry_price=150.0,
                predicted_profit_percent=8.0,
                confidence=0.8,
                target_percent=10.0,
                stop_loss_percent=4.0,
                reason_tags=["MEDIUM_CONFIDENCE"],
                risk_score=0.4,
                model_version="v1.0",
                backtest_expectancy=0.12
            )
        ]
        
        filtered_signals = signal_engine._filter_and_rank_signals(signals)
        
        # Should filter out low confidence and high risk signals
        assert len(filtered_signals) == 2
        
        # Should be ranked by confidence * predicted_profit
        assert filtered_signals[0].symbol == "SYMBOL3"  # 0.8 * 8.0 = 6.4
        assert filtered_signals[1].symbol == "SYMBOL1"  # 0.9 * 5.0 = 4.5
    
    def test_combine_signals(self, signal_engine):
        """Test signal combination logic"""
        rule_signal = SignalResult(
            symbol="SYMBOL1",
            action="BUY",
            entry_price=100.0,
            predicted_profit_percent=5.0,
            confidence=0.7,
            target_percent=7.0,
            stop_loss_percent=3.0,
            reason_tags=["RULE_BASED"],
            risk_score=0.4,
            model_version="v1.0",
            backtest_expectancy=0.1
        )
        
        ml_signal = SignalResult(
            symbol="SYMBOL1",
            action="BUY",
            entry_price=100.0,
            predicted_profit_percent=6.0,
            confidence=0.8,
            target_percent=8.0,
            stop_loss_percent=3.0,
            reason_tags=["ML_PREDICTION"],
            risk_score=0.3,
            model_version="v1.0",
            backtest_expectancy=0.12
        )
        
        combined = signal_engine._combine_signals(rule_signal, ml_signal, {}, {})
        
        assert combined is not None
        assert combined.action == "BUY"
        assert combined.confidence == 0.75  # (0.7 + 0.8) / 2
        assert "RULE_BASED" in combined.reason_tags
        assert "ML_PREDICTION" in combined.reason_tags
        assert len(combined.reason_tags) == 2  # No duplicates
    
    def test_combine_signals_rule_only(self, signal_engine):
        """Test signal combination with only rule-based signal"""
        rule_signal = SignalResult(
            symbol="SYMBOL1",
            action="BUY",
            entry_price=100.0,
            predicted_profit_percent=5.0,
            confidence=0.7,
            target_percent=7.0,
            stop_loss_percent=3.0,
            reason_tags=["RULE_BASED"],
            risk_score=0.4,
            model_version="v1.0",
            backtest_expectancy=0.1
        )
        
        combined = signal_engine._combine_signals(rule_signal, None, {}, {})
        
        assert combined == rule_signal
    
    def test_combine_signals_ml_only(self, signal_engine):
        """Test signal combination with only ML signal"""
        ml_signal = SignalResult(
            symbol="SYMBOL1",
            action="BUY",
            entry_price=100.0,
            predicted_profit_percent=6.0,
            confidence=0.8,
            target_percent=8.0,
            stop_loss_percent=3.0,
            reason_tags=["ML_PREDICTION"],
            risk_score=0.3,
            model_version="v1.0",
            backtest_expectancy=0.12
        )
        
        combined = signal_engine._combine_signals(None, ml_signal, {}, {})
        
        assert combined == ml_signal
    
    def test_combine_signals_none(self, signal_engine):
        """Test signal combination with no signals"""
        combined = signal_engine._combine_signals(None, None, {}, {})
        
        assert combined is None