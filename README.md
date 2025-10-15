# Indian F&O Trading Signal System

A production-grade Indian Futures & Options (F&O) trading signal system that uses free and open-source APIs for live F&O data, processes real-time option-chain and futures data, predicts buy/sell opportunities with expected percentage profit, and displays a complete live view of the entire F&O market.

## 🚀 Features

### 📊 Data Sources (Free & Open APIs)
- **NSE India Official APIs** for live F&O data
  - Option chains: NIFTY, BANKNIFTY, FINNIFTY
  - Futures data across all instruments
  - Real-time price updates every 3-5 seconds
- **Computed Greeks & IV** from live option prices
- **No paid data vendors** - completely free and open-source

### 🤖 Signal Generation Engine
- **Hybrid Rule-based + ML System**
  - Rule-based logic for OI surge, IV breakout, momentum
  - XGBoost/LSTM models for profit prediction
  - Confidence scoring and risk assessment
- **Signal Output Format**:
  ```json
  {
    "timestamp": "2025-10-15T09:30:12.345Z",
    "instrument": {
      "symbol": "NIFTY25OCT22000CE",
      "type": "OPTION",
      "underlying": "NIFTY",
      "expiry": "2025-10-31",
      "strike": 22000,
      "option_type": "CE"
    },
    "action": "BUY",
    "entry_price": 45.2,
    "predicted_profit_percent": 11.4,
    "confidence": 0.83,
    "target_percent": 12,
    "stop_loss_percent": 6,
    "reason_tags": ["IV_BREAKOUT", "OI_SURGE", "MOMENTUM_UP"],
    "model_version": "v1.1.2",
    "risk_score": 0.58,
    "backtest_expectancy": 0.082
  }
  ```

### 📈 Live Dashboard
- **Real-time F&O Grid** with complete option chain
- **Live Signal Feed** with WebSocket updates
- **Market Overview** with index levels and key metrics
- **Performance Analytics** and system statistics
- **Mobile-responsive** React frontend

### 🧪 Backtesting & Paper Trading
- **Historical Simulation** with 1-minute granularity
- **Performance Metrics**: Sharpe ratio, max drawdown, win rate
- **Paper Trading** with virtual portfolio management
- **Risk Management** with auto stop-loss and targets

### 🏗️ Technical Architecture
- **Backend**: Python FastAPI with WebSocket support
- **Frontend**: React with Tailwind CSS
- **Database**: PostgreSQL with TimescaleDB for time-series
- **Cache**: Redis for high-performance data access
- **Deployment**: Docker with production-ready configuration

## 🛠️ Installation & Setup

### Prerequisites
- Docker and Docker Compose
- Git

### Quick Start (Production)
```bash
# Clone the repository
git clone <repository-url>
cd fno-trading-system

# Start all services
docker-compose up -d

# Access the application
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Documentation: http://localhost:8000/docs
```

### Development Setup
```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Access development servers
# Frontend: http://localhost:3000 (with hot reload)
# Backend: http://localhost:8001 (with auto-reload)
```

### Manual Setup (Without Docker)
```bash
# Backend setup
cd backend
pip install -r requirements.txt
python -m uvicorn api.main:app --reload

# Frontend setup (in another terminal)
cd frontend
npm install
npm start

# Database setup
# Install PostgreSQL and Redis
# Update .env file with connection strings
```

## 📋 Environment Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/fno_trading
REDIS_URL=redis://localhost:6379/0

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True

# Signal Configuration
SIGNAL_UPDATE_INTERVAL=5
CONFIDENCE_THRESHOLD=0.7
RISK_SCORE_THRESHOLD=0.8
```

## 🔌 API Endpoints

### Market Data
- `GET /api/market/fno` - Live F&O market data
- `POST /api/market/option-chain` - Detailed option chain
- `GET /health` - System health check

### Trading Signals
- `POST /api/signals` - Get trading signals with filters
- `GET /api/signals/{signal_id}` - Signal details
- `WebSocket /ws` - Live signal updates

### Paper Trading
- `POST /api/paper-trading/portfolio` - Create portfolio
- `POST /api/paper-trading/execute` - Execute paper trade
- `GET /api/paper-trading/portfolio/{id}` - Portfolio status

### Backtesting
- `POST /api/backtesting/run` - Run backtest
- `GET /api/backtesting/results` - Get results

## 📊 Feature Engineering

The system computes comprehensive features for each option:

- **Greeks**: Delta, Gamma, Theta, Vega (Black-Scholes)
- **Implied Volatility** with Newton-Raphson method
- **Open Interest Changes** and volume surge ratios
- **Moneyness** and distance from ATM
- **Put-Call Ratio** and volatility skew
- **Max Pain** calculation
- **Technical Indicators**: RSI, EMA, Bollinger Bands

## 🤖 Signal Generation Logic

### Rule-Based Signals
- **OI Surge**: High OI increase with volume confirmation
- **IV Breakout**: Volatility expansion/contraction patterns
- **Momentum**: Price momentum with gamma considerations
- **Mean Reversion**: Max pain attraction and extreme moneyness
- **Theta Decay**: Time decay opportunities

### ML Models
- **Profit Prediction**: XGBoost regressor for % return
- **Direction Classification**: Gradient Boosting for BUY/SELL
- **Feature Importance**: Automatic feature selection
- **Model Retraining**: Scheduled updates with new data

## 📈 Performance Metrics

### Backtesting Metrics
- **Return Metrics**: Total return, CAGR, monthly returns
- **Risk Metrics**: Sharpe ratio, Sortino ratio, max drawdown
- **Trade Metrics**: Win rate, profit factor, expectancy
- **Risk Measures**: VaR, CVaR, maximum loss

### Real-time Monitoring
- **System Health**: API response times, data quality
- **Signal Performance**: Accuracy tracking, P&L attribution
- **Market Coverage**: Symbols tracked, options processed

## 🚨 Risk Management

### Position Sizing
- Maximum 10% of portfolio per position
- Confidence-based sizing
- Automatic risk score filtering

### Stop Loss & Targets
- Dynamic stop-loss based on volatility
- Profit targets with risk-reward ratios
- Time-based exits for theta decay

## 🔒 Disclaimer

**IMPORTANT**: This system is for educational and research purposes only. All data is sourced from free, public APIs. Trading signals are probabilistic predictions and not financial advice. Past performance does not guarantee future results. Always consult with qualified financial advisors before making investment decisions.

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the API documentation at `/docs`
- Review the system logs in the `logs/` directory

## 🚀 Roadmap

- [ ] Mobile app (React Native)
- [ ] Advanced ML models (LSTM, Transformer)
- [ ] Options strategy builder
- [ ] Social trading features
- [ ] Advanced charting with TradingView
- [ ] Automated trading integration
- [ ] Multi-timeframe analysis
- [ ] Sector-wise F&O analysis

---

**Built with ❤️ for the Indian F&O trading community**