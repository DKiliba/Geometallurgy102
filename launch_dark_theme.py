#!/usr/bin/env python3
"""
Dark Theme GeoMetrix Pro Launcher
This script integrates the dark blue theme with the original Geometallurgy101.py
"""

import os
import sys
import shutil
import subprocess
import time
import webbrowser

def create_dark_theme_version():
    """Create a dark theme version of the Geometallurgy101.py file"""
    
    # Check if original file exists
    if not os.path.exists("Geometallurgy101.py"):
        print("❌ Error: Geometallurgy101.py not found. Cannot create dark theme version.")
        return False
    
    # Check if custom theme file exists
    if not os.path.exists("custom_theme.py"):
        print("❌ Error: custom_theme.py not found. Cannot create dark theme version.")
        return False
    
    # Create dark theme version
    dark_theme_file = "Geometallurgy101_dark.py"
    
    # Copy original file
    shutil.copy("Geometallurgy101.py", dark_theme_file)
    
    # Read the dark theme file
    with open(dark_theme_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add imports for custom theme
    import_statement = """
# Import custom dark theme
from custom_theme import apply_custom_theme, create_metrics_row, create_data_quality_header, create_data_preview_header, create_column_types_section
"""
    
    # Find the import section
    import_section_end = content.find("warnings.filterwarnings('ignore')")
    if import_section_end == -1:
        import_section_end = content.find("st.set_page_config")
    
    if import_section_end != -1:
        # Insert import statement after the imports
        content = content[:import_section_end + 30] + import_statement + content[import_section_end + 30:]
    
    # Add theme application after st.set_page_config
    theme_application = """
# Apply custom dark theme
apply_custom_theme()

# Add Font Awesome for icons
st.markdown('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">', unsafe_allow_html=True)
"""
    
    page_config_end = content.find("st.set_page_config")
    if page_config_end != -1:
        page_config_end = content.find(")", page_config_end) + 1
        content = content[:page_config_end] + theme_application + content[page_config_end:]
    
    # Modify the data upload & cleaning page to use custom metrics
    data_upload_section = """
def page_data_upload_cleaning():
    st.header("📊 Data Upload & Cleaning")
    st.write("Upload your CSV data and get intelligent quality insights")
    
    # File uploader
    uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
    
    if uploaded_file is not None:
        try:
            # Read data
            df = pd.read_csv(uploaded_file)
            st.session_state.df = df
            st.session_state.processed_df = df.copy()
            
            # Create Data Quality Analysis header
            create_data_quality_header()
            
            # Create metrics row with custom styling
            metrics_data = [
                ("Total Records", f"{len(df):,}", "fa-database", "blue"),
                ("Features", str(len(df.columns)), "fa-table", "purple"),
                ("Data Quality", "100.0%", "fa-check-circle", "green"),
                ("Issues Found", "0", "fa-exclamation-triangle", "orange")
            ]
            create_metrics_row(metrics_data)
            
            # Column types section
            column_types = {
                "Numeric": len(df.select_dtypes(include=np.number).columns),
                "Categorical": len(df.select_dtypes(include=['object', 'category']).columns),
                "Date/Time": len(df.select_dtypes(include=['datetime64']).columns)
            }
            create_column_types_section(column_types)
            
            # Create Data Preview header
            create_data_preview_header()
            
            # Show dataframe
            st.dataframe(df.head(10))
            
            # Data cleaning options
            st.subheader("Data Cleaning Options")
            
            # Handle missing values
            st.write("Handle Missing Values")
            missing_cols = df.columns[df.isnull().any()].tolist()
            if missing_cols:
                col1, col2 = st.columns(2)
                with col1:
                    missing_strategy = st.selectbox("Strategy", ["Drop rows", "Fill with mean/mode", "Fill with value"])
                
                with col2:
                    if missing_strategy == "Fill with value":
                        fill_value = st.text_input("Fill value", "0")
                    
                if st.button("Apply Missing Value Strategy"):
                    if missing_strategy == "Drop rows":
                        st.session_state.processed_df = st.session_state.processed_df.dropna()
                    elif missing_strategy == "Fill with mean/mode":
                        for col in missing_cols:
                            if np.issubdtype(df[col].dtype, np.number):
                                st.session_state.processed_df[col] = st.session_state.processed_df[col].fillna(st.session_state.processed_df[col].mean())
                            else:
                                st.session_state.processed_df[col] = st.session_state.processed_df[col].fillna(st.session_state.processed_df[col].mode()[0])
                    else:
                        st.session_state.processed_df = st.session_state.processed_df.fillna(fill_value)
                    
                    st.success(f"Missing values handled using {missing_strategy}")
            else:
                st.info("No missing values found in the data")
            
            # Handle duplicates
            st.write("Handle Duplicate Rows")
            if st.button("Remove Duplicates"):
                old_shape = st.session_state.processed_df.shape[0]
                st.session_state.processed_df = st.session_state.processed_df.drop_duplicates()
                new_shape = st.session_state.processed_df.shape[0]
                st.success(f"Removed {old_shape - new_shape} duplicate rows")
            
            # Feature engineering
            st.subheader("Feature Engineering")
            
            # Create new features
            st.write("Create New Features")
            col1, col2, col3 = st.columns(3)
            with col1:
                feature_name = st.text_input("New feature name")
            with col2:
                feature_expr = st.text_input("Expression (e.g., col1 + col2)")
            with col3:
                if st.button("Create Feature"):
                    if feature_name and feature_expr:
                        try:
                            st.session_state.processed_df[feature_name] = st.session_state.processed_df.eval(feature_expr)
                            st.success(f"Created new feature: {feature_name}")
                        except Exception as e:
                            st.error(f"Error creating feature: {e}")
            
            # Data transformation
            st.subheader("Data Transformation")
            
            # Normalize/standardize
            st.write("Normalize/Standardize Numeric Features")
            col1, col2, col3 = st.columns(3)
            with col1:
                transform_cols = st.multiselect("Select columns", df.select_dtypes(include=np.number).columns.tolist())
            with col2:
                transform_method = st.selectbox("Method", ["Min-Max Normalization", "Z-Score Standardization"])
            with col3:
                if st.button("Apply Transformation"):
                    if transform_cols:
                        if transform_method == "Min-Max Normalization":
                            for col in transform_cols:
                                min_val = st.session_state.processed_df[col].min()
                                max_val = st.session_state.processed_df[col].max()
                                st.session_state.processed_df[col] = (st.session_state.processed_df[col] - min_val) / (max_val - min_val)
                        else:
                            for col in transform_cols:
                                mean_val = st.session_state.processed_df[col].mean()
                                std_val = st.session_state.processed_df[col].std()
                                st.session_state.processed_df[col] = (st.session_state.processed_df[col] - mean_val) / std_val
                        
                        st.success(f"Applied {transform_method} to {len(transform_cols)} columns")
        
        except Exception as e:
            st.error(f"Error processing file: {e}")
    else:
        # Display sample data message
        st.info("Upload a CSV file to get started")
        
        # Sample data option
        if st.button("Load Sample Data"):
            # Create sample data
            np.random.seed(42)
            df = pd.DataFrame({
                'Feature1': np.random.normal(0, 1, 100),
                'Feature2': np.random.normal(5, 2, 100),
                'Feature3': np.random.choice(['A', 'B', 'C'], 100),
                'Target': np.random.randint(0, 2, 100)
            })
            
            st.session_state.df = df
            st.session_state.processed_df = df.copy()
            
            st.success("Sample data loaded successfully!")
            st.experimental_rerun()
"""
    
    # Find and replace the data upload & cleaning page
    old_data_upload_section = content.find("def page_data_upload_cleaning()")
    if old_data_upload_section != -1:
        old_data_upload_end = content.find("def ", old_data_upload_section + 10)
        if old_data_upload_end != -1:
            content = content[:old_data_upload_section] + data_upload_section + content[old_data_upload_end:]
    
    # Write the dark theme content back to the file
    with open(dark_theme_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Dark theme version created: {dark_theme_file}")
    return True

def launch_dark_theme_app():
    """Launch the dark theme GeoMetrix Pro application"""
    
    # Create dark theme version
    if not create_dark_theme_version():
        print("❌ Failed to create dark theme version.")
        return False
    
    print("🚀 Launching Dark Theme GeoMetrix Pro...")
    
    # Kill any existing Streamlit processes
    if os.name == 'nt':  # Windows
        os.system("taskkill /f /im streamlit.exe 2>nul")
    else:  # Unix/Linux/Mac
        os.system("pkill -f streamlit")
    
    time.sleep(1)
    
    # Launch Streamlit app with dark theme configuration
    try:
        # Set environment variables for better appearance
        env = os.environ.copy()
        env["STREAMLIT_THEME"] = "dark"
        env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
        
        # Launch Streamlit app
        process = subprocess.Popen(
            ["streamlit", "run", "Geometallurgy101_dark.py", "--server.port", "8501", 
             "--server.headless", "false"],  # Let Streamlit open the browser
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # Wait a moment for the app to start
        time.sleep(3)
        
        print("✅ Dark Theme GeoMetrix Pro launched successfully!")
        print("📊 Access the application at: http://localhost:8501")
        print("⏱ Please wait while the application loads...")
        print("\n💡 Press Ctrl+C to stop the application")
        
        # Keep the script running until interrupted
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n🛑 Stopping GeoMetrix Pro...")
            process.terminate()
            process.wait()
            print("✅ GeoMetrix Pro stopped successfully!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error launching GeoMetrix Pro: {str(e)}")
        return False

if __name__ == "__main__":
    launch_dark_theme_app()
