"""
Pydantic models for API requests and responses
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class InstrumentType(str, Enum):
    OPTION = "OPTION"
    FUTURE = "FUTURE"

class OptionType(str, Enum):
    CE = "CE"
    PE = "PE"

class Action(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

class Instrument(BaseModel):
    symbol: str
    type: InstrumentType
    underlying: str
    expiry: Optional[str] = None
    strike: Optional[float] = None
    option_type: Optional[OptionType] = None

class SignalResponse(BaseModel):
    timestamp: datetime
    instrument: Instrument
    action: Action
    entry_price: float
    predicted_profit_percent: float
    confidence: float = Field(..., ge=0, le=1)
    target_percent: Optional[float] = None
    stop_loss_percent: Optional[float] = None
    reason_tags: List[str] = []
    model_version: Optional[str] = None
    risk_score: Optional[float] = Field(None, ge=0, le=1)
    backtest_expectancy: Optional[float] = None

class OptionDataResponse(BaseModel):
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
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None

class FutureDataResponse(BaseModel):
    symbol: str
    last_price: float
    change: float
    change_percent: float
    volume: int
    open_interest: int
    expiry: str
    underlying: str
    timestamp: datetime

class MarketDataResponse(BaseModel):
    options: List[OptionDataResponse]
    futures: List[FutureDataResponse]
    timestamp: datetime

class SignalHistoryRequest(BaseModel):
    limit: int = Field(100, ge=1, le=1000)
    symbol: Optional[str] = None
    action: Optional[Action] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class BacktestRequest(BaseModel):
    strategy_name: str
    start_date: datetime
    end_date: datetime
    initial_capital: float = Field(100000, gt=0)
    symbols: List[str] = []
    parameters: Dict[str, Any] = {}

class BacktestResponse(BaseModel):
    strategy_name: str
    start_date: datetime
    end_date: datetime
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl: float
    total_pnl_percent: float
    max_drawdown: float
    sharpe_ratio: float
    avg_profit_per_trade: float
    avg_loss_per_trade: float
    profit_factor: float
    max_consecutive_wins: int
    max_consecutive_losses: int
    avg_holding_period: float

class TradeRequest(BaseModel):
    signal_id: str
    quantity: int = Field(..., gt=0)
    entry_price: float = Field(..., gt=0)

class TradeResponse(BaseModel):
    id: str
    timestamp: datetime
    signal_id: str
    symbol: str
    action: Action
    quantity: int
    entry_price: float
    exit_price: Optional[float] = None
    exit_timestamp: Optional[datetime] = None
    pnl: Optional[float] = None
    pnl_percent: Optional[float] = None
    status: str
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None
    max_profit: Optional[float] = None
    max_loss: Optional[float] = None

class WebSocketMessage(BaseModel):
    type: str
    data: Optional[Dict[str, Any]] = None
    signals: Optional[List[SignalResponse]] = None
    timestamp: datetime