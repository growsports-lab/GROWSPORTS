"""
F&O Trading Signal Generation Engine
Combines rule-based logic with ML models to generate buy/sell signals with profit predictions.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging
from enum import Enum
import joblib
import os

# ML imports
from sklearn.ensemble import RandomForestRegressor, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_squared_error
import xgboost as xgb

logger = logging.getLogger(__name__)

class SignalAction(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

class SignalReason(Enum):
    IV_BREAKOUT = "IV_BREAKOUT"
    OI_SURGE = "OI_SURGE"
    MOMENTUM_UP = "MOMENTUM_UP"
    MOMENTUM_DOWN = "MOMENTUM_DOWN"
    VOLUME_SPIKE = "VOLUME_SPIKE"
    GAMMA_SQUEEZE = "GAMMA_SQUEEZE"
    THETA_DECAY = "THETA_DECAY"
    MEAN_REVERSION = "MEAN_REVERSION"
    TREND_FOLLOWING = "TREND_FOLLOWING"
    VOLATILITY_EXPANSION = "VOLATILITY_EXPANSION"
    VOLATILITY_CONTRACTION = "VOLATILITY_CONTRACTION"
    MAX_PAIN_ATTRACTION = "MAX_PAIN_ATTRACTION"

@dataclass
class TradingSignal:
    """Trading signal data structure"""
    timestamp: str
    instrument: Dict[str, Any]
    action: SignalAction
    entry_price: float
    predicted_profit_percent: float
    confidence: float
    target_percent: float
    stop_loss_percent: float
    reason_tags: List[SignalReason]
    model_version: str
    risk_score: float
    backtest_expectancy: float
    time_horizon_minutes: int = 60
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API responses"""
        data = asdict(self)
        data['action'] = self.action.value
        data['reason_tags'] = [reason.value for reason in self.reason_tags]
        return data

