/**
 * Utility functions for formatting data
 */

export const formatCurrency = (value: number): string => {
  if (isNaN(value) || value === null || value === undefined) return '₹0.00';
  
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};

export const formatPercent = (value: number): string => {
  if (isNaN(value) || value === null || value === undefined) return '0.00%';
  
  return new Intl.NumberFormat('en-IN', {
    style: 'percent',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value / 100);
};

export const formatNumber = (value: number): string => {
  if (isNaN(value) || value === null || value === undefined) return '0';
  
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
};

export const formatLargeNumber = (value: number): string => {
  if (isNaN(value) || value === null || value === undefined) return '0';
  
  if (value >= 10000000) {
    return (value / 10000000).toFixed(1) + 'Cr';
  } else if (value >= 100000) {
    return (value / 100000).toFixed(1) + 'L';
  } else if (value >= 1000) {
    return (value / 1000).toFixed(1) + 'K';
  }
  
  return value.toString();
};

export const formatDateTime = (date: string | Date): string => {
  const d = new Date(date);
  return d.toLocaleString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

export const formatTime = (date: string | Date): string => {
  const d = new Date(date);
  return d.toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
};

export const formatDate = (date: string | Date): string => {
  const d = new Date(date);
  return d.toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
};

export const getPriceChangeClass = (change: number): string => {
  if (change > 0) return 'price-up';
  if (change < 0) return 'price-down';
  return 'price-neutral';
};

export const getPriceChangeIcon = (change: number): string => {
  if (change > 0) return '↗';
  if (change < 0) return '↘';
  return '→';
};

export const calculatePercentageChange = (oldValue: number, newValue: number): number => {
  if (oldValue === 0) return 0;
  return ((newValue - oldValue) / oldValue) * 100;
};

export const formatDuration = (seconds: number): string => {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  
  if (hours > 0) {
    return `${hours}h ${minutes}m ${secs}s`;
  } else if (minutes > 0) {
    return `${minutes}m ${secs}s`;
  } else {
    return `${secs}s`;
  }
};

export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
};

export const capitalizeFirst = (text: string): string => {
  return text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
};

export const formatOptionSymbol = (symbol: string): string => {
  // Format option symbols for better readability
  // Example: NIFTY25OCT22000CE -> NIFTY 25OCT 22000 CE
  const match = symbol.match(/^([A-Z]+)(\d{2}[A-Z]{3})(\d+)([A-Z]{2})$/);
  if (match) {
    const [, underlying, expiry, strike, optionType] = match;
    return `${underlying} ${expiry} ${strike} ${optionType}`;
  }
  return symbol;
};

export const getOptionTypeColor = (optionType: string): string => {
  switch (optionType) {
    case 'CE':
      return 'bg-green-100 text-green-800';
    case 'PE':
      return 'bg-red-100 text-red-800';
    default:
      return 'bg-gray-100 text-gray-800';
  }
};

export const getSignalActionColor = (action: string): string => {
  switch (action) {
    case 'BUY':
      return 'text-green-600';
    case 'SELL':
      return 'text-red-600';
    case 'HOLD':
      return 'text-gray-600';
    default:
      return 'text-gray-600';
  }
};

export const getConfidenceLevel = (confidence: number): string => {
  if (confidence >= 0.9) return 'Very High';
  if (confidence >= 0.8) return 'High';
  if (confidence >= 0.7) return 'Medium-High';
  if (confidence >= 0.6) return 'Medium';
  if (confidence >= 0.5) return 'Low-Medium';
  return 'Low';
};

export const getRiskLevel = (risk: number): string => {
  if (risk <= 0.2) return 'Very Low';
  if (risk <= 0.4) return 'Low';
  if (risk <= 0.6) return 'Medium';
  if (risk <= 0.8) return 'High';
  return 'Very High';
};