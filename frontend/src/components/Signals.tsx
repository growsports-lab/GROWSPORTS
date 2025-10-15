import React, { useState, useEffect } from 'react';
import { useQuery } from 'react-query';
import { 
  Filter, 
  Search, 
  Download, 
  RefreshCw,
  AlertCircle,
  TrendingUp,
  TrendingDown,
  Clock
} from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';
import SignalCard from './SignalCard';
import { formatCurrency, formatPercent } from '../utils/formatters';

const Signals: React.FC = () => {
  const { signals: liveSignals } = useWebSocket();
  const [filters, setFilters] = useState({
    action: '',
    confidence: 0,
    search: ''
  });

  // Fetch historical signals
  const { data: historicalData, isLoading, refetch } = useQuery(
    'signals-history',
    async () => {
      const response = await fetch('http://localhost:8000/signals/history?limit=100');
      return response.json();
    },
    {
      refetchInterval: 10000,
    }
  );

  const allSignals = liveSignals || historicalData?.signals || [];
  
  const filteredSignals = allSignals.filter((signal: any) => {
    if (filters.action && signal.action !== filters.action) return false;
    if (filters.confidence > 0 && signal.confidence < filters.confidence) return false;
    if (filters.search && !signal.instrument?.symbol?.toLowerCase().includes(filters.search.toLowerCase())) return false;
    return true;
  });

  const signalStats = {
    total: allSignals.length,
    buy: allSignals.filter((s: any) => s.action === 'BUY').length,
    sell: allSignals.filter((s: any) => s.action === 'SELL').length,
    hold: allSignals.filter((s: any) => s.action === 'HOLD').length,
    highConfidence: allSignals.filter((s: any) => s.confidence >= 0.8).length,
  };

  const handleExport = () => {
    const csvContent = [
      ['Timestamp', 'Symbol', 'Action', 'Entry Price', 'Predicted Profit %', 'Confidence', 'Risk Score'],
      ...filteredSignals.map((signal: any) => [
        new Date(signal.timestamp).toISOString(),
        signal.instrument?.symbol || signal.symbol,
        signal.action,
        signal.entry_price,
        signal.predicted_profit_percent,
        signal.confidence,
        signal.risk_score
      ])
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `signals_${new Date().toISOString().split('T')[0]}.csv`;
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
          <h1 className="text-3xl font-bold text-gray-900">Trading Signals</h1>
          <p className="text-gray-600 mt-1">
            Real-time buy/sell signals with profit predictions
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
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 rounded-lg">
              <AlertCircle className="h-6 w-6 text-blue-600" />
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-600">Total Signals</p>
              <p className="text-2xl font-bold text-gray-900">{signalStats.total}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-green-100 rounded-lg">
              <TrendingUp className="h-6 w-6 text-green-600" />
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-600">Buy Signals</p>
              <p className="text-2xl font-bold text-gray-900">{signalStats.buy}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-red-100 rounded-lg">
              <TrendingDown className="h-6 w-6 text-red-600" />
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-600">Sell Signals</p>
              <p className="text-2xl font-bold text-gray-900">{signalStats.sell}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-yellow-100 rounded-lg">
              <Clock className="h-6 w-6 text-yellow-600" />
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-600">Hold Signals</p>
              <p className="text-2xl font-bold text-gray-900">{signalStats.hold}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-purple-100 rounded-lg">
              <AlertCircle className="h-6 w-6 text-purple-600" />
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-600">High Confidence</p>
              <p className="text-2xl font-bold text-gray-900">{signalStats.highConfidence}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex-1 min-w-64">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search symbols..."
                value={filters.search}
                onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>

          <select
            value={filters.action}
            onChange={(e) => setFilters(prev => ({ ...prev, action: e.target.value }))}
            className="px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="">All Actions</option>
            <option value="BUY">Buy</option>
            <option value="SELL">Sell</option>
            <option value="HOLD">Hold</option>
          </select>

          <select
            value={filters.confidence}
            onChange={(e) => setFilters(prev => ({ ...prev, confidence: parseFloat(e.target.value) }))}
            className="px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="0">All Confidence Levels</option>
            <option value="0.6">60%+ Confidence</option>
            <option value="0.7">70%+ Confidence</option>
            <option value="0.8">80%+ Confidence</option>
            <option value="0.9">90%+ Confidence</option>
          </select>

          <button
            onClick={() => setFilters({ action: '', confidence: 0, search: '' })}
            className="btn-secondary flex items-center space-x-2"
          >
            <Filter className="h-4 w-4" />
            <span>Clear Filters</span>
          </button>
        </div>
      </div>

      {/* Signals Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        {filteredSignals.length > 0 ? (
          filteredSignals.map((signal: any, index: number) => (
            <SignalCard key={index} signal={signal} />
          ))
        ) : (
          <div className="col-span-full text-center py-12">
            <AlertCircle className="h-12 w-12 mx-auto mb-4 text-gray-400" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No signals found</h3>
            <p className="text-gray-500">
              {filters.action || filters.confidence > 0 || filters.search
                ? 'Try adjusting your filters'
                : 'No signals available at the moment'
              }
            </p>
          </div>
        )}
      </div>

      {/* Pagination */}
      {filteredSignals.length > 0 && (
        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-700">
            Showing {filteredSignals.length} of {allSignals.length} signals
          </div>
          <div className="text-sm text-gray-500">
            Last updated: {new Date().toLocaleTimeString()}
          </div>
        </div>
      )}
    </div>
  );
};

export default Signals;