class RuleBasedSignals:
    """Rule-based signal generation logic"""
    
    def __init__(self):
        self.min_confidence = 0.6
        self.min_volume = 100
        self.min_oi = 1000
        
    def check_oi_surge_signal(self, features: Dict) -> Tuple[Optional[SignalAction], float, List[SignalReason]]:
        """Check for OI surge signals"""
        oi_change_ratio = features.get('oi_change_ratio', 0)
        volume_surge_ratio = features.get('volume_surge_ratio', 1)
        delta = features.get('delta', 0)
        
        reasons = []
        confidence = 0.0
        action = None
        
        # Strong OI increase with volume
        if oi_change_ratio > 0.2 and volume_surge_ratio > 2.0:
            reasons.append(SignalReason.OI_SURGE)
            confidence += 0.3
            
            # Direction based on delta
            if delta > 0.3:  # Call option with positive delta
                action = SignalAction.BUY
                confidence += 0.2
            elif delta < -0.3:  # Put option with negative delta
                action = SignalAction.BUY
                confidence += 0.2
        
        # Volume spike without OI increase (potential short-term move)
        elif volume_surge_ratio > 3.0:
            reasons.append(SignalReason.VOLUME_SPIKE)
            confidence += 0.2
            
        return action, confidence, reasons
    
    def check_iv_breakout_signal(self, features: Dict) -> Tuple[Optional[SignalAction], float, List[SignalReason]]:
        """Check for IV breakout signals"""
        iv_percentile = features.get('iv_percentile', 0.5)
        implied_volatility = features.get('implied_volatility', 0)
        vega = features.get('vega', 0)
        time_to_expiry_days = features.get('time_to_expiry_days', 0)
        
        reasons = []
        confidence = 0.0
        action = None
        
        # Low IV with potential for expansion
        if iv_percentile < 0.2 and time_to_expiry_days > 7:
            reasons.append(SignalReason.VOLATILITY_EXPANSION)
            action = SignalAction.BUY
            confidence += 0.25
            
        # High IV with potential for contraction
        elif iv_percentile > 0.8:
            reasons.append(SignalReason.VOLATILITY_CONTRACTION)
            action = SignalAction.SELL
            confidence += 0.2
            
        # IV breakout above historical levels
        elif iv_percentile > 0.9 and abs(vega) > 0.1:
            reasons.append(SignalReason.IV_BREAKOUT)
            action = SignalAction.BUY
            confidence += 0.3
            
        return action, confidence, reasons
    
    def check_momentum_signal(self, features: Dict, price_history: List[float]) -> Tuple[Optional[SignalAction], float, List[SignalReason]]:
        """Check for momentum signals"""
        if len(price_history) < 5:
            return None, 0.0, []
        
        delta = features.get('delta', 0)
        gamma = features.get('gamma', 0)
        moneyness = features.get('moneyness', 1)
        
        reasons = []
        confidence = 0.0
        action = None
        
        # Calculate price momentum
        recent_prices = price_history[-5:]
        price_change = (recent_prices[-1] - recent_prices[0]) / recent_prices[0]
        
        # Strong upward momentum
        if price_change > 0.05:  # 5% increase
            reasons.append(SignalReason.MOMENTUM_UP)
            
            # For options near ATM with high gamma
            if 0.95 <= moneyness <= 1.05 and gamma > 0.01:
                reasons.append(SignalReason.GAMMA_SQUEEZE)
                action = SignalAction.BUY
                confidence += 0.35
            else:
                action = SignalAction.BUY
                confidence += 0.25
                
        # Strong downward momentum
        elif price_change < -0.05:
            reasons.append(SignalReason.MOMENTUM_DOWN)
            action = SignalAction.SELL
            confidence += 0.2
            
        return action, confidence, reasons
    
    def check_theta_decay_signal(self, features: Dict) -> Tuple[Optional[SignalAction], float, List[SignalReason]]:
        """Check for theta decay opportunities"""
        theta = features.get('theta', 0)
        time_to_expiry_days = features.get('time_to_expiry_days', 30)
        is_itm = features.get('is_itm', False)
        implied_volatility = features.get('implied_volatility', 0)
        
        reasons = []
        confidence = 0.0
        action = None
        
        # High theta decay with low time to expiry
        if abs(theta) > 0.5 and time_to_expiry_days < 7:
            reasons.append(SignalReason.THETA_DECAY)
            
            # Sell OTM options with high theta
            if not is_itm and implied_volatility > 0.2:
                action = SignalAction.SELL
                confidence += 0.3
                
        return action, confidence, reasons
    
    def check_mean_reversion_signal(self, features: Dict, underlying_price: float, 
                                  max_pain_level: float) -> Tuple[Optional[SignalAction], float, List[SignalReason]]:
        """Check for mean reversion signals"""
        distance_from_atm = features.get('distance_from_atm', 0)
        moneyness = features.get('moneyness', 1)
        
        reasons = []
        confidence = 0.0
        action = None
        
        # Price attraction to max pain level
        if max_pain_level > 0:
            distance_to_max_pain = abs(underlying_price - max_pain_level) / underlying_price
            
            if distance_to_max_pain > 0.02:  # More than 2% away from max pain
                reasons.append(SignalReason.MAX_PAIN_ATTRACTION)
                
                # Expect reversion to max pain
                if underlying_price > max_pain_level:
                    # Price above max pain, expect downward move
                    if moneyness > 1.02:  # Call options
                        action = SignalAction.SELL
                    else:  # Put options
                        action = SignalAction.BUY
                else:
                    # Price below max pain, expect upward move
                    if moneyness < 0.98:  # Put options
                        action = SignalAction.SELL
                    else:  # Call options
                        action = SignalAction.BUY
                
                confidence += 0.15
        
        # Extreme moneyness reversion
        if moneyness > 1.1 or moneyness < 0.9:
            reasons.append(SignalReason.MEAN_REVERSION)
            confidence += 0.1
            
        return action, confidence, reasons

