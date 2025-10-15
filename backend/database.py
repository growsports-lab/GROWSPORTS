"""
Database configuration and models
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
import os

# Database URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://fno_user:fno_password@localhost:5432/fno_trading")

# Create engine
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Signal(Base):
    """Trading signal model"""
    __tablename__ = "signals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Instrument details
    symbol = Column(String(100), nullable=False, index=True)
    instrument_type = Column(String(20), nullable=False)  # OPTION, FUTURE
    underlying = Column(String(50), nullable=False)
    expiry = Column(String(20))
    strike = Column(Float)
    option_type = Column(String(5))  # CE, PE
    
    # Signal details
    action = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    entry_price = Column(Float, nullable=False)
    predicted_profit_percent = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    target_percent = Column(Float)
    stop_loss_percent = Column(Float)
    reason_tags = Column(JSON)  # List of reason tags
    model_version = Column(String(20))
    risk_score = Column(Float)
    backtest_expectancy = Column(Float)
    
    # Additional data
    volume = Column(Integer)
    open_interest = Column(Integer)
    implied_volatility = Column(Float)
    change_percent = Column(Float)
    
    def to_dict(self):
        return {
            "id": str(self.id),
            "timestamp": self.timestamp.isoformat(),
            "instrument": {
                "symbol": self.symbol,
                "type": self.instrument_type,
                "underlying": self.underlying,
                "expiry": self.expiry,
                "strike": self.strike,
                "option_type": self.option_type
            },
            "action": self.action,
            "entry_price": self.entry_price,
            "predicted_profit_percent": self.predicted_profit_percent,
            "confidence": self.confidence,
            "target_percent": self.target_percent,
            "stop_loss_percent": self.stop_loss_percent,
            "reason_tags": self.reason_tags or [],
            "model_version": self.model_version,
            "risk_score": self.risk_score,
            "backtest_expectancy": self.backtest_expectancy,
            "volume": self.volume,
            "open_interest": self.open_interest,
            "implied_volatility": self.implied_volatility,
            "change_percent": self.change_percent
        }

class OptionData(Base):
    """Option data model for historical storage"""
    __tablename__ = "option_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    symbol = Column(String(100), nullable=False, index=True)
    underlying = Column(String(50), nullable=False)
    strike = Column(Float, nullable=False)
    option_type = Column(String(5), nullable=False)
    expiry = Column(String(20), nullable=False)
    
    last_price = Column(Float)
    change = Column(Float)
    change_percent = Column(Float)
    volume = Column(Integer)
    open_interest = Column(Integer)
    implied_volatility = Column(Float)
    
    # Greeks
    delta = Column(Float)
    gamma = Column(Float)
    theta = Column(Float)
    vega = Column(Float)

class FutureData(Base):
    """Future data model for historical storage"""
    __tablename__ = "future_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    symbol = Column(String(100), nullable=False, index=True)
    underlying = Column(String(50), nullable=False)
    expiry = Column(String(20), nullable=False)
    
    last_price = Column(Float)
    change = Column(Float)
    change_percent = Column(Float)
    volume = Column(Integer)
    open_interest = Column(Integer)

class Trade(Base):
    """Paper trading model"""
    __tablename__ = "trades"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    signal_id = Column(UUID(as_uuid=True), nullable=False)
    symbol = Column(String(100), nullable=False)
    action = Column(String(10), nullable=False)  # BUY, SELL
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float)
    exit_timestamp = Column(DateTime)
    
    pnl = Column(Float)
    pnl_percent = Column(Float)
    status = Column(String(20), default="OPEN")  # OPEN, CLOSED
    
    # Risk management
    stop_loss = Column(Float)
    target_price = Column(Float)
    max_profit = Column(Float)
    max_loss = Column(Float)

class BacktestResult(Base):
    """Backtest results model"""
    __tablename__ = "backtest_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    strategy_name = Column(String(100), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    
    total_trades = Column(Integer)
    winning_trades = Column(Integer)
    losing_trades = Column(Integer)
    win_rate = Column(Float)
    
    total_pnl = Column(Float)
    total_pnl_percent = Column(Float)
    max_drawdown = Column(Float)
    sharpe_ratio = Column(Float)
    
    avg_profit_per_trade = Column(Float)
    avg_loss_per_trade = Column(Float)
    profit_factor = Column(Float)
    
    # Additional metrics
    max_consecutive_wins = Column(Integer)
    max_consecutive_losses = Column(Integer)
    avg_holding_period = Column(Float)  # in hours
    
    results_data = Column(JSON)  # Detailed results

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)