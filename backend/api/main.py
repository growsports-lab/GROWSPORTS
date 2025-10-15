"""
FastAPI main application for F&O Trading Signal System.
Provides REST API and WebSocket endpoints for live data streaming.
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import asyncio
import json
import logging
from datetime import datetime, timedelta
import uvicorn
import os
from contextlib import asynccontextmanager

# Import our modules
import sys
sys.path.append('/workspace/backend')

from core.data_fetcher.nse_client import NSEDataManager
from core.feature_engineering.options_calculator import FeatureEngineer
from core.signal_engine.signal_generator import SignalGenerator
from models.database import db_manager, db_ops
from services.cache_service import fno_cache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic models for API
class SignalRequest(BaseModel):
    symbols: Optional[List[str]] = Field(default=['NIFTY', 'BANKNIFTY'], description="List of symbols to analyze")
    min_confidence: Optional[float] = Field(default=0.7, ge=0.0, le=1.0, description="Minimum confidence threshold")
    max_risk_score: Optional[float] = Field(default=0.8, ge=0.0, le=1.0, description="Maximum risk score threshold")

class OptionChainRequest(BaseModel):
    symbol: str = Field(..., description="Symbol to fetch (NIFTY, BANKNIFTY, etc.)")
    include_greeks: Optional[bool] = Field(default=True, description="Include Greeks calculation")

class BacktestRequest(BaseModel):
    strategy_name: str = Field(..., description="Strategy name")
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    initial_capital: Optional[float] = Field(default=100000.0, description="Initial capital")
    symbols: Optional[List[str]] = Field(default=['NIFTY'], description="Symbols to backtest")

class PaperTradeRequest(BaseModel):
    signal_id: str = Field(..., description="Signal ID to execute")
    quantity: Optional[int] = Field(default=1, description="Quantity to trade")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.subscriptions: Dict[WebSocket, List[str]] = {}
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        self.subscriptions[websocket] = []
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.subscriptions:
            del self.subscriptions[websocket]
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str, channel: str = "all"):
        disconnected = []
        for websocket in self.active_connections:
            try:
                # Check if client is subscribed to this channel
                if channel == "all" or channel in self.subscriptions.get(websocket, []):
                    await websocket.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting to websocket: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected clients
        for websocket in disconnected:
            self.disconnect(websocket)
    
    def subscribe(self, websocket: WebSocket, channels: List[str]):
        if websocket in self.subscriptions:
            self.subscriptions[websocket].extend(channels)
            self.subscriptions[websocket] = list(set(self.subscriptions[websocket]))

# Global instances
manager = ConnectionManager()
nse_data_manager = NSEDataManager()
feature_engineer = FeatureEngineer()
signal_generator = SignalGenerator()

# Background task for live data streaming
class LiveDataStreamer:
    def __init__(self):
        self.running = False
        self.update_interval = 5  # seconds
        
    async def start_streaming(self):
        """Start live data streaming"""
        self.running = True
        logger.info("Starting live data streaming...")
        
        while self.running:
            try:
                await self.fetch_and_broadcast_data()
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"Error in live data streaming: {e}")
                await asyncio.sleep(self.update_interval)
    
    async def fetch_and_broadcast_data(self):
        """Fetch latest data and broadcast to WebSocket clients"""
        try:
            # Fetch live F&O data
            symbols = ['NIFTY', 'BANKNIFTY', 'FINNIFTY']
            fno_data = await nse_data_manager.get_live_fno_data(symbols)
            
            if fno_data:
                # Cache the data
                for symbol, chain_data in fno_data['option_chains'].items():
                    fno_cache.cache_option_chain(symbol, chain_data)
                
                fno_cache.cache_futures_data(fno_data['futures'])
                
                # Broadcast to WebSocket clients
                message = {
                    "type": "market_data_update",
                    "timestamp": datetime.now().isoformat(),
                    "data": {
                        "option_chains": {k: v['total_options'] for k, v in fno_data['option_chains'].items()},
                        "futures_count": len(fno_data['futures']),
                        "indices": list(fno_data['indices'].keys())
                    }
                }
                
                await manager.broadcast(json.dumps(message), "market_data")
                
                # Generate and broadcast signals
                await self.generate_and_broadcast_signals(fno_data)
                
        except Exception as e:
            logger.error(f"Error fetching and broadcasting data: {e}")
    
    async def generate_and_broadcast_signals(self, fno_data: Dict):
        """Generate signals and broadcast them"""
        try:
            new_signals = []
            
            for symbol, chain_data in fno_data['option_chains'].items():
                if 'parsed_options' not in chain_data:
                    continue
                
                # Get underlying price
                underlying_price = fno_data['indices'].get(symbol, {}).get('lastPrice', 0)
                if not underlying_price:
                    continue
                
                # Process each option
                for option in chain_data['parsed_options'][:20]:  # Limit to first 20 for performance
                    try:
                        # Engineer features
                        option_dict = {
                            'strike_price': option.strike_price,
                            'option_type': option.option_type,
                            'last_price': option.last_price,
                            'expiry_date': option.expiry_date,
                            'volume': option.volume,
                            'open_interest': option.open_interest,
                            'bid_price': option.bid_price,
                            'ask_price': option.ask_price
                        }
                        
                        features = feature_engineer.engineer_features(option_dict, underlying_price)
                        
                        # Get price history (mock for now)
                        price_history = [option.last_price] * 5
                        
                        # Generate signal
                        instrument_info = {
                            'symbol': f"{symbol}{option.expiry_date}{option.strike_price}{option.option_type}",
                            'type': 'OPTION',
                            'underlying': symbol,
                            'expiry': option.expiry_date,
                            'strike': option.strike_price,
                            'option_type': option.option_type
                        }
                        
                        signal = signal_generator.generate_signal(
                            features, price_history, underlying_price, 0, instrument_info
                        )
                        
                        if signal:
                            signal_dict = signal.to_dict()
                            new_signals.append(signal_dict)
                            
                            # Store in database
                            try:
                                signal_id = db_ops.store_trading_signal(signal_dict)
                                signal_dict['id'] = signal_id
                            except Exception as e:
                                logger.error(f"Error storing signal: {e}")
                        
                    except Exception as e:
                        logger.error(f"Error processing option {option.strike_price}{option.option_type}: {e}")
            
            # Broadcast new signals
            if new_signals:
                message = {
                    "type": "new_signals",
                    "timestamp": datetime.now().isoformat(),
                    "signals": new_signals
                }
                
                await manager.broadcast(json.dumps(message), "signals")
                logger.info(f"Broadcasted {len(new_signals)} new signals")
                
        except Exception as e:
            logger.error(f"Error generating and broadcasting signals: {e}")
    
    def stop_streaming(self):
        """Stop live data streaming"""
        self.running = False
        logger.info("Stopped live data streaming")

# Global streamer instance
live_streamer = LiveDataStreamer()

# Lifespan events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting F&O Trading Signal System...")
    
    # Initialize database
    try:
        db_manager.create_tables()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    
    # Start live data streaming
    asyncio.create_task(live_streamer.start_streaming())
    
    yield
    
    # Shutdown
    logger.info("Shutting down F&O Trading Signal System...")
    live_streamer.stop_streaming()

# Create FastAPI app
app = FastAPI(
    title="F&O Trading Signal System",
    description="Production-grade Indian F&O trading signal system with live data and ML predictions",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

# Market data endpoints
@app.get("/api/market/fno")
async def get_fno_data(symbols: Optional[str] = "NIFTY,BANKNIFTY"):
    """Get live F&O market data"""
    try:
        symbol_list = symbols.split(',') if symbols else ['NIFTY', 'BANKNIFTY']
        
        # Try cache first
        cached_data = {}
        for symbol in symbol_list:
            cached_chain = fno_cache.get_option_chain(symbol)
            if cached_chain:
                cached_data[symbol] = cached_chain
        
        # If we have all cached data, return it
        if len(cached_data) == len(symbol_list):
            return {
                "status": "success",
                "data": cached_data,
                "timestamp": datetime.now().isoformat(),
                "source": "cache"
            }
        
        # Fetch fresh data
        fno_data = await nse_data_manager.get_live_fno_data(symbol_list)
        
        if not fno_data:
            raise HTTPException(status_code=503, detail="Unable to fetch market data")
        
        # Cache the data
        for symbol, chain_data in fno_data['option_chains'].items():
            fno_cache.cache_option_chain(symbol, chain_data)
        
        return {
            "status": "success",
            "data": fno_data,
            "timestamp": datetime.now().isoformat(),
            "source": "live"
        }
        
    except Exception as e:
        logger.error(f"Error fetching F&O data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/market/option-chain")
async def get_option_chain(request: OptionChainRequest):
    """Get detailed option chain for a symbol"""
    try:
        # Check cache first
        cached_data = fno_cache.get_option_chain(request.symbol)
        if cached_data:
            return {
                "status": "success",
                "symbol": request.symbol,
                "data": cached_data,
                "timestamp": datetime.now().isoformat(),
                "source": "cache"
            }
        
        # Fetch fresh data
        fno_data = await nse_data_manager.get_live_fno_data([request.symbol])
        
        if request.symbol not in fno_data['option_chains']:
            raise HTTPException(status_code=404, detail=f"Option chain not found for {request.symbol}")
        
        chain_data = fno_data['option_chains'][request.symbol]
        
        # Add Greeks if requested
        if request.include_greeks:
            underlying_price = fno_data['indices'].get(request.symbol, {}).get('lastPrice', 0)
            
            for option in chain_data.get('parsed_options', []):
                option_dict = {
                    'strike_price': option.strike_price,
                    'option_type': option.option_type,
                    'last_price': option.last_price,
                    'expiry_date': option.expiry_date,
                }
                
                features = feature_engineer.engineer_features(option_dict, underlying_price)
                
                # Add computed Greeks to option data
                option.delta = features.get('delta')
                option.gamma = features.get('gamma')
                option.theta = features.get('theta')
                option.vega = features.get('vega')
                option.iv = features.get('implied_volatility')
        
        # Cache the enhanced data
        fno_cache.cache_option_chain(request.symbol, chain_data)
        
        return {
            "status": "success",
            "symbol": request.symbol,
            "data": chain_data,
            "timestamp": datetime.now().isoformat(),
            "source": "live"
        }
        
    except Exception as e:
        logger.error(f"Error fetching option chain for {request.symbol}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Signal endpoints
@app.post("/api/signals")
async def get_signals(request: SignalRequest):
    """Get trading signals"""
    try:
        # Check for cached active signals
        all_signals = []
        
        for symbol in request.symbols:
            cached_signals = fno_cache.get_active_signals(symbol)
            if cached_signals:
                all_signals.extend(cached_signals)
        
        # If no cached signals, get from database
        if not all_signals:
            for symbol in request.symbols:
                db_signals = db_ops.get_active_signals(symbol, limit=50)
                all_signals.extend(db_signals)
        
        # Filter by confidence and risk score
        filtered_signals = [
            signal for signal in all_signals
            if (signal.get('confidence', 0) >= request.min_confidence and
                signal.get('risk_score', 1) <= request.max_risk_score)
        ]
        
        # Sort by confidence descending
        filtered_signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        return {
            "status": "success",
            "signals": filtered_signals,
            "total_count": len(filtered_signals),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching signals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/signals/{signal_id}")
async def get_signal_details(signal_id: str):
    """Get detailed information about a specific signal"""
    try:
        # Check cache first
        cached_signal = fno_cache.get_signal(signal_id)
        if cached_signal:
            return {
                "status": "success",
                "signal": cached_signal,
                "timestamp": datetime.now().isoformat(),
                "source": "cache"
            }
        
        # Get from database
        # This would need to be implemented in db_ops
        raise HTTPException(status_code=404, detail="Signal not found")
        
    except Exception as e:
        logger.error(f"Error fetching signal {signal_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Receive subscription requests
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                
                if message.get("type") == "subscribe":
                    channels = message.get("channels", [])
                    manager.subscribe(websocket, channels)
                    
                    await manager.send_personal_message(
                        json.dumps({
                            "type": "subscription_confirmed",
                            "channels": channels,
                            "timestamp": datetime.now().isoformat()
                        }),
                        websocket
                    )
                
            except json.JSONDecodeError:
                await manager.send_personal_message(
                    json.dumps({
                        "type": "error",
                        "message": "Invalid JSON format",
                        "timestamp": datetime.now().isoformat()
                    }),
                    websocket
                )
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Statistics endpoint
@app.get("/api/stats/system")
async def get_system_stats():
    """Get system statistics"""
    try:
        # Get API call statistics
        api_stats = fno_cache.get_api_call_stats()
        
        # Get active connections
        active_connections = len(manager.active_connections)
        
        # Get database stats (simplified)
        stats = {
            "system": {
                "active_websocket_connections": active_connections,
                "api_calls_last_hour": sum(api_stats.values()),
                "cache_hit_rate": 0.85,  # Mock value
                "uptime_hours": 24,  # Mock value
            },
            "market_data": {
                "symbols_tracked": 3,
                "options_processed": 1500,  # Mock value
                "signals_generated_today": 45,  # Mock value
                "last_update": datetime.now().isoformat()
            },
            "api_endpoints": api_stats
        }
        
        return {
            "status": "success",
            "statistics": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching system stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 8000))
    host = os.getenv("API_HOST", "0.0.0.0")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )