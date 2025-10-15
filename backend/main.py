"""
Main FastAPI application for F&O Trading Signal System
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import asyncio
import json
from typing import List, Dict, Any
import logging
from datetime import datetime

from data_fetcher import NSEDataFetcher
from signal_engine import SignalEngine
from backtesting import BacktestingEngine
from paper_trading import PaperTradingEngine
from database import get_db, init_db, BacktestResult
from models import Signal, OptionData, FutureData, BacktestRequest, TradeRequest
from websocket_manager import WebSocketManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="F&O Trading Signal System",
    description="Indian Futures & Options Trading Signal System using free APIs",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
nse_fetcher = NSEDataFetcher()
signal_engine = SignalEngine()
backtesting_engine = BacktestingEngine()
paper_trading_engine = PaperTradingEngine()
websocket_manager = WebSocketManager()

@app.on_event("startup")
async def startup_event():
    """Initialize database and start background tasks"""
    await init_db()
    asyncio.create_task(data_fetching_loop())
    asyncio.create_task(signal_generation_loop())
    asyncio.create_task(paper_trading_loop())

@app.get("/")
async def root():
    return {"message": "F&O Trading Signal System API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/market/fno")
async def get_fno_data():
    """Get live F&O data"""
    try:
        data = await nse_fetcher.get_all_fno_data()
        return {"success": True, "data": data, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logger.error(f"Error fetching F&O data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/signals")
async def get_signals():
    """Get current trading signals"""
    try:
        signals = await signal_engine.get_current_signals()
        return {"success": True, "signals": signals, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logger.error(f"Error fetching signals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/signals/history")
async def get_signal_history(limit: int = 100):
    """Get signal history"""
    try:
        db = next(get_db())
        signals = db.query(Signal).order_by(Signal.timestamp.desc()).limit(limit).all()
        return {"success": True, "signals": [signal.to_dict() for signal in signals]}
    except Exception as e:
        logger.error(f"Error fetching signal history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/backtest")
async def run_backtest(request: BacktestRequest):
    """Run backtest for a strategy"""
    try:
        metrics = await backtesting_engine.run_backtest(
            strategy_name=request.strategy_name,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            symbols=request.symbols
        )
        return {"success": True, "metrics": metrics.__dict__}
    except Exception as e:
        logger.error(f"Error running backtest: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/backtest/results")
async def get_backtest_results(limit: int = 10):
    """Get backtest results"""
    try:
        db = next(get_db())
        results = db.query(BacktestResult).order_by(BacktestResult.timestamp.desc()).limit(limit).all()
        return {"success": True, "results": [result.__dict__ for result in results]}
    except Exception as e:
        logger.error(f"Error fetching backtest results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/portfolio")
async def get_portfolio():
    """Get paper trading portfolio"""
    try:
        portfolio = paper_trading_engine.get_portfolio_summary()
        return {"success": True, "portfolio": portfolio.__dict__}
    except Exception as e:
        logger.error(f"Error fetching portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/trades")
async def get_trades(limit: int = 100):
    """Get trade history"""
    try:
        trades = paper_trading_engine.get_trade_history(limit)
        return {"success": True, "trades": trades}
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/trades")
async def execute_trade(request: TradeRequest):
    """Execute a paper trade"""
    try:
        # Get the signal
        db = next(get_db())
        signal = db.query(Signal).filter(Signal.id == request.signal_id).first()
        
        if not signal:
            raise HTTPException(status_code=404, detail="Signal not found")
        
        # Create signal dict
        signal_dict = signal.to_dict()
        signal_dict['id'] = str(signal.id)
        
        # Process the trade
        result = await paper_trading_engine.process_signal(signal_dict)
        
        if result:
            return {"success": True, "message": "Trade executed successfully", "result": result}
        else:
            return {"success": False, "message": "Trade execution failed"}
            
    except Exception as e:
        logger.error(f"Error executing trade: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/performance")
async def get_performance():
    """Get performance metrics"""
    try:
        portfolio = paper_trading_engine.get_portfolio_summary()
        return {"success": True, "metrics": portfolio.__dict__}
    except Exception as e:
        logger.error(f"Error fetching performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/portfolio/reset")
async def reset_portfolio():
    """Reset paper trading portfolio"""
    try:
        await paper_trading_engine.reset_portfolio()
        return {"success": True, "message": "Portfolio reset successfully"}
    except Exception as e:
        logger.error(f"Error resetting portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/positions")
async def get_positions():
    """Get current positions"""
    try:
        positions = paper_trading_engine.get_positions()
        return {"success": True, "positions": positions}
    except Exception as e:
        logger.error(f"Error fetching positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time data streaming"""
    await websocket_manager.connect(websocket)
    try:
        while True:
            # Send periodic updates
            data = await nse_fetcher.get_all_fno_data()
            signals = await signal_engine.get_current_signals()
            portfolio = paper_trading_engine.get_portfolio_summary()
            
            message = {
                "type": "market_update",
                "data": data,
                "signals": signals,
                "portfolio": portfolio.__dict__,
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket_manager.broadcast(json.dumps(message, default=str))
            await asyncio.sleep(5)  # Update every 5 seconds
            
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)

async def data_fetching_loop():
    """Background task to continuously fetch NSE data"""
    while True:
        try:
            await nse_fetcher.fetch_and_cache_data()
            await asyncio.sleep(3)  # Fetch every 3 seconds
        except Exception as e:
            logger.error(f"Error in data fetching loop: {e}")
            await asyncio.sleep(10)  # Wait longer on error

async def signal_generation_loop():
    """Background task to generate trading signals"""
    while True:
        try:
            signals = await signal_engine.generate_signals()
            
            # Process signals for paper trading
            for signal in signals:
                signal_dict = {
                    'id': str(signal.symbol),  # Use symbol as ID for simplicity
                    'symbol': signal.symbol,
                    'action': signal.action,
                    'entry_price': signal.entry_price,
                    'confidence': signal.confidence,
                    'predicted_profit_percent': signal.predicted_profit_percent,
                    'target_percent': signal.target_percent,
                    'stop_loss_percent': signal.stop_loss_percent,
                    'reason_tags': signal.reason_tags,
                    'risk_score': signal.risk_score
                }
                
                # Process signal for paper trading
                await paper_trading_engine.process_signal(signal_dict)
            
            await asyncio.sleep(5)  # Generate signals every 5 seconds
        except Exception as e:
            logger.error(f"Error in signal generation loop: {e}")
            await asyncio.sleep(10)  # Wait longer on error

async def paper_trading_loop():
    """Background task to update paper trading positions"""
    while True:
        try:
            await paper_trading_engine.update_positions()
            await asyncio.sleep(10)  # Update positions every 10 seconds
        except Exception as e:
            logger.error(f"Error in paper trading loop: {e}")
            await asyncio.sleep(30)  # Wait longer on error

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)