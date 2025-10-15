import React from 'react';
import { TrendingUp, TrendingDown, Clock, Target, Shield } from 'lucide-react';

const SignalCard = ({ signal, compact = false }) => {
  const getActionColor = (action) => {
    switch (action?.toUpperCase()) {
      case 'BUY':
        return 'text-green-700 bg-green-100 border-green-200';
      case 'SELL':
        return 'text-red-700 bg-red-100 border-red-200';
      case 'HOLD':
        return 'text-yellow-700 bg-yellow-100 border-yellow-200';
      default:
        return 'text-gray-700 bg-gray-100 border-gray-200';
    }
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.9) return 'text-green-700 bg-green-50';
    if (confidence >= 0.8) return 'text-green-600 bg-green-50';
    if (confidence >= 0.7) return 'text-yellow-600 bg-yellow-50';
    if (confidence >= 0.6) return 'text-orange-600 bg-orange-50';
    return 'text-red-600 bg-red-50';
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-IN', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const ActionIcon = signal.action === 'BUY' ? TrendingUp : TrendingDown;

  if (compact) {
    return (
      <div className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2">
            <span className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium border ${getActionColor(signal.action)}`}>
              <ActionIcon className="w-3 h-3 mr-1" />
              {signal.action}
            </span>
            <span className="font-medium text-gray-900">
              {signal.instrument?.symbol || 'Unknown'}
            </span>
          </div>
          <span className="text-xs text-gray-500">
            {formatTime(signal.timestamp)}
          </span>
        </div>
        
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center space-x-4">
            <span className="text-gray-600">
              ₹{signal.entry_price?.toFixed(2)}
            </span>
            <span className={`px-2 py-1 rounded text-xs ${getConfidenceColor(signal.confidence)}`}>
              {((signal.confidence || 0) * 100).toFixed(0)}% confidence
            </span>
          </div>
          <span className="font-medium text-green-600">
            +{signal.predicted_profit_percent?.toFixed(1)}%
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-6 hover:shadow-lg transition-shadow">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-3">
          <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium border ${getActionColor(signal.action)}`}>
            <ActionIcon className="w-4 h-4 mr-1" />
            {signal.action}
          </span>
          <div>
            <h3 className="font-semibold text-gray-900">
              {signal.instrument?.symbol || 'Unknown Symbol'}
            </h3>
            <p className="text-sm text-gray-500">
              {signal.instrument?.strike} {signal.instrument?.option_type} • 
              Exp: {signal.instrument?.expiry ? new Date(signal.instrument.expiry).toLocaleDateString() : 'N/A'}
            </p>
          </div>
        </div>
        
        <div className="text-right">
          <p className="text-sm text-gray-500">Generated</p>
          <p className="text-sm font-medium text-gray-900">
            {formatTime(signal.timestamp)}
          </p>
        </div>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
        <div className="text-center">
          <p className="text-xs text-gray-500 mb-1">Entry Price</p>
          <p className="text-lg font-semibold text-gray-900">
            ₹{signal.entry_price?.toFixed(2)}
          </p>
        </div>
        
        <div className="text-center">
          <p className="text-xs text-gray-500 mb-1">Predicted Profit</p>
          <p className="text-lg font-semibold text-green-600">
            +{signal.predicted_profit_percent?.toFixed(1)}%
          </p>
        </div>
        
        <div className="text-center">
          <p className="text-xs text-gray-500 mb-1">Confidence</p>
          <p className={`text-lg font-semibold ${getConfidenceColor(signal.confidence).split(' ')[0]}`}>
            {((signal.confidence || 0) * 100).toFixed(0)}%
          </p>
        </div>
        
        <div className="text-center">
          <p className="text-xs text-gray-500 mb-1">Risk Score</p>
          <p className={`text-lg font-semibold ${
            (signal.risk_score || 0) <= 0.3 ? 'text-green-600' :
            (signal.risk_score || 0) <= 0.6 ? 'text-yellow-600' : 'text-red-600'
          }`}>
            {((signal.risk_score || 0) * 100).toFixed(0)}%
          </p>
        </div>
      </div>

      {/* Risk Management */}
      <div className="flex items-center justify-between mb-4 p-3 bg-gray-50 rounded-lg">
        <div className="flex items-center space-x-1 text-sm">
          <Target className="w-4 h-4 text-green-600" />
          <span className="text-gray-600">Target:</span>
          <span className="font-medium text-green-600">
            +{signal.target_percent?.toFixed(1)}%
          </span>
        </div>
        
        <div className="flex items-center space-x-1 text-sm">
          <Shield className="w-4 h-4 text-red-600" />
          <span className="text-gray-600">Stop Loss:</span>
          <span className="font-medium text-red-600">
            -{signal.stop_loss_percent?.toFixed(1)}%
          </span>
        </div>
        
        <div className="flex items-center space-x-1 text-sm">
          <Clock className="w-4 h-4 text-blue-600" />
          <span className="text-gray-600">Horizon:</span>
          <span className="font-medium text-blue-600">
            {signal.time_horizon_minutes || 60}m
          </span>
        </div>
      </div>

      {/* Reason Tags */}
      {signal.reason_tags && signal.reason_tags.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {signal.reason_tags.map((tag, index) => (
            <span
              key={index}
              className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-blue-100 text-blue-800"
            >
              {tag.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      )}
    </div>
  );
};

export default SignalCard;