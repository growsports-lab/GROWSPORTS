import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useWebSocket } from '../context/WebSocketContext';

const LiveChart = () => {
  const { marketData } = useWebSocket();
  const [chartData, setChartData] = useState([]);
  const [selectedSymbol, setSelectedSymbol] = useState('NIFTY');

  useEffect(() => {
    // Update chart data when new market data arrives
    if (marketData.indices && marketData.indices[selectedSymbol]) {
      const newDataPoint = {
        time: new Date().toLocaleTimeString('en-IN', { 
          hour: '2-digit', 
          minute: '2-digit' 
        }),
        price: marketData.indices[selectedSymbol].lastPrice || 0,
        timestamp: Date.now()
      };

      setChartData(prevData => {
        const newData = [...prevData, newDataPoint];
        // Keep only last 20 data points
        return newData.slice(-20);
      });
    }
  }, [marketData, selectedSymbol]);

  // Generate mock data for demonstration if no real data
  useEffect(() => {
    if (chartData.length === 0) {
      const mockData = [];
      const basePrice = selectedSymbol === 'NIFTY' ? 21950 : 
                       selectedSymbol === 'BANKNIFTY' ? 46800 : 19650;
      
      for (let i = 0; i < 10; i++) {
        const time = new Date(Date.now() - (9 - i) * 60000);
        mockData.push({
          time: time.toLocaleTimeString('en-IN', { 
            hour: '2-digit', 
            minute: '2-digit' 
          }),
          price: basePrice + (Math.random() - 0.5) * 100,
          timestamp: time.getTime()
        });
      }
      setChartData(mockData);
    }
  }, [selectedSymbol, chartData.length]);

  const currentPrice = chartData.length > 0 ? chartData[chartData.length - 1].price : 0;
  const previousPrice = chartData.length > 1 ? chartData[chartData.length - 2].price : currentPrice;
  const priceChange = currentPrice - previousPrice;
  const priceChangePercent = previousPrice !== 0 ? (priceChange / previousPrice) * 100 : 0;

  const isPositive = priceChange >= 0;

  return (
    <div className="space-y-4">
      {/* Symbol Selector */}
      <div className="flex space-x-2">
        {['NIFTY', 'BANKNIFTY', 'FINNIFTY'].map((symbol) => (
          <button
            key={symbol}
            onClick={() => {
              setSelectedSymbol(symbol);
              setChartData([]); // Reset chart data for new symbol
            }}
            className={`px-3 py-1 text-xs font-medium rounded ${
              selectedSymbol === symbol
                ? 'bg-blue-100 text-blue-700 border border-blue-200'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {symbol}
          </button>
        ))}
      </div>

      {/* Current Price */}
      <div className="text-center">
        <h4 className="text-sm font-medium text-gray-600">{selectedSymbol}</h4>
        <p className="text-2xl font-bold text-gray-900">
          {currentPrice.toFixed(2)}
        </p>
        <p className={`text-sm font-medium ${
          isPositive ? 'text-green-600' : 'text-red-600'
        }`}>
          {isPositive ? '+' : ''}{priceChange.toFixed(2)} ({priceChangePercent.toFixed(2)}%)
        </p>
      </div>

      {/* Chart */}
      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis 
              dataKey="time" 
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 10, fill: '#666' }}
            />
            <YAxis 
              domain={['dataMin - 10', 'dataMax + 10']}
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 10, fill: '#666' }}
              width={60}
            />
            <Tooltip 
              contentStyle={{
                backgroundColor: '#fff',
                border: '1px solid #e5e7eb',
                borderRadius: '6px',
                fontSize: '12px'
              }}
              formatter={(value) => [`₹${value.toFixed(2)}`, 'Price']}
            />
            <Line 
              type="monotone" 
              dataKey="price" 
              stroke={isPositive ? '#10b981' : '#ef4444'}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, fill: isPositive ? '#10b981' : '#ef4444' }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Chart Info */}
      <div className="text-xs text-gray-500 text-center">
        Live price movement • Updates every minute
      </div>
    </div>
  );
};

export default LiveChart;