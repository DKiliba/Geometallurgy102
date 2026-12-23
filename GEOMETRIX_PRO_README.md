# DANALYTICA Enterprise Edition

![DANALYTICA Banner](https://via.placeholder.com/800x200/1e3a8a/ffffff?text=DANALYTICA+Pro+Enterprise)

## Advanced Geometallurgical Analytics Platform

DANALYTICA Enterprise Edition is a comprehensive, enterprise-grade platform for advanced geometallurgical analytics, machine learning, and predictive modeling. Built with modern web technologies and AI capabilities, it provides a seamless experience for data scientists, engineers, and analysts working with complex geological and metallurgical data.

## 🌟 Key Features

### Core Analytics
- **Advanced Data Management**: Upload, clean, and preprocess large datasets with intelligent validation
- **Interactive Visualizations**: Create stunning, interactive charts and dashboards with professional styling
- **Machine Learning Models**: State-of-the-art ML models for classification and regression with AI-powered feature selection
- **Statistical Analysis**: Comprehensive statistical tools and hypothesis testing with intuitive reporting
- **Predictive Analytics**: Advanced forecasting with confidence intervals and scenario modeling
- **Time Series Analysis**: Specialized temporal data analysis tools with decomposition and anomaly detection

### Enterprise Features
- **AI-Powered Analysis**: OpenAI integration for intelligent insights and recommendations
- **Email Notifications**: Automated email system for user onboarding and consultation requests
- **Consultation Services**: Expert consultation request system with priority management
- **Scheduled Tasks**: Automated workflow scheduling with Celery and Redis
- **API Access**: RESTful API with JWT authentication for programmatic access
- **Role-Based Access Control**: User roles and subscription tiers for enterprise team management
- **Audit Logging**: Comprehensive activity tracking and monitoring

### Professional UI
- **Dark Mode**: Professional dark blue theme for reduced eye strain
- **Responsive Design**: Fully responsive layout works on any device
- **Interactive Dashboard**: Real-time analytics dashboard with custom metrics
- **Enhanced Charts**: Professional-grade visualization with customizable styling
- **Font Awesome Integration**: Beautiful icons for improved visual hierarchy

## 🚀 Getting Started

### Quick Start
The easiest way to get started is to use the provided launcher:

```
launch_geometrix_pro.bat
```

This will open a menu where you can choose:
- **Full Platform**: Launches both web portal and dashboard
- **Web Portal Only**: Launches just the web application
- **Dashboard Only**: Launches just the Streamlit dashboard
- **Change Theme**: Switch between dark and light themes

### Advanced Launch Options
For more control, use the Python launcher directly:

```bash
python launch_geometrix_pro.py --mode both --theme dark
```

Options:
- `--mode`: Choose `web`, `desktop`, or `both` (default: both)
- `--theme`: Choose `light` or `dark` (default: dark)
- `--debug`: Enable debug mode (default: false)
- `--port`: Specify port for web application (default: 5000)
- `--streamlit-port`: Specify port for Streamlit dashboard (default: 8501)

## 💾 System Requirements

- **Python**: 3.8 or higher
- **OS**: Windows 10/11, macOS, or Linux
- **RAM**: 8GB minimum (16GB recommended)
- **Disk Space**: 500MB for installation, plus space for your data
- **Browser**: Modern web browser (Chrome, Firefox, Edge recommended)

## 📦 Installation

### 1. Prerequisites
Ensure you have Python 3.8+ installed and available in your PATH.

### 2. Setup
The launcher will automatically:
- Create a virtual environment if needed
- Install required dependencies
- Initialize the database
- Start Redis server for task queuing

### 3. Manual Setup
If you prefer manual setup:

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python app.py --init-db

# Start Redis server (required for task scheduling)
# Windows: Use redis\redis-server.exe redis\redis.windows.conf
# Linux/Mac: redis-server
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the root directory:

```
# Flask Configuration
SECRET_KEY=your-super-secret-key-here
FLASK_ENV=production

# Database
DATABASE_URL=sqlite:///instance/users.db

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Theme (light or dark)
DANALYTICA_THEME=dark
```

### Theme Configuration
You can set your preferred theme:
- Via the launcher menu
- By editing the `.theme` file (contains either "light" or "dark")
- Using environment variables: `DANALYTICA_THEME=dark`

## 💻 Usage

### Web Portal
The web portal provides access to:
- User registration and authentication
- Project management
- Dataset uploads and management
- Consultation requests
- Task scheduling
- API key management

Access at: http://localhost:5000

### Analytics Dashboard
The Streamlit dashboard provides:
- Interactive data analysis
- Machine learning model building
- Visualization creation
- Statistical analysis
- Report generation
- AI-powered insights

Access at: http://localhost:8501

### API Access
All features are available via RESTful API:

```bash
# Get your API key from the user profile page
export API_KEY="your-api-key-here"

# AI Analysis Example
curl -X POST http://localhost:5000/api/ai/analyze \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type": "feature_importance", "parameters": {"dataset": "my_data", "target": "recovery"}}'
```

## 🔒 Security Features

- **Password Hashing**: Secure password storage with Werkzeug
- **Session Management**: Flask-Login with secure cookie handling
- **JWT Tokens**: Secure API authentication with expiration
- **API Keys**: Individual user API keys for programmatic access
- **Encryption**: Data encryption at rest and in transit
- **Access Control**: Role-based permissions system
- **Audit Logging**: Comprehensive activity tracking
- **Rate Limiting**: API abuse prevention

## 📊 Visualization Gallery

DANALYTICA Enterprise includes enhanced visualizations:

- **Feature Importance**: Advanced feature importance visualization with SHAP values
- **Feature Interaction**: Interactive feature relationship exploration
- **PCA Visualization**: Dimensionality reduction with principal component analysis
- **Correlation Network**: Network graph of feature relationships
- **Time Series Analysis**: Advanced time series decomposition and forecasting
- **Statistical Summaries**: Comprehensive statistical visualizations

## 🌐 Production Deployment

For production deployment:

1. Use a proper WSGI server (Gunicorn recommended)
2. Set up behind a reverse proxy (Nginx recommended)
3. Use PostgreSQL instead of SQLite
4. Configure proper SSL certificates
5. Set up production Redis instance
6. Use environment variables for all secrets
7. Configure logging and monitoring

## 📚 Additional Resources

- **Tutorial Videos**: Check the `tutorials` folder for video guides
- **Sample Datasets**: Example datasets in the `sample_data` folder
- **API Documentation**: Full API documentation at http://localhost:5000/api/docs
- **User Guide**: Comprehensive user guide in the `docs` folder

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Support

- **Email**: support@localhost
- **Documentation**: Check the docs folder for detailed guides
- **Issues**: Report bugs via the built-in feedback form
- **Consultation**: Use the built-in consultation system for expert guidance

---

**DANALYTICA Enterprise** - Transforming geometallurgical analysis with AI-powered insights and enterprise-grade automation.
