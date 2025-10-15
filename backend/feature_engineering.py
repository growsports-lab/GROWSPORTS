"""
Feature engineering for F&O data
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from scipy import stats
import ta

logger = logging.getLogger(__name__)

@dataclass
class Features:
    """Container for calculated features"""
    # Price features
    price_change_percent: float
    volume_ratio: float
    oi_change_percent: float
    
    # Volatility features
    implied_volatility: float
    iv_percentile: float
    iv_skew: float
    
    # Greeks
    delta: float
    gamma: float
    theta: float
    vega: float
    
    # Time features
    time_to_expiry: float
    is_weekly_expiry: bool
    
    # Market structure features
    put_call_ratio: float
    atm_distance: float
    moneyness: float
    
    # Technical indicators
    rsi: float
    ema_ratio: float
    vwap_deviation: float
    
    # Risk features
    risk_score: float
    liquidity_score: float

class FeatureEngineer:
    """Feature engineering for F&O data"""
    
    def __init__(self):
        self.historical_data = {}  # Cache for historical data
        self.feature_cache = {}    # Cache for calculated features
    
    def calculate_features(self, options_data: List[Dict], futures_data: List[Dict], 
                          spot_prices: Dict[str, float]) -> Dict[str, Features]:
        """Calculate features for all options"""
        features = {}
        
        try:
            # Group options by underlying
            options_by_underlying = {}
            for option in options_data:
                underlying = option.get('underlying', '')
                if underlying not in options_by_underlying:
                    options_by_underlying[underlying] = []
                options_by_underlying[underlying].append(option)
            
            # Calculate features for each underlying
            for underlying, options in options_by_underlying.items():
                spot_price = spot_prices.get(underlying, 0)
                if spot_price == 0:
                    continue
                
                # Calculate market-wide features
                market_features = self._calculate_market_features(options, spot_price)
                
                # Calculate individual option features
                for option in options:
                    symbol = option.get('symbol', '')
                    if not symbol:
                        continue
                    
                    try:
                        feature = self._calculate_option_features(
                            option, options, futures_data, spot_price, market_features
                        )
                        features[symbol] = feature
                    except Exception as e:
                        logger.error(f"Error calculating features for {symbol}: {e}")
                        continue
            
        except Exception as e:
            logger.error(f"Error in feature calculation: {e}")
        
        return features
    
    def _calculate_market_features(self, options: List[Dict], spot_price: float) -> Dict[str, float]:
        """Calculate market-wide features"""
        try:
            # Separate calls and puts
            calls = [opt for opt in options if opt.get('option_type') == 'CE']
            puts = [opt for opt in options if opt.get('option_type') == 'PE']
            
            # Calculate Put-Call Ratio
            total_call_oi = sum(opt.get('open_interest', 0) for opt in calls)
            total_put_oi = sum(opt.get('open_interest', 0) for opt in puts)
            put_call_ratio = total_put_oi / max(total_call_oi, 1)
            
            # Calculate IV skew
            call_ivs = [opt.get('implied_volatility', 0) for opt in calls if opt.get('implied_volatility', 0) > 0]
            put_ivs = [opt.get('implied_volatility', 0) for opt in puts if opt.get('implied_volatility', 0) > 0]
            
            avg_call_iv = np.mean(call_ivs) if call_ivs else 0
            avg_put_iv = np.mean(put_ivs) if put_ivs else 0
            iv_skew = avg_call_iv - avg_put_iv
            
            # Calculate average IV
            all_ivs = [opt.get('implied_volatility', 0) for opt in options if opt.get('implied_volatility', 0) > 0]
            avg_iv = np.mean(all_ivs) if all_ivs else 0
            
            return {
                'put_call_ratio': put_call_ratio,
                'iv_skew': iv_skew,
                'avg_iv': avg_iv,
                'total_volume': sum(opt.get('volume', 0) for opt in options),
                'total_oi': sum(opt.get('open_interest', 0) for opt in options)
            }
            
        except Exception as e:
            logger.error(f"Error calculating market features: {e}")
            return {
                'put_call_ratio': 1.0,
                'iv_skew': 0.0,
                'avg_iv': 0.0,
                'total_volume': 0,
                'total_oi': 0
            }
    
    def _calculate_option_features(self, option: Dict, all_options: List[Dict], 
                                 futures_data: List[Dict], spot_price: float,
                                 market_features: Dict[str, float]) -> Features:
        """Calculate features for a single option"""
        try:
            # Basic price features
            last_price = option.get('last_price', 0)
            change_percent = option.get('change_percent', 0)
            volume = option.get('volume', 0)
            oi = option.get('open_interest', 0)
            iv = option.get('implied_volatility', 0)
            
            # Volume ratio (current vs average)
            avg_volume = self._get_average_volume(option.get('symbol', ''))
            volume_ratio = volume / max(avg_volume, 1)
            
            # OI change
            oi_change = self._get_oi_change(option.get('symbol', ''), oi)
            oi_change_percent = (oi_change / max(oi, 1)) * 100 if oi > 0 else 0
            
            # Time to expiry
            expiry = option.get('expiry', '')
            time_to_expiry = self._calculate_time_to_expiry(expiry)
            is_weekly_expiry = self._is_weekly_expiry(expiry)
            
            # Moneyness
            strike = option.get('strike', 0)
            moneyness = spot_price / max(strike, 1) if strike > 0 else 1
            
            # ATM distance
            atm_distance = abs(spot_price - strike) / spot_price if spot_price > 0 else 1
            
            # Greeks (simplified calculation)
            delta, gamma, theta, vega = self._calculate_greeks(
                spot_price, strike, time_to_expiry, iv, option.get('option_type', 'CE')
            )
            
            # IV percentile
            iv_percentile = self._calculate_iv_percentile(option.get('symbol', ''), iv)
            
            # Technical indicators
            rsi = self._calculate_rsi(option.get('symbol', ''), last_price)
            ema_ratio = self._calculate_ema_ratio(option.get('symbol', ''), last_price)
            vwap_deviation = self._calculate_vwap_deviation(option.get('symbol', ''), last_price)
            
            # Risk and liquidity scores
            risk_score = self._calculate_risk_score(option, market_features)
            liquidity_score = self._calculate_liquidity_score(option, market_features)
            
            return Features(
                price_change_percent=change_percent,
                volume_ratio=volume_ratio,
                oi_change_percent=oi_change_percent,
                implied_volatility=iv,
                iv_percentile=iv_percentile,
                iv_skew=market_features.get('iv_skew', 0),
                delta=delta,
                gamma=gamma,
                theta=theta,
                vega=vega,
                time_to_expiry=time_to_expiry,
                is_weekly_expiry=is_weekly_expiry,
                put_call_ratio=market_features.get('put_call_ratio', 1),
                atm_distance=atm_distance,
                moneyness=moneyness,
                rsi=rsi,
                ema_ratio=ema_ratio,
                vwap_deviation=vwap_deviation,
                risk_score=risk_score,
                liquidity_score=liquidity_score
            )
            
        except Exception as e:
            logger.error(f"Error calculating option features: {e}")
            return self._get_default_features()
    
    def _calculate_greeks(self, spot: float, strike: float, time_to_expiry: float, 
                         iv: float, option_type: str) -> Tuple[float, float, float, float]:
        """Calculate Black-Scholes Greeks"""
        try:
            if time_to_expiry <= 0 or iv <= 0:
                return 0.0, 0.0, 0.0, 0.0
            
            # Risk-free rate (approximate)
            r = 0.05
            
            # Black-Scholes calculations
            d1 = (np.log(spot/strike) + (r + 0.5*iv**2)*time_to_expiry) / (iv*np.sqrt(time_to_expiry))
            d2 = d1 - iv*np.sqrt(time_to_expiry)
            
            # Delta
            if option_type == 'CE':
                delta = stats.norm.cdf(d1)
            else:
                delta = stats.norm.cdf(d1) - 1
            
            # Gamma
            gamma = stats.norm.pdf(d1) / (spot * iv * np.sqrt(time_to_expiry))
            
            # Theta
            theta = -spot * stats.norm.pdf(d1) * iv / (2 * np.sqrt(time_to_expiry)) - \
                   r * strike * np.exp(-r*time_to_expiry) * stats.norm.cdf(d2)
            
            # Vega
            vega = spot * stats.norm.pdf(d1) * np.sqrt(time_to_expiry)
            
            return delta, gamma, theta, vega
            
        except Exception as e:
            logger.error(f"Error calculating Greeks: {e}")
            return 0.0, 0.0, 0.0, 0.0
    
    def _calculate_time_to_expiry(self, expiry_date: str) -> float:
        """Calculate time to expiry in years"""
        try:
            if not expiry_date:
                return 0
            expiry = datetime.strptime(expiry_date, "%d-%b-%Y")
            now = datetime.now()
            return max(0, (expiry - now).total_seconds() / (365.25 * 24 * 3600))
        except:
            return 0
    
    def _is_weekly_expiry(self, expiry_date: str) -> bool:
        """Check if it's a weekly expiry (Thursday)"""
        try:
            if not expiry_date:
                return False
            expiry = datetime.strptime(expiry_date, "%d-%b-%Y")
            return expiry.weekday() == 3  # Thursday
        except:
            return False
    
    def _get_average_volume(self, symbol: str, days: int = 5) -> float:
        """Get average volume over last N days"""
        # This would typically query historical data
        # For now, return a default value
        return 1000
    
    def _get_oi_change(self, symbol: str, current_oi: int) -> int:
        """Get OI change from previous day"""
        # This would typically query historical data
        # For now, return a default value
        return 0
    
    def _calculate_iv_percentile(self, symbol: str, current_iv: float) -> float:
        """Calculate IV percentile over last 30 days"""
        # This would typically query historical IV data
        # For now, return a default value
        return 50.0
    
    def _calculate_rsi(self, symbol: str, current_price: float) -> float:
        """Calculate RSI for the option"""
        # This would typically use historical price data
        # For now, return a default value
        return 50.0
    
    def _calculate_ema_ratio(self, symbol: str, current_price: float) -> float:
        """Calculate EMA ratio"""
        # This would typically use historical price data
        # For now, return a default value
        return 1.0
    
    def _calculate_vwap_deviation(self, symbol: str, current_price: float) -> float:
        """Calculate VWAP deviation"""
        # This would typically use historical price data
        # For now, return a default value
        return 0.0
    
    def _calculate_risk_score(self, option: Dict, market_features: Dict[str, float]) -> float:
        """Calculate risk score (0-1, higher = riskier)"""
        try:
            risk_factors = []
            
            # High IV = higher risk
            iv = option.get('implied_volatility', 0)
            if iv > 50:
                risk_factors.append(0.8)
            elif iv > 30:
                risk_factors.append(0.5)
            else:
                risk_factors.append(0.2)
            
            # Low liquidity = higher risk
            volume = option.get('volume', 0)
            if volume < 100:
                risk_factors.append(0.9)
            elif volume < 1000:
                risk_factors.append(0.6)
            else:
                risk_factors.append(0.3)
            
            # Close to expiry = higher risk
            time_to_expiry = self._calculate_time_to_expiry(option.get('expiry', ''))
            if time_to_expiry < 0.01:  # Less than 1 day
                risk_factors.append(0.9)
            elif time_to_expiry < 0.1:  # Less than 1 week
                risk_factors.append(0.6)
            else:
                risk_factors.append(0.3)
            
            return np.mean(risk_factors)
            
        except Exception as e:
            logger.error(f"Error calculating risk score: {e}")
            return 0.5
    
    def _calculate_liquidity_score(self, option: Dict, market_features: Dict[str, float]) -> float:
        """Calculate liquidity score (0-1, higher = more liquid)"""
        try:
            volume = option.get('volume', 0)
            oi = option.get('open_interest', 0)
            
            # Volume score
            volume_score = min(volume / 10000, 1.0)  # Normalize to 0-1
            
            # OI score
            oi_score = min(oi / 100000, 1.0)  # Normalize to 0-1
            
            # Combined liquidity score
            liquidity_score = (volume_score * 0.6 + oi_score * 0.4)
            
            return liquidity_score
            
        except Exception as e:
            logger.error(f"Error calculating liquidity score: {e}")
            return 0.5
    
    def _get_default_features(self) -> Features:
        """Return default features when calculation fails"""
        return Features(
            price_change_percent=0.0,
            volume_ratio=1.0,
            oi_change_percent=0.0,
            implied_volatility=0.0,
            iv_percentile=50.0,
            iv_skew=0.0,
            delta=0.0,
            gamma=0.0,
            theta=0.0,
            vega=0.0,
            time_to_expiry=0.0,
            is_weekly_expiry=False,
            put_call_ratio=1.0,
            atm_distance=0.0,
            moneyness=1.0,
            rsi=50.0,
            ema_ratio=1.0,
            vwap_deviation=0.0,
            risk_score=0.5,
            liquidity_score=0.5
        )