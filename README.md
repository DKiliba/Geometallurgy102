# DANALYTICA - Advanced Data Analytics Platform

DANALYTICA is a downloadable desktop analytics platform for data science, machine learning, geostatistics, and metallurgical analysis. It combines a Flask web portal with a Streamlit analytics engine.

## Quick Start (Desktop)

1. Run `INSTALL_DANALYTICA.bat` (first time only)
2. Double-click **DANALYTICA** on your Desktop, or run `START_DANALYTICA.bat`
3. Open http://localhost:5000 and sign in

See `DANALYTICA_DISTRIBUTION.md` for building a release ZIP or Windows installer.

## Overview

DANALYTICA is a full-stack analytics platform that combines powerful data processing capabilities with intuitive user interfaces. The platform features a dual-tool architecture with both a Flask-based web portal for user management and a Streamlit-based analytics dashboard for advanced data analysis.

### Key Highlights
- **Dual-Tool System**: Separate web portal and analytics tools running on different ports
- **Machine Learning Suite**: State-of-the-art ML models for classification and regression
- **Desktop Installable**: ZIP + installer script, or Inno Setup `.exe`
- **Mobile Responsive**: Fully responsive design that works on all devices

## ✨ Features

### Core Analytics
- **Advanced Data Management**: Upload, clean, and preprocess large datasets with intelligent validation
- **Interactive Visualizations**: Create stunning, interactive charts and dashboards with professional styling
- **Machine Learning Models**: State-of-the-art ML models including:
  - XGBoost, LightGBM, CatBoost
  - Random Forest, Gradient Boosting
  - Support Vector Machines
  - Neural Networks
  - SHAP values for model interpretability
- **Statistical Analysis**: Comprehensive statistical tools and hypothesis testing
- **Predictive Analytics**: Advanced forecasting with confidence intervals
- **Time Series Analysis**: Specialized temporal data analysis tools
- **Geostatistics**: Professional kriging and variogram fitting (GeoStrata Pro)

### Enterprise Features
- **AI-Powered Analysis**: OpenAI GPT integration for intelligent insights and recommendations
- **Voice Assistant**: Multilingual voice control with OpenAI Whisper (99+ languages)
- **Email Notifications**: Automated email system for user onboarding and consultation requests
- **Consultation Services**: Expert consultation request system with priority management
- **Scheduled Tasks**: Automated workflow scheduling with Celery and Redis
- **API Access**: RESTful API with JWT authentication for programmatic access
- **Role-Based Access Control**: User roles (user, admin, premium) and subscription tiers
- **Audit Logging**: Comprehensive activity tracking and monitoring

### User Interface
- **Dual-Tool Architecture**: 
  - Flask Web Portal (Port 5000): User management, authentication, payments
  - Streamlit Analytics Tools (Ports 8501/8502): Data analysis and visualization
- **Dark Mode**: Professional dark blue theme for reduced eye strain
- **Responsive Design**: Fully responsive layout works on any device
- **Mobile-Optimized**: Touch-optimized interface for tablets and phones
- **Interactive Dashboard**: Real-time analytics dashboard with custom metrics

### Payment & Subscription
- **7-Day Free Trial**: Automatic trial period for new users
- **Flutterwave Integration**: Secure online card payments
- **Subscription Management**: Monthly recurring subscriptions with auto-renewal
- **Multi-Currency Support**: USD, TZS, EUR, GBP, KES, NGN
- **Grace Period**: 3-day grace period after subscription expiration
- **Bank Transfer Option**: NMB Bank account for direct transfers

### Security & Compliance
- **Enterprise Security**: Bank-level encryption and secure data handling
- **JWT Authentication**: Secure token-based authentication
- **API Key Management**: Individual API keys for each user
- **Rate Limiting**: API rate limiting to prevent abuse
- **Password Reset**: Secure password reset with token-based verification
- **Session Management**: Secure session handling with configurable lifetimes

## 🛠️ Technology Stack

### Backend
- **Web Framework**: Flask 2.3.3
- **Database**: SQLite (development), PostgreSQL (production)
- **ORM**: SQLAlchemy 3.0.5
- **Authentication**: Flask-Login, JWT
- **Task Queue**: Celery 5.3.4 with Redis 5.0.1
- **Email**: Flask-Mail with SMTP support
- **API**: RESTful API with Flask-CORS

### Frontend
- **Web Portal**: Bootstrap 5, JavaScript, HTML5/CSS3
- **Analytics Dashboard**: Streamlit 1.28.1
- **Visualization**: Plotly 5.17.0, Matplotlib 3.7.2, Seaborn 0.12.2

