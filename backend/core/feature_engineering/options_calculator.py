"""
Options feature engineering and Greeks calculation module.
Implements Black-Scholes model and various technical indicators for F&O analysis.
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import math
import logging

logger = logging.getLogger(__name__)

class OptionsCalculator:
    """Options pricing and Greeks calculator using Black-Scholes model"""
    
    @staticmethod
    def black_scholes_call(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """
        Calculate Black-Scholes call option price
        
        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free rate
            sigma: Volatility
            
        Returns:
            Call option theoretical price
        """
        if T <= 0:
            return max(S - K, 0)
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        call_price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        return call_price
    
    @staticmethod
    def black_scholes_put(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """
        Calculate Black-Scholes put option price
        
        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free rate
            sigma: Volatility
            
        Returns:
            Put option theoretical price
        """
        if T <= 0:
            return max(K - S, 0)
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        put_price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
        return put_price
    
    @staticmethod
    def calculate_delta(S: float, K: float, T: float, r: float, sigma: float, option_type: str) -> float:
        """Calculate option delta (price sensitivity to underlying)"""
        if T <= 0:
            if option_type.upper() == 'CE':
                return 1.0 if S > K else 0.0
            else:
                return -1.0 if S < K else 0.0
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        
        if option_type.upper() == 'CE':
            return norm.cdf(d1)
        else:
            return norm.cdf(d1) - 1
    
    @staticmethod
    def calculate_gamma(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate option gamma (delta sensitivity to underlying)"""
        if T <= 0:
            return 0.0
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
        return gamma
    
    @staticmethod
    def calculate_theta(S: float, K: float, T: float, r: float, sigma: float, option_type: str) -> float:
        """Calculate option theta (time decay)"""
        if T <= 0:
            return 0.0
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        if option_type.upper() == 'CE':
            theta = (-S * norm.pdf(d1) * sigma / (2 * np.sqrt(T)) 
                    - r * K * np.exp(-r * T) * norm.cdf(d2))
        else:
            theta = (-S * norm.pdf(d1) * sigma / (2 * np.sqrt(T)) 
                    + r * K * np.exp(-r * T) * norm.cdf(-d2))
        
        return theta / 365  # Convert to daily theta
    
    @staticmethod
    def calculate_vega(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate option vega (volatility sensitivity)"""
        if T <= 0:
            return 0.0
        
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        vega = S * norm.pdf(d1) * np.sqrt(T)
        return vega / 100  # Convert to 1% volatility change
    
    @staticmethod
    def implied_volatility(market_price: float, S: float, K: float, T: float, 
                          r: float, option_type: str, max_iterations: int = 100) -> Optional[float]:
        """
        Calculate implied volatility using Brent's method
        
        Args:
            market_price: Current market price of option
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free rate
            option_type: 'CE' for call, 'PE' for put
            max_iterations: Maximum iterations for convergence
            
        Returns:
            Implied volatility or None if calculation fails
        """
        if T <= 0 or market_price <= 0:
            return None
        
        def objective_function(sigma):
            if option_type.upper() == 'CE':
                theoretical_price = OptionsCalculator.black_scholes_call(S, K, T, r, sigma)
            else:
                theoretical_price = OptionsCalculator.black_scholes_put(S, K, T, r, sigma)
            return theoretical_price - market_price
        
        try:
            # Use Brent's method to find root
            iv = brentq(objective_function, 0.001, 5.0, maxiter=max_iterations)
            return iv
        except (ValueError, RuntimeError):
            # If Brent's method fails, try Newton-Raphson
            try:
                sigma = 0.2  # Initial guess
                for _ in range(max_iterations):
                    if option_type.upper() == 'CE':
                        price = OptionsCalculator.black_scholes_call(S, K, T, r, sigma)
                    else:
                        price = OptionsCalculator.black_scholes_put(S, K, T, r, sigma)
                    
                    vega = OptionsCalculator.calculate_vega(S, K, T, r, sigma) * 100
                    
                    if abs(vega) < 1e-6:
                        break
                    
                    sigma_new = sigma - (price - market_price) / vega
                    
                    if abs(sigma_new - sigma) < 1e-6:
                        return sigma_new
                    
                    sigma = max(sigma_new, 0.001)  # Ensure positive volatility
                
                return sigma if sigma > 0.001 else None
            except:
                return None

class FeatureEngineer:
    """Feature engineering for F&O trading signals"""
    
    def __init__(self, risk_free_rate: float = 0.06):
        self.risk_free_rate = risk_free_rate
        self.calculator = OptionsCalculator()
        
    def calculate_time_to_expiry(self, expiry_date: str) -> float:
        """
        Calculate time to expiry in years
        
        Args:
            expiry_date: Expiry date string (format: 'DD-MMM-YYYY')
            
        Returns:
            Time to expiry in years
        """
        try:
            # Parse different date formats
            if '-' in expiry_date:
                if len(expiry_date.split('-')[2]) == 4:
                    expiry = datetime.strptime(expiry_date, '%d-%b-%Y')
                else:
                    expiry = datetime.strptime(expiry_date, '%d-%m-%y')
            else:
                expiry = datetime.strptime(expiry_date, '%Y-%m-%d')
            
            now = datetime.now()
            days_to_expiry = (expiry - now).days
            
            # Include time of day for more precision
            hours_to_expiry = (expiry - now).total_seconds() / 3600
            return max(hours_to_expiry / (365 * 24), 1/365)  # Minimum 1 day
            
        except Exception as e:
            logger.error(f"Error parsing expiry date {expiry_date}: {e}")
            return 1/365  # Default to 1 day
    
    def calculate_moneyness(self, spot_price: float, strike_price: float) -> float:
        """Calculate option moneyness (S/K)"""
        return spot_price / strike_price if strike_price > 0 else 0
    
    def calculate_oi_change_ratio(self, current_oi: int, previous_oi: int) -> float:
        """Calculate open interest change ratio"""
        if previous_oi == 0:
            return 1.0 if current_oi > 0 else 0.0
        return (current_oi - previous_oi) / previous_oi
    
    def calculate_volume_surge_ratio(self, current_volume: int, avg_volume: int) -> float:
        """Calculate volume surge ratio compared to average"""
        if avg_volume == 0:
            return 1.0 if current_volume > 0 else 0.0
        return current_volume / avg_volume
    
    def calculate_put_call_ratio(self, put_oi: int, call_oi: int) -> float:
        """Calculate Put-Call ratio"""
        if call_oi == 0:
            return float('inf') if put_oi > 0 else 0.0
        return put_oi / call_oi
    
    def calculate_iv_percentile(self, current_iv: float, iv_history: List[float]) -> float:
        """Calculate IV percentile over historical data"""
        if not iv_history or current_iv is None:
            return 0.5
        
        iv_array = np.array(iv_history)
        percentile = (iv_array < current_iv).sum() / len(iv_array)
        return percentile
    
    def calculate_skew(self, call_ivs: List[float], put_ivs: List[float]) -> float:
        """Calculate volatility skew (put IV - call IV)"""
        if not call_ivs or not put_ivs:
            return 0.0
        
        avg_call_iv = np.mean([iv for iv in call_ivs if iv is not None])
        avg_put_iv = np.mean([iv for iv in put_ivs if iv is not None])
        
        return avg_put_iv - avg_call_iv
    
    def calculate_max_pain(self, option_chain: List[Dict]) -> float:
        """
        Calculate max pain point (strike with minimum total option value)
        
        Args:
            option_chain: List of option data dictionaries
            
        Returns:
            Max pain strike price
        """
        strike_pain = {}
        
        for option in option_chain:
            strike = option.get('strike_price', 0)
            if strike == 0:
                continue
                
            if strike not in strike_pain:
                strike_pain[strike] = 0
            
            # Calculate pain for this strike
            for other_option in option_chain:
                other_strike = other_option.get('strike_price', 0)
                oi = other_option.get('open_interest', 0)
                option_type = other_option.get('option_type', '')
                
                if option_type == 'CE' and strike > other_strike:
                    # Call options in-the-money
                    strike_pain[strike] += (strike - other_strike) * oi
                elif option_type == 'PE' and strike < other_strike:
                    # Put options in-the-money
                    strike_pain[strike] += (other_strike - strike) * oi
        
        if not strike_pain:
            return 0.0
        
        # Return strike with minimum pain
        return min(strike_pain.items(), key=lambda x: x[1])[0]
    
    def engineer_features(self, option_data: Dict, spot_price: float, 
                         historical_data: Optional[Dict] = None) -> Dict:
        """
        Engineer comprehensive features for an option
        
        Args:
            option_data: Single option data dictionary
            spot_price: Current underlying spot price
            historical_data: Historical data for calculations
            
        Returns:
            Dictionary of engineered features
        """
        features = {}
        
        # Basic option data
        strike_price = option_data.get('strike_price', 0)
        option_type = option_data.get('option_type', '')
        market_price = option_data.get('last_price', 0)
        expiry_date = option_data.get('expiry_date', '')
        volume = option_data.get('volume', 0)
        oi = option_data.get('open_interest', 0)
        
        # Time to expiry
        time_to_expiry = self.calculate_time_to_expiry(expiry_date)
        features['time_to_expiry_days'] = time_to_expiry * 365
        features['time_to_expiry_years'] = time_to_expiry
        
        # Moneyness
        features['moneyness'] = self.calculate_moneyness(spot_price, strike_price)
        features['is_itm'] = (spot_price > strike_price) if option_type == 'CE' else (spot_price < strike_price)
        features['is_atm'] = abs(spot_price - strike_price) / spot_price < 0.02  # Within 2%
        
        # Distance from ATM
        features['distance_from_atm'] = abs(spot_price - strike_price) / spot_price
        
        # Calculate Greeks and IV if market price is available
        if market_price > 0 and time_to_expiry > 0:
            # Calculate implied volatility
            iv = self.calculator.implied_volatility(
                market_price, spot_price, strike_price, 
                time_to_expiry, self.risk_free_rate, option_type
            )
            
            if iv is not None:
                features['implied_volatility'] = iv
                
                # Calculate Greeks
                features['delta'] = self.calculator.calculate_delta(
                    spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv, option_type
                )
                features['gamma'] = self.calculator.calculate_gamma(
                    spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv
                )
                features['theta'] = self.calculator.calculate_theta(
                    spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv, option_type
                )
                features['vega'] = self.calculator.calculate_vega(
                    spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv
                )
                
                # Theoretical price
                if option_type == 'CE':
                    theoretical_price = self.calculator.black_scholes_call(
                        spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv
                    )
                else:
                    theoretical_price = self.calculator.black_scholes_put(
                        spot_price, strike_price, time_to_expiry, self.risk_free_rate, iv
                    )
                
                features['theoretical_price'] = theoretical_price
                features['price_vs_theoretical'] = (market_price - theoretical_price) / theoretical_price if theoretical_price > 0 else 0
        
        # Volume and OI features
        features['volume'] = volume
        features['open_interest'] = oi
        features['volume_oi_ratio'] = volume / oi if oi > 0 else 0
        
        # Historical comparisons if available
        if historical_data:
            prev_oi = historical_data.get('previous_oi', oi)
            avg_volume = historical_data.get('avg_volume', volume)
            iv_history = historical_data.get('iv_history', [])
            
            features['oi_change_ratio'] = self.calculate_oi_change_ratio(oi, prev_oi)
            features['volume_surge_ratio'] = self.calculate_volume_surge_ratio(volume, avg_volume)
            
            if 'implied_volatility' in features:
                features['iv_percentile'] = self.calculate_iv_percentile(
                    features['implied_volatility'], iv_history
                )
        
        # Liquidity indicators
        bid_price = option_data.get('bid_price', 0)
        ask_price = option_data.get('ask_price', 0)
        
        if bid_price > 0 and ask_price > 0:
            features['bid_ask_spread'] = ask_price - bid_price
            features['bid_ask_spread_pct'] = (ask_price - bid_price) / ((ask_price + bid_price) / 2)
            features['mid_price'] = (bid_price + ask_price) / 2
        
        return features

class TechnicalIndicators:
    """Technical indicators for F&O analysis"""
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """Calculate RSI (Relative Strength Index)"""
        if len(prices) < period + 1:
            return 50.0
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> float:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return np.mean(prices) if prices else 0.0
        
        multiplier = 2 / (period + 1)
        ema = prices[0]
        
        for price in prices[1:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        
        return ema
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, 
                                 std_dev: float = 2) -> Tuple[float, float, float]:
        """Calculate Bollinger Bands (upper, middle, lower)"""
        if len(prices) < period:
            mean_price = np.mean(prices) if prices else 0.0
            return mean_price, mean_price, mean_price
        
        recent_prices = prices[-period:]
        middle = np.mean(recent_prices)
        std = np.std(recent_prices)
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        return upper, middle, lower

if __name__ == "__main__":
    # Test the feature engineering
    calculator = OptionsCalculator()
    engineer = FeatureEngineer()
    
    # Test option data
    option_data = {
        'strike_price': 22000,
        'option_type': 'CE',
        'last_price': 45.2,
        'expiry_date': '31-Oct-2024',
        'volume': 1500,
        'open_interest': 25000,
        'bid_price': 44.8,
        'ask_price': 45.6
    }
    
    spot_price = 21950
    
    print("=== Options Feature Engineering Test ===")
    features = engineer.engineer_features(option_data, spot_price)
    
    for key, value in features.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")
    
    # Test Greeks calculation
    print("\n=== Greeks Calculation Test ===")
    iv = calculator.implied_volatility(45.2, 21950, 22000, 30/365, 0.06, 'CE')
    if iv:
        print(f"Implied Volatility: {iv:.4f}")
        print(f"Delta: {calculator.calculate_delta(21950, 22000, 30/365, 0.06, iv, 'CE'):.4f}")
        print(f"Gamma: {calculator.calculate_gamma(21950, 22000, 30/365, 0.06, iv):.6f}")
        print(f"Theta: {calculator.calculate_theta(21950, 22000, 30/365, 0.06, iv, 'CE'):.4f}")
        print(f"Vega: {calculator.calculate_vega(21950, 22000, 30/365, 0.06, iv):.4f}")