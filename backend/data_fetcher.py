"""
NSE Data Fetcher for F&O data using free APIs
"""

import aiohttp
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from dataclasses import dataclass
import redis
import os

logger = logging.getLogger(__name__)

@dataclass
class OptionData:
    symbol: str
    strike: float
    option_type: str
    expiry: str
    last_price: float
    change: float
    change_percent: float
    volume: int
    open_interest: int
    implied_volatility: float
    underlying: str
    timestamp: datetime

@dataclass
class FutureData:
    symbol: str
    last_price: float
    change: float
    change_percent: float
    volume: int
    open_interest: int
    expiry: str
    underlying: str
    timestamp: datetime

class NSEDataFetcher:
    """Fetches F&O data from NSE free APIs"""
    
    def __init__(self):
        self.base_url = "https://www.nseindia.com"
        self.session = None
        self.redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def _get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession(headers=self.headers)
        return self.session
    
    async def _make_request(self, url: str, params: Dict = None) -> Dict:
        """Make HTTP request with error handling"""
        session = await self._get_session()
        try:
            async with session.get(url, params=params, timeout=10) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"Request failed with status {response.status}: {url}")
                    return {}
        except Exception as e:
            logger.error(f"Request error for {url}: {e}")
            return {}
    
    async def _get_cookies(self):
        """Get NSE cookies by visiting the main page first"""
        session = await self._get_session()
        try:
            async with session.get(f"{self.base_url}/", timeout=10) as response:
                # Cookies are automatically handled by aiohttp
                pass
        except Exception as e:
            logger.error(f"Error getting cookies: {e}")
    
    async def get_option_chain(self, symbol: str = "NIFTY") -> Dict:
        """Fetch option chain data for given symbol"""
        await self._get_cookies()
        
        url = f"{self.base_url}/api/option-chain-indices"
        params = {"symbol": symbol}
        
        data = await self._make_request(url, params)
        
        if not data:
            logger.warning(f"No data received for option chain: {symbol}")
            return {}
        
        return data
    
    async def get_futures_data(self) -> Dict:
        """Fetch futures data"""
        await self._get_cookies()
        
        url = f"{self.base_url}/api/liveEquity-derivatives"
        params = {"index": "futures"}
        
        data = await self._make_request(url, params)
        
        if not data:
            logger.warning("No data received for futures")
            return {}
        
        return data
    
    def _parse_option_chain(self, data: Dict, symbol: str) -> List[OptionData]:
        """Parse option chain data into structured format"""
        options = []
        
        try:
            if "records" not in data or "data" not in data["records"]:
                return options
            
            records = data["records"]["data"]
            timestamp = datetime.now()
            
            for record in records:
                try:
                    # Parse call option
                    if "CE" in record and record["CE"]:
                        ce_data = record["CE"]
                        option = OptionData(
                            symbol=f"{symbol}{ce_data.get('expiryDate', '')}{int(record['strikePrice'])}CE",
                            strike=float(record["strikePrice"]),
                            option_type="CE",
                            expiry=ce_data.get("expiryDate", ""),
                            last_price=float(ce_data.get("lastPrice", 0)),
                            change=float(ce_data.get("change", 0)),
                            change_percent=float(ce_data.get("changeinOpenInterest", 0)),
                            volume=int(ce_data.get("totalTradedVolume", 0)),
                            open_interest=int(ce_data.get("openInterest", 0)),
                            implied_volatility=float(ce_data.get("impliedVolatility", 0)),
                            underlying=symbol,
                            timestamp=timestamp
                        )
                        options.append(option)
                    
                    # Parse put option
                    if "PE" in record and record["PE"]:
                        pe_data = record["PE"]
                        option = OptionData(
                            symbol=f"{symbol}{pe_data.get('expiryDate', '')}{int(record['strikePrice'])}PE",
                            strike=float(record["strikePrice"]),
                            option_type="PE",
                            expiry=pe_data.get("expiryDate", ""),
                            last_price=float(pe_data.get("lastPrice", 0)),
                            change=float(pe_data.get("change", 0)),
                            change_percent=float(pe_data.get("changeinOpenInterest", 0)),
                            volume=int(pe_data.get("totalTradedVolume", 0)),
                            open_interest=int(pe_data.get("openInterest", 0)),
                            implied_volatility=float(pe_data.get("impliedVolatility", 0)),
                            underlying=symbol,
                            timestamp=timestamp
                        )
                        options.append(option)
                        
                except Exception as e:
                    logger.warning(f"Error parsing option record: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing option chain: {e}")
        
        return options
    
    def _parse_futures_data(self, data: Dict) -> List[FutureData]:
        """Parse futures data into structured format"""
        futures = []
        
        try:
            if "data" not in data:
                return futures
            
            records = data["data"]
            timestamp = datetime.now()
            
            for record in records:
                try:
                    future = FutureData(
                        symbol=record.get("symbol", ""),
                        last_price=float(record.get("lastPrice", 0)),
                        change=float(record.get("change", 0)),
                        change_percent=float(record.get("pChange", 0)),
                        volume=int(record.get("totalTradedVolume", 0)),
                        open_interest=int(record.get("openInterest", 0)),
                        expiry=record.get("expiryDate", ""),
                        underlying=record.get("underlying", ""),
                        timestamp=timestamp
                    )
                    futures.append(future)
                    
                except Exception as e:
                    logger.warning(f"Error parsing future record: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing futures data: {e}")
        
        return futures
    
    async def fetch_and_cache_data(self):
        """Fetch all F&O data and cache it"""
        try:
            # Fetch option chains for major indices
            nifty_options = await self.get_option_chain("NIFTY")
            banknifty_options = await self.get_option_chain("BANKNIFTY")
            
            # Fetch futures data
            futures_data = await self.get_futures_data()
            
            # Parse and cache data
            all_options = []
            all_options.extend(self._parse_option_chain(nifty_options, "NIFTY"))
            all_options.extend(self._parse_option_chain(banknifty_options, "BANKNIFTY"))
            
            all_futures = self._parse_futures_data(futures_data)
            
            # Cache in Redis
            cache_data = {
                "options": [option.__dict__ for option in all_options],
                "futures": [future.__dict__ for future in all_futures],
                "timestamp": datetime.now().isoformat()
            }
            
            self.redis_client.setex("fno_data", 10, json.dumps(cache_data, default=str))
            
            logger.info(f"Cached {len(all_options)} options and {len(all_futures)} futures")
            
        except Exception as e:
            logger.error(f"Error fetching and caching data: {e}")
    
    async def get_all_fno_data(self) -> Dict:
        """Get all cached F&O data"""
        try:
            cached_data = self.redis_client.get("fno_data")
            if cached_data:
                return json.loads(cached_data)
            else:
                # If no cached data, fetch fresh
                await self.fetch_and_cache_data()
                cached_data = self.redis_client.get("fno_data")
                return json.loads(cached_data) if cached_data else {"options": [], "futures": [], "timestamp": datetime.now().isoformat()}
        except Exception as e:
            logger.error(f"Error getting F&O data: {e}")
            return {"options": [], "futures": [], "timestamp": datetime.now().isoformat()}
    
    def calculate_greeks(self, option_data: OptionData, spot_price: float, risk_free_rate: float = 0.05) -> Dict:
        """Calculate approximate Greeks for options"""
        try:
            S = spot_price
            K = option_data.strike
            T = self._time_to_expiry(option_data.expiry)
            r = risk_free_rate
            sigma = option_data.implied_volatility / 100
            
            if T <= 0:
                return {"delta": 0, "gamma": 0, "theta": 0, "vega": 0}
            
            # Black-Scholes calculations (simplified)
            d1 = (np.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*np.sqrt(T))
            d2 = d1 - sigma*np.sqrt(T)
            
            # Delta
            if option_data.option_type == "CE":
                delta = self._normal_cdf(d1)
            else:
                delta = self._normal_cdf(d1) - 1
            
            # Gamma
            gamma = self._normal_pdf(d1) / (S * sigma * np.sqrt(T))
            
            # Theta (simplified)
            theta = -S * self._normal_pdf(d1) * sigma / (2 * np.sqrt(T)) - r * K * np.exp(-r*T) * self._normal_cdf(d2)
            
            # Vega
            vega = S * self._normal_pdf(d1) * np.sqrt(T)
            
            return {
                "delta": round(delta, 4),
                "gamma": round(gamma, 4),
                "theta": round(theta, 4),
                "vega": round(vega, 4)
            }
            
        except Exception as e:
            logger.error(f"Error calculating Greeks: {e}")
            return {"delta": 0, "gamma": 0, "theta": 0, "vega": 0}
    
    def _time_to_expiry(self, expiry_date: str) -> float:
        """Calculate time to expiry in years"""
        try:
            if not expiry_date:
                return 0
            expiry = datetime.strptime(expiry_date, "%d-%b-%Y")
            now = datetime.now()
            return max(0, (expiry - now).total_seconds() / (365.25 * 24 * 3600))
        except:
            return 0
    
    def _normal_cdf(self, x):
        """Cumulative distribution function of standard normal distribution"""
        return 0.5 * (1 + np.sign(x) * np.sqrt(1 - np.exp(-2 * x**2 / np.pi)))
    
    def _normal_pdf(self, x):
        """Probability density function of standard normal distribution"""
        return np.exp(-0.5 * x**2) / np.sqrt(2 * np.pi)