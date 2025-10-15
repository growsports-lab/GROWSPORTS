# F&O Trading Signal System - Deployment Guide

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose installed
- At least 4GB RAM available
- Ports 3000, 8000, 5432, and 6379 available

### 1. Clone and Setup
```bash
git clone <repository-url>
cd fno-trading-signal-system
```

### 2. Environment Configuration
```bash
# Copy environment file
cp backend/.env.example backend/.env

# Edit configuration if needed
nano backend/.env
```

### 3. Start the System
```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Access the Application
- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Database**: localhost:5432 (fno_trading)

## 🔧 Configuration

### Environment Variables
Key configuration options in `backend/.env`:

```bash
# Database
DATABASE_URL=postgresql://fno_user:fno_password@postgres:5432/fno_trading
REDIS_URL=redis://redis:6379

# Trading Parameters
INITIAL_CAPITAL=100000
MAX_POSITION_SIZE=0.1
STOP_LOSS_PERCENT=0.05
TARGET_PROFIT_PERCENT=0.15

# Risk Management
MAX_DAILY_LOSS=0.05
MAX_TOTAL_DRAWDOWN=0.20

# Signal Configuration
MIN_CONFIDENCE=0.6
MAX_RISK_SCORE=0.8
```

### Trading Parameters
- **Initial Capital**: Starting capital for paper trading (default: ₹1,00,000)
- **Max Position Size**: Maximum % of capital per position (default: 10%)
- **Stop Loss**: Default stop loss percentage (default: 5%)
- **Target Profit**: Default target profit percentage (default: 15%)
- **Max Positions**: Maximum concurrent positions (default: 10)

## 📊 System Architecture

### Services
1. **Backend** (Port 8000): FastAPI application
2. **Frontend** (Port 3000): React dashboard
3. **PostgreSQL** (Port 5432): Database
4. **Redis** (Port 6379): Caching and session storage
5. **Celery**: Background task processing

### Data Flow
1. NSE Data Fetcher → Redis Cache
2. Feature Engineering → Signal Generation
3. Signal Engine → Database + WebSocket
4. Frontend ← WebSocket ← Backend
5. Paper Trading ← Signal Processing

## 🛠️ Development Setup

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Database Management
```bash
# Create migration
cd backend
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## 🧪 Testing

### Run Tests
```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# Integration tests
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

### Test Coverage
- Unit tests for all major components
- Integration tests for API endpoints
- WebSocket connection tests
- Database migration tests

## 📈 Monitoring

### Health Checks
- Backend: `GET /health`
- Database: Check PostgreSQL connection
- Redis: Check Redis connection
- WebSocket: Check connection status

### Logs
```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres
docker-compose logs redis
```

### Performance Monitoring
- Database query performance
- Redis cache hit rates
- WebSocket connection count
- Signal generation frequency

## 🔒 Security

### API Security
- CORS enabled for frontend
- Input validation on all endpoints
- Rate limiting (if needed)
- Error handling without sensitive data exposure

### Database Security
- Connection encryption
- User authentication
- Regular backups
- Access logging

## 📦 Production Deployment

### Docker Production
```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy to production
docker-compose -f docker-compose.prod.yml up -d
```

### Environment Variables for Production
```bash
# Production database
DATABASE_URL=postgresql://user:password@prod-db:5432/fno_trading

# Production Redis
REDIS_URL=redis://prod-redis:6379

# Security
SECRET_KEY=your-production-secret-key
DEBUG=False

# Logging
LOG_LEVEL=INFO
LOG_FILE=/app/logs/trading_system.log
```

### Scaling
- **Horizontal**: Add more backend instances
- **Database**: Use read replicas for queries
- **Redis**: Use Redis Cluster for caching
- **Load Balancer**: Use Nginx or similar

## 🚨 Troubleshooting

### Common Issues

1. **Database Connection Failed**
   ```bash
   # Check if PostgreSQL is running
   docker-compose ps postgres
   
   # Check logs
   docker-compose logs postgres
   ```

2. **Redis Connection Failed**
   ```bash
   # Check if Redis is running
   docker-compose ps redis
   
   # Check logs
   docker-compose logs redis
   ```

3. **WebSocket Connection Issues**
   - Check if backend is running on port 8000
   - Verify CORS settings
   - Check browser console for errors

4. **Data Not Updating**
   - Check if data fetcher is running
   - Verify NSE API access
   - Check Redis cache

### Performance Issues

1. **Slow Signal Generation**
   - Check database query performance
   - Optimize feature engineering
   - Consider caching strategies

2. **High Memory Usage**
   - Monitor Redis memory usage
   - Check for memory leaks
   - Optimize data structures

3. **Database Performance**
   - Add indexes for frequently queried columns
   - Optimize queries
   - Consider connection pooling

## 📋 Maintenance

### Regular Tasks
1. **Database Backup**
   ```bash
   docker-compose exec postgres pg_dump -U fno_user fno_trading > backup.sql
   ```

2. **Log Rotation**
   ```bash
   # Configure logrotate for application logs
   # Clean up old logs regularly
   ```

3. **Cache Cleanup**
   ```bash
   # Redis memory optimization
   docker-compose exec redis redis-cli FLUSHDB
   ```

4. **Update Dependencies**
   ```bash
   # Backend
   cd backend && pip list --outdated
   
   # Frontend
   cd frontend && npm outdated
   ```

### Monitoring Alerts
- Database connection failures
- High error rates
- Memory usage thresholds
- Disk space warnings
- WebSocket connection drops

## 📞 Support

For issues and questions:
1. Check the logs first
2. Review this documentation
3. Check GitHub issues
4. Contact the development team

---

**Happy Trading! 📈**