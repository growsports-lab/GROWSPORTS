"""
Backtesting engine for F&O trading strategies
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
import json
from sqlalchemy.orm import Session

from database import get_db, BacktestResult, OptionData, FutureData, Signal
from signal_engine import SignalEngine
from feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)

@dataclass
class Trade:
    """Individual trade record"""
    symbol: str
    action: str  # BUY, SELL
    entry_time: datetime
    exit_time: Optional[datetime]
    entry_price: float
    exit_price: Optional[float]
    quantity: int
    pnl: float
    pnl_percent: float
    status: str  # OPEN, CLOSED

@dataclass
class BacktestMetrics:
    """Backtest performance metrics"""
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

class BacktestingEngine:
    """Backtesting engine for F&O strategies"""
    
    def __init__(self):
        self.signal_engine = SignalEngine()
        self.feature_engineer = FeatureEngineer()
    
    async def run_backtest(self, strategy_name: str, start_date: datetime, 
                          end_date: datetime, initial_capital: float = 100000,
                          symbols: List[str] = None) -> BacktestMetrics:
        """Run backtest for a given strategy and time period"""
        try:
            logger.info(f"Starting backtest for {strategy_name} from {start_date} to {end_date}")
            
            # Get historical data
            historical_data = await self._get_historical_data(start_date, end_date, symbols)
            
            if not historical_data:
                logger.warning("No historical data available for backtest")
                return self._get_empty_metrics()
            
            # Generate signals for historical data
            signals = await self._generate_historical_signals(historical_data)
            
            # Execute trades
            trades = await self._execute_trades(signals, historical_data, initial_capital)
            
            # Calculate metrics
            metrics = self._calculate_metrics(trades, initial_capital)
            
            # Save backtest results
            await self._save_backtest_results(strategy_name, start_date, end_date, metrics, trades)
            
            logger.info(f"Backtest completed - Total P&L: {metrics.total_pnl:.2f}, Win Rate: {metrics.win_rate:.2f}%")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error in backtest: {e}")
            return self._get_empty_metrics()
    
    async def _get_historical_data(self, start_date: datetime, end_date: datetime, 
                                  symbols: List[str] = None) -> List[Dict]:
        """Get historical F&O data for backtesting"""
        try:
            db = next(get_db())
            
            # Query option data
            option_query = db.query(OptionData).filter(
                OptionData.timestamp >= start_date,
                OptionData.timestamp <= end_date
            )
            
            if symbols:
                option_query = option_query.filter(OptionData.symbol.in_(symbols))
            
            option_data = option_query.order_by(OptionData.timestamp).all()
            
            # Query future data
            future_query = db.query(FutureData).filter(
                FutureData.timestamp >= start_date,
                FutureData.timestamp <= end_date
            )
            
            if symbols:
                future_query = future_query.filter(FutureData.symbol.in_(symbols))
            
            future_data = future_query.order_by(FutureData.timestamp).all()
            
            # Combine and format data
            historical_data = []
            
            for option in option_data:
                historical_data.append({
                    'timestamp': option.timestamp,
                    'symbol': option.symbol,
                    'type': 'OPTION',
                    'underlying': option.underlying,
                    'strike': option.strike,
                    'option_type': option.option_type,
                    'expiry': option.expiry,
                    'last_price': option.last_price,
                    'change': option.change,
                    'change_percent': option.change_percent,
                    'volume': option.volume,
                    'open_interest': option.open_interest,
                    'implied_volatility': option.implied_volatility,
                    'delta': option.delta,
                    'gamma': option.gamma,
                    'theta': option.theta,
                    'vega': option.vega
                })
            
            for future in future_data:
                historical_data.append({
                    'timestamp': future.timestamp,
                    'symbol': future.symbol,
                    'type': 'FUTURE',
                    'underlying': future.underlying,
                    'expiry': future.expiry,
                    'last_price': future.last_price,
                    'change': future.change,
                    'change_percent': future.change_percent,
                    'volume': future.volume,
                    'open_interest': future.open_interest,
                    'implied_volatility': 0,
                    'delta': 1.0,
                    'gamma': 0,
                    'theta': 0,
                    'vega': 0
                })
            
            # Sort by timestamp
            historical_data.sort(key=lambda x: x['timestamp'])
            
            logger.info(f"Retrieved {len(historical_data)} historical data points")
            return historical_data
            
        except Exception as e:
            logger.error(f"Error getting historical data: {e}")
            return []
        finally:
            db.close()
    
    async def _generate_historical_signals(self, historical_data: List[Dict]) -> List[Dict]:
        """Generate signals for historical data"""
        try:
            signals = []
            
            # Group data by timestamp
            data_by_time = {}
            for data_point in historical_data:
                timestamp = data_point['timestamp']
                if timestamp not in data_by_time:
                    data_by_time[timestamp] = {'options': [], 'futures': []}
                
                if data_point['type'] == 'OPTION':
                    data_by_time[timestamp]['options'].append(data_point)
                else:
                    data_by_time[timestamp]['futures'].append(data_point)
            
            # Generate signals for each time point
            for timestamp, data in data_by_time.items():
                try:
                    # Calculate spot prices
                    spot_prices = self._calculate_spot_prices(data['futures'])
                    
                    # Calculate features
                    features = self.feature_engineer.calculate_features(
                        data['options'], data['futures'], spot_prices
                    )
                    
                    # Generate signals for options
                    for option in data['options']:
                        symbol = option.get('symbol', '')
                        if symbol in features:
                            signal = self._generate_historical_signal(option, features[symbol], spot_prices)
                            if signal:
                                signals.append(signal)
                    
                    # Generate signals for futures
                    for future in data['futures']:
                        signal = self._generate_historical_future_signal(future, spot_prices)
                        if signal:
                            signals.append(signal)
                            
                except Exception as e:
                    logger.warning(f"Error generating signals for {timestamp}: {e}")
                    continue
            
            logger.info(f"Generated {len(signals)} historical signals")
            return signals
            
        except Exception as e:
            logger.error(f"Error generating historical signals: {e}")
            return []
    
    def _calculate_spot_prices(self, futures_data: List[Dict]) -> Dict[str, float]:
        """Calculate spot prices from futures data"""
        spot_prices = {}
        
        for future in futures_data:
            underlying = future.get('underlying', '')
            if underlying and underlying not in spot_prices:
                spot_prices[underlying] = future.get('last_price', 0)
        
        return spot_prices
    
    def _generate_historical_signal(self, option: Dict, features, spot_prices: Dict[str, float]) -> Optional[Dict]:
        """Generate signal for historical option data"""
        try:
            # Simplified signal generation for backtesting
            change_percent = option.get('change_percent', 0)
            volume = option.get('volume', 0)
            oi = option.get('open_interest', 0)
            iv = option.get('implied_volatility', 0)
            
            # Simple momentum signal
            if abs(change_percent) > 2 and volume > 1000 and oi > 10000:
                action = "BUY" if change_percent > 0 else "SELL"
                confidence = min(abs(change_percent) / 10.0, 1.0)
                
                return {
                    'timestamp': option['timestamp'],
                    'symbol': option['symbol'],
                    'action': action,
                    'entry_price': option['last_price'],
                    'predicted_profit_percent': abs(change_percent) * 0.5,
                    'confidence': confidence,
                    'target_percent': abs(change_percent) * 1.5,
                    'stop_loss_percent': abs(change_percent) * 0.5,
                    'reason_tags': ['MOMENTUM', 'VOLUME', 'OI'],
                    'risk_score': 0.5,
                    'model_version': 'backtest_v1.0',
                    'backtest_expectancy': 0.1
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating historical signal: {e}")
            return None
    
    def _generate_historical_future_signal(self, future: Dict, spot_prices: Dict[str, float]) -> Optional[Dict]:
        """Generate signal for historical future data"""
        try:
            change_percent = future.get('change_percent', 0)
            volume = future.get('volume', 0)
            
            if abs(change_percent) > 1.5 and volume > 5000:
                action = "BUY" if change_percent > 0 else "SELL"
                confidence = min(abs(change_percent) / 5.0, 1.0)
                
                return {
                    'timestamp': future['timestamp'],
                    'symbol': future['symbol'],
                    'action': action,
                    'entry_price': future['last_price'],
                    'predicted_profit_percent': abs(change_percent) * 0.3,
                    'confidence': confidence,
                    'target_percent': abs(change_percent) * 1.2,
                    'stop_loss_percent': abs(change_percent) * 0.4,
                    'reason_tags': ['FUTURE_MOMENTUM'],
                    'risk_score': 0.4,
                    'model_version': 'backtest_v1.0',
                    'backtest_expectancy': 0.08
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating historical future signal: {e}")
            return None
    
    async def _execute_trades(self, signals: List[Dict], historical_data: List[Dict], 
                            initial_capital: float) -> List[Trade]:
        """Execute trades based on signals"""
        try:
            trades = []
            open_trades = {}
            capital = initial_capital
            
            # Create price lookup for quick access
            price_lookup = {}
            for data_point in historical_data:
                key = f"{data_point['symbol']}_{data_point['timestamp']}"
                price_lookup[key] = data_point['last_price']
            
            # Process signals chronologically
            signals.sort(key=lambda x: x['timestamp'])
            
            for signal in signals:
                symbol = signal['symbol']
                timestamp = signal['timestamp']
                action = signal['action']
                entry_price = signal['entry_price']
                confidence = signal['confidence']
                
                # Skip if confidence too low
                if confidence < 0.6:
                    continue
                
                # Calculate position size (simplified)
                position_size = min(capital * 0.1 / entry_price, 100)  # Max 10% of capital per trade
                
                if position_size < 1:
                    continue
                
                if action == "BUY":
                    # Open long position
                    trade = Trade(
                        symbol=symbol,
                        action="BUY",
                        entry_time=timestamp,
                        exit_time=None,
                        entry_price=entry_price,
                        exit_price=None,
                        quantity=int(position_size),
                        pnl=0,
                        pnl_percent=0,
                        status="OPEN"
                    )
                    
                    open_trades[symbol] = trade
                    trades.append(trade)
                    capital -= entry_price * position_size
                
                elif action == "SELL" and symbol in open_trades:
                    # Close existing position
                    open_trade = open_trades[symbol]
                    exit_price = self._get_exit_price(symbol, timestamp, price_lookup)
                    
                    if exit_price:
                        pnl = (exit_price - open_trade.entry_price) * open_trade.quantity
                        pnl_percent = (exit_price - open_trade.entry_price) / open_trade.entry_price * 100
                        
                        open_trade.exit_time = timestamp
                        open_trade.exit_price = exit_price
                        open_trade.pnl = pnl
                        open_trade.pnl_percent = pnl_percent
                        open_trade.status = "CLOSED"
                        
                        capital += exit_price * open_trade.quantity
                        del open_trades[symbol]
            
            # Close remaining open trades
            for trade in open_trades.values():
                trade.status = "CLOSED"
                trade.pnl = 0  # Mark as break-even for simplicity
                trade.pnl_percent = 0
            
            logger.info(f"Executed {len(trades)} trades")
            return trades
            
        except Exception as e:
            logger.error(f"Error executing trades: {e}")
            return []
    
    def _get_exit_price(self, symbol: str, timestamp: datetime, price_lookup: Dict) -> Optional[float]:
        """Get exit price for a trade"""
        try:
            # Look for price within next few minutes
            for i in range(1, 6):  # Check next 5 time periods
                check_time = timestamp + timedelta(minutes=i)
                key = f"{symbol}_{check_time}"
                
                if key in price_lookup:
                    return price_lookup[key]
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting exit price: {e}")
            return None
    
    def _calculate_metrics(self, trades: List[Trade], initial_capital: float) -> BacktestMetrics:
        """Calculate backtest performance metrics"""
        try:
            if not trades:
                return self._get_empty_metrics()
            
            # Basic counts
            total_trades = len(trades)
            closed_trades = [t for t in trades if t.status == "CLOSED"]
            winning_trades = [t for t in closed_trades if t.pnl > 0]
            losing_trades = [t for t in closed_trades if t.pnl < 0]
            
            # Win rate
            win_rate = len(winning_trades) / len(closed_trades) * 100 if closed_trades else 0
            
            # P&L
            total_pnl = sum(t.pnl for t in closed_trades)
            total_pnl_percent = (total_pnl / initial_capital) * 100 if initial_capital > 0 else 0
            
            # Average profit/loss
            avg_profit = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
            avg_loss = np.mean([t.pnl for t in losing_trades]) if losing_trades else 0
            
            # Profit factor
            total_profit = sum(t.pnl for t in winning_trades) if winning_trades else 0
            total_loss = abs(sum(t.pnl for t in losing_trades)) if losing_trades else 1
            profit_factor = total_profit / total_loss if total_loss > 0 else 0
            
            # Consecutive wins/losses
            max_consecutive_wins = self._calculate_max_consecutive(closed_trades, True)
            max_consecutive_losses = self._calculate_max_consecutive(closed_trades, False)
            
            # Average holding period
            holding_periods = []
            for trade in closed_trades:
                if trade.exit_time and trade.entry_time:
                    duration = (trade.exit_time - trade.entry_time).total_seconds() / 3600  # hours
                    holding_periods.append(duration)
            
            avg_holding_period = np.mean(holding_periods) if holding_periods else 0
            
            # Drawdown calculation
            max_drawdown = self._calculate_max_drawdown(closed_trades, initial_capital)
            
            # Sharpe ratio (simplified)
            returns = [t.pnl_percent for t in closed_trades if t.pnl_percent != 0]
            sharpe_ratio = np.mean(returns) / np.std(returns) if len(returns) > 1 and np.std(returns) > 0 else 0
            
            return BacktestMetrics(
                total_trades=total_trades,
                winning_trades=len(winning_trades),
                losing_trades=len(losing_trades),
                win_rate=win_rate,
                total_pnl=total_pnl,
                total_pnl_percent=total_pnl_percent,
                max_drawdown=max_drawdown,
                sharpe_ratio=sharpe_ratio,
                avg_profit_per_trade=avg_profit,
                avg_loss_per_trade=avg_loss,
                profit_factor=profit_factor,
                max_consecutive_wins=max_consecutive_wins,
                max_consecutive_losses=max_consecutive_losses,
                avg_holding_period=avg_holding_period
            )
            
        except Exception as e:
            logger.error(f"Error calculating metrics: {e}")
            return self._get_empty_metrics()
    
    def _calculate_max_consecutive(self, trades: List[Trade], wins: bool) -> int:
        """Calculate maximum consecutive wins or losses"""
        try:
            max_consecutive = 0
            current_consecutive = 0
            
            for trade in trades:
                is_win = trade.pnl > 0
                
                if (wins and is_win) or (not wins and not is_win):
                    current_consecutive += 1
                    max_consecutive = max(max_consecutive, current_consecutive)
                else:
                    current_consecutive = 0
            
            return max_consecutive
            
        except Exception as e:
            logger.error(f"Error calculating consecutive wins/losses: {e}")
            return 0
    
    def _calculate_max_drawdown(self, trades: List[Trade], initial_capital: float) -> float:
        """Calculate maximum drawdown"""
        try:
            if not trades:
                return 0
            
            # Calculate cumulative P&L
            cumulative_pnl = [initial_capital]
            for trade in trades:
                cumulative_pnl.append(cumulative_pnl[-1] + trade.pnl)
            
            # Calculate drawdown
            peak = cumulative_pnl[0]
            max_drawdown = 0
            
            for value in cumulative_pnl:
                if value > peak:
                    peak = value
                drawdown = (peak - value) / peak * 100
                max_drawdown = max(max_drawdown, drawdown)
            
            return max_drawdown
            
        except Exception as e:
            logger.error(f"Error calculating max drawdown: {e}")
            return 0
    
    def _get_empty_metrics(self) -> BacktestMetrics:
        """Return empty metrics when no data available"""
        return BacktestMetrics(
            total_trades=0,
            winning_trades=0,
            losing_trades=0,
            win_rate=0,
            total_pnl=0,
            total_pnl_percent=0,
            max_drawdown=0,
            sharpe_ratio=0,
            avg_profit_per_trade=0,
            avg_loss_per_trade=0,
            profit_factor=0,
            max_consecutive_wins=0,
            max_consecutive_losses=0,
            avg_holding_period=0
        )
    
    async def _save_backtest_results(self, strategy_name: str, start_date: datetime, 
                                   end_date: datetime, metrics: BacktestMetrics, 
                                   trades: List[Trade]):
        """Save backtest results to database"""
        try:
            db = next(get_db())
            
            # Create backtest result record
            result = BacktestResult(
                strategy_name=strategy_name,
                start_date=start_date,
                end_date=end_date,
                total_trades=metrics.total_trades,
                winning_trades=metrics.winning_trades,
                losing_trades=metrics.losing_trades,
                win_rate=metrics.win_rate,
                total_pnl=metrics.total_pnl,
                total_pnl_percent=metrics.total_pnl_percent,
                max_drawdown=metrics.max_drawdown,
                sharpe_ratio=metrics.sharpe_ratio,
                avg_profit_per_trade=metrics.avg_profit_per_trade,
                avg_loss_per_trade=metrics.avg_loss_per_trade,
                profit_factor=metrics.profit_factor,
                max_consecutive_wins=metrics.max_consecutive_wins,
                max_consecutive_losses=metrics.max_consecutive_losses,
                avg_holding_period=metrics.avg_holding_period,
                results_data={
                    'trades': [
                        {
                            'symbol': t.symbol,
                            'action': t.action,
                            'entry_time': t.entry_time.isoformat(),
                            'exit_time': t.exit_time.isoformat() if t.exit_time else None,
                            'entry_price': t.entry_price,
                            'exit_price': t.exit_price,
                            'quantity': t.quantity,
                            'pnl': t.pnl,
                            'pnl_percent': t.pnl_percent,
                            'status': t.status
                        }
                        for t in trades
                    ]
                }
            )
            
            db.add(result)
            db.commit()
            
            logger.info(f"Saved backtest results for {strategy_name}")
            
        except Exception as e:
            logger.error(f"Error saving backtest results: {e}")
        finally:
            db.close()