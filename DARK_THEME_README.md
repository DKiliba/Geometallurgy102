# DANALYTICA Dark Theme

This package adds a professional dark blue theme to the DANALYTICA application, matching the design shown in the screenshot.

## Features

- **Dark Blue Theme**: Professional dark blue background with proper contrast
- **Gradient Metric Cards**: Beautiful gradient cards for metrics with icons
- **Data Quality Analysis**: Enhanced data quality section with styled metrics
- **Font Awesome Icons**: Integration of Font Awesome icons throughout the interface
- **Responsive Layout**: Properly styled for all screen sizes
- **Light/Dark Mode**: Support for both light and dark themes

## How to Use

### Option 1: Run with Dark Theme

Simply run the included batch file:

```
run_dark_theme.bat
```

This will launch DANALYTICA with the dark blue theme.

### Option 2: Manual Launch with Theme Selection

You can also manually launch the application with your preferred theme:

```
python launch_enhanced_geometrix.py --theme dark
```

or

```
python launch_enhanced_geometrix.py --theme light
```

## Screenshots

The dark theme includes:

1. Professional dark blue background
2. Colorful gradient metric cards with icons
3. Enhanced data quality analysis section
4. Styled data tables and inputs
5. Font Awesome icons for better visual hierarchy

## Customization

The theme colors are defined using CSS variables and can be easily customized in the `streamlit_enhancements.py` file.

## Requirements

- Streamlit
- Font Awesome (automatically loaded from CDN)
- Python 3.6+

## Notes

- The theme is applied at runtime and does not modify the original application files
- All functionality remains the same, only the appearance is enhanced