### Data Science & ML
- **Data Processing**: Pandas 2.1.1, NumPy 1.24.3
- **Machine Learning**: 
  - scikit-learn 1.3.0
  - XGBoost 2.0.0
  - LightGBM 4.1.0
  - CatBoost 1.2.2
  - SHAP 0.43.0
- **Statistics**: statsmodels 0.14.0, scipy 1.11.4
- **Optimization**: scikit-optimize 0.9.0

### AI & Voice
- **OpenAI Integration**: OpenAI API for GPT and Whisper
- **Voice Recognition**: OpenAI Whisper (multilingual)
- **Text-to-Speech**: Offline TTS engine

### Deployment
- **Production Server**: Gunicorn 21.2.0
- **Web Server**: Nginx (production)
- **Process Management**: Windows Services, systemd (Linux)

## 📋 Prerequisites

- **Python**: 3.8 or higher
- **Operating System**: Windows 10/11, macOS, or Linux
- **RAM**: 8GB minimum (16GB recommended)
- **Disk Space**: 500MB for installation, plus space for your data
- **Browser**: Modern web browser (Chrome, Firefox, Edge recommended)
- **Redis Server**: Required for Celery task queue
- **SMTP Server**: For email notifications (Gmail, SendGrid, etc.)
- **OpenAI API Key**: For AI features and voice assistant

## 🚀 Installation

### Quick Start (Windows)

1. **Run the launcher**:
   ```bash
   launch_danalytica.bat
   ```

2. **Or use the Python launcher**:
   ```bash
   python launch_danalytica.py
   ```

The launcher will automatically:
- Create a virtual environment if needed
- Install required dependencies
- Initialize the database
- Start Redis server (if available)
- Launch the application

### Manual Installation

#### 1. Clone the Repository
```bash
git clone <repository-url>
cd Geometallurgy101
```

#### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

#### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 4. Environment Configuration
Create a `.env` file in the root directory:

```bash
# Flask Configuration
SECRET_KEY=your-super-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=True

# Database
DATABASE_URL=sqlite:///users.db

# Domain Configuration
DOMAIN_NAME=localhost
SITE_URL=https://localhost

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
SUPPORT_EMAIL=admin@localhost
ADMIN_EMAIL=admin@localhost

# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Flutterwave Configuration (for payments)
FLUTTERWAVE_PUBLIC_KEY=your-public-key
FLUTTERWAVE_SECRET_KEY=your-secret-key
FLUTTERWAVE_ENCRYPTION_KEY=your-encryption-key
```

#### 5. Initialize Database
```bash
python init_db.py
# Or
python app.py
```

#### 6. Start Redis Server

**On Windows**:
```bash
# Download Redis for Windows and start the server
redis\redis-server.exe redis\redis.windows.conf
```

**On macOS** (with Homebrew):
```bash
brew install redis
brew services start redis
```

**On Ubuntu/Debian**:
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

#### 7. Start Celery Worker (Optional, for scheduled tasks)
```bash
celery -A app.celery worker --loglevel=info
```

#### 8. Start the Application

**Option 1: Using the launcher**:
```bash
python launch_danalytica.py
```

**Option 2: Manual start**:
```bash
# Start Flask web portal
python app.py

# In another terminal, start Streamlit analytics tool
streamlit run Geometallurgy101_enhanced.py --server.port 8501
```

## 🌐 Usage

### Web Portal (Flask - Port 5000)

1. **Access the application**: Open your browser and navigate to `http://localhost:5000`
2. **Register**: Create a new account (7-day free trial automatically activated)
3. **Login**: Access your dashboard
4. **Launch Tools**: Click "Launch" to start the analytics tools
5. **Manage Subscription**: Upgrade to Pro or manage your subscription
6. **Request Consultation**: Use the consultation system for expert guidance

### Analytics Tools (Streamlit - Port 8501/8502)

1. **Data Upload**: Upload CSV, Excel, or other data files
2. **Data Cleaning**: Use intelligent data cleaning tools
3. **Visualization**: Create interactive charts and graphs
4. **Machine Learning**: Train and evaluate ML models
5. **Statistical Analysis**: Run comprehensive statistical tests
6. **Voice Assistant**: Use voice commands for hands-free operation

### Voice Assistant

The voice assistant supports:
- **99+ Languages**: Automatic language detection
- **Voice Commands**: Natural language commands for analytics
- **Text-to-Speech**: Spoken results and insights
- **File Upload**: Upload audio files for transcription

**Quick Start**:
1. Navigate to the analytics tool
2. Click the microphone icon in the sidebar
3. Speak your command (e.g., "Create a histogram of column X")
4. The system will execute your command and respond

