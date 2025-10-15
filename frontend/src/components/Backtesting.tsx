import React, { useState } from 'react';
import { useQuery } from 'react-query';
import { 
  Play, 
  Download, 
  BarChart3, 
  TrendingUp, 
  TrendingDown,
  Target,
  AlertCircle,
  Clock,
  CheckCircle
} from 'lucide-react';
import { formatCurrency, formatPercent, formatNumber } from '../utils/formatters';

const Backtesting: React.FC = () => {
  const [backtestForm, setBacktestForm] = useState({
    strategy_name: 'Momentum Strategy',
    start_date: '2024-01-01',
    end_date: '2024-12-31',
    initial_capital: 100000,
    symbols: ['NIFTY', 'BANKNIFTY']
  });

  const [isRunning, setIsRunning] = useState(false);

  // Fetch backtest results
  const { data: backtestData, isLoading, refetch } = useQuery(
    'backtest-results',
    async () => {
      const response = await fetch('http://localhost:8000/backtest/results?limit=10');
      return response.json();
    }
  );

  const handleRunBacktest = async () => {
    setIsRunning(true);
    try {
      const response = await fetch('http://localhost:8000/backtest', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...backtestForm,
          start_date: new Date(backtestForm.start_date).toISOString(),
          end_date: new Date(backtestForm.end_date).toISOString(),
        }),
      });

      if (response.ok) {
        await refetch();
        alert('Backtest completed successfully!');
      } else {
        alert('Backtest failed. Please try again.');
      }
    } catch (error) {
      console.error('Error running backtest:', error);
      alert('Error running backtest. Please try again.');
    } finally {
      setIsRunning(false);
    }
  };

  const handleExport = (result: any) => {
    const csvContent = [
      ['Metric', 'Value'],
      ['Strategy Name', result.strategy_name],
      ['Start Date', result.start_date],
      ['End Date', result.end_date],
      ['Total Trades', result.total_trades],
      ['Winning Trades', result.winning_trades],
      ['Losing Trades', result.losing_trades],
      ['Win Rate %', result.win_rate],
      ['Total P&L', result.total_pnl],
      ['Total P&L %', result.total_pnl_percent],
      ['Max Drawdown %', result.max_drawdown],
      ['Sharpe Ratio', result.sharpe_ratio],
      ['Avg Profit per Trade', result.avg_profit_per_trade],
      ['Avg Loss per Trade', result.avg_loss_per_trade],
      ['Profit Factor', result.profit_factor],
      ['Max Consecutive Wins', result.max_consecutive_wins],
      ['Max Consecutive Losses', result.max_consecutive_losses],
      ['Avg Holding Period (hours)', result.avg_holding_period],
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `backtest_${result.strategy_name}_${new Date().toISOString().split('T')[0]}.csv`;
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

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Backtesting</h1>
          <p className="text-gray-600 mt-1">
            Test trading strategies on historical data
          </p>
        </div>
      </div>

      {/* Backtest Form */}
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Run New Backtest</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Strategy Name
            </label>
            <input
              type="text"
              value={backtestForm.strategy_name}
              onChange={(e) => setBacktestForm(prev => ({ ...prev, strategy_name: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Initial Capital
            </label>
            <input
              type="number"
              value={backtestForm.initial_capital}
              onChange={(e) => setBacktestForm(prev => ({ ...prev, initial_capital: parseFloat(e.target.value) }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Start Date
            </label>
            <input
              type="date"
              value={backtestForm.start_date}
              onChange={(e) => setBacktestForm(prev => ({ ...prev, start_date: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              End Date
            </label>
            <input
              type="date"
              value={backtestForm.end_date}
              onChange={(e) => setBacktestForm(prev => ({ ...prev, end_date: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>

        <div className="mt-4">
          <button
            onClick={handleRunBacktest}
            disabled={isRunning}
            className="btn-primary flex items-center space-x-2"
          >
            {isRunning ? (
              <>
                <div className="loading-spinner h-4 w-4"></div>
                <span>Running...</span>
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                <span>Run Backtest</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Backtest Results */}
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Backtest Results</h2>
        {backtestData?.results && backtestData.results.length > 0 ? (
          <div className="space-y-4">
            {backtestData.results.map((result: any, index: number) => (
              <div key={index} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900">
                      {result.strategy_name}
                    </h3>
                    <p className="text-sm text-gray-600">
                      {new Date(result.start_date).toLocaleDateString()} - {new Date(result.end_date).toLocaleDateString()}
                    </p>
                  </div>
                  <button
                    onClick={() => handleExport(result)}
                    className="btn-secondary flex items-center space-x-2"
                  >
                    <Download className="h-4 w-4" />
                    <span>Export</span>
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="text-center">
                    <div className="text-2xl font-bold text-gray-900">
                      {formatNumber(result.total_trades)}
                    </div>
                    <div className="text-sm text-gray-600">Total Trades</div>
                  </div>

                  <div className="text-center">
                    <div className="text-2xl font-bold text-green-600">
                      {formatPercent(result.win_rate)}
                    </div>
                    <div className="text-sm text-gray-600">Win Rate</div>
                  </div>

                  <div className="text-center">
                    <div className={`text-2xl font-bold ${
                      result.total_pnl > 0 ? 'text-green-600' : 
                      result.total_pnl < 0 ? 'text-red-600' : 'text-gray-600'
                    }`}>
                      {formatCurrency(result.total_pnl)}
                    </div>
                    <div className="text-sm text-gray-600">Total P&L</div>
                  </div>

                  <div className="text-center">
                    <div className={`text-2xl font-bold ${
                      result.total_pnl_percent > 0 ? 'text-green-600' : 
                      result.total_pnl_percent < 0 ? 'text-red-600' : 'text-gray-600'
                    }`}>
                      {formatPercent(result.total_pnl_percent)}
                    </div>
                    <div className="text-sm text-gray-600">P&L %</div>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Max Drawdown:</span>
                    <span className="font-medium text-red-600">
                      {formatPercent(result.max_drawdown)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Sharpe Ratio:</span>
                    <span className="font-medium">{result.sharpe_ratio?.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Profit Factor:</span>
                    <span className="font-medium">{result.profit_factor?.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Avg Holding:</span>
                    <span className="font-medium">{result.avg_holding_period?.toFixed(1)}h</span>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Winning Trades:</span>
                    <span className="font-medium text-green-600">{formatNumber(result.winning_trades)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Losing Trades:</span>
                    <span className="font-medium text-red-600">{formatNumber(result.losing_trades)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Avg Profit:</span>
                    <span className="font-medium text-green-600">
                      {formatCurrency(result.avg_profit_per_trade)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Avg Loss:</span>
                    <span className="font-medium text-red-600">
                      {formatCurrency(result.avg_loss_per_trade)}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500">
            <BarChart3 className="h-12 w-12 mx-auto mb-4 text-gray-400" />
            <p>No backtest results available</p>
            <p className="text-sm">Run a backtest to see results here</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Backtesting;