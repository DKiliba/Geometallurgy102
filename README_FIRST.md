# DANALYTICA Installation Guide

## Important: Dependency Installation

DANALYTICA requires several Python packages that may need compilation tools. For the best experience, follow these installation steps:

### For Windows Users

1. Run the installer first:
   ```
   .\install_dependencies.bat
   ```

   This script will:
   - Install core dependencies from pre-compiled packages
   - Set up the dark theme
   - Prepare your environment

2. If you encounter any errors (especially with pandas or numpy), you have two options:

   **Option A: Use Pre-installed Anaconda**
   - Install Anaconda/Miniconda from https://www.anaconda.com/download
   - Create a new environment: `conda create -n geometrix python=3.9`
   - Activate it: `conda activate geometrix`
   - Install dependencies: `conda install pandas numpy matplotlib scikit-learn streamlit flask`
   - Then run: `pip install -r simplified_requirements.txt --no-deps`

   **Option B: Install Visual Studio Build Tools**
   - Download VS Build Tools from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Select "Desktop Development with C++" during installation
   - Run the installer again: `.\install_dependencies.bat`

### For Linux/Mac Users

1. Install build dependencies:
   ```
   # Ubuntu/Debian
   sudo apt-get install build-essential python3-dev

   # Mac
   xcode-select --install
   ```

2. Run the installer:
   ```
   bash install_dependencies.sh
   ```

## Running DANALYTICA

After successful installation:

```
.\launch_danalytica.bat
```

This will start the DANALYTICA Enterprise platform with both web interface and analytics dashboard.

## Troubleshooting

If you encounter any issues:

1. Make sure Python 3.8+ is installed and in your PATH
2. Try running with the minimum dependencies: `python launch_danalytica.py --mode desktop`
3. Check the logs directory for error messages

For assistance, please contact support@localhost
