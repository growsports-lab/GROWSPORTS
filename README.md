# F&O Trading Signal System

A production-grade Indian Futures & Options (F&O) trading signal system that uses free and open-source APIs for live F&O data, processes real-time option-chain and futures data, predicts buy/sell opportunities with expected percentage profit, and displays a complete live view of the entire F&O market.

## 🚀 Features

### Core Functionality
- **Live F&O Data**: Real-time data from NSE India free APIs
- **Signal Generation**: Rule-based + ML hybrid approach
- **Profit Prediction**: Expected percentage profit for each signal
- **Live Dashboard**: Complete F&O market view with real-time updates
- **Paper Trading**: Virtual trading simulation
- **Backtesting**: Historical strategy testing
- **WebSocket Streaming**: Real-time data updates

### Data Sources
- ✅ NSE India official APIs (unofficial JSON endpoints)
- ✅ F&O live option chain data
- ✅ Futures data
- ✅ Open Interest, IV, Greeks computation
- ❌ No paid data vendors
- ❌ No stock cash or equity API usage

### Signal Output Format
```json
{
  "timestamp": "2025-01-15T09:30:12.345Z",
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

## 🛠 Technology Stack

### Backend
- **Python 3.11+**
- **FastAPI** - Modern, fast web framework
- **SQLAlchemy** - ORM for database operations
- **PostgreSQL** - Primary database
- **Redis** - Caching and session storage
- **Celery** - Background task processing
- **XGBoost** - ML model for predictions
- **scikit-learn** - Feature engineering and ML utilities

### Frontend
- **React 18** - Modern UI library
- **TypeScript** - Type-safe JavaScript
- **Tailwind CSS** - Utility-first CSS framework
- **React Query** - Data fetching and caching
- **Socket.io** - WebSocket client
- **Recharts** - Data visualization
- **Vite** - Fast build tool

### Infrastructure
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration
- **PostgreSQL** - Database
- **Redis** - Cache and message broker

## 📦 Installation

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd fno-trading-signal-system
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start the services**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Local Development

1. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

2. **Frontend Setup**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Database Setup**
   ```bash
   # Start PostgreSQL and Redis
   docker-compose up -d postgres redis
   
   # Run migrations
   cd backend
   python -c "from database import init_db; import asyncio; asyncio.run(init_db())"
   ```

## 🚀 Usage

### Dashboard
- **Live Market View**: Real-time F&O data with sorting and filtering
- **Signal Overview**: Current trading signals with confidence scores
- **Portfolio Summary**: Paper trading performance metrics

### Signals
- **Signal Management**: View, filter, and export trading signals
- **Real-time Updates**: Live signal generation and updates
- **Performance Tracking**: Signal success rates and metrics

### Portfolio
- **Position Management**: View active positions and P&L
- **Trade History**: Complete trading history with performance metrics
- **Risk Management**: Stop-loss and target price tracking

### Backtesting
- **Strategy Testing**: Test strategies on historical data
- **Performance Metrics**: Win rate, Sharpe ratio, drawdown analysis
- **Export Results**: Download backtest results as CSV

## 📊 API Endpoints

### Market Data
- `GET /market/fno` - Get live F&O data
- `GET /signals` - Get current trading signals
- `GET /signals/history` - Get signal history

### Portfolio
- `GET /portfolio` - Get portfolio summary
- `GET /trades` - Get trade history
- `POST /trades` - Execute paper trade
- `GET /positions` - Get current positions

### Backtesting
- `POST /backtest` - Run backtest
- `GET /backtest/results` - Get backtest results

### WebSocket
- `WS /stream` - Real-time market data and signals

## 🔧 Configuration

### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/fno_trading

# Redis
REDIS_URL=redis://localhost:6379

# API
API_HOST=0.0.0.0
API_PORT=8000

# Trading
MIN_CONFIDENCE=0.6
MAX_RISK_SCORE=0.8
MAX_POSITION_SIZE=0.1
```

### Signal Configuration
- **Min Confidence**: Minimum confidence threshold for signals
- **Max Risk Score**: Maximum risk score for position sizing
- **Position Sizing**: Maximum percentage of capital per position

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

### Integration Tests
```bash
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

## 📈 Performance

### Data Update Frequency
- **Option Chain**: Every 3-5 seconds
- **Futures Data**: Every 3-5 seconds
- **Signal Generation**: Every 5 seconds
- **Position Updates**: Every 10 seconds

### Scalability
- **Horizontal Scaling**: Multiple worker processes
- **Caching**: Redis for data caching
- **Database Optimization**: Indexed queries and connection pooling
- **WebSocket**: Efficient real-time updates

## 🔒 Security

### Data Protection
- **No Sensitive Data**: Only public market data
- **Input Validation**: All inputs validated and sanitized
- **Rate Limiting**: API rate limiting implemented
- **CORS**: Configured for production use

### Disclaimer
> This system is for educational and research purposes. All data is from free, public APIs. Predictions are probabilistic and not financial advice. Past performance does not guarantee future results.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the documentation
- Review the API documentation at `/docs`

## 🔄 Changelog

### v1.0.0
- Initial release
- Live F&O data fetching
- Signal generation engine
- Paper trading system
- Backtesting framework
- Web dashboard
- WebSocket streaming

## 📚 Additional Resources

- [NSE India](https://www.nseindia.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://reactjs.org/)
- [Tailwind CSS](https://tailwindcss.com/)

---

**Disclaimer**: This system is for educational and research purposes only. Trading involves risk, and past performance does not guarantee future results. Always do your own research and consider consulting with a financial advisor before making investment decisions.