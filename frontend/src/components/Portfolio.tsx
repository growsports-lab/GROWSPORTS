import React, { useState, useEffect } from 'react';
import { useQuery } from 'react-query';
import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign, 
  Target,
  AlertCircle,
  RefreshCw,
  Download,
  BarChart3,
  PieChart
} from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';
import { formatCurrency, formatPercent, formatNumber } from '../utils/formatters';

const Portfolio: React.FC = () => {
  const { portfolio: livePortfolio } = useWebSocket();
  const [viewMode, setViewMode] = useState<'summary' | 'positions' | 'trades'>('summary');

  // Fetch portfolio data
  const { data: portfolioData, isLoading, refetch } = useQuery(
    'portfolio',
    async () => {
      const response = await fetch('http://localhost:8000/portfolio');
      return response.json();
    },
    {
      refetchInterval: 5000,
    }
  );

  // Fetch trades data
  const { data: tradesData } = useQuery(
    'trades',
    async () => {
      const response = await fetch('http://localhost:8000/trades?limit=100');
      return response.json();
    },
    {
      refetchInterval: 10000,
    }
  );

  const portfolio = livePortfolio || portfolioData?.portfolio;
  const trades = tradesData?.trades || [];

  const handleExport = () => {
    if (!portfolio) return;

    const csvContent = [
      ['Metric', 'Value'],
      ['Total Capital', portfolio.total_capital],
      ['Available Capital', portfolio.available_capital],
      ['Total P&L', portfolio.total_pnl],
      ['Total P&L %', portfolio.total_pnl_percent],
      ['Total Trades', portfolio.total_trades],
      ['Winning Trades', portfolio.winning_trades],
      ['Losing Trades', portfolio.losing_trades],
      ['Win Rate %', portfolio.win_rate],
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `portfolio_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="loading-spinner"></div>
      </div>
    );
  }

  if (!portfolio) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="h-12 w-12 mx-auto mb-4 text-gray-400" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">No portfolio data</h3>
        <p className="text-gray-500">Portfolio data is not available at the moment</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Portfolio</h1>
          <p className="text-gray-600 mt-1">
            Paper trading portfolio and performance metrics
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={() => refetch()}
            className="btn-secondary flex items-center space-x-2"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleExport}
            className="btn-primary flex items-center space-x-2"
          >
            <Download className="h-4 w-4" />
            <span>Export</span>
          </button>
        </div>
      </div>

      {/* View Mode Tabs */}
      <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg w-fit">
        <button
          onClick={() => setViewMode('summary')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            viewMode === 'summary'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          }`}
        >
          <BarChart3 className="h-4 w-4 inline mr-2" />
          Summary
        </button>
        <button
          onClick={() => setViewMode('positions')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            viewMode === 'positions'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          }`}
        >
          <Target className="h-4 w-4 inline mr-2" />
          Positions
        </button>
        <button
          onClick={() => setViewMode('trades')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            viewMode === 'trades'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          }`}
        >
          <PieChart className="h-4 w-4 inline mr-2" />
          Trade History
        </button>
      </div>

      {/* Summary View */}
      {viewMode === 'summary' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* P&L Overview */}
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">P&L Overview</h2>
            <div className="space-y-4">
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-600">Total P&L</span>
                  <div className="flex items-center space-x-1">
                    {portfolio.total_pnl > 0 ? (
                      <TrendingUp className="h-4 w-4 text-green-600" />
                    ) : portfolio.total_pnl < 0 ? (
                      <TrendingDown className="h-4 w-4 text-red-600" />
                    ) : (
                      <DollarSign className="h-4 w-4 text-gray-600" />
                    )}
                    <span className={`text-2xl font-bold ${
                      portfolio.total_pnl > 0 ? 'text-green-600' : 
                      portfolio.total_pnl < 0 ? 'text-red-600' : 'text-gray-600'
                    }`}>
                      {formatCurrency(portfolio.total_pnl)}
                    </span>
                  </div>
                </div>
                <div className={`text-sm ${
                  portfolio.total_pnl > 0 ? 'text-green-600' : 
                  portfolio.total_pnl < 0 ? 'text-red-600' : 'text-gray-600'
                }`}>
                  {formatPercent(portfolio.total_pnl_percent)} of capital
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="text-center">
                  <div className="text-2xl font-bold text-gray-900">
                    {formatCurrency(portfolio.total_capital)}
                  </div>
                  <div className="text-sm text-gray-600">Total Capital</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-green-600">
                    {formatCurrency(portfolio.available_capital)}
                  </div>
                  <div className="text-sm text-gray-600">Available</div>
                </div>
              </div>
            </div>
          </div>

          {/* Trade Statistics */}
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Trade Statistics</h2>
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="text-center">
                  <div className="text-2xl font-bold text-gray-900">
                    {formatNumber(portfolio.total_trades)}
                  </div>
                  <div className="text-sm text-gray-600">Total Trades</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-green-600">
                    {formatPercent(portfolio.win_rate)}
                  </div>
                  <div className="text-sm text-gray-600">Win Rate</div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="text-center">
                  <div className="text-xl font-bold text-green-600">
                    {formatNumber(portfolio.winning_trades)}
                  </div>
                  <div className="text-sm text-gray-600">Wins</div>
                </div>
                <div className="text-center">
                  <div className="text-xl font-bold text-red-600">
                    {formatNumber(portfolio.losing_trades)}
                  </div>
                  <div className="text-sm text-gray-600">Losses</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Positions View */}
      {viewMode === 'positions' && (
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Active Positions</h2>
          {portfolio.positions && portfolio.positions.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="table-header">Symbol</th>
                    <th className="table-header">Action</th>
                    <th className="table-header">Quantity</th>
                    <th className="table-header">Entry Price</th>
                    <th className="table-header">Current Price</th>
                    <th className="table-header">P&L</th>
                    <th className="table-header">P&L %</th>
                    <th className="table-header">Stop Loss</th>
                    <th className="table-header">Target</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {portfolio.positions.map((position: any, index: number) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="table-cell font-medium">{position.symbol}</td>
                      <td className="table-cell">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                          position.action === 'BUY' 
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-800'
                        }`}>
                          {position.action}
                        </span>
                      </td>
                      <td className="table-cell">{formatNumber(position.quantity)}</td>
                      <td className="table-cell">{formatCurrency(position.entry_price)}</td>
                      <td className="table-cell">{formatCurrency(position.current_price)}</td>
                      <td className={`table-cell font-medium ${
                        position.unrealized_pnl > 0 ? 'text-green-600' : 
                        position.unrealized_pnl < 0 ? 'text-red-600' : 'text-gray-600'
                      }`}>
                        {formatCurrency(position.unrealized_pnl)}
                      </td>
                      <td className={`table-cell font-medium ${
                        position.unrealized_pnl_percent > 0 ? 'text-green-600' : 
                        position.unrealized_pnl_percent < 0 ? 'text-red-600' : 'text-gray-600'
                      }`}>
                        {formatPercent(position.unrealized_pnl_percent)}
                      </td>
                      <td className="table-cell">{formatCurrency(position.stop_loss)}</td>
                      <td className="table-cell">{formatCurrency(position.target_price)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <Target className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No active positions</p>
            </div>
          )}
        </div>
      )}

      {/* Trades View */}
      {viewMode === 'trades' && (
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Trade History</h2>
          {trades.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="table-header">Symbol</th>
                    <th className="table-header">Action</th>
                    <th className="table-header">Quantity</th>
                    <th className="table-header">Entry Price</th>
                    <th className="table-header">Exit Price</th>
                    <th className="table-header">P&L</th>
                    <th className="table-header">P&L %</th>
                    <th className="table-header">Status</th>
                    <th className="table-header">Date</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {trades.map((trade: any, index: number) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="table-cell font-medium">{trade.symbol}</td>
                      <td className="table-cell">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                          trade.action === 'BUY' 
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-800'
                        }`}>
                          {trade.action}
                        </span>
                      </td>
                      <td className="table-cell">{formatNumber(trade.quantity)}</td>
                      <td className="table-cell">{formatCurrency(trade.entry_price)}</td>
                      <td className="table-cell">
                        {trade.exit_price ? formatCurrency(trade.exit_price) : '-'}
                      </td>
                      <td className={`table-cell font-medium ${
                        trade.pnl > 0 ? 'text-green-600' : 
                        trade.pnl < 0 ? 'text-red-600' : 'text-gray-600'
                      }`}>
                        {trade.pnl ? formatCurrency(trade.pnl) : '-'}
                      </td>
                      <td className={`table-cell font-medium ${
                        trade.pnl_percent > 0 ? 'text-green-600' : 
                        trade.pnl_percent < 0 ? 'text-red-600' : 'text-gray-600'
                      }`}>
                        {trade.pnl_percent ? formatPercent(trade.pnl_percent) : '-'}
                      </td>
                      <td className="table-cell">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                          trade.status === 'CLOSED' 
                            ? 'bg-green-100 text-green-800'
                            : 'bg-yellow-100 text-yellow-800'
                        }`}>
                          {trade.status}
                        </span>
                      </td>
                      <td className="table-cell text-sm text-gray-500">
                        {new Date(trade.timestamp).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <PieChart className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No trades found</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Portfolio;