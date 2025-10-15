"""
NSE India API client for F&O data fetching.
Uses free, open-source NSE endpoints for option chains and futures data.
"""

import asyncio
import aiohttp
import requests
import json
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class OptionData:
    """Option data structure"""
    strike_price: float
    expiry_date: str
    option_type: str  # CE or PE
    last_price: float
    change: float
    percent_change: float
    volume: int
    open_interest: int
    iv: Optional[float] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None
    bid_price: Optional[float] = None
    ask_price: Optional[float] = None
    bid_qty: Optional[int] = None
    ask_qty: Optional[int] = None

@dataclass
class FuturesData:
    """Futures data structure"""
    symbol: str
    expiry_date: str
    last_price: float
    change: float
    percent_change: float
    volume: int
    open_interest: int
    high: float
    low: float
    open_price: float
    prev_close: float

class NSEClient:
    """NSE India API client for F&O data"""
    
    def __init__(self):
        self.base_url = "https://www.nseindia.com"
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.last_request_time = {}
        self.rate_limit_delay = 1.0  # seconds between requests
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=30)
        )
        # Initialize session with NSE homepage to get cookies
        await self._initialize_session()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def _initialize_session(self):
        """Initialize session by visiting NSE homepage to get required cookies"""
        try:
            async with self.session.get(f"{self.base_url}/") as response:
                if response.status == 200:
                    logger.info("NSE session initialized successfully")
                else:
                    logger.warning(f"NSE session initialization returned status: {response.status}")
        except Exception as e:
            logger.error(f"Failed to initialize NSE session: {e}")
    
    async def _rate_limited_request(self, url: str, endpoint_key: str) -> Optional[Dict]:
        """Make rate-limited request to NSE API"""
        # Rate limiting
        current_time = time.time()
        if endpoint_key in self.last_request_time:
            time_since_last = current_time - self.last_request_time[endpoint_key]
            if time_since_last < self.rate_limit_delay:
                await asyncio.sleep(self.rate_limit_delay - time_since_last)
        
        self.last_request_time[endpoint_key] = time.time()
        
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.debug(f"Successfully fetched data from {endpoint_key}")
                    return data
                else:
                    logger.error(f"HTTP {response.status} for {endpoint_key}: {url}")
                    return None
        except asyncio.TimeoutError:
            logger.error(f"Timeout for {endpoint_key}: {url}")
            return None
        except Exception as e:
            logger.error(f"Error fetching {endpoint_key}: {e}")
            return None
    
    async def get_option_chain(self, symbol: str = "NIFTY") -> Optional[Dict]:
        """
        Fetch option chain data for given symbol (NIFTY, BANKNIFTY, etc.)
        
        Args:
            symbol: Index symbol (NIFTY, BANKNIFTY, FINNIFTY, etc.)
            
        Returns:
            Option chain data or None if failed
        """
        url = f"{self.base_url}/api/option-chain-indices?symbol={symbol}"
        return await self._rate_limited_request(url, f"option_chain_{symbol}")
    
    async def get_futures_data(self) -> Optional[Dict]:
        """
        Fetch futures data for all instruments
        
        Returns:
            Futures data or None if failed
        """
        url = f"{self.base_url}/api/liveEquity-derivatives?index=futures"
        return await self._rate_limited_request(url, "futures_data")
    
    async def get_index_data(self, symbol: str = "NIFTY") -> Optional[Dict]:
        """
        Fetch current index data
        
        Args:
            symbol: Index symbol
            
        Returns:
            Index data or None if failed
        """
        url = f"{self.base_url}/api/equity-stockIndices?index={symbol}"
        return await self._rate_limited_request(url, f"index_{symbol}")
    
    def parse_option_chain(self, raw_data: Dict) -> List[OptionData]:
        """
        Parse raw option chain data into structured format
        
        Args:
            raw_data: Raw JSON response from NSE API
            
        Returns:
            List of OptionData objects
        """
        options = []
        
        if not raw_data or 'records' not in raw_data:
            logger.error("Invalid option chain data format")
            return options
        
        records = raw_data['records']
        if 'data' not in records:
            logger.error("No data field in option chain records")
            return options
        
        for record in records['data']:
            strike_price = record.get('strikePrice', 0)
            expiry_date = record.get('expiryDate', '')
            
            # Parse CE (Call) options
            if 'CE' in record:
                ce_data = record['CE']
                ce_option = OptionData(
                    strike_price=strike_price,
                    expiry_date=expiry_date,
                    option_type='CE',
                    last_price=ce_data.get('lastPrice', 0),
                    change=ce_data.get('change', 0),
                    percent_change=ce_data.get('pChange', 0),
                    volume=ce_data.get('totalTradedVolume', 0),
                    open_interest=ce_data.get('openInterest', 0),
                    iv=ce_data.get('impliedVolatility', None),
                    bid_price=ce_data.get('bidprice', None),
                    ask_price=ce_data.get('askPrice', None),
                    bid_qty=ce_data.get('bidQty', None),
                    ask_qty=ce_data.get('askQty', None)
                )
                options.append(ce_option)
            
            # Parse PE (Put) options
            if 'PE' in record:
                pe_data = record['PE']
                pe_option = OptionData(
                    strike_price=strike_price,
                    expiry_date=expiry_date,
                    option_type='PE',
                    last_price=pe_data.get('lastPrice', 0),
                    change=pe_data.get('change', 0),
                    percent_change=pe_data.get('pChange', 0),
                    volume=pe_data.get('totalTradedVolume', 0),
                    open_interest=pe_data.get('openInterest', 0),
                    iv=pe_data.get('impliedVolatility', None),
                    bid_price=pe_data.get('bidprice', None),
                    ask_price=pe_data.get('askPrice', None),
                    bid_qty=pe_data.get('bidQty', None),
                    ask_qty=pe_data.get('askQty', None)
                )
                options.append(pe_option)
        
        logger.info(f"Parsed {len(options)} options from chain data")
        return options
    
    def parse_futures_data(self, raw_data: Dict) -> List[FuturesData]:
        """
        Parse raw futures data into structured format
        
        Args:
            raw_data: Raw JSON response from NSE API
            
        Returns:
            List of FuturesData objects
        """
        futures = []
        
        if not raw_data or 'data' not in raw_data:
            logger.error("Invalid futures data format")
            return futures
        
        for record in raw_data['data']:
            future = FuturesData(
                symbol=record.get('underlying', ''),
                expiry_date=record.get('date', ''),
                last_price=record.get('lastPrice', 0),
                change=record.get('change', 0),
                percent_change=record.get('pChange', 0),
                volume=record.get('totalTradedVolume', 0),
                open_interest=record.get('openInterest', 0),
                high=record.get('dayHigh', 0),
                low=record.get('dayLow', 0),
                open_price=record.get('open', 0),
                prev_close=record.get('previousClose', 0)
            )
            futures.append(future)
        
        logger.info(f"Parsed {len(futures)} futures from data")
        return futures