### API Access

All features are available via RESTful API:

```bash
# Get your API key from the dashboard
export API_KEY="your-api-key-here"

# AI Analysis
curl -X POST http://localhost:5000/api/ai/analyze \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type": "text_analysis", "parameters": {"text": "Your text here"}}'

# Schedule a Task
curl -X POST http://localhost:5000/api/schedule-task \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"task_name": "Daily Analysis", "task_type": "data_analysis", "schedule": "daily"}'
```

## 🔧 Configuration

### Production Deployment

1. **Set environment variables**:
   ```bash
   export FLASK_ENV=production
   export SECRET_KEY=your-production-secret-key
   ```

2. **Use PostgreSQL** instead of SQLite:
   ```bash
   export DATABASE_URL=postgresql://user:password@localhost/geometrix
   ```

3. **Configure SSL certificates** for HTTPS

4. **Set up Nginx** as reverse proxy (see `nginx_production_complete.conf`)

5. **Use Gunicorn** for production:
   ```bash
   gunicorn --bind 0.0.0.0:5000 app:app
   ```

### Email Configuration

- **Gmail**: Use App Passwords for 2FA accounts
- **SendGrid**: Configure with API keys
- **AWS SES**: Use IAM credentials
- **Custom SMTP**: Configure with your server details

### Payment Configuration

1. **Get Flutterwave credentials** from [Flutterwave Dashboard](https://dashboard.flutterwave.com)
2. **Update payment configuration** in `app.py`:
   ```python
   FLUTTERWAVE_CONFIG = {
       'public_key': 'your-public-key',
       'secret_key': 'your-secret-key',
       'encryption_key': 'your-encryption-key'
   }
   ```
3. **Configure webhook URL** for payment callbacks

## 📊 Project Structure

```
Geometallurgy101/
├── app.py                          # Main Flask application
├── Geometallurgy101_enhanced.py    # Streamlit analytics tool
├── voice_assistant.py              # Voice assistant engine
├── geostrata_professional_kriging.py  # Geostatistics tool
├── config.py                       # Configuration management
├── requirements.txt                # Python dependencies
├── templates/                      # HTML templates
├── static/                         # CSS, JS, images
├── data/                           # Data files
├── uploads/                        # User uploads
├── logs/                           # Application logs
├── backups/                        # Database backups
└── README.md                       # This file
```

## 🔒 Security Features

### Authentication
- **Password Hashing**: Secure password storage with Werkzeug
- **Session Management**: Flask-Login integration
- **JWT Tokens**: Secure API authentication
- **API Keys**: Individual user API keys

### Data Protection
- **Encryption**: Data encryption at rest and in transit
- **Access Control**: Role-based permissions
- **Audit Logging**: Comprehensive activity tracking
- **Rate Limiting**: API abuse prevention
- **CSRF Protection**: Cross-site request forgery protection

## 📈 Features by Subscription Tier

### Free Trial (7 days)
- Data upload and cleaning
- Basic visualizations
- Limited ML model training

### Pro Subscription
- All trial features
- Advanced ML models
- Statistical analysis
- Predictive analytics
- API access
- Priority support

### Admin
- All Pro features
- Admin panel
- User management
- Payment management
- System analytics
- Unlimited usage

## 🚀 Deployment

### Windows Service Installation

```bash
# Install as Windows service
install_main_service.bat

# Uninstall service
uninstall_main_service.bat
```

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000 8501

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

### Docker Compose

```yaml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
      - db
  
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
  
  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=geometrix
      - POSTGRES_USER=geometrix
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

- **Documentation**: Check this README and inline code comments
- **Issues**: Report bugs via GitHub Issues
- **Consultation**: Use the built-in consultation system
- **Email**: support@localhost

## 🔮 Roadmap

### Upcoming Features
- **Real-time Collaboration**: Multi-user editing and sharing
- **Advanced ML Models**: Custom model training and deployment
- **Data Pipeline**: ETL workflows and data transformation
- **Mobile App**: Native mobile applications
- **Integration APIs**: Third-party system integrations
- **Advanced Analytics**: Enhanced predictive modeling and forecasting

### Performance Improvements
- **Caching**: Redis-based caching system
- **Async Processing**: Background task optimization
- **Database Optimization**: Query optimization and indexing
- **CDN Integration**: Content delivery network support

## 📞 Contact

- **Website**: https://localhost
- **Email**: admin@localhost
- **Support**: support@localhost

---

**DANALYTICA** - Transforming geometallurgical analysis with AI-powered insights and enterprise-grade automation.

Built with ❤️ for the mining and metallurgical industry.
