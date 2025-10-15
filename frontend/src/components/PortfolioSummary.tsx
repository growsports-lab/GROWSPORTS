import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign, 
  Target,
  AlertCircle,
  CheckCircle,
  XCircle
} from 'lucide-react';
import { formatCurrency, formatPercent, formatNumber } from '../utils/formatters';

interface PortfolioSummaryProps {
  portfolio: any;
}

const PortfolioSummary: React.FC<PortfolioSummaryProps> = ({ portfolio }) => {
  if (!portfolio) {
    return (
      <div className="text-center py-4 text-gray-500">
        <AlertCircle className="h-8 w-8 mx-auto mb-2 text-gray-400" />
        <p>No portfolio data available</p>
      </div>
    );
  }

  const {
    total_capital = 0,
    available_capital = 0,
    total_pnl = 0,
    total_pnl_percent = 0,
    positions = [],
    total_trades = 0,
    winning_trades = 0,
    losing_trades = 0,
    win_rate = 0
  } = portfolio;

  const invested_capital = total_capital - available_capital;
  const invested_percent = total_capital > 0 ? (invested_capital / total_capital) * 100 : 0;

  const getPnLColor = (pnl: number) => {
    if (pnl > 0) return 'text-green-600';
    if (pnl < 0) return 'text-red-600';
    return 'text-gray-600';
  };

  const getPnLIcon = (pnl: number) => {
    if (pnl > 0) return <TrendingUp className="h-4 w-4 text-green-600" />;
    if (pnl < 0) return <TrendingDown className="h-4 w-4 text-red-600" />;
    return <DollarSign className="h-4 w-4 text-gray-600" />;
  };

  return (
    <div className="space-y-4">
      {/* P&L Summary */}
      <div className="bg-gray-50 rounded-lg p-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-gray-600">Total P&L</span>
          <div className="flex items-center space-x-1">
            {getPnLIcon(total_pnl)}
            <span className={`text-lg font-bold ${getPnLColor(total_pnl)}`}>
              {formatCurrency(total_pnl)}
            </span>
          </div>
        </div>
        <div className={`text-sm ${getPnLColor(total_pnl)}`}>
          {formatPercent(total_pnl_percent)} of capital
        </div>
      </div>

      {/* Capital Allocation */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Total Capital</span>
          <span className="font-medium">{formatCurrency(total_capital)}</span>
        </div>
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Available</span>
          <span className="font-medium text-green-600">{formatCurrency(available_capital)}</span>
        </div>
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Invested</span>
          <span className="font-medium text-blue-600">{formatCurrency(invested_capital)}</span>
        </div>
        
        {/* Investment Progress Bar */}
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div 
            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${invested_percent}%` }}
          ></div>
        </div>
        <div className="text-xs text-gray-500 text-center">
          {formatPercent(invested_percent)} invested
        </div>
      </div>

      {/* Trade Statistics */}
      <div className="space-y-2">
        <h4 className="text-sm font-medium text-gray-700">Trade Statistics</h4>
        <div className="grid grid-cols-2 gap-2 text-sm">
          <div className="flex items-center justify-between">
            <span className="text-gray-600">Total Trades</span>
            <span className="font-medium">{formatNumber(total_trades)}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-gray-600">Win Rate</span>
            <span className="font-medium text-green-600">{formatPercent(win_rate)}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-gray-600">Wins</span>
            <span className="font-medium text-green-600">{formatNumber(winning_trades)}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-gray-600">Losses</span>
            <span className="font-medium text-red-600">{formatNumber(losing_trades)}</span>
          </div>
        </div>
      </div>

      {/* Active Positions */}
      <div className="space-y-2">
        <h4 className="text-sm font-medium text-gray-700">Active Positions</h4>
        {positions.length > 0 ? (
          <div className="space-y-2 max-h-32 overflow-y-auto">
            {positions.slice(0, 3).map((position: any, index: number) => (
              <div key={index} className="bg-gray-50 rounded p-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium truncate">{position.symbol}</span>
                  <div className="flex items-center space-x-1">
                    {position.unrealized_pnl > 0 ? (
                      <CheckCircle className="h-3 w-3 text-green-600" />
                    ) : position.unrealized_pnl < 0 ? (
                      <XCircle className="h-3 w-3 text-red-600" />
                    ) : (
                      <Target className="h-3 w-3 text-gray-600" />
                    )}
                    <span className={getPnLColor(position.unrealized_pnl)}>
                      {formatPercent(position.unrealized_pnl_percent)}
                    </span>
                  </div>
                </div>
                <div className="text-xs text-gray-500">
                  {position.action} {formatNumber(position.quantity)} @ {formatCurrency(position.entry_price)}
                </div>
              </div>
            ))}
            {positions.length > 3 && (
              <div className="text-xs text-gray-500 text-center">
                +{positions.length - 3} more positions
              </div>
            )}
          </div>
        ) : (
          <div className="text-center py-2 text-gray-500">
            <Target className="h-6 w-6 mx-auto mb-1 text-gray-400" />
            <p className="text-xs">No active positions</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default PortfolioSummary;