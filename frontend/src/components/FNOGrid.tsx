import React, { useState, useMemo } from 'react';
import { 
  ChevronUp, 
  ChevronDown, 
  ArrowUpRight, 
  ArrowDownRight,
  Filter,
  Search
} from 'lucide-react';
import { formatCurrency, formatPercent, formatNumber } from '../utils/formatters';

interface FNOGridProps {
  data: any;
}

interface SortConfig {
  key: string;
  direction: 'asc' | 'desc';
}

const FNOGrid: React.FC<FNOGridProps> = ({ data }) => {
  const [sortConfig, setSortConfig] = useState<SortConfig>({ key: 'last_price', direction: 'desc' });
  const [filter, setFilter] = useState('');
  const [showOptions, setShowOptions] = useState(true);
  const [showFutures, setShowFutures] = useState(true);

  const options = data?.options || [];
  const futures = data?.futures || [];

  const sortedAndFilteredData = useMemo(() => {
    let filtered = [];

    if (showOptions) {
      filtered = [...filtered, ...options];
    }
    if (showFutures) {
      filtered = [...filtered, ...futures];
    }

    // Apply search filter
    if (filter) {
      filtered = filtered.filter((item: any) =>
        item.symbol?.toLowerCase().includes(filter.toLowerCase()) ||
        item.underlying?.toLowerCase().includes(filter.toLowerCase())
      );
    }

    // Apply sorting
    filtered.sort((a: any, b: any) => {
      const aValue = a[sortConfig.key] || 0;
      const bValue = b[sortConfig.key] || 0;

      if (aValue < bValue) {
        return sortConfig.direction === 'asc' ? -1 : 1;
      }
      if (aValue > bValue) {
        return sortConfig.direction === 'asc' ? 1 : -1;
      }
      return 0;
    });

    return filtered;
  }, [options, futures, sortConfig, filter, showOptions, showFutures]);

  const handleSort = (key: string) => {
    setSortConfig(prev => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc'
    }));
  };

  const getSortIcon = (key: string) => {
    if (sortConfig.key !== key) return null;
    return sortConfig.direction === 'asc' ? 
      <ChevronUp className="h-4 w-4" /> : 
      <ChevronDown className="h-4 w-4" />;
  };

  const getPriceChangeClass = (change: number) => {
    if (change > 0) return 'price-up';
    if (change < 0) return 'price-down';
    return 'price-neutral';
  };

  const getPriceChangeIcon = (change: number) => {
    if (change > 0) return <ArrowUpRight className="h-4 w-4" />;
    if (change < 0) return <ArrowDownRight className="h-4 w-4" />;
    return null;
  };

  if (!data) {
    return (
      <div className="text-center py-8 text-gray-500">
        <div className="loading-spinner mx-auto mb-4"></div>
        <p>Loading market data...</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="relative flex-1 min-w-64">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search symbols..."
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
        
        <div className="flex items-center space-x-4">
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={showOptions}
              onChange={(e) => setShowOptions(e.target.checked)}
              className="mr-2"
            />
            <span className="text-sm text-gray-700">Options</span>
          </label>
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={showFutures}
              onChange={(e) => setShowFutures(e.target.checked)}
              className="mr-2"
            />
            <span className="text-sm text-gray-700">Futures</span>
          </label>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th 
                className="table-header cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('symbol')}
              >
                <div className="flex items-center space-x-1">
                  <span>Symbol</span>
                  {getSortIcon('symbol')}
                </div>
              </th>
              <th 
                className="table-header cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('last_price')}
              >
                <div className="flex items-center space-x-1">
                  <span>Price</span>
                  {getSortIcon('last_price')}
                </div>
              </th>
              <th 
                className="table-header cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('change_percent')}
              >
                <div className="flex items-center space-x-1">
                  <span>Change %</span>
                  {getSortIcon('change_percent')}
                </div>
              </th>
              <th 
                className="table-header cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('volume')}
              >
                <div className="flex items-center space-x-1">
                  <span>Volume</span>
                  {getSortIcon('volume')}
                </div>
              </th>
              <th 
                className="table-header cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('open_interest')}
              >
                <div className="flex items-center space-x-1">
                  <span>OI</span>
                  {getSortIcon('open_interest')}
                </div>
              </th>
              <th className="table-header">IV</th>
              <th className="table-header">Type</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {sortedAndFilteredData.slice(0, 100).map((item: any, index: number) => (
              <tr key={index} className="hover:bg-gray-50">
                <td className="table-cell">
                  <div>
                    <div className="font-medium text-gray-900">{item.symbol}</div>
                    {item.underlying && (
                      <div className="text-sm text-gray-500">{item.underlying}</div>
                    )}
                  </div>
                </td>
                <td className="table-cell">
                  <div className="font-medium">{formatCurrency(item.last_price)}</div>
                </td>
                <td className="table-cell">
                  <div className={`flex items-center space-x-1 ${getPriceChangeClass(item.change_percent)}`}>
                    {getPriceChangeIcon(item.change_percent)}
                    <span className="font-medium">
                      {formatPercent(item.change_percent)}
                    </span>
                  </div>
                </td>
                <td className="table-cell">
                  <div className="text-sm">{formatNumber(item.volume)}</div>
                </td>
                <td className="table-cell">
                  <div className="text-sm">{formatNumber(item.open_interest)}</div>
                </td>
                <td className="table-cell">
                  <div className="text-sm">
                    {item.implied_volatility ? formatPercent(item.implied_volatility) : '-'}
                  </div>
                </td>
                <td className="table-cell">
                  <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                    item.option_type === 'CE' 
                      ? 'bg-green-100 text-green-800'
                      : item.option_type === 'PE'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-blue-100 text-blue-800'
                  }`}>
                    {item.option_type || 'FUTURE'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {sortedAndFilteredData.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <Filter className="h-8 w-8 mx-auto mb-2 text-gray-400" />
          <p>No data found matching your filters</p>
        </div>
      )}
    </div>
  );
};

export default FNOGrid;