"""
Paper trading simulation engine for F&O signals.
Allows virtual trading with real-time market data without actual money.
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging
import json
import uuid

# Import our modules
import sys
sys.path.append('/workspace/backend')

from core.signal_engine.signal_generator import TradingSignal, SignalAction
from models.database import db_ops, PaperTrades
from services.cache_service import fno_cache

logger = logging.getLogger(__name__)

@dataclass
class PaperPosition:
    """Paper trading position"""
    id: str
    signal_id: str
    symbol: str
    strike_price: float
    option_type: str
    action: str  # BUY, SELL
    quantity: int
    entry_price: float
    entry_time: datetime
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_pnl_percent: float = 0.0
    status: str = "OPEN"  # OPEN, CLOSED
    
    # Exit details
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    realized_pnl: Optional[float] = None
    realized_pnl_percent: Optional[float] = None
    
    # Risk management
    stop_loss_price: Optional[float] = None
    target_price: Optional[float] = None
    
    def update_current_price(self, new_price: float):
        """Update current price and calculate unrealized P&L"""
        self.current_price = new_price
        
        if self.action == "BUY":
            self.unrealized_pnl = (new_price - self.entry_price) * self.quantity
        else:  # SELL
            self.unrealized_pnl = (self.entry_price - new_price) * self.quantity
        
        if self.entry_price > 0:
            self.unrealized_pnl_percent = (self.unrealized_pnl / (self.entry_price * self.quantity)) * 100
    
    def close_position(self, exit_price: float, exit_time: datetime):
        """Close the position"""
        self.exit_price = exit_price
        self.exit_time = exit_time
        self.status = "CLOSED"
        
        if self.action == "BUY":
            self.realized_pnl = (exit_price - self.entry_price) * self.quantity
        else:  # SELL
            self.realized_pnl = (self.entry_price - exit_price) * self.quantity
        
        if self.entry_price > 0:
            self.realized_pnl_percent = (self.realized_pnl / (self.entry_price * self.quantity)) * 100
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class PaperPortfolio:
    """Paper trading portfolio"""
    id: str
    initial_capital: float
    current_cash: float
    total_value: float
    positions: List[PaperPosition]
    closed_positions: List[PaperPosition]
    
    # Performance metrics
    total_pnl: float = 0.0
    total_pnl_percent: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    
    # Statistics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    max_drawdown_percent: float = 0.0
    
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    
    def calculate_metrics(self):
        """Calculate portfolio metrics"""
        # Calculate unrealized P&L from open positions
        self.unrealized_pnl = sum(pos.unrealized_pnl for pos in self.positions)
        
        # Calculate realized P&L from closed positions
        self.realized_pnl = sum(pos.realized_pnl or 0 for pos in self.closed_positions)
        
        # Total P&L
        self.total_pnl = self.realized_pnl + self.unrealized_pnl
        self.total_pnl_percent = (self.total_pnl / self.initial_capital) * 100
        
        # Portfolio value
        positions_value = sum(pos.current_price * pos.quantity for pos in self.positions)
        self.total_value = self.current_cash + positions_value
        
        # Trade statistics
        self.total_trades = len(self.closed_positions)
        self.winning_trades = len([pos for pos in self.closed_positions if (pos.realized_pnl or 0) > 0])
        self.losing_trades = len([pos for pos in self.closed_positions if (pos.realized_pnl or 0) < 0])
        self.win_rate = self.winning_trades / self.total_trades if self.total_trades > 0 else 0.0
        
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "initial_capital": self.initial_capital,
            "current_cash": self.current_cash,
            "total_value": self.total_value,
            "total_pnl": self.total_pnl,
            "total_pnl_percent": self.total_pnl_percent,
            "unrealized_pnl": self.unrealized_pnl,
            "realized_pnl": self.realized_pnl,
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": self.win_rate,
            "max_drawdown": self.max_drawdown,
            "max_drawdown_percent": self.max_drawdown_percent,
            "open_positions": len(self.positions),
            "closed_positions": len(self.closed_positions),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class PaperTradingEngine:
    """Paper trading simulation engine"""
    
    def __init__(self, initial_capital: float = 100000.0):
        self.portfolios: Dict[str, PaperPortfolio] = {}
        self.default_initial_capital = initial_capital
        
        # Trading parameters
        self.transaction_cost_percent = 0.002  # 0.2% transaction cost
        self.slippage_percent = 0.001  # 0.1% slippage
        self.max_position_size_percent = 10.0  # 10% of portfolio per position
        
        # Risk management
        self.auto_stop_loss = True
        self.auto_target = True
        self.max_open_positions = 20
        
        # Price update tracking
        self.last_price_update = {}
        
    def create_portfolio(self, portfolio_id: str = None, initial_capital: float = None) -> str:
        """Create a new paper trading portfolio"""
        if portfolio_id is None:
            portfolio_id = str(uuid.uuid4())
        
        if initial_capital is None:
            initial_capital = self.default_initial_capital
        
        portfolio = PaperPortfolio(
            id=portfolio_id,
            initial_capital=initial_capital,
            current_cash=initial_capital,
            total_value=initial_capital,
            positions=[],
            closed_positions=[]
        )
        
        self.portfolios[portfolio_id] = portfolio
        logger.info(f"Created paper trading portfolio {portfolio_id} with ₹{initial_capital}")
        
        return portfolio_id
    
    def get_portfolio(self, portfolio_id: str) -> Optional[PaperPortfolio]:
        """Get portfolio by ID"""
        return self.portfolios.get(portfolio_id)
    
    def execute_signal(self, portfolio_id: str, signal: TradingSignal, quantity: int = 1) -> Dict[str, Any]:
        """Execute a trading signal in paper portfolio"""
        portfolio = self.get_portfolio(portfolio_id)
        if not portfolio:
            return {"success": False, "error": "Portfolio not found"}
        
        try:
            # Validate signal action
            if signal.action not in [SignalAction.BUY, SignalAction.SELL]:
                return {"success": False, "error": "Invalid signal action"}
            
            # Check position limits
            if len(portfolio.positions) >= self.max_open_positions:
                return {"success": False, "error": "Maximum open positions reached"}
            
            # Calculate position size
            position_value = signal.entry_price * quantity
            max_position_value = portfolio.total_value * (self.max_position_size_percent / 100)
            
            if position_value > max_position_value:
                # Adjust quantity to fit position size limit
                quantity = int(max_position_value / signal.entry_price)
                position_value = signal.entry_price * quantity
            
            if quantity <= 0:
                return {"success": False, "error": "Insufficient funds for minimum quantity"}
            
            # Calculate costs
            transaction_cost = position_value * self.transaction_cost_percent
            slippage_cost = position_value * self.slippage_percent
            total_cost = position_value + transaction_cost + slippage_cost
            
            # Check available cash
            if total_cost > portfolio.current_cash:
                return {"success": False, "error": "Insufficient cash"}
            
            # Create position
            position = PaperPosition(
                id=str(uuid.uuid4()),
                signal_id=signal.timestamp,  # Use timestamp as signal ID for now
                symbol=signal.instrument.get('symbol', ''),
                strike_price=signal.instrument.get('strike', 0),
                option_type=signal.instrument.get('option_type', ''),
                action=signal.action.value,
                quantity=quantity,
                entry_price=signal.entry_price,
                entry_time=datetime.now(),
                current_price=signal.entry_price,
                stop_loss_price=signal.entry_price * (1 - signal.stop_loss_percent / 100),
                target_price=signal.entry_price * (1 + signal.target_percent / 100)
            )
            
            # Update portfolio
            portfolio.current_cash -= total_cost
            portfolio.positions.append(position)
            portfolio.calculate_metrics()
            
            # Store in database
            try:
                trade_record = {
                    'signal_id': position.signal_id,
                    'symbol': position.symbol,
                    'action': position.action,
                    'quantity': position.quantity,
                    'entry_price': position.entry_price,
                    'portfolio_value_before': portfolio.total_value + total_cost
                }
                # db_ops.store_paper_trade(trade_record)  # Implement this in db_ops
            except Exception as e:
                logger.error(f"Error storing paper trade: {e}")
            
            logger.info(f"Executed paper trade: {signal.action.value} {quantity} {position.symbol} at ₹{signal.entry_price}")
            
            return {
                "success": True,
                "position_id": position.id,
                "symbol": position.symbol,
                "action": position.action,
                "quantity": quantity,
                "entry_price": signal.entry_price,
                "total_cost": total_cost,
                "remaining_cash": portfolio.current_cash
            }
            
        except Exception as e:
            logger.error(f"Error executing paper trade: {e}")
            return {"success": False, "error": str(e)}
    
    def close_position(self, portfolio_id: str, position_id: str, exit_price: float = None) -> Dict[str, Any]:
        """Close a specific position"""
        portfolio = self.get_portfolio(portfolio_id)
        if not portfolio:
            return {"success": False, "error": "Portfolio not found"}
        
        # Find position
        position = None
        for pos in portfolio.positions:
            if pos.id == position_id:
                position = pos
                break
        
        if not position:
            return {"success": False, "error": "Position not found"}
        
        try:
            # Use current price if exit price not provided
            if exit_price is None:
                exit_price = position.current_price
            
            # Calculate exit costs
            exit_value = exit_price * position.quantity
            transaction_cost = exit_value * self.transaction_cost_percent
            net_proceeds = exit_value - transaction_cost
            
            # Close position
            position.close_position(exit_price, datetime.now())
            
            # Update portfolio
            portfolio.current_cash += net_proceeds
            portfolio.positions.remove(position)
            portfolio.closed_positions.append(position)
            portfolio.calculate_metrics()
            
            logger.info(f"Closed paper position: {position.symbol} P&L: ₹{position.realized_pnl:.2f}")
            
            return {
                "success": True,
                "position_id": position_id,
                "exit_price": exit_price,
                "realized_pnl": position.realized_pnl,
                "realized_pnl_percent": position.realized_pnl_percent,
                "net_proceeds": net_proceeds
            }
            
        except Exception as e:
            logger.error(f"Error closing paper position: {e}")
            return {"success": False, "error": str(e)}
    
    def update_position_prices(self, portfolio_id: str, price_updates: Dict[str, float]):
        """Update current prices for positions"""
        portfolio = self.get_portfolio(portfolio_id)
        if not portfolio:
            return
        
        positions_to_close = []
        
        for position in portfolio.positions:
            # Create price key for lookup
            price_key = f"{position.symbol}_{position.strike_price}_{position.option_type}"
            
            if price_key in price_updates:
                new_price = price_updates[price_key]
                position.update_current_price(new_price)
                
                # Check auto-exit conditions
                if self.auto_stop_loss and position.stop_loss_price and new_price <= position.stop_loss_price:
                    positions_to_close.append((position.id, new_price, "STOP_LOSS"))
                
                elif self.auto_target and position.target_price and new_price >= position.target_price:
                    positions_to_close.append((position.id, new_price, "TARGET"))
        
        # Close positions that hit stop loss or target
        for position_id, exit_price, reason in positions_to_close:
            result = self.close_position(portfolio_id, position_id, exit_price)
            if result["success"]:
                logger.info(f"Auto-closed position {position_id} due to {reason}")
        
        # Recalculate portfolio metrics
        portfolio.calculate_metrics()
    
    async def start_price_monitoring(self, portfolio_id: str, symbols: List[str]):
        """Start monitoring prices for portfolio positions"""
        logger.info(f"Starting price monitoring for portfolio {portfolio_id}")
        
        while True:
            try:
                portfolio = self.get_portfolio(portfolio_id)
                if not portfolio or not portfolio.positions:
                    await asyncio.sleep(5)
                    continue
                
                # Get current prices from cache
                price_updates = {}
                
                for symbol in symbols:
                    cached_chain = fno_cache.get_option_chain(symbol)
                    if cached_chain and 'parsed_options' in cached_chain:
                        for option in cached_chain['parsed_options']:
                            price_key = f"{symbol}_{option.strike_price}_{option.option_type}"
                            price_updates[price_key] = option.last_price
                
                # Update position prices
                if price_updates:
                    self.update_position_prices(portfolio_id, price_updates)
                
                await asyncio.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in price monitoring: {e}")
                await asyncio.sleep(5)
    
    def get_portfolio_summary(self, portfolio_id: str) -> Optional[Dict]:
        """Get portfolio summary"""
        portfolio = self.get_portfolio(portfolio_id)
        if not portfolio:
            return None
        
        portfolio.calculate_metrics()
        
        return {
            "portfolio": portfolio.to_dict(),
            "open_positions": [pos.to_dict() for pos in portfolio.positions],
            "recent_trades": [pos.to_dict() for pos in portfolio.closed_positions[-10:]],  # Last 10 trades
            "performance": {
                "daily_pnl": portfolio.total_pnl,  # Simplified
                "best_trade": max([pos.realized_pnl or 0 for pos in portfolio.closed_positions], default=0),
                "worst_trade": min([pos.realized_pnl or 0 for pos in portfolio.closed_positions], default=0),
                "avg_trade_duration": self._calculate_avg_trade_duration(portfolio.closed_positions)
            }
        }
    
    def _calculate_avg_trade_duration(self, closed_positions: List[PaperPosition]) -> float:
        """Calculate average trade duration in hours"""
        if not closed_positions:
            return 0.0
        
        durations = []
        for pos in closed_positions:
            if pos.exit_time and pos.entry_time:
                duration = (pos.exit_time - pos.entry_time).total_seconds() / 3600
                durations.append(duration)
        
        return sum(durations) / len(durations) if durations else 0.0
    
    def reset_portfolio(self, portfolio_id: str) -> bool:
        """Reset portfolio to initial state"""
        portfolio = self.get_portfolio(portfolio_id)
        if not portfolio:
            return False
        
        # Close all positions at current price
        for position in portfolio.positions[:]:  # Create copy to avoid modification during iteration
            self.close_position(portfolio_id, position.id)
        
        # Reset to initial capital
        portfolio.current_cash = portfolio.initial_capital
        portfolio.total_value = portfolio.initial_capital
        portfolio.positions = []
        portfolio.closed_positions = []
        portfolio.calculate_metrics()
        
        logger.info(f"Reset portfolio {portfolio_id} to initial state")
        return True

# Global paper trading engine instance
paper_trader = PaperTradingEngine()

if __name__ == "__main__":
    # Test paper trading engine
    logging.basicConfig(level=logging.INFO)
    
    # Create test portfolio
    portfolio_id = paper_trader.create_portfolio(initial_capital=50000)
    
    # Create mock signal
    from core.signal_engine.signal_generator import TradingSignal, SignalAction
    
    test_signal = TradingSignal(
        timestamp=datetime.now().isoformat(),
        instrument={
            'symbol': 'NIFTY25OCT22000CE',
            'type': 'OPTION',
            'underlying': 'NIFTY',
            'expiry': '2025-10-31',
            'strike': 22000,
            'option_type': 'CE'
        },
        action=SignalAction.BUY,
        entry_price=45.2,
        predicted_profit_percent=8.5,
        confidence=0.75,
        target_percent=10.0,
        stop_loss_percent=5.0,
        reason_tags=[],
        model_version="v1.0.0",
        risk_score=0.6,
        backtest_expectancy=0.08
    )
    
    # Execute trade
    result = paper_trader.execute_signal(portfolio_id, test_signal, quantity=10)
    print("Trade execution result:", result)
    
    # Get portfolio summary
    summary = paper_trader.get_portfolio_summary(portfolio_id)
    print("Portfolio summary:", json.dumps(summary, indent=2, default=str))
    
    # Simulate price update
    price_updates = {"NIFTY_22000_CE": 48.5}  # Price increased
    paper_trader.update_position_prices(portfolio_id, price_updates)
    
    # Get updated summary
    summary = paper_trader.get_portfolio_summary(portfolio_id)
    print("Updated portfolio summary:", json.dumps(summary, indent=2, default=str))