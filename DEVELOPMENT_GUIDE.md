# 🔧 DANALYTICA - Development Guide

This guide explains how to run your website in development mode with automatic reloading when you make changes.

## 🚀 Quick Start

### Option 1: Simple Development Mode (Recommended)
```bash
# Double-click this file or run in terminal:
run_dev.bat
```

### Option 2: Manual Python Command
```bash
python dev_launcher.py
```

### Option 3: Direct Flask Development
```bash
# Set environment variables
set FLASK_ENV=development
set FLASK_DEBUG=1

# Run the app
python app.py
```

## ✨ Development Features

When running in development mode, you get:

- **🔄 Auto-reload**: Server automatically restarts when you change any Python file
- **🐛 Debug mode**: Detailed error messages and stack traces
- **📝 Template reload**: HTML templates reload automatically
- **🌐 Browser auto-open**: Website opens automatically in your browser
- **📊 Debug toolbar**: Interactive debugging tools (if Flask-DebugToolbar is installed)

## 🛠️ How It Works

### Auto-Reload Mechanism
1. Flask's built-in development server watches for file changes
2. When you save a `.py` file, Flask detects the change
3. Server automatically restarts with your changes
4. Browser refreshes to show updated content

### File Watching
The development server monitors these file types:
- `.py` files (Python code)
- `.html` files (Templates)
- `.css` files (Styles)
- `.js` files (JavaScript)

## 📁 Development Files

- `dev_launcher.py` - Main development launcher
- `run_dev.bat` - Windows batch file for easy startup
- `dev_server.py` - Advanced development server with file watching
- `DEVELOPMENT_GUIDE.md` - This guide

## 🔧 Configuration

### Environment Variables
```bash
FLASK_ENV=development    # Enables development mode
FLASK_DEBUG=1           # Enables debug mode
```

### Flask Configuration
Your app is already configured with:
```python
app.run(debug=True, host='0.0.0.0', port=5000)
```

## 🌐 Accessing Your Website

- **Local access**: http://localhost:5000
- **Network access**: http://[your-ip]:5000
- **Auto-opens**: Browser opens automatically when you start the server

## 🐛 Troubleshooting

### Server Won't Start
1. Check if port 5000 is already in use
2. Make sure all dependencies are installed: `pip install -r requirements.txt`
3. Check for syntax errors in your Python files

### Auto-reload Not Working
1. Make sure you're running in development mode
2. Check that `FLASK_DEBUG=1` is set
3. Try restarting the development server

### Browser Doesn't Open
1. Check your default browser settings
2. Manually navigate to http://localhost:5000
3. Check firewall settings

## 📝 Development Workflow

1. **Start development server**: Run `run_dev.bat` or `python dev_launcher.py`
2. **Make changes**: Edit your Python files, templates, or static files
3. **Save files**: The server automatically detects changes and reloads
4. **View changes**: Refresh your browser to see updates
5. **Debug**: Use the debug toolbar for interactive debugging

## 🔄 Hot Reloading Tips

- **Save frequently**: The server only reloads when you save files
- **Check console**: Watch the terminal for reload messages
- **Browser cache**: Hard refresh (Ctrl+F5) if changes don't appear
- **File watching**: Only Python files trigger full reloads

## 🛑 Stopping the Server

- Press `Ctrl+C` in the terminal
- Close the terminal window
- The server will stop gracefully

## 🚀 Production vs Development

### Development Mode
- Auto-reload enabled
- Debug mode on
- Detailed error messages
- Debug toolbar available
- Slower performance (acceptable for development)

### Production Mode
- No auto-reload
- Debug mode off
- Minimal error messages
- Optimized performance
- Security hardened

## 📚 Additional Resources

- [Flask Development Server](https://flask.palletsprojects.com/en/2.3.x/server/)
- [Flask Debug Mode](https://flask.palletsprojects.com/en/2.3.x/debugging/)
- [Flask Configuration](https://flask.palletsprojects.com/en/2.3.x/config/)

---

**Happy coding! 🎉** Your development environment is now set up for efficient web development with automatic reloading.