class MLSignalPredictor:
    """Machine Learning based signal prediction"""
    
    def __init__(self, model_dir: str = "models"):
        self.model_dir = model_dir
        self.profit_model = None
        self.direction_model = None
        self.scaler = StandardScaler()
        self.feature_columns = []
        self.model_version = "v1.0.0"
        
        # Ensure model directory exists
        os.makedirs(model_dir, exist_ok=True)
        
    def prepare_features(self, features: Dict) -> np.ndarray:
        """Prepare features for ML model"""
        # Define feature columns for ML model
        ml_features = [
            'time_to_expiry_days', 'moneyness', 'implied_volatility',
            'delta', 'gamma', 'theta', 'vega', 'volume_oi_ratio',
            'oi_change_ratio', 'volume_surge_ratio', 'distance_from_atm',
            'iv_percentile', 'bid_ask_spread_pct'
        ]
        
        # Extract features with defaults
        feature_vector = []
        for feature in ml_features:
            value = features.get(feature, 0.0)
            # Handle None values
            if value is None:
                value = 0.0
            feature_vector.append(float(value))
        
        return np.array(feature_vector).reshape(1, -1)
    
    def train_models(self, training_data: pd.DataFrame):
        """Train ML models on historical data"""
        if training_data.empty:
            logger.warning("No training data available for ML models")
            return
        
        # Prepare features
        feature_columns = [
            'time_to_expiry_days', 'moneyness', 'implied_volatility',
            'delta', 'gamma', 'theta', 'vega', 'volume_oi_ratio',
            'oi_change_ratio', 'volume_surge_ratio', 'distance_from_atm',
            'iv_percentile', 'bid_ask_spread_pct'
        ]
        
        # Filter available columns
        available_columns = [col for col in feature_columns if col in training_data.columns]
        
        if len(available_columns) < 5:
            logger.warning("Insufficient features for ML training")
            return
        
        X = training_data[available_columns].fillna(0)
        
        # Train profit prediction model
        if 'actual_profit_percent' in training_data.columns:
            y_profit = training_data['actual_profit_percent'].fillna(0)
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_profit, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train XGBoost regressor for profit prediction
            self.profit_model = xgb.XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )
            
            self.profit_model.fit(X_train_scaled, y_train)
            
            # Evaluate
            y_pred = self.profit_model.predict(X_test_scaled)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            logger.info(f"Profit prediction model RMSE: {rmse:.4f}")
        
        # Train direction prediction model
        if 'signal_direction' in training_data.columns:
            y_direction = training_data['signal_direction'].fillna(0)
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_direction, test_size=0.2, random_state=42
            )
            
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train Gradient Boosting classifier for direction
            self.direction_model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
            
            self.direction_model.fit(X_train_scaled, y_train)
            
            # Evaluate
            y_pred = self.direction_model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            logger.info(f"Direction prediction model accuracy: {accuracy:.4f}")
        
        self.feature_columns = available_columns
        self.save_models()
    
    def predict_profit(self, features: Dict) -> Tuple[float, float]:
        """
        Predict profit percentage and confidence
        
        Returns:
            Tuple of (predicted_profit_percent, confidence)
        """
        if self.profit_model is None:
            return 0.0, 0.0
        
        try:
            feature_vector = self.prepare_features(features)
            feature_vector_scaled = self.scaler.transform(feature_vector)
            
            profit_pred = self.profit_model.predict(feature_vector_scaled)[0]
            
            # Calculate confidence based on feature quality
            confidence = self._calculate_prediction_confidence(features)
            
            return float(profit_pred), confidence
            
        except Exception as e:
            logger.error(f"Error in profit prediction: {e}")
            return 0.0, 0.0
    
    def predict_direction(self, features: Dict) -> Tuple[Optional[SignalAction], float]:
        """
        Predict signal direction and confidence
        
        Returns:
            Tuple of (predicted_action, confidence)
        """
        if self.direction_model is None:
            return None, 0.0
        
        try:
            feature_vector = self.prepare_features(features)
            feature_vector_scaled = self.scaler.transform(feature_vector)
            
            direction_pred = self.direction_model.predict(feature_vector_scaled)[0]
            direction_proba = self.direction_model.predict_proba(feature_vector_scaled)[0]
            
            # Convert prediction to action
            if direction_pred == 1:
                action = SignalAction.BUY
            elif direction_pred == -1:
                action = SignalAction.SELL
            else:
                action = SignalAction.HOLD
            
            # Confidence from probability
            confidence = max(direction_proba)
            
            return action, confidence
            
        except Exception as e:
            logger.error(f"Error in direction prediction: {e}")
            return None, 0.0
    
    def _calculate_prediction_confidence(self, features: Dict) -> float:
        """Calculate prediction confidence based on feature quality"""
        confidence = 0.5  # Base confidence
        
        # Higher confidence for liquid options
        volume_oi_ratio = features.get('volume_oi_ratio', 0)
        if volume_oi_ratio > 0.1:
            confidence += 0.1
        
        # Higher confidence for options with good IV data
        if features.get('implied_volatility', 0) > 0:
            confidence += 0.1
        
        # Higher confidence for ATM options
        distance_from_atm = features.get('distance_from_atm', 1)
        if distance_from_atm < 0.05:
            confidence += 0.1
        
        # Higher confidence with more time to expiry
        time_to_expiry = features.get('time_to_expiry_days', 0)
        if time_to_expiry > 7:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def save_models(self):
        """Save trained models to disk"""
        try:
            if self.profit_model:
                joblib.dump(self.profit_model, f"{self.model_dir}/profit_model.pkl")
            if self.direction_model:
                joblib.dump(self.direction_model, f"{self.model_dir}/direction_model.pkl")
            joblib.dump(self.scaler, f"{self.model_dir}/scaler.pkl")
            
            logger.info("Models saved successfully")
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def load_models(self):
        """Load trained models from disk"""
        try:
            profit_model_path = f"{self.model_dir}/profit_model.pkl"
            direction_model_path = f"{self.model_dir}/direction_model.pkl"
            scaler_path = f"{self.model_dir}/scaler.pkl"
            
            if os.path.exists(profit_model_path):
                self.profit_model = joblib.load(profit_model_path)
            if os.path.exists(direction_model_path):
                self.direction_model = joblib.load(direction_model_path)
            if os.path.exists(scaler_path):
                self.scaler = joblib.load(scaler_path)
            
            logger.info("Models loaded successfully")
        except Exception as e:
            logger.error(f"Error loading models: {e}")

