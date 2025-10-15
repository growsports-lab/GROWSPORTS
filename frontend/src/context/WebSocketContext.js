import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { io } from 'socket.io-client';
import toast from 'react-hot-toast';

const WebSocketContext = createContext();

export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [marketData, setMarketData] = useState({});
  const [signals, setSignals] = useState([]);
  const [systemStats, setSystemStats] = useState({});

  // Initialize WebSocket connection
  useEffect(() => {
    const wsUrl = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/ws';
    const newSocket = io(wsUrl, {
      transports: ['websocket'],
      autoConnect: true,
    });

    newSocket.on('connect', () => {
      console.log('WebSocket connected');
      setIsConnected(true);
      toast.success('Connected to live data feed');
      
      // Subscribe to channels
      newSocket.emit('message', JSON.stringify({
        type: 'subscribe',
        channels: ['market_data', 'signals', 'system_stats']
      }));
    });

    newSocket.on('disconnect', () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
      toast.error('Disconnected from live data feed');
    });

    newSocket.on('message', (data) => {
      try {
        const message = JSON.parse(data);
        handleWebSocketMessage(message);
      } catch (error) {
        console.error('Error parsing WebSocket message:', error);
      }
    });

    newSocket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error);
      toast.error('Failed to connect to live data feed');
    });

    setSocket(newSocket);

    return () => {
      newSocket.close();
    };
  }, []);

  const handleWebSocketMessage = useCallback((message) => {
    switch (message.type) {
      case 'market_data_update':
        setMarketData(prevData => ({
          ...prevData,
          ...message.data,
          lastUpdate: message.timestamp
        }));
        break;

      case 'new_signals':
        setSignals(prevSignals => {
          const newSignals = message.signals || [];
          // Merge new signals with existing ones, avoiding duplicates
          const existingIds = new Set(prevSignals.map(s => s.id));
          const uniqueNewSignals = newSignals.filter(s => !existingIds.has(s.id));
          
          // Keep only the latest 100 signals
          const allSignals = [...uniqueNewSignals, ...prevSignals].slice(0, 100);
          
          // Show toast for new signals
          if (uniqueNewSignals.length > 0) {
            toast.success(`${uniqueNewSignals.length} new trading signals generated`);
          }
          
          return allSignals;
        });
        break;

      case 'system_stats_update':
        setSystemStats(message.stats || {});
        break;

      case 'subscription_confirmed':
        console.log('Subscribed to channels:', message.channels);
        break;

      case 'error':
        console.error('WebSocket error:', message.message);
        toast.error(message.message);
        break;

      default:
        console.log('Unknown message type:', message.type);
    }
  }, []);

  const subscribe = useCallback((channels) => {
    if (socket && isConnected) {
      socket.emit('message', JSON.stringify({
        type: 'subscribe',
        channels: channels
      }));
    }
  }, [socket, isConnected]);

  const unsubscribe = useCallback((channels) => {
    if (socket && isConnected) {
      socket.emit('message', JSON.stringify({
        type: 'unsubscribe',
        channels: channels
      }));
    }
  }, [socket, isConnected]);

  const sendMessage = useCallback((message) => {
    if (socket && isConnected) {
      socket.emit('message', JSON.stringify(message));
    }
  }, [socket, isConnected]);

  const value = {
    socket,
    isConnected,
    marketData,
    signals,
    systemStats,
    subscribe,
    unsubscribe,
    sendMessage,
    
    // Helper methods
    getConnectionStatus: () => isConnected ? 'Connected' : 'Disconnected',
    getLastUpdate: () => marketData.lastUpdate,
    getSignalCount: () => signals.length,
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};