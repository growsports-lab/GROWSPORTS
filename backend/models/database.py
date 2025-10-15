"""
Database models for F&O trading signal system using SQLAlchemy.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timedelta
import uuid
import os
from typing import Optional, List, Dict, Any
import json
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class OptionChainData(Base):
    """Option chain data storage"""
    __tablename__ = "option_chain_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(20), nullable=False)  # NIFTY, BANKNIFTY, etc.
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    option_type = Column(String(2), nullable=False)  # CE or PE
    
    # Price data
    last_price = Column(Float)
    change = Column(Float)
    percent_change = Column(Float)
    
    # Volume and OI
    volume = Column(Integer, default=0)
    open_interest = Column(Integer, default=0)
    
    # Greeks and IV
    implied_volatility = Column(Float)
    delta = Column(Float)
    gamma = Column(Float)
    theta = Column(Float)
    vega = Column(Float)
    
    # Bid-Ask data
    bid_price = Column(Float)
    ask_price = Column(Float)
    bid_qty = Column(Integer)
    ask_qty = Column(Integer)
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow)
    underlying_price = Column(Float)
    
    # Indexes for faster queries
    __table_args__ = (
        Index('idx_symbol_expiry_strike_type', 'symbol', 'expiry_date', 'strike_price', 'option_type'),
        Index('idx_timestamp', 'timestamp'),
        Index('idx_symbol_timestamp', 'symbol', 'timestamp'),
    )

class FuturesData(Base):
    """Futures data storage"""
    __tablename__ = "futures_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(50), nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    
    # Price data
    last_price = Column(Float)
    change = Column(Float)
    percent_change = Column(Float)
    high = Column(Float)
    low = Column(Float)
    open_price = Column(Float)
    prev_close = Column(Float)
    
    # Volume and OI
    volume = Column(Integer, default=0)
    open_interest = Column(Integer, default=0)
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_futures_symbol_expiry', 'symbol', 'expiry_date'),
        Index('idx_futures_timestamp', 'timestamp'),
    )

class TradingSignals(Base):
    """Trading signals storage"""
    __tablename__ = "trading_signals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Signal identification
    symbol = Column(String(50), nullable=False)
    strike_price = Column(Float)
    expiry_date = Column(DateTime)
    option_type = Column(String(2))  # CE, PE, or null for futures
    
    # Signal data
    action = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    entry_price = Column(Float, nullable=False)
    predicted_profit_percent = Column(Float)
    confidence = Column(Float)
    target_percent = Column(Float)
    stop_loss_percent = Column(Float)
    
    # Model information
    model_version = Column(String(20))
    risk_score = Column(Float)
    backtest_expectancy = Column(Float)
    time_horizon_minutes = Column(Integer, default=60)
    
    # Reason tags (JSON array)
    reason_tags = Column(JSON)
    
    # Instrument details (JSON)
    instrument_details = Column(JSON)
    
    # Status tracking
    status = Column(String(20), default='ACTIVE')  # ACTIVE, EXECUTED, EXPIRED, CANCELLED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Performance tracking (filled when signal is executed)
    actual_entry_price = Column(Float)
    actual_exit_price = Column(Float)
    actual_profit_percent = Column(Float)
    execution_timestamp = Column(DateTime)
    
    # Indexes
    __table_args__ = (
        Index('idx_signals_symbol_created', 'symbol', 'created_at'),
        Index('idx_signals_status', 'status'),
        Index('idx_signals_created_at', 'created_at'),
    )

class PaperTrades(Base):
    """Paper trading simulation records"""
    __tablename__ = "paper_trades"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_id = Column(UUID(as_uuid=True), nullable=False)
    
    # Trade details
    symbol = Column(String(50), nullable=False)
    action = Column(String(10), nullable=False)  # BUY, SELL
    quantity = Column(Integer, default=1)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float)
    
    # Trade status
    status = Column(String(20), default='OPEN')  # OPEN, CLOSED, CANCELLED
    
    # P&L calculation
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    
    # Timestamps
    entry_time = Column(DateTime, default=datetime.utcnow)
    exit_time = Column(DateTime)
    
    # Portfolio tracking
    portfolio_value_before = Column(Float)
    portfolio_value_after = Column(Float)
    
    # Indexes
    __table_args__ = (
        Index('idx_paper_trades_signal', 'signal_id'),
        Index('idx_paper_trades_status', 'status'),
        Index('idx_paper_trades_entry_time', 'entry_time'),
    )

class MarketData(Base):
    """General market data storage"""
    __tablename__ = "market_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(20), nullable=False)
    
    # Index data
    last_price = Column(Float)
    change = Column(Float)
    percent_change = Column(Float)
    high = Column(Float)
    low = Column(Float)
    open_price = Column(Float)
    prev_close = Column(Float)
    
    # Additional market metrics
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_market_data_symbol_timestamp', 'symbol', 'timestamp'),
    )

class BacktestResults(Base):
    """Backtest results storage"""
    __tablename__ = "backtest_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Backtest configuration
    strategy_name = Column(String(100), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Float, default=100000.0)
    
    # Performance metrics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    
    # P&L metrics
    total_pnl = Column(Float, default=0.0)
    total_return_percent = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    
    # Risk metrics
    var_95 = Column(Float)  # Value at Risk (95%)
    max_loss = Column(Float)
    avg_trade_duration_hours = Column(Float)
    
    # Configuration and results (JSON)
    strategy_config = Column(JSON)
    detailed_results = Column(JSON)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_backtest_strategy_date', 'strategy_name', 'start_date'),
    )

class SystemMetrics(Base):
    """System performance and health metrics"""
    __tablename__ = "system_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # API performance
    api_response_time_ms = Column(Float)
    data_fetch_success_rate = Column(Float)
    signal_generation_time_ms = Column(Float)
    
    # Data quality
    data_completeness_percent = Column(Float)
    missing_data_points = Column(Integer, default=0)
    
    # System health
    memory_usage_mb = Column(Float)
    cpu_usage_percent = Column(Float)
    active_connections = Column(Integer, default=0)
    
    # Business metrics
    signals_generated_count = Column(Integer, default=0)
    active_signals_count = Column(Integer, default=0)
    
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_system_metrics_timestamp', 'timestamp'),
    )

# Database connection and session management
class DatabaseManager:
    """Database connection and session management"""
    
    def __init__(self, database_url: str = None):
        if database_url is None:
            database_url = os.getenv('DATABASE_URL', 'postgresql://user:password@localhost:5432/fno_trading')
        
        self.engine = create_engine(
            database_url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            echo=False  # Set to True for SQL debugging
        )
        
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
    
    def create_tables(self):
        """Create all database tables"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()
    
    def close_session(self, session: Session):
        """Close database session"""
        try:
            session.close()
        except Exception as e:
            logger.error(f"Error closing database session: {e}")

