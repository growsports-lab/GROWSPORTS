import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  Target, 
  Shield, 
  Clock,
  AlertTriangle,
  CheckCircle
} from 'lucide-react';
import { formatCurrency, formatPercent } from '../utils/formatters';

interface SignalCardProps {
  signal: any;
  compact?: boolean;
}

const SignalCard: React.FC<SignalCardProps> = ({ signal, compact = false }) => {
  const getActionIcon = (action: string) => {
    switch (action) {
      case 'BUY':
        return <TrendingUp className="h-4 w-4 text-green-600" />;
      case 'SELL':
        return <TrendingDown className="h-4 w-4 text-red-600" />;
      default:
        return <Clock className="h-4 w-4 text-gray-600" />;
    }
  };

  const getActionClass = (action: string) => {
    switch (action) {
      case 'BUY':
        return 'signal-buy';
      case 'SELL':
        return 'signal-sell';
      default:
        return 'signal-hold';
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600';
    if (confidence >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getRiskColor = (risk: number) => {
    if (risk <= 0.3) return 'text-green-600';
    if (risk <= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  if (compact) {
    return (
      <div className="bg-gray-50 rounded-lg p-3 border border-gray-200">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2">
            {getActionIcon(signal.action)}
            <span className={`text-sm font-medium ${getActionClass(signal.action)}`}>
              {signal.action}
            </span>
          </div>
          <div className="text-right">
            <div className="text-sm font-medium text-gray-900">
              {formatCurrency(signal.entry_price)}
            </div>
            <div className={`text-xs ${getConfidenceColor(signal.confidence)}`}>
              {formatPercent(signal.confidence * 100)} confidence
            </div>
          </div>
        </div>
        
        <div className="text-sm text-gray-600 mb-2">
          {signal.instrument?.symbol || signal.symbol}
        </div>
        
        <div className="flex items-center justify-between text-xs">
          <div className="flex items-center space-x-1">
            <Target className="h-3 w-3 text-blue-600" />
            <span className="text-blue-600">
              +{formatPercent(signal.predicted_profit_percent)}
            </span>
          </div>
          <div className="flex items-center space-x-1">
            <Shield className="h-3 w-3 text-gray-600" />
            <span className={getRiskColor(signal.risk_score)}>
              Risk: {formatPercent(signal.risk_score * 100)}
            </span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center space-x-3">
          {getActionIcon(signal.action)}
          <div>
            <h3 className={`text-lg font-semibold ${getActionClass(signal.action)}`}>
              {signal.action} Signal
            </h3>
            <p className="text-sm text-gray-600">
              {signal.instrument?.symbol || signal.symbol}
            </p>
          </div>
        </div>
        
        <div className="text-right">
          <div className="text-2xl font-bold text-gray-900">
            {formatCurrency(signal.entry_price)}
          </div>
          <div className={`text-sm ${getConfidenceColor(signal.confidence)}`}>
            {formatPercent(signal.confidence * 100)} confidence
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-green-50 rounded-lg p-3">
          <div className="flex items-center space-x-2 mb-1">
            <Target className="h-4 w-4 text-green-600" />
            <span className="text-sm font-medium text-green-800">Target</span>
          </div>
          <div className="text-lg font-bold text-green-900">
            +{formatPercent(signal.predicted_profit_percent)}
          </div>
        </div>
        
        <div className="bg-red-50 rounded-lg p-3">
          <div className="flex items-center space-x-2 mb-1">
            <Shield className="h-4 w-4 text-red-600" />
            <span className="text-sm font-medium text-red-800">Stop Loss</span>
          </div>
          <div className="text-lg font-bold text-red-900">
            -{formatPercent(signal.stop_loss_percent || 5)}
          </div>
        </div>
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Risk Score</span>
          <span className={getRiskColor(signal.risk_score)}>
            {formatPercent(signal.risk_score * 100)}
          </span>
        </div>
        
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Model Version</span>
          <span className="text-gray-900">{signal.model_version || 'v1.0'}</span>
        </div>
        
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Expected Return</span>
          <span className="text-green-600 font-medium">
            {formatPercent(signal.backtest_expectancy * 100)}
          </span>
        </div>
      </div>

      {signal.reason_tags && signal.reason_tags.length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <div className="flex flex-wrap gap-2">
            {signal.reason_tags.map((tag: string, index: number) => (
              <span
                key={index}
                className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
              >
                {tag.replace(/_/g, ' ')}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4 pt-4 border-t border-gray-200">
        <div className="flex items-center justify-between text-xs text-gray-500">
          <div className="flex items-center space-x-1">
            <Clock className="h-3 w-3" />
            <span>
              {new Date(signal.timestamp).toLocaleTimeString()}
            </span>
          </div>
          <div className="flex items-center space-x-1">
            <CheckCircle className="h-3 w-3 text-green-600" />
            <span>Active</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SignalCard;