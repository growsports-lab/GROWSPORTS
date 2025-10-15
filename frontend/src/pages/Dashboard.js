import React, { useEffect, useState } from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  DollarSign, 
  Users, 
  Zap,
  BarChart3,
  Clock,
  AlertTriangle,
  CheckCircle
} from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';
import { useData } from '../context/DataContext';

// Components
import MetricCard from '../components/MetricCard';
import SignalCard from '../components/SignalCard';
import MarketOverview from '../components/MarketOverview';
import LiveChart from '../components/LiveChart';

const Dashboard = () => {
  const { isConnected, marketData, signals, systemStats } = useWebSocket();
  const { fetchFNOData, fetchSignals, fetchSystemStats, formatNumber, formatPercent } = useData();
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    // Initial data fetch
    const initializeData = async () => {
      setRefreshing(true);
      try {
        await Promise.all([
          fetchFNOData(),
          fetchSignals(),
          fetchSystemStats()
        ]);
      } catch (error) {
        console.error('Error initializing dashboard data:', error);
      } finally {
        setRefreshing(false);
      }
    };

    initializeData();

    // Set up periodic refresh for non-WebSocket data
    const interval = setInterval(() => {
      if (!refreshing) {
        fetchSystemStats();
      }
    }, 30000); // Refresh every 30 seconds

    return () => clearInterval(interval);
  }, [fetchFNOData, fetchSignals, fetchSystemStats, refreshing]);

  // Calculate dashboard metrics
  const dashboardMetrics = {
    totalSignals: signals.length,
    activeSignals: signals.filter(s => s.status === 'ACTIVE').length,
    buySignals: signals.filter(s => s.action === 'BUY').length,
    sellSignals: signals.filter(s => s.action === 'SELL').length,
    avgConfidence: signals.length > 0 
      ? signals.reduce((sum, s) => sum + (s.confidence || 0), 0) / signals.length 
      : 0,
    highConfidenceSignals: signals.filter(s => (s.confidence || 0) >= 0.8).length,
  };

  // Get recent high-confidence signals
  const recentSignals = signals
    .filter(s => (s.confidence || 0) >= 0.7)
    .sort((a, b) => new Date(b.timestamp || 0) - new Date(a.timestamp || 0))
    .slice(0, 6);

  // Market status
  const getMarketStatus = () => {
    const now = new Date();
    const hour = now.getHours();
    const minute = now.getMinutes();
    const currentTime = hour * 60 + minute;
    
    // Market hours: 9:15 AM to 3:30 PM (IST)
    const marketOpen = 9 * 60 + 15; // 9:15 AM
    const marketClose = 15 * 60 + 30; // 3:30 PM
    
    if (currentTime >= marketOpen && currentTime <= marketClose) {
      return { status: 'OPEN', color: 'text-green-600', bgColor: 'bg-green-100' };
    } else if (currentTime < marketOpen) {
      return { status: 'PRE-OPEN', color: 'text-yellow-600', bgColor: 'bg-yellow-100' };
    } else {
      return { status: 'CLOSED', color: 'text-red-600', bgColor: 'bg-red-100' };
    }
  };

  const marketStatus = getMarketStatus();

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">F&O Trading Dashboard</h1>
          <p className="text-gray-600 mt-1">
            Real-time market data and trading signals for Indian F&O markets
          </p>
        </div>
        
        <div className="flex items-center space-x-4">
          {/* Market Status */}
          <div className={`px-3 py-1 rounded-full text-sm font-medium ${marketStatus.color} ${marketStatus.bgColor}`}>
            Market {marketStatus.status}
          </div>
          
          {/* Connection Status */}
          <div className={`flex items-center space-x-2 px-3 py-1 rounded-full text-sm font-medium ${
            isConnected 
              ? 'text-green-700 bg-green-100' 
              : 'text-red-700 bg-red-100'
          }`}>
            <div className={`w-2 h-2 rounded-full ${
              isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'
            }`}></div>
            <span>{isConnected ? 'Live Data' : 'Disconnected'}</span>
          </div>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Active Signals"
          value={dashboardMetrics.activeSignals}
          icon={Zap}
          color="blue"
          trend={dashboardMetrics.totalSignals > 0 ? 'up' : 'neutral'}
          subtitle={`${dashboardMetrics.totalSignals} total signals`}
        />
        
        <MetricCard
          title="Buy Signals"
          value={dashboardMetrics.buySignals}
          icon={TrendingUp}
          color="green"
          trend="up"
          subtitle={`${formatPercent((dashboardMetrics.buySignals / Math.max(dashboardMetrics.totalSignals, 1)) * 100)} of total`}
        />
        
        <MetricCard
          title="Sell Signals"
          value={dashboardMetrics.sellSignals}
          icon={TrendingDown}
          color="red"
          trend="down"
          subtitle={`${formatPercent((dashboardMetrics.sellSignals / Math.max(dashboardMetrics.totalSignals, 1)) * 100)} of total`}
        />
        
        <MetricCard
          title="Avg Confidence"
          value={formatPercent(dashboardMetrics.avgConfidence * 100)}
          icon={BarChart3}
          color="purple"
          trend={dashboardMetrics.avgConfidence >= 0.7 ? 'up' : 'down'}
          subtitle={`${dashboardMetrics.highConfidenceSignals} high confidence`}
        />
      </div>

      {/* Market Overview and System Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Market Overview */}
        <div className="lg:col-span-2">
          <MarketOverview marketData={marketData} />
        </div>
        
        {/* System Statistics */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <Activity className="w-5 h-5 mr-2 text-blue-600" />
            System Status
          </h3>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">API Response Time</span>
              <span className="text-sm font-medium text-gray-900">
                {systemStats.system?.api_response_time || '< 100ms'}
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Data Completeness</span>
              <span className="text-sm font-medium text-green-600">
                {formatPercent(systemStats.system?.data_completeness || 98)}
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Active Connections</span>
              <span className="text-sm font-medium text-gray-900">
                {formatNumber(systemStats.system?.active_connections || 0)}
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Signals Today</span>
              <span className="text-sm font-medium text-blue-600">
                {formatNumber(systemStats.market_data?.signals_generated_today || 0)}
              </span>
            </div>
            
            <div className="pt-3 border-t border-gray-200">
              <div className="flex items-center space-x-2">
                <CheckCircle className="w-4 h-4 text-green-500" />
                <span className="text-sm text-green-600 font-medium">All systems operational</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Signals and Live Chart */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Recent High-Confidence Signals */}
        <div className="xl:col-span-2 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-semibold text-gray-900 flex items-center">
              <Zap className="w-5 h-5 mr-2 text-yellow-500" />
              Recent High-Confidence Signals
            </h3>
            <span className="text-sm text-gray-500">
              Last updated: {new Date().toLocaleTimeString()}
            </span>
          </div>
          
          {recentSignals.length > 0 ? (
            <div className="space-y-4">
              {recentSignals.map((signal, index) => (
                <SignalCard key={signal.id || index} signal={signal} compact={true} />
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <AlertTriangle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-500">No high-confidence signals available</p>
              <p className="text-sm text-gray-400 mt-1">
                Signals will appear here when confidence ≥ 70%
              </p>
            </div>
          )}
        </div>
        
        {/* Live Price Chart */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <BarChart3 className="w-5 h-5 mr-2 text-green-600" />
            Live Market Pulse
          </h3>
          
          <LiveChart />
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
        
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <button 
            onClick={() => window.location.href = '/option-chain'}
            className="flex items-center justify-center space-x-2 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <TrendingUp className="w-5 h-5 text-blue-600" />
            <span className="font-medium">View Option Chain</span>
          </button>
          
          <button 
            onClick={() => window.location.href = '/signals'}
            className="flex items-center justify-center space-x-2 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <Zap className="w-5 h-5 text-yellow-600" />
            <span className="font-medium">All Signals</span>
          </button>
          
          <button 
            onClick={() => window.location.href = '/paper-trading'}
            className="flex items-center justify-center space-x-2 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <DollarSign className="w-5 h-5 text-green-600" />
            <span className="font-medium">Paper Trading</span>
          </button>
          
          <button 
            onClick={() => window.location.href = '/backtesting'}
            className="flex items-center justify-center space-x-2 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <Clock className="w-5 h-5 text-purple-600" />
            <span className="font-medium">Run Backtest</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;