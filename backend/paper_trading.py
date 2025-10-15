"""
Paper trading simulation system
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from sqlalchemy.orm import Session
import json

from database import get_db, Trade, Signal
from data_fetcher import NSEDataFetcher

logger = logging.getLogger(__name__)

@dataclass
class Position:
    """Current position in paper trading"""
    symbol: str
    action: str  # BUY, SELL
    quantity: int
    entry_price: float
    entry_time: datetime
    current_price: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None

@dataclass
class Portfolio:
    """Paper trading portfolio"""
    total_capital: float
    available_capital: float
    total_pnl: float
    total_pnl_percent: float
    positions: List[Position]
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float

class PaperTradingEngine:
    """Paper trading simulation engine"""
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.nse_fetcher = NSEDataFetcher()
        self.positions = {}
        self.trade_history = []
        self.current_capital = initial_capital
        self.max_position_size = 0.1  # Max 10% of capital per position
        self.stop_loss_percent = 0.05  # 5% stop loss
        self.target_percent = 0.15  # 15% target profit
        
    async def process_signal(self, signal: Dict) -> Optional[Dict]:
        """Process a trading signal and execute paper trade"""
        try:
            symbol = signal.get('symbol', '')
            action = signal.get('action', '')
            entry_price = signal.get('entry_price', 0)
            confidence = signal.get('confidence', 0)
            
            if not symbol or not action or entry_price <= 0:
                return None
            
            # Skip if confidence too low
            if confidence < 0.6:
                return None
            
            # Check if we already have a position in this symbol
            if symbol in self.positions:
                return await self._handle_existing_position(symbol, action, entry_price)
            
            # Calculate position size
            position_size = self._calculate_position_size(entry_price, confidence)
            
            if position_size < 1:
                return None
            
            # Execute new position
            return await self._open_position(symbol, action, entry_price, position_size, signal)
            
        except Exception as e:
            logger.error(f"Error processing signal: {e}")
            return None
    
    async def _handle_existing_position(self, symbol: str, action: str, entry_price: float) -> Optional[Dict]:
        """Handle signal for existing position"""
        try:
            position = self.positions[symbol]
            
            # If same action, skip
            if position.action == action:
                return None
            
            # Close existing position
            return await self._close_position(symbol, entry_price, "SIGNAL_CLOSE")
            
        except Exception as e:
            logger.error(f"Error handling existing position: {e}")
            return None
    
    async def _open_position(self, symbol: str, action: str, entry_price: float, 
                           quantity: int, signal: Dict) -> Dict:
        """Open a new position"""
        try:
            # Check if we have enough capital
            required_capital = entry_price * quantity
            
            if required_capital > self.current_capital:
                logger.warning(f"Insufficient capital for {symbol}")
                return None
            
            # Create position
            position = Position(
                symbol=symbol,
                action=action,
                quantity=quantity,
                entry_price=entry_price,
                entry_time=datetime.now(),
                current_price=entry_price,
                unrealized_pnl=0,
                unrealized_pnl_percent=0,
                stop_loss=self._calculate_stop_loss(entry_price, action),
                target_price=self._calculate_target_price(entry_price, action)
            )
            
            # Update capital
            self.current_capital -= required_capital
            
            # Store position
            self.positions[symbol] = position
            
            # Create trade record
            trade = Trade(
                signal_id=signal.get('id', ''),
                symbol=symbol,
                action=action,
                quantity=quantity,
                entry_price=entry_price,
                stop_loss=position.stop_loss,
                target_price=position.target_price,
                status="OPEN"
            )
            
            # Save to database
            await self._save_trade(trade)
            
            logger.info(f"Opened {action} position in {symbol}: {quantity} @ {entry_price}")
            
            return {
                'action': 'OPENED',
                'symbol': symbol,
                'action_type': action,
                'quantity': quantity,
                'entry_price': entry_price,
                'stop_loss': position.stop_loss,
                'target_price': position.target_price,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error opening position: {e}")
            return None
    
    async def _close_position(self, symbol: str, exit_price: float, reason: str) -> Dict:
        """Close an existing position"""
        try:
            if symbol not in self.positions:
                return None
            
            position = self.positions[symbol]
            
            # Calculate P&L
            if position.action == "BUY":
                pnl = (exit_price - position.entry_price) * position.quantity
            else:  # SELL
                pnl = (position.entry_price - exit_price) * position.quantity
            
            pnl_percent = (pnl / (position.entry_price * position.quantity)) * 100
            
            # Update capital
            self.current_capital += exit_price * position.quantity
            
            # Create trade record
            trade = Trade(
                signal_id="",
                symbol=symbol,
                action="CLOSE",
                quantity=position.quantity,
                entry_price=position.entry_price,
                exit_price=exit_price,
                exit_timestamp=datetime.now(),
                pnl=pnl,
                pnl_percent=pnl_percent,
                status="CLOSED"
            )
            
            # Save to database
            await self._save_trade(trade)
            
            # Add to trade history
            self.trade_history.append({
                'symbol': symbol,
                'action': position.action,
                'quantity': position.quantity,
                'entry_price': position.entry_price,
                'exit_price': exit_price,
                'entry_time': position.entry_time.isoformat(),
                'exit_time': datetime.now().isoformat(),
                'pnl': pnl,
                'pnl_percent': pnl_percent,
                'reason': reason
            })
            
            # Remove position
            del self.positions[symbol]
            
            logger.info(f"Closed {position.action} position in {symbol}: P&L = {pnl:.2f} ({pnl_percent:.2f}%)")
            
            return {
                'action': 'CLOSED',
                'symbol': symbol,
                'exit_price': exit_price,
                'pnl': pnl,
                'pnl_percent': pnl_percent,
                'reason': reason,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return None
    
    def _calculate_position_size(self, entry_price: float, confidence: float) -> int:
        """Calculate position size based on capital and confidence"""
        try:
            # Base position size as percentage of available capital
            base_size_percent = self.max_position_size * confidence
            
            # Calculate quantity
            max_quantity = int((self.current_capital * base_size_percent) / entry_price)
            
            # Ensure minimum quantity
            return max(1, min(max_quantity, 100))  # Cap at 100 units
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 1
    
    def _calculate_stop_loss(self, entry_price: float, action: str) -> float:
        """Calculate stop loss price"""
        try:
            if action == "BUY":
                return entry_price * (1 - self.stop_loss_percent)
            else:  # SELL
                return entry_price * (1 + self.stop_loss_percent)
        except Exception as e:
            logger.error(f"Error calculating stop loss: {e}")
            return entry_price
    
    def _calculate_target_price(self, entry_price: float, action: str) -> float:
        """Calculate target price"""
        try:
            if action == "BUY":
                return entry_price * (1 + self.target_percent)
            else:  # SELL
                return entry_price * (1 - self.target_percent)
        except Exception as e:
            logger.error(f"Error calculating target price: {e}")
            return entry_price
    
    async def update_positions(self):
        """Update current prices and check stop loss/target"""
        try:
            # Get current market data
            fno_data = await self.nse_fetcher.get_all_fno_data()
            all_options = fno_data.get('options', [])
            all_futures = fno_data.get('futures', [])
            
            # Create price lookup
            price_lookup = {}
            for option in all_options:
                price_lookup[option.get('symbol', '')] = option.get('last_price', 0)
            for future in all_futures:
                price_lookup[future.get('symbol', '')] = future.get('last_price', 0)
            
            # Update positions
            positions_to_close = []
            
            for symbol, position in self.positions.items():
                current_price = price_lookup.get(symbol, position.current_price)
                
                # Update position
                position.current_price = current_price
                
                if position.action == "BUY":
                    position.unrealized_pnl = (current_price - position.entry_price) * position.quantity
                else:  # SELL
                    position.unrealized_pnl = (position.entry_price - current_price) * position.quantity
                
                position.unrealized_pnl_percent = (position.unrealized_pnl / (position.entry_price * position.quantity)) * 100
                
                # Check stop loss
                if position.stop_loss and self._should_trigger_stop_loss(position, current_price):
                    positions_to_close.append((symbol, current_price, "STOP_LOSS"))
                
                # Check target
                elif position.target_price and self._should_trigger_target(position, current_price):
                    positions_to_close.append((symbol, current_price, "TARGET_HIT"))
            
            # Close positions that hit stop loss or target
            for symbol, price, reason in positions_to_close:
                await self._close_position(symbol, price, reason)
            
        except Exception as e:
            logger.error(f"Error updating positions: {e}")
    
    def _should_trigger_stop_loss(self, position: Position, current_price: float) -> bool:
        """Check if stop loss should trigger"""
        try:
            if position.action == "BUY":
                return current_price <= position.stop_loss
            else:  # SELL
                return current_price >= position.stop_loss
        except Exception as e:
            logger.error(f"Error checking stop loss: {e}")
            return False
    
    def _should_trigger_target(self, position: Position, current_price: float) -> bool:
        """Check if target should trigger"""
        try:
            if position.action == "BUY":
                return current_price >= position.target_price
            else:  # SELL
                return current_price <= position.target_price
        except Exception as e:
            logger.error(f"Error checking target: {e}")
            return False
    
    async def _save_trade(self, trade: Trade):
        """Save trade to database"""
        try:
            db = next(get_db())
            db.add(trade)
            db.commit()
        except Exception as e:
            logger.error(f"Error saving trade: {e}")
        finally:
            db.close()
    
    def get_portfolio_summary(self) -> Portfolio:
        """Get current portfolio summary"""
        try:
            # Calculate total P&L
            total_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
            
            # Add realized P&L from closed trades
            realized_pnl = sum(trade.get('pnl', 0) for trade in self.trade_history)
            total_pnl += realized_pnl
            
            # Calculate total P&L percentage
            total_pnl_percent = (total_pnl / self.initial_capital) * 100
            
            # Calculate trade statistics
            total_trades = len(self.trade_history)
            winning_trades = len([t for t in self.trade_history if t.get('pnl', 0) > 0])
            losing_trades = len([t for t in self.trade_history if t.get('pnl', 0) < 0])
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            
            return Portfolio(
                total_capital=self.initial_capital,
                available_capital=self.current_capital,
                total_pnl=total_pnl,
                total_pnl_percent=total_pnl_percent,
                positions=list(self.positions.values()),
                total_trades=total_trades,
                winning_trades=winning_trades,
                losing_trades=losing_trades,
                win_rate=win_rate
            )
            
        except Exception as e:
            logger.error(f"Error getting portfolio summary: {e}")
            return Portfolio(
                total_capital=self.initial_capital,
                available_capital=self.current_capital,
                total_pnl=0,
                total_pnl_percent=0,
                positions=[],
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0
            )
    
    def get_trade_history(self, limit: int = 100) -> List[Dict]:
        """Get trade history"""
        try:
            return self.trade_history[-limit:] if self.trade_history else []
        except Exception as e:
            logger.error(f"Error getting trade history: {e}")
            return []
    
    def get_positions(self) -> List[Dict]:
        """Get current positions"""
        try:
            return [
                {
                    'symbol': pos.symbol,
                    'action': pos.action,
                    'quantity': pos.quantity,
                    'entry_price': pos.entry_price,
                    'current_price': pos.current_price,
                    'unrealized_pnl': pos.unrealized_pnl,
                    'unrealized_pnl_percent': pos.unrealized_pnl_percent,
                    'stop_loss': pos.stop_loss,
                    'target_price': pos.target_price,
                    'entry_time': pos.entry_time.isoformat()
                }
                for pos in self.positions.values()
            ]
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    async def reset_portfolio(self):
        """Reset portfolio to initial state"""
        try:
            self.positions.clear()
            self.trade_history.clear()
            self.current_capital = self.initial_capital
            logger.info("Portfolio reset to initial state")
        except Exception as e:
            logger.error(f"Error resetting portfolio: {e}")