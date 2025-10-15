import React, { useState, useEffect } from 'react';
import { useQuery } from 'react-query';
import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign, 
  Activity,
  AlertCircle,
  CheckCircle,
  Clock
} from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';
import FNOGrid from './FNOGrid';
import SignalCard from './SignalCard';
import PortfolioSummary from './PortfolioSummary';
import { formatCurrency, formatPercent, formatNumber } from '../utils/formatters';

const Dashboard: React.FC = () => {
  const { marketData, signals, portfolio } = useWebSocket();
  const [stats, setStats] = useState({
    totalOptions: 0,
    totalFutures: 0,
    activeSignals: 0,
    totalVolume: 0,
  });

  // Fetch initial data
  const { data: initialData, isLoading } = useQuery(
    'market-data',
    async () => {
      const response = await fetch('http://localhost:8000/market/fno');
      return response.json();
    },
    {
      refetchInterval: 5000,
    }
  );

  useEffect(() => {
    if (marketData || initialData?.data) {
      const data = marketData || initialData?.data;
      setStats({
        totalOptions: data?.options?.length || 0,
        totalFutures: data?.futures?.length || 0,
        activeSignals: signals?.length || 0,
        totalVolume: data?.options?.reduce((sum: number, opt: any) => sum + (opt.volume || 0), 0) || 0,
      });
    }
  }, [marketData, initialData, signals]);

  const topSignals = signals?.slice(0, 5) || [];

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
          <h1 className="text-3xl font-bold text-gray-900">F&O Trading Dashboard</h1>
          <p className="text-gray-600 mt-1">
            Real-time Indian Futures & Options trading signals
          </p>
        </div>
        <div className="text-right">
          <div className="text-sm text-gray-500">Last Updated</div>
          <div className="text-lg font-semibold text-gray-900">
            {new Date().toLocaleTimeString()}
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 rounded-lg">
              <Activity className="h-6 w-6 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total Options</p>
              <p className="text-2xl font-bold text-gray-900">{stats.totalOptions}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-green-100 rounded-lg">
              <TrendingUp className="h-6 w-6 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total Futures</p>
              <p className="text-2xl font-bold text-gray-900">{stats.totalFutures}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-yellow-100 rounded-lg">
              <AlertCircle className="h-6 w-6 text-yellow-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Active Signals</p>
              <p className="text-2xl font-bold text-gray-900">{stats.activeSignals}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="p-2 bg-purple-100 rounded-lg">
              <DollarSign className="h-6 w-6 text-purple-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total Volume</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatNumber(stats.totalVolume)}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* F&O Data Grid */}
        <div className="lg:col-span-2">
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-900">Live F&O Data</h2>
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full pulse-live"></div>
                <span className="text-sm text-gray-600">Live</span>
              </div>
            </div>
            <FNOGrid data={marketData || initialData?.data} />
          </div>
        </div>

        {/* Signals and Portfolio */}
        <div className="space-y-6">
          {/* Top Signals */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-900">Top Signals</h2>
              <CheckCircle className="h-5 w-5 text-green-600" />
            </div>
            <div className="space-y-3">
              {topSignals.length > 0 ? (
                topSignals.map((signal, index) => (
                  <SignalCard key={index} signal={signal} compact />
                ))
              ) : (
                <div className="text-center py-4 text-gray-500">
                  <Clock className="h-8 w-8 mx-auto mb-2 text-gray-400" />
                  <p>No active signals</p>
                </div>
              )}
            </div>
          </div>

          {/* Portfolio Summary */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-900">Portfolio</h2>
              <TrendingUp className="h-5 w-5 text-blue-600" />
            </div>
            <PortfolioSummary portfolio={portfolio} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;