class NSEDataManager:
    """Manager class for NSE data operations"""
    
    def __init__(self):
        self.client = NSEClient()
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes
        
    async def get_live_fno_data(self, symbols: List[str] = None) -> Dict[str, Any]:
        """
        Get comprehensive F&O data for specified symbols
        
        Args:
            symbols: List of symbols to fetch (default: ['NIFTY', 'BANKNIFTY'])
            
        Returns:
            Dictionary containing option chains and futures data
        """
        if symbols is None:
            symbols = ['NIFTY', 'BANKNIFTY', 'FINNIFTY']
        
        data = {
            'timestamp': datetime.now().isoformat(),
            'option_chains': {},
            'futures': [],
            'indices': {}
        }
        
        async with self.client as client:
            # Fetch option chains for each symbol
            option_tasks = [client.get_option_chain(symbol) for symbol in symbols]
            option_results = await asyncio.gather(*option_tasks, return_exceptions=True)
            
            for symbol, result in zip(symbols, option_results):
                if isinstance(result, Exception):
                    logger.error(f"Failed to fetch option chain for {symbol}: {result}")
                    continue
                    
                if result:
                    parsed_options = client.parse_option_chain(result)
                    data['option_chains'][symbol] = {
                        'raw_data': result,
                        'parsed_options': parsed_options,
                        'total_options': len(parsed_options)
                    }
            
            # Fetch futures data
            futures_result = await client.get_futures_data()
            if futures_result:
                parsed_futures = client.parse_futures_data(futures_result)
                data['futures'] = parsed_futures
            
            # Fetch index data
            index_tasks = [client.get_index_data(symbol) for symbol in symbols]
            index_results = await asyncio.gather(*index_tasks, return_exceptions=True)
            
            for symbol, result in zip(symbols, index_results):
                if isinstance(result, Exception):
                    logger.error(f"Failed to fetch index data for {symbol}: {result}")
                    continue
                    
                if result:
                    data['indices'][symbol] = result
        
        return data

# Synchronous wrapper for testing
def sync_get_option_chain(symbol: str = "NIFTY") -> Optional[Dict]:
    """Synchronous wrapper for getting option chain data"""
    async def _fetch():
        async with NSEClient() as client:
            return await client.get_option_chain(symbol)
    
    return asyncio.run(_fetch())

if __name__ == "__main__":
    # Test the NSE client
    logging.basicConfig(level=logging.INFO)
    
    async def test_nse_client():
        manager = NSEDataManager()
        data = await manager.get_live_fno_data(['NIFTY', 'BANKNIFTY'])
        
        print("=== F&O Data Summary ===")
        print(f"Timestamp: {data['timestamp']}")
        print(f"Option chains: {list(data['option_chains'].keys())}")
        print(f"Total futures: {len(data['futures'])}")
        print(f"Indices: {list(data['indices'].keys())}")
        
        # Print sample option data
        for symbol, chain_data in data['option_chains'].items():
            options = chain_data['parsed_options']
            if options:
                print(f"\n{symbol} Options (sample):")
                for i, opt in enumerate(options[:5]):  # First 5 options
                    print(f"  {opt.option_type} {opt.strike_price}: ₹{opt.last_price} (OI: {opt.open_interest})")
    
    asyncio.run(test_nse_client())