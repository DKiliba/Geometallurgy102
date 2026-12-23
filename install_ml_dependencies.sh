#!/bin/bash
# Install Missing ML Libraries for Geometrix Tool
# Run on server: bash install_ml_dependencies.sh

set -e

echo "🤖 Installing Machine Learning Dependencies"
echo "==========================================="
echo ""

# Activate virtual environment
cd /var/www/geometrixpro
source venv/bin/activate

echo "📦 Installing XGBoost..."
pip install xgboost

echo "📦 Installing LightGBM..."
pip install lightgbm

echo "📦 Installing CatBoost..."
pip install catboost

echo "📦 Installing SHAP (for model explanations)..."
pip install shap

echo "📦 Installing additional ML tools..."
pip install scikit-optimize
pip install imbalanced-learn

echo ""
echo "✅ All ML dependencies installed!"
echo ""
echo "🔄 Restarting Streamlit..."

# Kill existing Streamlit
pkill -9 -f "streamlit run" 2>/dev/null || true
fuser -k 8501/tcp 2>/dev/null || true

sleep 2

# Start Streamlit in background
nohup streamlit run Geometallurgy101.py --server.port 8501 --server.address 0.0.0.0 --server.headless true > /tmp/streamlit.log 2>&1 &

echo "✅ Streamlit restarted!"
echo ""
echo "🎉 Setup complete! Machine Learning should now work."
echo ""
echo "📊 Test your ML features at: https://tool.geometrixpro.com"

