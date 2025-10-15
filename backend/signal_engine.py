"""
Signal generation engine combining rule-based and ML approaches
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging
import json
import pickle
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import xgboost as xgb
from dataclasses import dataclass
import redis
import os

from feature_engineering import FeatureEngineer, Features
from database import get_db, Signal
from data_fetcher import NSEDataFetcher

logger = logging.getLogger(__name__)

@dataclass
class SignalResult:
    """Result of signal generation"""
    symbol: str
    action: str  # BUY, SELL, HOLD
    entry_price: float
    predicted_profit_percent: float
    confidence: float
    target_percent: float
    stop_loss_percent: float
    reason_tags: List[str]
    risk_score: float
    model_version: str
    backtest_expectancy: float

class SignalEngine:
    """Main signal generation engine"""
    
    def __init__(self):
        self.feature_engineer = FeatureEngineer()
        self.nse_fetcher = NSEDataFetcher()
        self.redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
        
        # ML Models
        self.profit_predictor = None
        self.direction_predictor = None
        self.scaler = StandardScaler()
        
        # Model parameters
        self.model_version = "v1.0.0"
        self.min_confidence = 0.6
        self.max_risk_score = 0.8
        
        # Initialize models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize ML models"""
        try:
            # Try to load pre-trained models
            self._load_models()
        except Exception as e:
            logger.warning(f"Could not load pre-trained models: {e}")
            # Initialize with default models
            self._create_default_models()
    
    def _create_default_models(self):
        """Create default ML models"""
        self.profit_predictor = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        
        self.direction_predictor = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
    
    def _load_models(self):
        """Load pre-trained models from Redis"""
        try:
            # Load profit predictor
            profit_model_data = self.redis_client.get("profit_predictor_model")
            if profit_model_data:
                self.profit_predictor = pickle.loads(profit_model_data)
            
            # Load direction predictor
            direction_model_data = self.redis_client.get("direction_predictor_model")
            if direction_model_data:
                self.direction_predictor = pickle.loads(direction_model_data)
            
            # Load scaler
            scaler_data = self.redis_client.get("feature_scaler")
            if scaler_data:
                self.scaler = pickle.loads(scaler_data)
                
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            raise
    
    def _save_models(self):
        """Save trained models to Redis"""
        try:
            if self.profit_predictor:
                self.redis_client.setex("profit_predictor_model", 86400, pickle.dumps(self.profit_predictor))
            
            if self.direction_predictor:
                self.redis_client.setex("direction_predictor_model", 86400, pickle.dumps(self.direction_predictor))
            
            self.redis_client.setex("feature_scaler", 86400, pickle.dumps(self.scaler))
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    async def generate_signals(self) -> List[SignalResult]:
        """Generate trading signals for all F&O instruments"""
        try:
            # Get latest F&O data
            fno_data = await self.nse_fetcher.get_all_fno_data()
            options_data = fno_data.get('options', [])
            futures_data = fno_data.get('futures', [])
            
            if not options_data and not futures_data:
                logger.warning("No F&O data available for signal generation")
                return []
            
            # Calculate spot prices (approximate from futures)
            spot_prices = self._calculate_spot_prices(futures_data)
            
            # Calculate features
            features = self.feature_engineer.calculate_features(
                options_data, futures_data, spot_prices
            )
            
            # Generate signals
            signals = []
            
            # Generate signals for options
            for option in options_data:
                symbol = option.get('symbol', '')
                if symbol in features:
                    signal = self._generate_option_signal(option, features[symbol], spot_prices)
                    if signal:
                        signals.append(signal)
            
            # Generate signals for futures
            for future in futures_data:
                signal = self._generate_future_signal(future, spot_prices)
                if signal:
                    signals.append(signal)
            
            # Filter and rank signals
            filtered_signals = self._filter_and_rank_signals(signals)
            
            # Save signals to database
            await self._save_signals_to_db(filtered_signals)
            
            logger.info(f"Generated {len(filtered_signals)} trading signals")
            return filtered_signals
            
        except Exception as e:
            logger.error(f"Error generating signals: {e}")
            return []
    
    def _calculate_spot_prices(self, futures_data: List[Dict]) -> Dict[str, float]:
        """Calculate approximate spot prices from futures data"""
        spot_prices = {}
        
        try:
            for future in futures_data:
                underlying = future.get('underlying', '')
                if underlying and underlying not in spot_prices:
                    # Use futures price as approximate spot price
                    spot_prices[underlying] = future.get('last_price', 0)
        except Exception as e:
            logger.error(f"Error calculating spot prices: {e}")
        
        return spot_prices
    
    def _generate_option_signal(self, option: Dict, features: Features, 
                               spot_prices: Dict[str, float]) -> Optional[SignalResult]:
        """Generate signal for an option"""
        try:
            # Rule-based signal generation
            rule_signal = self._rule_based_signal(option, features)
            
            # ML-based signal generation
            ml_signal = self._ml_based_signal(option, features)
            
            # Combine signals
            final_signal = self._combine_signals(rule_signal, ml_signal, option, features)
            
            return final_signal
            
        except Exception as e:
            logger.error(f"Error generating option signal: {e}")
            return None
    
    def _generate_future_signal(self, future: Dict, spot_prices: Dict[str, float]) -> Optional[SignalResult]:
        """Generate signal for a future"""
        try:
            # Simple momentum-based signal for futures
            change_percent = future.get('change_percent', 0)
            volume = future.get('volume', 0)
            
            if abs(change_percent) > 1.0 and volume > 1000:
                action = "BUY" if change_percent > 0 else "SELL"
                confidence = min(abs(change_percent) / 5.0, 1.0)
                
                return SignalResult(
                    symbol=future.get('symbol', ''),
                    action=action,
                    entry_price=future.get('last_price', 0),
                    predicted_profit_percent=abs(change_percent) * 0.5,
                    confidence=confidence,
                    target_percent=abs(change_percent) * 1.5,
                    stop_loss_percent=abs(change_percent) * 0.5,
                    reason_tags=["MOMENTUM", "VOLUME_SURGE"],
                    risk_score=0.5,
                    model_version=self.model_version,
                    backtest_expectancy=0.1
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating future signal: {e}")
            return None
    
    def _rule_based_signal(self, option: Dict, features: Features) -> Optional[SignalResult]:
        """Generate rule-based signal"""
        try:
            reason_tags = []
            confidence = 0.0
            action = "HOLD"
            predicted_profit = 0.0
            
            # Rule 1: High OI increase + Price increase = Strong signal
            if features.oi_change_percent > 20 and features.price_change_percent > 2:
                reason_tags.append("OI_SURGE")
                reason_tags.append("PRICE_MOMENTUM")
                confidence += 0.3
                action = "BUY"
                predicted_profit += 5.0
            
            # Rule 2: High IV + Volume surge = Volatility play
            if features.implied_volatility > 30 and features.volume_ratio > 2:
                reason_tags.append("IV_BREAKOUT")
                reason_tags.append("VOLUME_SURGE")
                confidence += 0.25
                if action == "HOLD":
                    action = "BUY"
                predicted_profit += 3.0
            
            # Rule 3: RSI oversold/overbought
            if features.rsi < 30:
                reason_tags.append("OVERSOLD")
                confidence += 0.2
                if action == "HOLD":
                    action = "BUY"
                predicted_profit += 2.0
            elif features.rsi > 70:
                reason_tags.append("OVERBOUGHT")
                confidence += 0.2
                if action == "HOLD":
                    action = "SELL"
                predicted_profit += 2.0
            
            # Rule 4: ATM options with high gamma
            if features.atm_distance < 0.02 and features.gamma > 0.01:
                reason_tags.append("ATM_GAMMA")
                confidence += 0.15
                if action == "HOLD":
                    action = "BUY"
                predicted_profit += 1.5
            
            # Rule 5: Put-Call ratio extreme
            if features.put_call_ratio > 1.5:
                reason_tags.append("PUT_CALL_RATIO")
                confidence += 0.1
                if action == "HOLD":
                    action = "BUY"  # Buy calls when PCR is high
                predicted_profit += 1.0
            
            if confidence < 0.3:
                return None
            
            return SignalResult(
                symbol=option.get('symbol', ''),
                action=action,
                entry_price=option.get('last_price', 0),
                predicted_profit_percent=predicted_profit,
                confidence=min(confidence, 1.0),
                target_percent=predicted_profit * 1.5,
                stop_loss_percent=predicted_profit * 0.5,
                reason_tags=reason_tags,
                risk_score=features.risk_score,
                model_version=self.model_version,
                backtest_expectancy=0.1
            )
            
        except Exception as e:
            logger.error(f"Error in rule-based signal: {e}")
            return None
    
    def _ml_based_signal(self, option: Dict, features: Features) -> Optional[SignalResult]:
        """Generate ML-based signal"""
        try:
            if not self.profit_predictor or not self.direction_predictor:
                return None
            
            # Prepare feature vector
            feature_vector = self._prepare_feature_vector(features)
            
            # Predict profit percentage
            predicted_profit = self.profit_predictor.predict([feature_vector])[0]
            
            # Predict direction
            direction_proba = self.direction_predictor.predict_proba([feature_vector])[0]
            direction = self.direction_predictor.predict([feature_vector])[0]
            
            # Calculate confidence based on prediction probability
            confidence = max(direction_proba)
            
            if confidence < self.min_confidence:
                return None
            
            action = "BUY" if direction == 1 else "SELL"
            
            return SignalResult(
                symbol=option.get('symbol', ''),
                action=action,
                entry_price=option.get('last_price', 0),
                predicted_profit_percent=abs(predicted_profit),
                confidence=confidence,
                target_percent=abs(predicted_profit) * 1.5,
                stop_loss_percent=abs(predicted_profit) * 0.5,
                reason_tags=["ML_PREDICTION"],
                risk_score=features.risk_score,
                model_version=self.model_version,
                backtest_expectancy=0.1
            )
            
        except Exception as e:
            logger.error(f"Error in ML-based signal: {e}")
            return None
    
    def _prepare_feature_vector(self, features: Features) -> List[float]:
        """Prepare feature vector for ML models"""
        return [
            features.price_change_percent,
            features.volume_ratio,
            features.oi_change_percent,
            features.implied_volatility,
            features.iv_percentile,
            features.iv_skew,
            features.delta,
            features.gamma,
            features.theta,
            features.vega,
            features.time_to_expiry,
            float(features.is_weekly_expiry),
            features.put_call_ratio,
            features.atm_distance,
            features.moneyness,
            features.rsi,
            features.ema_ratio,
            features.vwap_deviation,
            features.risk_score,
            features.liquidity_score
        ]
    
    def _combine_signals(self, rule_signal: Optional[SignalResult], 
                        ml_signal: Optional[SignalResult], 
                        option: Dict, features: Features) -> Optional[SignalResult]:
        """Combine rule-based and ML signals"""
        try:
            if not rule_signal and not ml_signal:
                return None
            
            if rule_signal and not ml_signal:
                return rule_signal
            
            if ml_signal and not rule_signal:
                return ml_signal
            
            # Both signals exist - combine them
            combined_confidence = (rule_signal.confidence + ml_signal.confidence) / 2
            
            # Use the signal with higher confidence
            if rule_signal.confidence > ml_signal.confidence:
                base_signal = rule_signal
                base_signal.confidence = combined_confidence
                base_signal.reason_tags.extend(ml_signal.reason_tags)
            else:
                base_signal = ml_signal
                base_signal.confidence = combined_confidence
                base_signal.reason_tags.extend(rule_signal.reason_tags)
            
            # Remove duplicates from reason tags
            base_signal.reason_tags = list(set(base_signal.reason_tags))
            
            return base_signal
            
        except Exception as e:
            logger.error(f"Error combining signals: {e}")
            return rule_signal or ml_signal
    
    def _filter_and_rank_signals(self, signals: List[SignalResult]) -> List[SignalResult]:
        """Filter and rank signals by quality"""
        try:
            # Filter signals by minimum confidence and maximum risk
            filtered_signals = [
                signal for signal in signals
                if signal.confidence >= self.min_confidence and signal.risk_score <= self.max_risk_score
            ]
            
            # Sort by confidence and predicted profit
            filtered_signals.sort(
                key=lambda x: (x.confidence * x.predicted_profit_percent),
                reverse=True
            )
            
            # Return top 20 signals
            return filtered_signals[:20]
            
        except Exception as e:
            logger.error(f"Error filtering signals: {e}")
            return signals
    
    async def _save_signals_to_db(self, signals: List[SignalResult]):
        """Save signals to database"""
        try:
            db = next(get_db())
            
            for signal in signals:
                db_signal = Signal(
                    symbol=signal.symbol,
                    instrument_type="OPTION",
                    underlying=signal.symbol.split('25')[0] if '25' in signal.symbol else "UNKNOWN",
                    action=signal.action,
                    entry_price=signal.entry_price,
                    predicted_profit_percent=signal.predicted_profit_percent,
                    confidence=signal.confidence,
                    target_percent=signal.target_percent,
                    stop_loss_percent=signal.stop_loss_percent,
                    reason_tags=signal.reason_tags,
                    model_version=signal.model_version,
                    risk_score=signal.risk_score,
                    backtest_expectancy=signal.backtest_expectancy
                )
                db.add(db_signal)
            
            db.commit()
            logger.info(f"Saved {len(signals)} signals to database")
            
        except Exception as e:
            logger.error(f"Error saving signals to database: {e}")
        finally:
            db.close()
    
    async def get_current_signals(self) -> List[Dict]:
        """Get current signals from database"""
        try:
            db = next(get_db())
            recent_signals = db.query(Signal).filter(
                Signal.timestamp >= datetime.now() - timedelta(minutes=10)
            ).order_by(Signal.timestamp.desc()).limit(50).all()
            
            return [signal.to_dict() for signal in recent_signals]
            
        except Exception as e:
            logger.error(f"Error getting current signals: {e}")
            return []
        finally:
            db.close()
    
    def train_models(self, historical_data: List[Dict]):
        """Train ML models on historical data"""
        try:
            if not historical_data:
                logger.warning("No historical data available for training")
                return
            
            # Prepare training data
            X, y_profit, y_direction = self._prepare_training_data(historical_data)
            
            if len(X) < 100:
                logger.warning("Insufficient data for training")
                return
            
            # Split data
            X_train, X_test, y_profit_train, y_profit_test, y_dir_train, y_dir_test = train_test_split(
                X, y_profit, y_direction, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train profit predictor
            self.profit_predictor.fit(X_train_scaled, y_profit_train)
            profit_pred = self.profit_predictor.predict(X_test_scaled)
            profit_mse = mean_squared_error(y_profit_test, profit_pred)
            profit_r2 = r2_score(y_profit_test, profit_pred)
            
            # Train direction predictor
            self.direction_predictor.fit(X_train_scaled, y_dir_train)
            dir_pred = self.direction_predictor.predict(X_test_scaled)
            dir_accuracy = (dir_pred == y_dir_test).mean()
            
            logger.info(f"Model training completed - Profit MSE: {profit_mse:.4f}, R2: {profit_r2:.4f}, Direction Accuracy: {dir_accuracy:.4f}")
            
            # Save models
            self._save_models()
            
        except Exception as e:
            logger.error(f"Error training models: {e}")
    
    def _prepare_training_data(self, historical_data: List[Dict]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Prepare training data from historical data"""
        # This is a simplified version - in practice, you'd need more sophisticated data preparation
        X = []
        y_profit = []
        y_direction = []
        
        for data_point in historical_data:
            try:
                # Extract features (simplified)
                features = [
                    data_point.get('price_change_percent', 0),
                    data_point.get('volume_ratio', 1),
                    data_point.get('oi_change_percent', 0),
                    data_point.get('implied_volatility', 0),
                    data_point.get('rsi', 50),
                    data_point.get('delta', 0),
                    data_point.get('gamma', 0),
                    data_point.get('theta', 0),
                    data_point.get('vega', 0),
                ]
                
                X.append(features)
                y_profit.append(data_point.get('actual_profit_percent', 0))
                y_direction.append(1 if data_point.get('actual_profit_percent', 0) > 0 else 0)
                
            except Exception as e:
                logger.warning(f"Error preparing training data point: {e}")
                continue
        
        return np.array(X), np.array(y_profit), np.array(y_direction)