class SignalGenerator:
    """Main signal generation engine"""
    
    def __init__(self, model_dir: str = "models"):
        self.rule_engine = RuleBasedSignals()
        self.ml_predictor = MLSignalPredictor(model_dir)
        self.min_confidence = 0.7
        self.max_risk_score = 0.8
        
        # Load pre-trained models if available
        self.ml_predictor.load_models()
    
    def generate_signal(self, features: Dict, price_history: List[float],
                       underlying_price: float, max_pain_level: float = 0,
                       instrument_info: Dict = None) -> Optional[TradingSignal]:
        """
        Generate comprehensive trading signal
        
        Args:
            features: Engineered features dictionary
            price_history: Historical price data
            underlying_price: Current underlying asset price
            max_pain_level: Max pain strike level
            instrument_info: Instrument metadata
            
        Returns:
            TradingSignal object or None
        """
        if instrument_info is None:
            instrument_info = {}
        
        # Collect signals from different sources
        signals = []
        all_reasons = []
        total_confidence = 0.0
        
        # Rule-based signals
        oi_action, oi_conf, oi_reasons = self.rule_engine.check_oi_surge_signal(features)
        if oi_action and oi_conf > 0.1:
            signals.append((oi_action, oi_conf))
            all_reasons.extend(oi_reasons)
            total_confidence += oi_conf
        
        iv_action, iv_conf, iv_reasons = self.rule_engine.check_iv_breakout_signal(features)
        if iv_action and iv_conf > 0.1:
            signals.append((iv_action, iv_conf))
            all_reasons.extend(iv_reasons)
            total_confidence += iv_conf
        
        momentum_action, momentum_conf, momentum_reasons = self.rule_engine.check_momentum_signal(features, price_history)
        if momentum_action and momentum_conf > 0.1:
            signals.append((momentum_action, momentum_conf))
            all_reasons.extend(momentum_reasons)
            total_confidence += momentum_conf
        
        theta_action, theta_conf, theta_reasons = self.rule_engine.check_theta_decay_signal(features)
        if theta_action and theta_conf > 0.1:
            signals.append((theta_action, theta_conf))
            all_reasons.extend(theta_reasons)
            total_confidence += theta_conf
        
        reversion_action, reversion_conf, reversion_reasons = self.rule_engine.check_mean_reversion_signal(
            features, underlying_price, max_pain_level
        )
        if reversion_action and reversion_conf > 0.1:
            signals.append((reversion_action, reversion_conf))
            all_reasons.extend(reversion_reasons)
            total_confidence += reversion_conf
        
        # ML predictions
        ml_profit, ml_profit_conf = self.ml_predictor.predict_profit(features)
        ml_direction, ml_direction_conf = self.ml_predictor.predict_direction(features)
        
        if ml_direction and ml_direction_conf > 0.6:
            signals.append((ml_direction, ml_direction_conf))
            total_confidence += ml_direction_conf
        
        # No signals generated
        if not signals:
            return None
        
        # Aggregate signals
        buy_weight = sum(conf for action, conf in signals if action == SignalAction.BUY)
        sell_weight = sum(conf for action, conf in signals if action == SignalAction.SELL)
        
        # Determine final action
        if buy_weight > sell_weight and buy_weight > 0.3:
            final_action = SignalAction.BUY
            confidence = min(buy_weight, 1.0)
        elif sell_weight > buy_weight and sell_weight > 0.3:
            final_action = SignalAction.SELL
            confidence = min(sell_weight, 1.0)
        else:
            final_action = SignalAction.HOLD
            confidence = 0.5
        
        # Skip low confidence signals
        if confidence < self.min_confidence:
            return None
        
        # Calculate profit prediction
        if abs(ml_profit) > 0.5:  # ML model has meaningful prediction
            predicted_profit = ml_profit
        else:
            # Use rule-based profit estimation
            predicted_profit = self._estimate_rule_based_profit(features, final_action, all_reasons)
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(features, final_action)
        
        # Skip high-risk signals
        if risk_score > self.max_risk_score:
            return None
        
        # Calculate targets and stops
        target_percent, stop_loss_percent = self._calculate_targets_and_stops(
            predicted_profit, confidence, risk_score
        )
        
        # Create signal
        signal = TradingSignal(
            timestamp=datetime.now().isoformat(),
            instrument=instrument_info,
            action=final_action,
            entry_price=features.get('last_price', 0),
            predicted_profit_percent=predicted_profit,
            confidence=confidence,
            target_percent=target_percent,
            stop_loss_percent=stop_loss_percent,
            reason_tags=list(set(all_reasons)),  # Remove duplicates
            model_version=self.ml_predictor.model_version,
            risk_score=risk_score,
            backtest_expectancy=0.0,  # To be filled by backtesting
            time_horizon_minutes=60
        )
        
        return signal
    
    def _estimate_rule_based_profit(self, features: Dict, action: SignalAction, 
                                  reasons: List[SignalReason]) -> float:
        """Estimate profit based on rule-based logic"""
        base_profit = 0.0
        
        # Profit estimation based on reasons
        for reason in reasons:
            if reason == SignalReason.OI_SURGE:
                base_profit += 8.0
            elif reason == SignalReason.IV_BREAKOUT:
                base_profit += 12.0
            elif reason == SignalReason.MOMENTUM_UP:
                base_profit += 6.0
            elif reason == SignalReason.GAMMA_SQUEEZE:
                base_profit += 15.0
            elif reason == SignalReason.VOLUME_SPIKE:
                base_profit += 4.0
            elif reason == SignalReason.VOLATILITY_EXPANSION:
                base_profit += 10.0
        
        # Adjust based on option characteristics
        time_to_expiry = features.get('time_to_expiry_days', 30)
        moneyness = features.get('moneyness', 1)
        
        # Time decay adjustment
        if time_to_expiry < 7:
            base_profit *= 0.7  # Reduce for short-term options
        elif time_to_expiry > 30:
            base_profit *= 1.2  # Increase for longer-term options
        
        # Moneyness adjustment
        if 0.95 <= moneyness <= 1.05:  # ATM
            base_profit *= 1.1
        elif moneyness < 0.9 or moneyness > 1.1:  # Deep OTM/ITM
            base_profit *= 0.8
        
        # Direction adjustment
        if action == SignalAction.SELL:
            base_profit *= 0.8  # Conservative for sell signals
        
        return min(base_profit, 25.0)  # Cap at 25%
    
    def _calculate_risk_score(self, features: Dict, action: SignalAction) -> float:
        """Calculate risk score for the signal"""
        risk = 0.0
        
        # Liquidity risk
        volume_oi_ratio = features.get('volume_oi_ratio', 0)
        if volume_oi_ratio < 0.05:
            risk += 0.3
        
        # Time decay risk
        time_to_expiry = features.get('time_to_expiry_days', 30)
        if time_to_expiry < 3:
            risk += 0.4
        elif time_to_expiry < 7:
            risk += 0.2
        
        # Volatility risk
        iv_percentile = features.get('iv_percentile', 0.5)
        if iv_percentile > 0.9:
            risk += 0.2
        
        # Moneyness risk
        distance_from_atm = features.get('distance_from_atm', 0)
        if distance_from_atm > 0.1:
            risk += 0.3
        
        # Bid-ask spread risk
        bid_ask_spread_pct = features.get('bid_ask_spread_pct', 0)
        if bid_ask_spread_pct > 0.1:
            risk += 0.2
        
        return min(risk, 1.0)
    
    def _calculate_targets_and_stops(self, predicted_profit: float, confidence: float, 
                                   risk_score: float) -> Tuple[float, float]:
        """Calculate target and stop-loss percentages"""
        # Base target is predicted profit
        target = abs(predicted_profit)
        
        # Adjust target based on confidence
        target *= confidence
        
        # Calculate stop loss (risk-adjusted)
        stop_loss = target * (0.3 + risk_score * 0.4)  # 30-70% of target
        
        # Minimum and maximum bounds
        target = max(target, 2.0)  # Minimum 2% target
        target = min(target, 30.0)  # Maximum 30% target
        
        stop_loss = max(stop_loss, 1.0)  # Minimum 1% stop
        stop_loss = min(stop_loss, 15.0)  # Maximum 15% stop
        
        return target, stop_loss

if __name__ == "__main__":
    # Test signal generation
    logging.basicConfig(level=logging.INFO)
    
    generator = SignalGenerator()
    
    # Test features
    test_features = {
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
    underlying_price = 21950
    max_pain = 22000
    
    instrument_info = {
        'symbol': 'NIFTY25OCT22000CE',
        'type': 'OPTION',
        'underlying': 'NIFTY',
        'expiry': '2025-10-31',
        'strike': 22000,
        'option_type': 'CE'
    }
    
    signal = generator.generate_signal(
        test_features, price_history, underlying_price, max_pain, instrument_info
    )
    
    if signal:
        print("=== Generated Signal ===")
        signal_dict = signal.to_dict()
        for key, value in signal_dict.items():
            print(f"{key}: {value}")
    else:
        print("No signal generated")