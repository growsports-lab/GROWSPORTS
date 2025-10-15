"""
Backtesting engine for F&O trading strategies.
Simulates historical trading based on generated signals and calculates performance metrics.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass, asdict
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import our modules
import sys
sys.path.append('/workspace/backend')

from core.signal_engine.signal_generator import SignalGenerator, TradingSignal, SignalAction
from core.feature_engineering.options_calculator import FeatureEngineer
from models.database import db_ops, BacktestResults

logger = logging.getLogger(__name__)

@dataclass
class Trade:
    """Individual trade record"""
    signal_id: str
    symbol: str
    action: str  # BUY, SELL
    entry_time: datetime
    entry_price: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    quantity: int = 1
    pnl: float = 0.0
    pnl_percent: float = 0.0
    status: str = "OPEN"  # OPEN, CLOSED, STOPPED
    stop_loss_price: Optional[float] = None
    target_price: Optional[float] = None
    reason: str = ""

@dataclass
class PortfolioSnapshot:
    """Portfolio state at a point in time"""
    timestamp: datetime
    cash: float
    positions_value: float
    total_value: float
    open_positions: int
    realized_pnl: float
    unrealized_pnl: float

@dataclass
class BacktestMetrics:
    """Comprehensive backtest performance metrics"""
    # Basic metrics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    
    # P&L metrics
    total_pnl: float
    total_return_percent: float
    avg_trade_pnl: float
    avg_winning_trade: float
    avg_losing_trade: float
    
    # Risk metrics
    max_drawdown: float
    max_drawdown_percent: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    
    # Additional metrics
    profit_factor: float
    expectancy: float
    avg_trade_duration_hours: float
    max_consecutive_wins: int
    max_consecutive_losses: int
    
    # Risk measures
    var_95: float  # Value at Risk (95%)
    cvar_95: float  # Conditional VaR
    max_loss: float
    
    # Time-based metrics
    monthly_returns: List[float]
    daily_returns: List[float]
    
    def to_dict(self) -> Dict:
        return asdict(self)

class BacktestEngine:
    """Main backtesting engine"""
    
    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        self.signal_generator = SignalGenerator()
        self.feature_engineer = FeatureEngineer()
        
        # Trading parameters
        self.max_position_size = 0.1  # 10% of portfolio per position
        self.transaction_cost_percent = 0.002  # 0.2% transaction cost
        self.slippage_percent = 0.001  # 0.1% slippage
        
        # Risk management
        self.max_portfolio_risk = 0.2  # 20% max portfolio risk
        self.max_open_positions = 10
        
    def prepare_historical_data(self, symbol: str, start_date: datetime, 
                              end_date: datetime) -> pd.DataFrame:
        """
        Prepare historical data for backtesting
        Note: In production, this would load from historical data sources
        """
        # Mock historical data generation for demonstration
        # In real implementation, this would load from database or files
        
        date_range = pd.date_range(start=start_date, end=end_date, freq='1min')
        
        # Generate mock option chain data
        data_points = []
        base_price = 22000
        
        for timestamp in date_range:
            # Skip weekends and market hours
            if timestamp.weekday() >= 5:  # Saturday, Sunday
                continue
            if timestamp.hour < 9 or timestamp.hour > 15:  # Market hours 9:15 to 15:30
                continue
            
            # Generate mock underlying price with some volatility
            price_change = np.random.normal(0, 0.002)  # 0.2% volatility
            current_price = base_price * (1 + price_change)
            
            # Generate mock options around current price
            strikes = np.arange(current_price - 500, current_price + 500, 50)
            
            for strike in strikes:
                for option_type in ['CE', 'PE']:
                    # Mock option pricing
                    moneyness = current_price / strike
                    time_to_expiry = 30  # 30 days
                    
                    if option_type == 'CE':
                        intrinsic = max(current_price - strike, 0)
                        time_value = max(strike * 0.02 * (time_to_expiry / 365), 5)
                    else:
                        intrinsic = max(strike - current_price, 0)
                        time_value = max(strike * 0.02 * (time_to_expiry / 365), 5)
                    
                    option_price = intrinsic + time_value + np.random.normal(0, 2)
                    option_price = max(option_price, 0.5)  # Minimum price
                    
                    # Mock volume and OI
                    volume = np.random.poisson(100) if abs(moneyness - 1) < 0.05 else np.random.poisson(20)
                    oi = np.random.poisson(1000) if abs(moneyness - 1) < 0.05 else np.random.poisson(200)
                    
                    data_point = {
                        'timestamp': timestamp,
                        'symbol': symbol,
                        'underlying_price': current_price,
                        'strike_price': strike,
                        'option_type': option_type,
                        'last_price': option_price,
                        'volume': volume,
                        'open_interest': oi,
                        'expiry_date': timestamp + timedelta(days=time_to_expiry)
                    }
                    
                    data_points.append(data_point)
        
        return pd.DataFrame(data_points)
    
    def generate_signals_for_backtest(self, historical_data: pd.DataFrame) -> List[TradingSignal]:
        """Generate trading signals from historical data"""
        signals = []
        
        # Group by timestamp to process each time point
        for timestamp, group in historical_data.groupby('timestamp'):
            try:
                underlying_price = group['underlying_price'].iloc[0]
                
                # Process each option
                for _, row in group.iterrows():
                    # Engineer features
                    option_dict = {
                        'strike_price': row['strike_price'],
                        'option_type': row['option_type'],
                        'last_price': row['last_price'],
                        'expiry_date': row['expiry_date'].strftime('%d-%b-%Y'),
                        'volume': row['volume'],
                        'open_interest': row['open_interest']
                    }
                    
                    features = self.feature_engineer.engineer_features(option_dict, underlying_price)
                    
                    # Mock price history (in real implementation, this would be actual history)
                    price_history = [row['last_price']] * 5
                    
                    # Generate signal
                    instrument_info = {
                        'symbol': f"{row['symbol']}{row['expiry_date'].strftime('%y%m%d')}{int(row['strike_price'])}{row['option_type']}",
                        'type': 'OPTION',
                        'underlying': row['symbol'],
                        'expiry': row['expiry_date'].strftime('%Y-%m-%d'),
                        'strike': row['strike_price'],
                        'option_type': row['option_type']
                    }
                    
                    signal = self.signal_generator.generate_signal(
                        features, price_history, underlying_price, 0, instrument_info
                    )
                    
                    if signal:
                        # Override timestamp with historical timestamp
                        signal.timestamp = timestamp.isoformat()
                        signals.append(signal)
                        
            except Exception as e:
                logger.error(f"Error generating signal for timestamp {timestamp}: {e}")
                continue
        
        logger.info(f"Generated {len(signals)} signals for backtest")
        return signals
    
    def simulate_trading(self, signals: List[TradingSignal], 
                        historical_data: pd.DataFrame) -> Tuple[List[Trade], List[PortfolioSnapshot]]:
        """Simulate trading based on signals"""
        
        # Initialize portfolio
        cash = self.initial_capital
        open_trades = {}  # signal_id -> Trade
        closed_trades = []
        portfolio_history = []
        
        # Create price lookup for efficient access
        price_data = {}
        for _, row in historical_data.iterrows():
            key = (row['timestamp'], row['symbol'], row['strike_price'], row['option_type'])
            price_data[key] = row['last_price']
        
        # Sort signals by timestamp
        signals.sort(key=lambda x: x.timestamp)
        
        # Process each signal
        for signal in signals:
            try:
                signal_time = datetime.fromisoformat(signal.timestamp)
                
                # Check if we should open a new position
                if signal.action in [SignalAction.BUY, SignalAction.SELL]:
                    # Risk management checks
                    if len(open_trades) >= self.max_open_positions:
                        continue
                    
                    position_size = min(
                        cash * self.max_position_size,
                        cash * signal.confidence * 0.2  # Size based on confidence
                    )
                    
                    if position_size < signal.entry_price * 100:  # Minimum position size
                        continue
                    
                    # Calculate quantity
                    quantity = int(position_size / signal.entry_price)
                    if quantity <= 0:
                        continue
                    
                    # Apply transaction costs
                    transaction_cost = signal.entry_price * quantity * self.transaction_cost_percent
                    slippage_cost = signal.entry_price * quantity * self.slippage_percent
                    
                    total_cost = (signal.entry_price * quantity) + transaction_cost + slippage_cost
                    
                    if total_cost > cash:
                        continue  # Insufficient funds
                    
                    # Create trade
                    trade = Trade(
                        signal_id=f"signal_{len(closed_trades) + len(open_trades)}",
                        symbol=signal.instrument['symbol'],
                        action=signal.action.value,
                        entry_time=signal_time,
                        entry_price=signal.entry_price,
                        quantity=quantity,
                        target_price=signal.entry_price * (1 + signal.target_percent / 100),
                        stop_loss_price=signal.entry_price * (1 - signal.stop_loss_percent / 100)
                    )
                    
                    # Update cash
                    cash -= total_cost
                    open_trades[trade.signal_id] = trade
                
                # Check for position exits
                trades_to_close = []
                
                for trade_id, trade in open_trades.items():
                    # Get current price
                    instrument = None
                    for s in signals:
                        if s.instrument['symbol'] == trade.symbol:
                            instrument = s.instrument
                            break
                    
                    if not instrument:
                        continue
                    
                    price_key = (
                        signal_time,
                        instrument['underlying'],
                        instrument['strike'],
                        instrument['option_type']
                    )
                    
                    current_price = price_data.get(price_key)
                    if current_price is None:
                        continue
                    
                    # Check exit conditions
                    should_exit = False
                    exit_reason = ""
                    
                    # Target hit
                    if current_price >= trade.target_price:
                        should_exit = True
                        exit_reason = "TARGET_HIT"
                    
                    # Stop loss hit
                    elif current_price <= trade.stop_loss_price:
                        should_exit = True
                        exit_reason = "STOP_LOSS"
                    
                    # Time-based exit (e.g., end of day)
                    elif (signal_time - trade.entry_time).total_seconds() > 3600 * 6:  # 6 hours
                        should_exit = True
                        exit_reason = "TIME_EXIT"
                    
                    if should_exit:
                        # Close position
                        trade.exit_time = signal_time
                        trade.exit_price = current_price
                        trade.status = "CLOSED"
                        trade.reason = exit_reason
                        
                        # Calculate P&L
                        if trade.action == "BUY":
                            trade.pnl = (current_price - trade.entry_price) * trade.quantity
                        else:
                            trade.pnl = (trade.entry_price - current_price) * trade.quantity
                        
                        # Apply exit transaction costs
                        exit_cost = current_price * trade.quantity * self.transaction_cost_percent
                        trade.pnl -= exit_cost
                        
                        trade.pnl_percent = (trade.pnl / (trade.entry_price * trade.quantity)) * 100
                        
                        # Update cash
                        cash += (current_price * trade.quantity) - exit_cost
                        
                        trades_to_close.append(trade_id)
                        closed_trades.append(trade)
                
                # Remove closed trades
                for trade_id in trades_to_close:
                    del open_trades[trade_id]
                
                # Record portfolio snapshot
                positions_value = sum(
                    price_data.get((signal_time, 
                                  next((s.instrument['underlying'] for s in signals 
                                       if s.instrument['symbol'] == trade.symbol), ''),
                                  next((s.instrument['strike'] for s in signals 
                                       if s.instrument['symbol'] == trade.symbol), 0),
                                  next((s.instrument['option_type'] for s in signals 
                                       if s.instrument['symbol'] == trade.symbol), '')), 
                                 trade.entry_price) * trade.quantity
                    for trade in open_trades.values()
                )
                
                total_value = cash + positions_value
                realized_pnl = sum(trade.pnl for trade in closed_trades)
                unrealized_pnl = positions_value - sum(
                    trade.entry_price * trade.quantity for trade in open_trades.values()
                )
                
                snapshot = PortfolioSnapshot(
                    timestamp=signal_time,
                    cash=cash,
                    positions_value=positions_value,
                    total_value=total_value,
                    open_positions=len(open_trades),
                    realized_pnl=realized_pnl,
                    unrealized_pnl=unrealized_pnl
                )
                
                portfolio_history.append(snapshot)
                
            except Exception as e:
                logger.error(f"Error processing signal {signal.timestamp}: {e}")
                continue
        
        # Close any remaining open positions at the end
        for trade in open_trades.values():
            trade.exit_time = datetime.fromisoformat(signals[-1].timestamp) if signals else datetime.now()
            trade.exit_price = trade.entry_price  # Assume exit at entry price
            trade.status = "CLOSED"
            trade.reason = "END_OF_BACKTEST"
            trade.pnl = 0  # No profit/loss
            trade.pnl_percent = 0
            closed_trades.append(trade)
        
        return closed_trades, portfolio_history
    
    def calculate_metrics(self, trades: List[Trade], 
                         portfolio_history: List[PortfolioSnapshot]) -> BacktestMetrics:
        """Calculate comprehensive backtest metrics"""
        
        if not trades:
            return BacktestMetrics(
                total_trades=0, winning_trades=0, losing_trades=0, win_rate=0.0,
                total_pnl=0.0, total_return_percent=0.0, avg_trade_pnl=0.0,
                avg_winning_trade=0.0, avg_losing_trade=0.0,
                max_drawdown=0.0, max_drawdown_percent=0.0,
                sharpe_ratio=0.0, sortino_ratio=0.0, calmar_ratio=0.0,
                profit_factor=0.0, expectancy=0.0, avg_trade_duration_hours=0.0,
                max_consecutive_wins=0, max_consecutive_losses=0,
                var_95=0.0, cvar_95=0.0, max_loss=0.0,
                monthly_returns=[], daily_returns=[]
            )
        
        # Basic metrics
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t.pnl > 0])
        losing_trades = len([t for t in trades if t.pnl < 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L metrics
        total_pnl = sum(trade.pnl for trade in trades)
        total_return_percent = (total_pnl / self.initial_capital) * 100
        avg_trade_pnl = total_pnl / total_trades
        
        winning_pnls = [t.pnl for t in trades if t.pnl > 0]
        losing_pnls = [t.pnl for t in trades if t.pnl < 0]
        
        avg_winning_trade = np.mean(winning_pnls) if winning_pnls else 0
        avg_losing_trade = np.mean(losing_pnls) if losing_pnls else 0
        
        # Risk metrics
        portfolio_values = [snapshot.total_value for snapshot in portfolio_history]
        
        if len(portfolio_values) > 1:
            # Calculate drawdowns
            peak = portfolio_values[0]
            max_drawdown = 0
            max_drawdown_percent = 0
            
            for value in portfolio_values:
                if value > peak:
                    peak = value
                
                drawdown = peak - value
                drawdown_percent = (drawdown / peak) * 100 if peak > 0 else 0
                
                max_drawdown = max(max_drawdown, drawdown)
                max_drawdown_percent = max(max_drawdown_percent, drawdown_percent)
            
            # Calculate returns for Sharpe ratio
            returns = np.diff(portfolio_values) / portfolio_values[:-1]
            daily_returns = list(returns)
            
            if len(returns) > 1:
                sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0
                
                # Sortino ratio (downside deviation)
                downside_returns = returns[returns < 0]
                sortino_ratio = (np.mean(returns) / np.std(downside_returns) * np.sqrt(252) 
                               if len(downside_returns) > 0 and np.std(downside_returns) > 0 else 0)
            else:
                sharpe_ratio = 0
                sortino_ratio = 0
        else:
            max_drawdown = 0
            max_drawdown_percent = 0
            sharpe_ratio = 0
            sortino_ratio = 0
            daily_returns = []
        
        # Calmar ratio
        calmar_ratio = (total_return_percent / max_drawdown_percent 
                       if max_drawdown_percent > 0 else 0)
        
        # Profit factor
        gross_profit = sum(winning_pnls) if winning_pnls else 0
        gross_loss = abs(sum(losing_pnls)) if losing_pnls else 1
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # Expectancy
        expectancy = (win_rate * avg_winning_trade) + ((1 - win_rate) * avg_losing_trade)
        
        # Trade duration
        durations = []
        for trade in trades:
            if trade.exit_time and trade.entry_time:
                duration = (trade.exit_time - trade.entry_time).total_seconds() / 3600
                durations.append(duration)
        
        avg_trade_duration_hours = np.mean(durations) if durations else 0
        
        # Consecutive wins/losses
        consecutive_wins = 0
        consecutive_losses = 0
        max_consecutive_wins = 0
        max_consecutive_losses = 0
        
        for trade in trades:
            if trade.pnl > 0:
                consecutive_wins += 1
                consecutive_losses = 0
                max_consecutive_wins = max(max_consecutive_wins, consecutive_wins)
            elif trade.pnl < 0:
                consecutive_losses += 1
                consecutive_wins = 0
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
        
        # Risk measures
        trade_pnls = [trade.pnl for trade in trades]
        if trade_pnls:
            var_95 = np.percentile(trade_pnls, 5)  # 5th percentile
            cvar_95 = np.mean([pnl for pnl in trade_pnls if pnl <= var_95])
            max_loss = min(trade_pnls)
        else:
            var_95 = 0
            cvar_95 = 0
            max_loss = 0
        
        # Monthly returns (simplified)
        monthly_returns = []
        if portfolio_history:
            # Group by month and calculate returns
            monthly_values = {}
            for snapshot in portfolio_history:
                month_key = snapshot.timestamp.strftime('%Y-%m')
                if month_key not in monthly_values:
                    monthly_values[month_key] = []
                monthly_values[month_key].append(snapshot.total_value)
            
            prev_month_end = self.initial_capital
            for month in sorted(monthly_values.keys()):
                month_end = monthly_values[month][-1]
                monthly_return = ((month_end - prev_month_end) / prev_month_end) * 100
                monthly_returns.append(monthly_return)
                prev_month_end = month_end
        
        return BacktestMetrics(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            total_pnl=total_pnl,
            total_return_percent=total_return_percent,
            avg_trade_pnl=avg_trade_pnl,
            avg_winning_trade=avg_winning_trade,
            avg_losing_trade=avg_losing_trade,
            max_drawdown=max_drawdown,
            max_drawdown_percent=max_drawdown_percent,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            profit_factor=profit_factor,
            expectancy=expectancy,
            avg_trade_duration_hours=avg_trade_duration_hours,
            max_consecutive_wins=max_consecutive_wins,
            max_consecutive_losses=max_consecutive_losses,
            var_95=var_95,
            cvar_95=cvar_95,
            max_loss=max_loss,
            monthly_returns=monthly_returns,
            daily_returns=daily_returns
        )
    
    async def run_backtest(self, strategy_name: str, symbols: List[str],
                          start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Run complete backtest"""
        
        logger.info(f"Starting backtest: {strategy_name} from {start_date} to {end_date}")
        
        try:
            all_trades = []
            all_portfolio_history = []
            
            # Run backtest for each symbol
            for symbol in symbols:
                logger.info(f"Processing symbol: {symbol}")
                
                # Prepare historical data
                historical_data = self.prepare_historical_data(symbol, start_date, end_date)
                
                if historical_data.empty:
                    logger.warning(f"No historical data for {symbol}")
                    continue
                
                # Generate signals
                signals = self.generate_signals_for_backtest(historical_data)
                
                if not signals:
                    logger.warning(f"No signals generated for {symbol}")
                    continue
                
                # Simulate trading
                trades, portfolio_history = self.simulate_trading(signals, historical_data)
                
                all_trades.extend(trades)
                all_portfolio_history.extend(portfolio_history)
            
            # Calculate metrics
            metrics = self.calculate_metrics(all_trades, all_portfolio_history)
            
            # Prepare results
            results = {
                "strategy_name": strategy_name,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "symbols": symbols,
                "initial_capital": self.initial_capital,
                "metrics": metrics.to_dict(),
                "trades": [asdict(trade) for trade in all_trades[-100:]],  # Last 100 trades
                "portfolio_history": [asdict(snapshot) for snapshot in all_portfolio_history[-1000:]]  # Last 1000 snapshots
            }
            
            logger.info(f"Backtest completed: {metrics.total_trades} trades, "
                       f"{metrics.total_return_percent:.2f}% return")
            
            return results
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            raise

if __name__ == "__main__":
    # Test backtest engine
    logging.basicConfig(level=logging.INFO)
    
    async def test_backtest():
        engine = BacktestEngine(initial_capital=100000)
        
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 7)  # Short test period
        
        results = await engine.run_backtest(
            strategy_name="Test Strategy",
            symbols=["NIFTY"],
            start_date=start_date,
            end_date=end_date
        )
        
        print("=== Backtest Results ===")
        print(f"Strategy: {results['strategy_name']}")
        print(f"Period: {results['start_date']} to {results['end_date']}")
        print(f"Total Trades: {results['metrics']['total_trades']}")
        print(f"Win Rate: {results['metrics']['win_rate']:.2%}")
        print(f"Total Return: {results['metrics']['total_return_percent']:.2f}%")
        print(f"Sharpe Ratio: {results['metrics']['sharpe_ratio']:.2f}")
        print(f"Max Drawdown: {results['metrics']['max_drawdown_percent']:.2f}%")
    
    asyncio.run(test_backtest())