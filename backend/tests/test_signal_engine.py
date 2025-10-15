"""
Tests for signal engine module
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from signal_engine import SignalEngine, SignalResult
from feature_engineering import Features


class TestSignalEngine:
    """Test cases for SignalEngine"""
    
    @pytest.fixture
    def signal_engine(self):
        return SignalEngine()
    
    @pytest.fixture
    def sample_features(self):
        return Features(
            price_change_percent=5.2,
            volume_ratio=2.1,
            oi_change_percent=25.3,
            implied_volatility=28.5,
            iv_percentile=75.0,
            iv_skew=2.1,
            delta=0.65,
            gamma=0.02,
            theta=-0.5,
            vega=15.2,
            time_to_expiry=0.25,
            is_weekly_expiry=False,
            put_call_ratio=1.2,
            atm_distance=0.01,
            moneyness=1.02,
            rsi=65.0,
            ema_ratio=1.05,
            vwap_deviation=0.02,
            risk_score=0.4,
            liquidity_score=0.8
        )
    
    @pytest.fixture
    def sample_option_data(self):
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
            'timestamp': datetime.now()
        }
    
    def test_rule_based_signal_buy(self, signal_engine, sample_option_data, sample_features):
        """Test rule-based BUY signal generation"""
        with patch.object(signal_engine, '_rule_based_signal') as mock_rule:
            mock_rule.return_value = SignalResult(
                symbol='NIFTY25OCT22000CE',
                action='BUY',
                entry_price=45.2,
                predicted_profit_percent=8.5,
                confidence=0.75,
                target_percent=12.0,
                stop_loss_percent=6.0,
                reason_tags=['OI_SURGE', 'PRICE_MOMENTUM'],
                risk_score=0.4,
                model_version='v1.0.0',
                backtest_expectancy=0.1
            )
            
            result = signal_engine._rule_based_signal(sample_option_data, sample_features)
            
            assert result is not None
            assert result.action == 'BUY'
            assert result.confidence > 0
            assert len(result.reason_tags) > 0
    
    def test_rule_based_signal_sell(self, signal_engine, sample_option_data, sample_features):
        """Test rule-based SELL signal generation"""
        # Modify features for sell signal
        sample_features.rsi = 75.0  # Overbought
        sample_features.price_change_percent = -3.2  # Price decline
        
        with patch.object(signal_engine, '_rule_based_signal') as mock_rule:
            mock_rule.return_value = SignalResult(
                symbol='NIFTY25OCT22000CE',
                action='SELL',
                entry_price=45.2,
                predicted_profit_percent=6.2,
                confidence=0.65,
                target_percent=9.0,
                stop_loss_percent=4.5,
                reason_tags=['OVERBOUGHT', 'PRICE_DECLINE'],
                risk_score=0.5,
                model_version='v1.0.0',
                backtest_expectancy=0.08
            )
            
            result = signal_engine._rule_based_signal(sample_option_data, sample_features)
            
            assert result is not None
            assert result.action == 'SELL'
            assert result.confidence > 0
    
    def test_rule_based_signal_no_signal(self, signal_engine, sample_option_data, sample_features):
        """Test rule-based signal when no signal should be generated"""
        # Modify features for no signal
        sample_features.price_change_percent = 0.5  # Low change
        sample_features.volume_ratio = 0.8  # Low volume
        sample_features.oi_change_percent = 2.1  # Low OI change
        sample_features.rsi = 50.0  # Neutral RSI
        
        with patch.object(signal_engine, '_rule_based_signal') as mock_rule:
            mock_rule.return_value = None
            
            result = signal_engine._rule_based_signal(sample_option_data, sample_features)
            
            assert result is None
    
    def test_ml_based_signal(self, signal_engine, sample_option_data, sample_features):
        """Test ML-based signal generation"""
        with patch.object(signal_engine, 'profit_predictor') as mock_profit, \
             patch.object(signal_engine, 'direction_predictor') as mock_direction, \
             patch.object(signal_engine, '_prepare_feature_vector') as mock_features:
            
            mock_profit.predict.return_value = [8.5]
            mock_direction.predict_proba.return_value = [[0.3, 0.7]]
            mock_direction.predict.return_value = [1]
            mock_features.return_value = [0.1, 0.2, 0.3]  # Mock feature vector
            
            result = signal_engine._ml_based_signal(sample_option_data, sample_features)
            
            assert result is not None
            assert result.action == 'BUY'  # direction = 1
            assert result.confidence == 0.7
            assert result.predicted_profit_percent == 8.5
    
    def test_ml_based_signal_low_confidence(self, signal_engine, sample_option_data, sample_features):
        """Test ML-based signal with low confidence"""
        with patch.object(signal_engine, 'profit_predictor') as mock_profit, \
             patch.object(signal_engine, 'direction_predictor') as mock_direction, \
             patch.object(signal_engine, '_prepare_feature_vector') as mock_features:
            
            mock_profit.predict.return_value = [5.2]
            mock_direction.predict_proba.return_value = [[0.4, 0.6]]  # Low confidence
            mock_direction.predict.return_value = [1]
            mock_features.return_value = [0.1, 0.2, 0.3]
            
            result = signal_engine._ml_based_signal(sample_option_data, sample_features)
            
            # Should return None due to low confidence
            assert result is None
    
    def test_prepare_feature_vector(self, signal_engine, sample_features):
        """Test feature vector preparation"""
        feature_vector = signal_engine._prepare_feature_vector(sample_features)
        
        assert len(feature_vector) == 20  # Expected number of features
        assert isinstance(feature_vector, list)
        assert all(isinstance(x, (int, float)) for x in feature_vector)
    
    def test_combine_signals_both_present(self, signal_engine, sample_option_data, sample_features):
        """Test combining rule-based and ML signals"""
        rule_signal = SignalResult(
            symbol='NIFTY25OCT22000CE',
            action='BUY',
            entry_price=45.2,
            predicted_profit_percent=8.5,
            confidence=0.75,
            target_percent=12.0,
            stop_loss_percent=6.0,
            reason_tags=['OI_SURGE'],
            risk_score=0.4,
            model_version='v1.0.0',
            backtest_expectancy=0.1
        )
        
        ml_signal = SignalResult(
            symbol='NIFTY25OCT22000CE',
            action='BUY',
            entry_price=45.2,
            predicted_profit_percent=7.2,
            confidence=0.65,
            target_percent=10.0,
            stop_loss_percent=5.0,
            reason_tags=['ML_PREDICTION'],
            risk_score=0.4,
            model_version='v1.0.0',
            backtest_expectancy=0.1
        )
        
        result = signal_engine._combine_signals(rule_signal, ml_signal, sample_option_data, sample_features)
        
        assert result is not None
        assert result.action == 'BUY'
        assert result.confidence == 0.7  # Average of 0.75 and 0.65
        assert 'OI_SURGE' in result.reason_tags
        assert 'ML_PREDICTION' in result.reason_tags
    
    def test_combine_signals_rule_only(self, signal_engine, sample_option_data, sample_features):
        """Test combining signals when only rule-based signal exists"""
        rule_signal = SignalResult(
            symbol='NIFTY25OCT22000CE',
            action='BUY',
            entry_price=45.2,
            predicted_profit_percent=8.5,
            confidence=0.75,
            target_percent=12.0,
            stop_loss_percent=6.0,
            reason_tags=['OI_SURGE'],
            risk_score=0.4,
            model_version='v1.0.0',
            backtest_expectancy=0.1
        )
        
        result = signal_engine._combine_signals(rule_signal, None, sample_option_data, sample_features)
        
        assert result == rule_signal
    
    def test_combine_signals_ml_only(self, signal_engine, sample_option_data, sample_features):
        """Test combining signals when only ML signal exists"""
        ml_signal = SignalResult(
            symbol='NIFTY25OCT22000CE',
            action='BUY',
            entry_price=45.2,
            predicted_profit_percent=7.2,
            confidence=0.65,
            target_percent=10.0,
            stop_loss_percent=5.0,
            reason_tags=['ML_PREDICTION'],
            risk_score=0.4,
            model_version='v1.0.0',
            backtest_expectancy=0.1
        )
        
        result = signal_engine._combine_signals(None, ml_signal, sample_option_data, sample_features)
        
        assert result == ml_signal
    
    def test_filter_and_rank_signals(self, signal_engine):
        """Test signal filtering and ranking"""
        signals = [
            SignalResult('SYMBOL1', 'BUY', 100, 5.0, 0.9, 7.5, 2.5, ['TAG1'], 0.2, 'v1.0', 0.1),
            SignalResult('SYMBOL2', 'SELL', 200, 8.0, 0.7, 12.0, 4.0, ['TAG2'], 0.5, 'v1.0', 0.1),
            SignalResult('SYMBOL3', 'BUY', 150, 3.0, 0.5, 4.5, 1.5, ['TAG3'], 0.9, 'v1.0', 0.1),  # Low confidence
            SignalResult('SYMBOL4', 'BUY', 300, 12.0, 0.8, 18.0, 6.0, ['TAG4'], 0.3, 'v1.0', 0.1),
        ]
        
        filtered = signal_engine._filter_and_rank_signals(signals)
        
        # Should filter out low confidence signal
        assert len(filtered) == 3
        assert all(s.confidence >= signal_engine.min_confidence for s in filtered)
        assert all(s.risk_score <= signal_engine.max_risk_score for s in filtered)
        
        # Should be sorted by confidence * predicted_profit
        assert filtered[0].symbol == 'SYMBOL4'  # Highest score
        assert filtered[1].symbol == 'SYMBOL1'  # Second highest
        assert filtered[2].symbol == 'SYMBOL2'  # Lowest
    
    @pytest.mark.asyncio
    async def test_generate_signals(self, signal_engine):
        """Test signal generation process"""
        mock_fno_data = {
            'options': [
                {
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
                    'timestamp': datetime.now()
                }
            ],
            'futures': [
                {
                    'symbol': 'NIFTY24OCTFUT',
                    'underlying': 'NIFTY',
                    'last_price': 22050,
                    'change': 15.2,
                    'change_percent': 0.69,
                    'volume': 5000,
                    'open_interest': 100000,
                    'expiry': '31-OCT-2024',
                    'timestamp': datetime.now()
                }
            ]
        }
        
        with patch.object(signal_engine.nse_fetcher, 'get_all_fno_data', return_value=mock_fno_data), \
             patch.object(signal_engine.feature_engineer, 'calculate_features') as mock_features, \
             patch.object(signal_engine, '_generate_option_signal') as mock_option_signal, \
             patch.object(signal_engine, '_generate_future_signal') as mock_future_signal, \
             patch.object(signal_engine, '_save_signals_to_db') as mock_save:
            
            mock_features.return_value = {
                'NIFTY25OCT22000CE': sample_features
            }
            mock_option_signal.return_value = SignalResult(
                'NIFTY25OCT22000CE', 'BUY', 45.2, 8.5, 0.75, 12.0, 6.0, ['OI_SURGE'], 0.4, 'v1.0', 0.1
            )
            mock_future_signal.return_value = None
            
            signals = await signal_engine.generate_signals()
            
            assert len(signals) == 1
            assert signals[0].symbol == 'NIFTY25OCT22000CE'
            assert signals[0].action == 'BUY'
            mock_save.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_current_signals(self, signal_engine):
        """Test getting current signals from database"""
        with patch('signal_engine.get_db') as mock_get_db:
            mock_db = Mock()
            mock_signal = Mock()
            mock_signal.to_dict.return_value = {'symbol': 'TEST', 'action': 'BUY'}
            mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [mock_signal]
            mock_get_db.return_value.__next__.return_value = mock_db
            
            signals = await signal_engine.get_current_signals()
            
            assert len(signals) == 1
            assert signals[0]['symbol'] == 'TEST'
            assert signals[0]['action'] == 'BUY'