# Database operations
class DatabaseOperations:
    """Database CRUD operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def store_option_chain_data(self, option_data_list: List[Dict]):
        """Store option chain data"""
        session = self.db_manager.get_session()
        try:
            for option_data in option_data_list:
                option_record = OptionChainData(
                    symbol=option_data.get('symbol'),
                    strike_price=option_data.get('strike_price'),
                    expiry_date=datetime.strptime(option_data.get('expiry_date'), '%d-%b-%Y') 
                        if isinstance(option_data.get('expiry_date'), str) 
                        else option_data.get('expiry_date'),
                    option_type=option_data.get('option_type'),
                    last_price=option_data.get('last_price'),
                    change=option_data.get('change'),
                    percent_change=option_data.get('percent_change'),
                    volume=option_data.get('volume', 0),
                    open_interest=option_data.get('open_interest', 0),
                    implied_volatility=option_data.get('iv'),
                    delta=option_data.get('delta'),
                    gamma=option_data.get('gamma'),
                    theta=option_data.get('theta'),
                    vega=option_data.get('vega'),
                    bid_price=option_data.get('bid_price'),
                    ask_price=option_data.get('ask_price'),
                    bid_qty=option_data.get('bid_qty'),
                    ask_qty=option_data.get('ask_qty'),
                    underlying_price=option_data.get('underlying_price')
                )
                session.add(option_record)
            
            session.commit()
            logger.info(f"Stored {len(option_data_list)} option chain records")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing option chain data: {e}")
            raise
        finally:
            self.db_manager.close_session(session)
    
    def store_trading_signal(self, signal_data: Dict) -> str:
        """Store trading signal and return signal ID"""
        session = self.db_manager.get_session()
        try:
            signal_record = TradingSignals(
                symbol=signal_data.get('instrument', {}).get('symbol', ''),
                strike_price=signal_data.get('instrument', {}).get('strike'),
                expiry_date=datetime.fromisoformat(signal_data.get('instrument', {}).get('expiry', '2024-01-01')),
                option_type=signal_data.get('instrument', {}).get('option_type'),
                action=signal_data.get('action'),
                entry_price=signal_data.get('entry_price'),
                predicted_profit_percent=signal_data.get('predicted_profit_percent'),
                confidence=signal_data.get('confidence'),
                target_percent=signal_data.get('target_percent'),
                stop_loss_percent=signal_data.get('stop_loss_percent'),
                model_version=signal_data.get('model_version'),
                risk_score=signal_data.get('risk_score'),
                backtest_expectancy=signal_data.get('backtest_expectancy'),
                time_horizon_minutes=signal_data.get('time_horizon_minutes', 60),
                reason_tags=signal_data.get('reason_tags', []),
                instrument_details=signal_data.get('instrument', {})
            )
            
            session.add(signal_record)
            session.commit()
            
            signal_id = str(signal_record.id)
            logger.info(f"Stored trading signal with ID: {signal_id}")
            return signal_id
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing trading signal: {e}")
            raise
        finally:
            self.db_manager.close_session(session)
    
    def get_active_signals(self, symbol: str = None, limit: int = 100) -> List[Dict]:
        """Get active trading signals"""
        session = self.db_manager.get_session()
        try:
            query = session.query(TradingSignals).filter(TradingSignals.status == 'ACTIVE')
            
            if symbol:
                query = query.filter(TradingSignals.symbol == symbol)
            
            query = query.order_by(TradingSignals.created_at.desc()).limit(limit)
            
            signals = []
            for signal in query.all():
                signal_dict = {
                    'id': str(signal.id),
                    'symbol': signal.symbol,
                    'action': signal.action,
                    'entry_price': signal.entry_price,
                    'predicted_profit_percent': signal.predicted_profit_percent,
                    'confidence': signal.confidence,
                    'target_percent': signal.target_percent,
                    'stop_loss_percent': signal.stop_loss_percent,
                    'reason_tags': signal.reason_tags,
                    'created_at': signal.created_at.isoformat(),
                    'instrument_details': signal.instrument_details
                }
                signals.append(signal_dict)
            
            return signals
            
        except Exception as e:
            logger.error(f"Error getting active signals: {e}")
            return []
        finally:
            self.db_manager.close_session(session)
    
    def cleanup_old_data(self, days_to_keep: int = 30):
        """Clean up old data to manage database size"""
        session = self.db_manager.get_session()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            # Clean old option chain data
            deleted_options = session.query(OptionChainData).filter(
                OptionChainData.timestamp < cutoff_date
            ).delete()
            
            # Clean old futures data
            deleted_futures = session.query(FuturesData).filter(
                FuturesData.timestamp < cutoff_date
            ).delete()
            
            # Clean old system metrics
            deleted_metrics = session.query(SystemMetrics).filter(
                SystemMetrics.timestamp < cutoff_date
            ).delete()
            
            session.commit()
            
            logger.info(f"Cleaned up old data: {deleted_options} options, "
                       f"{deleted_futures} futures, {deleted_metrics} metrics")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error cleaning up old data: {e}")
        finally:
            self.db_manager.close_session(session)

# Initialize database manager
db_manager = DatabaseManager()
db_ops = DatabaseOperations(db_manager)

if __name__ == "__main__":
    # Test database setup
    logging.basicConfig(level=logging.INFO)
    
    print("Creating database tables...")
    db_manager.create_tables()
    
    # Test data insertion
    test_option_data = [{
        'symbol': 'NIFTY',
        'strike_price': 22000,
        'expiry_date': '31-Oct-2024',
        'option_type': 'CE',
        'last_price': 45.2,
        'change': 2.1,
        'percent_change': 4.87,
        'volume': 1500,
        'open_interest': 25000,
        'underlying_price': 21950
    }]
    
    print("Testing data insertion...")
    db_ops.store_option_chain_data(test_option_data)
    
    print("Database setup completed successfully!")