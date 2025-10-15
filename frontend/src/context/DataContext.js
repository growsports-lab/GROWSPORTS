import React, { createContext, useContext, useState, useCallback } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

const DataContext = createContext();

export const useData = () => {
  const context = useContext(DataContext);
  if (!context) {
    throw new Error('useData must be used within a DataProvider');
  }
  return context;
};

// Configure axios defaults
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
axios.defaults.baseURL = API_BASE_URL;

export const DataProvider = ({ children }) => {
  const [loading, setLoading] = useState(false);
  const [optionChains, setOptionChains] = useState({});
  const [futuresData, setFuturesData] = useState([]);
  const [activeSignals, setActiveSignals] = useState([]);
  const [portfolios, setPortfolios] = useState({});
  const [backtestResults, setBacktestResults] = useState([]);

  // Generic API call wrapper
  const apiCall = useCallback(async (method, url, data = null, showToast = true) => {
    try {
      setLoading(true);
      const response = await axios({
        method,
        url,
        data,
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (showToast && response.data.status === 'success') {
        toast.success('Operation completed successfully');
      }
      
      return response.data;
    } catch (error) {
      console.error(`API Error (${method} ${url}):`, error);
      
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.message || 
                          error.message || 
                          'An error occurred';
      
      if (showToast) {
        toast.error(errorMessage);
      }
      
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  // Market Data APIs
  const fetchFNOData = useCallback(async (symbols = 'NIFTY,BANKNIFTY') => {
    try {
      const response = await apiCall('GET', `/api/market/fno?symbols=${symbols}`, null, false);
      
      if (response.data.option_chains) {
        setOptionChains(response.data.option_chains);
      }
      
      if (response.data.futures) {
        setFuturesData(response.data.futures);
      }
      
      return response;
    } catch (error) {
      console.error('Error fetching F&O data:', error);
      return null;
    }
  }, [apiCall]);

  const fetchOptionChain = useCallback(async (symbol, includeGreeks = true) => {
    try {
      const response = await apiCall('POST', '/api/market/option-chain', {
        symbol,
        include_greeks: includeGreeks
      }, false);
      
      if (response.data) {
        setOptionChains(prev => ({
          ...prev,
          [symbol]: response.data
        }));
      }
      
      return response;
    } catch (error) {
      console.error(`Error fetching option chain for ${symbol}:`, error);
      return null;
    }
  }, [apiCall]);

  // Signal APIs
  const fetchSignals = useCallback(async (symbols = ['NIFTY', 'BANKNIFTY'], minConfidence = 0.7, maxRiskScore = 0.8) => {
    try {
      const response = await apiCall('POST', '/api/signals', {
        symbols,
        min_confidence: minConfidence,
        max_risk_score: maxRiskScore
      }, false);
      
      if (response.signals) {
        setActiveSignals(response.signals);
      }
      
      return response;
    } catch (error) {
      console.error('Error fetching signals:', error);
      return null;
    }
  }, [apiCall]);

  const fetchSignalDetails = useCallback(async (signalId) => {
    try {
      const response = await apiCall('GET', `/api/signals/${signalId}`, null, false);
      return response;
    } catch (error) {
      console.error(`Error fetching signal ${signalId}:`, error);
      return null;
    }
  }, [apiCall]);

  // Paper Trading APIs
  const createPaperPortfolio = useCallback(async (initialCapital = 100000) => {
    try {
      const response = await apiCall('POST', '/api/paper-trading/portfolio', {
        initial_capital: initialCapital
      });
      
      if (response.portfolio_id) {
        // Fetch portfolio details
        const portfolioDetails = await fetchPaperPortfolio(response.portfolio_id);
        return portfolioDetails;
      }
      
      return response;
    } catch (error) {
      console.error('Error creating paper portfolio:', error);
      return null;
    }
  }, [apiCall]);

  const fetchPaperPortfolio = useCallback(async (portfolioId) => {
    try {
      const response = await apiCall('GET', `/api/paper-trading/portfolio/${portfolioId}`, null, false);
      
      if (response.portfolio) {
        setPortfolios(prev => ({
          ...prev,
          [portfolioId]: response
        }));
      }
      
      return response;
    } catch (error) {
      console.error(`Error fetching portfolio ${portfolioId}:`, error);
      return null;
    }
  }, [apiCall]);

  const executePaperTrade = useCallback(async (portfolioId, signalId, quantity = 1) => {
    try {
      const response = await apiCall('POST', '/api/paper-trading/execute', {
        portfolio_id: portfolioId,
        signal_id: signalId,
        quantity
      });
      
      // Refresh portfolio data
      await fetchPaperPortfolio(portfolioId);
      
      return response;
    } catch (error) {
      console.error('Error executing paper trade:', error);
      return null;
    }
  }, [apiCall, fetchPaperPortfolio]);

  const closePaperPosition = useCallback(async (portfolioId, positionId, exitPrice = null) => {
    try {
      const response = await apiCall('POST', '/api/paper-trading/close', {
        portfolio_id: portfolioId,
        position_id: positionId,
        exit_price: exitPrice
      });
      
      // Refresh portfolio data
      await fetchPaperPortfolio(portfolioId);
      
      return response;
    } catch (error) {
      console.error('Error closing paper position:', error);
      return null;
    }
  }, [apiCall, fetchPaperPortfolio]);

  // Backtesting APIs
  const runBacktest = useCallback(async (strategyName, startDate, endDate, symbols = ['NIFTY'], initialCapital = 100000) => {
    try {
      const response = await apiCall('POST', '/api/backtesting/run', {
        strategy_name: strategyName,
        start_date: startDate,
        end_date: endDate,
        symbols,
        initial_capital: initialCapital
      });
      
      if (response.results) {
        setBacktestResults(prev => [response.results, ...prev.slice(0, 9)]); // Keep last 10 results
      }
      
      return response;
    } catch (error) {
      console.error('Error running backtest:', error);
      return null;
    }
  }, [apiCall]);

  const fetchBacktestResults = useCallback(async (limit = 10) => {
    try {
      const response = await apiCall('GET', `/api/backtesting/results?limit=${limit}`, null, false);
      
      if (response.results) {
        setBacktestResults(response.results);
      }
      
      return response;
    } catch (error) {
      console.error('Error fetching backtest results:', error);
      return null;
    }
  }, [apiCall]);

  // System APIs
  const fetchSystemStats = useCallback(async () => {
    try {
      const response = await apiCall('GET', '/api/stats/system', null, false);
      return response;
    } catch (error) {
      console.error('Error fetching system stats:', error);
      return null;
    }
  }, [apiCall]);

  // Health check
  const checkHealth = useCallback(async () => {
    try {
      const response = await apiCall('GET', '/health', null, false);
      return response;
    } catch (error) {
      console.error('Health check failed:', error);
      return null;
    }
  }, [apiCall]);

  // Utility functions
  const formatPrice = useCallback((price) => {
    if (typeof price !== 'number') return '0.00';
    return price.toFixed(2);
  }, []);

  const formatPercent = useCallback((percent) => {
    if (typeof percent !== 'number') return '0.00%';
    return `${percent.toFixed(2)}%`;
  }, []);

  const formatNumber = useCallback((num) => {
    if (typeof num !== 'number') return '0';
    return num.toLocaleString('en-IN');
  }, []);

  const getSignalColor = useCallback((action) => {
    switch (action?.toUpperCase()) {
      case 'BUY':
        return 'text-green-600 bg-green-50';
      case 'SELL':
        return 'text-red-600 bg-red-50';
      case 'HOLD':
        return 'text-yellow-600 bg-yellow-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  }, []);

  const getConfidenceLevel = useCallback((confidence) => {
    if (confidence >= 0.9) return { level: 'Very High', color: 'text-green-700 bg-green-100' };
    if (confidence >= 0.8) return { level: 'High', color: 'text-green-600 bg-green-50' };
    if (confidence >= 0.7) return { level: 'Medium', color: 'text-yellow-600 bg-yellow-50' };
    if (confidence >= 0.6) return { level: 'Low', color: 'text-orange-600 bg-orange-50' };
    return { level: 'Very Low', color: 'text-red-600 bg-red-50' };
  }, []);

  const value = {
    // State
    loading,
    optionChains,
    futuresData,
    activeSignals,
    portfolios,
    backtestResults,

    // Market Data
    fetchFNOData,
    fetchOptionChain,

    // Signals
    fetchSignals,
    fetchSignalDetails,

    // Paper Trading
    createPaperPortfolio,
    fetchPaperPortfolio,
    executePaperTrade,
    closePaperPosition,

    // Backtesting
    runBacktest,
    fetchBacktestResults,

    // System
    fetchSystemStats,
    checkHealth,

    // Utilities
    formatPrice,
    formatPercent,
    formatNumber,
    getSignalColor,
    getConfidenceLevel,

    // Raw API call
    apiCall,
  };

  return (
    <DataContext.Provider value={value}>
      {children}
    </DataContext.Provider>
  );
};