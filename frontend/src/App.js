import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import './App.css';

// Components
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import OptionChain from './pages/OptionChain';
import Signals from './pages/Signals';
import PaperTrading from './pages/PaperTrading';
import Backtesting from './pages/Backtesting';
import Analytics from './pages/Analytics';

// Context
import { WebSocketProvider } from './context/WebSocketContext';
import { DataProvider } from './context/DataContext';

function App() {
  return (
    <Router>
      <WebSocketProvider>
        <DataProvider>
          <div className="App min-h-screen bg-gray-50">
            <Navbar />
            <main className="container mx-auto px-4 py-6">
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/option-chain" element={<OptionChain />} />
                <Route path="/signals" element={<Signals />} />
                <Route path="/paper-trading" element={<PaperTrading />} />
                <Route path="/backtesting" element={<Backtesting />} />
                <Route path="/analytics" element={<Analytics />} />
              </Routes>
            </main>
            <Toaster 
              position="top-right"
              toastOptions={{
                duration: 4000,
                style: {
                  background: '#363636',
                  color: '#fff',
                },
              }}
            />
          </div>
        </DataProvider>
      </WebSocketProvider>
    </Router>
  );
}

export default App;