@echo off
echo Installing required dependencies...
pip install -r requirements.txt

echo.
echo Updating database schema...
python update_db.py

echo.
echo Starting application...
python app.py
