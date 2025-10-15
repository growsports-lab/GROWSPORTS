import React from 'react';
import { TrendingUp, TrendingDown, BarChart3 } from 'lucide-react';

const MarketOverview = ({ marketData }) => {
  const symbols = ['NIFTY', 'BANKNIFTY', 'FINNIFTY'];
  
  const getChangeColor = (change) => {
    if (change > 0) return 'text-green-600';
    if (change < 0) return 'text-red-600';
    return 'text-gray-600';
  };

  const getChangeIcon = (change) => {
    if (change > 0) return <TrendingUp className="w-4 h-4" />;
    if (change < 0) return <TrendingDown className="w-4 h-4" />;
    return <BarChart3 className="w-4 h-4" />;
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
        <BarChart3 className="w-5 h-5 mr-2 text-blue-600" />
        Market Overview
      </h3>
      
      <div className="space-y-4">
        {symbols.map((symbol) => {
          const data = marketData.indices?.[symbol] || {};
          const optionChainData = marketData.option_chains?.[symbol];
          
          return (
            <div key={symbol} className="border border-gray-100 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h4 className="font-semibold text-gray-900">{symbol}</h4>
                  <p className="text-2xl font-bold text-gray-900">
                    {data.lastPrice?.toFixed(2) || '---'}
                  </p>
                </div>
                
                <div className="text-right">
                  <div className={`flex items-center space-x-1 ${getChangeColor(data.change)}`}>
                    {getChangeIcon(data.change)}
                    <span className="font-medium">
                      {data.change?.toFixed(2) || '0.00'}
                    </span>
                    <span className="text-sm">
                      ({data.pChange?.toFixed(2) || '0.00'}%)
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    H: {data.dayHigh?.toFixed(2) || '---'} | L: {data.dayLow?.toFixed(2) || '---'}
                  </p>
                </div>
              </div>
              
              {optionChainData && (
                <div className="grid grid-cols-3 gap-4 pt-3 border-t border-gray-100">
                  <div className="text-center">
                    <p className="text-xs text-gray-500">Options</p>
                    <p className="font-medium text-gray-900">
                      {optionChainData.total_options || 0}
                    </p>
                  </div>
                  
                  <div className="text-center">
                    <p className="text-xs text-gray-500">PCR</p>
                    <p className="font-medium text-gray-900">
                      {optionChainData.pcr?.toFixed(2) || '---'}
                    </p>
                  </div>
                  
                  <div className="text-center">
                    <p className="text-xs text-gray-500">Max Pain</p>
                    <p className="font-medium text-gray-900">
                      {optionChainData.max_pain?.toFixed(0) || '---'}
                    </p>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
      
      <div className="mt-4 pt-4 border-t border-gray-200">
        <div className="flex items-center justify-between text-sm text-gray-500">
          <span>Last Updated:</span>
          <span>
            {marketData.lastUpdate 
              ? new Date(marketData.lastUpdate).toLocaleTimeString()
              : 'Never'
            }
          </span>
        </div>
      </div>
    </div>
  );
};

export default MarketOverview;