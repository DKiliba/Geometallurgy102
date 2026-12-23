#!/usr/bin/env python3
"""
Enhanced GeoMetrix Pro Launcher
This script integrates enhanced charts and styling with the original Geometallurgy101.py
"""

import os
import sys
import shutil
import subprocess
import time
import webbrowser

def create_enhanced_version():
    """Create an enhanced version of the Geometallurgy101.py file"""
    
    # Check if original file exists
    if not os.path.exists("Geometallurgy101.py"):
        print("❌ Error: Geometallurgy101.py not found. Cannot create enhanced version.")
        return False
    
    # Check if enhanced charts file exists
    if not os.path.exists("enhanced_charts.py"):
        print("❌ Error: enhanced_charts.py not found. Cannot create enhanced version.")
        return False
    
    # Check if streamlit_enhancements.py exists
    if not os.path.exists("streamlit_enhancements.py"):
        print("❌ Error: streamlit_enhancements.py not found. Cannot create enhanced version.")
        return False
    
    # Create enhanced version
    enhanced_file = "Geometallurgy101_enhanced.py"
    
    # Copy original file
    shutil.copy("Geometallurgy101.py", enhanced_file)
    
    # Read the enhanced file
    with open(enhanced_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add imports for enhanced charts
    import_statement = """
# Import enhanced charts
try:
    from enhanced_charts import (
        apply_chart_theme,
        feature_importance_chart,
        feature_interaction_chart,
        shap_summary_plot,
        pca_visualization,
        correlation_network,
        feature_target_relationship,
        reverse_engineering_chart,
        multi_feature_sensitivity
    )
    ENHANCED_CHARTS_AVAILABLE = True
except ImportError:
    ENHANCED_CHARTS_AVAILABLE = False
"""
    
    # Find the import section
    import_section_end = content.find("warnings.filterwarnings('ignore')")
    if import_section_end == -1:
        import_section_end = content.find("st.set_page_config")
    
    if import_section_end != -1:
        # Insert import statement after the imports
        content = content[:import_section_end + 30] + import_statement + content[import_section_end + 30:]
    
    # Enhance feature importance visualization
    feature_importance_section = """
            if len(importance_scores) > 0:
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_scores
                }).sort_values('Importance', ascending=False)
                
                # Feature Importance Plot
                if ENHANCED_CHARTS_AVAILABLE:
                    # Use enhanced feature importance chart
                    fig_importance, _ = feature_importance_chart(st.session_state.best_model, feature_names, X_test)
                else:
                    fig_importance = px.bar(
                        importance_df, 
                        x='Importance', 
                        y='Feature', 
                        orientation='h',
                        title="Feature Importance Ranking",
                        color='Importance',
                        color_continuous_scale='viridis'
                    )
                    fig_importance.update_layout(yaxis={'categoryorder':'total ascending'})
                
                st.plotly_chart(fig_importance, use_container_width=True)
"""
    
    # Find and replace the feature importance section
    old_feature_importance_section = """
            if len(importance_scores) > 0:
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_scores
                }).sort_values('Importance', ascending=False)
                
                # Feature Importance Plot
                fig_importance = px.bar(
                    importance_df, 
                    x='Importance', 
                    y='Feature', 
                    orientation='h',
                    title="Feature Importance Ranking",
                    color='Importance',
                    color_continuous_scale='viridis'
                )
                fig_importance.update_layout(yaxis={'categoryorder':'total ascending'})
                st.plotly_chart(fig_importance, use_container_width=True)
"""
    
    content = content.replace(old_feature_importance_section, feature_importance_section)
    
    # Add feature interaction analysis
    feature_interaction_section = """
                # Feature Interaction Analysis
                st.subheader("🔄 Feature Interaction Analysis")
                st.write("How features work together:")
                
                if len(feature_names) >= 2:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        feature1 = st.selectbox("Select first feature:", feature_names)
                    
                    with col2:
                        remaining_features = [f for f in feature_names if f != feature1]
                        feature2 = st.selectbox("Select second feature:", remaining_features)
                    
                    if ENHANCED_CHARTS_AVAILABLE:
                        # Use enhanced feature interaction chart
                        fig_interaction = feature_interaction_chart(df, feature1, feature2, target)
                    else:
                        # Basic interaction plot
                        fig_interaction = px.scatter(
                            df, 
                            x=feature1, 
                            y=feature2, 
                            color=target,
                            title=f"Feature Interaction: {feature1} vs {feature2}"
                        )
                    
                    st.plotly_chart(fig_interaction, use_container_width=True)
                    
                    # Show correlation
                    correlation = df[[feature1, feature2]].corr().iloc[0, 1]
                    correlation_color = "blue" if correlation > 0 else "red"
                    
                    st.markdown(f"<div style='background-color: rgba(240, 240, 240, 0.8); padding: 10px; border-radius: 5px;'>"
                                f"<b>{feature1}</b> and <b>{feature2}</b> show "
                                f"<span style='color: {correlation_color};'><b>{abs(correlation):.3f}</b> "
                                f"{'positive' if correlation > 0 else 'negative'} correlation</span> - "
                                f"{'may provide complementary information' if abs(correlation) < 0.7 else 'may be redundant'}"
                                f"</div>", unsafe_allow_html=True)
                else:
                    st.info("Need at least two features for interaction analysis")
                
                # SHAP Analysis
                st.subheader("🔍 SHAP Feature Analysis")
                
                if ENHANCED_CHARTS_AVAILABLE:
                    if st.button("Generate SHAP Analysis"):
                        with st.spinner("Generating SHAP analysis..."):
                            try:
                                # Create SHAP plot
                                shap_plot = shap_summary_plot(st.session_state.best_model, X_test, feature_names)
                                if shap_plot:
                                    st.pyplot(shap_plot)
                            except Exception as e:
                                st.error(f"Error generating SHAP plot: {str(e)}")
                                st.info("💡 Tip: Install 'shap' package for advanced SHAP analysis: pip install shap")
                else:
                    st.info("💡 Install enhanced charts for SHAP visualization: pip install shap")
"""
    
    # Find a good place to insert the feature interaction section
    ai_generated_explanations = "# AI-Generated Explanations for Top Features"
    if ai_generated_explanations in content:
        # Insert feature interaction section before AI-generated explanations
        content = content.replace(ai_generated_explanations, feature_interaction_section + "\n                " + ai_generated_explanations)
    
    # Add PCA visualization to the ML section
    pca_visualization_section = """
                # PCA Visualization
                st.subheader("🧩 PCA Visualization")
                
                if len(feature_names) >= 2:
                    n_components = min(3, len(feature_names))
                    
                    if ENHANCED_CHARTS_AVAILABLE:
                        # Use enhanced PCA visualization
                        fig_pca = pca_visualization(X, y, n_components)
                        st.plotly_chart(fig_pca, use_container_width=True)
                    else:
                        # Basic PCA
                        from sklearn.decomposition import PCA
                        from sklearn.preprocessing import StandardScaler
                        
                        # Standardize data
                        scaler = StandardScaler()
                        X_scaled = scaler.fit_transform(X)
                        
                        # Apply PCA
                        pca = PCA(n_components=n_components)
                        X_pca = pca.fit_transform(X_scaled)
                        
                        # Create dataframe for plotting
                        pca_df = pd.DataFrame(X_pca, columns=[f'PC{i+1}' for i in range(n_components)])
                        pca_df['target'] = y
                        
                        # Create figure
                        if n_components == 2:
                            fig_pca = px.scatter(
                                pca_df,
                                x='PC1',
                                y='PC2',
                                color='target',
                                title="PCA: Principal Component Analysis"
                            )
                        else:
                            fig_pca = px.scatter_3d(
                                pca_df,
                                x='PC1',
                                y='PC2',
                                z='PC3',
                                color='target',
                                title="PCA: Principal Component Analysis (3D)"
                            )
                        
                        st.plotly_chart(fig_pca, use_container_width=True)
                        
                        # Show explained variance
                        st.write(f"Explained variance: {pca.explained_variance_ratio_.sum():.2%}")
                else:
                    st.info("Need at least two features for PCA visualization")
"""
    
    # Find a good place to insert the PCA visualization section
    model_performance_section = "# Model Performance"
    if model_performance_section in content:
        # Insert PCA visualization section before model performance section
        content = content.replace(model_performance_section, pca_visualization_section + "\n                " + model_performance_section)
    
    # Enhance reverse engineering section
    reverse_engineering_section = """
        # Ready for Reverse Engineering?
        st.subheader("🧠 Ready for Reverse Engineering?")
        st.write("Now that you have a trained model, you can use AI-powered reverse engineering!")
        
        if ENHANCED_CHARTS_AVAILABLE:
            # Enhanced reverse engineering preview
            feature_ranges = []
            for feature in st.session_state.ml_feature_names:
                if feature in df.columns:
                    feature_ranges.append((df[feature].min(), df[feature].max()))
                else:
                    feature_ranges.append((0, 1))  # Default range
            
            # Select a feature to vary
            feature_to_vary = st.selectbox("Select a feature to analyze:", st.session_state.ml_feature_names)
            feature_idx = st.session_state.ml_feature_names.index(feature_to_vary)
            
            # Get current prediction as target
            base_sample = np.zeros((1, len(st.session_state.ml_feature_names)))
            for i, (feature, (min_val, max_val)) in enumerate(zip(st.session_state.ml_feature_names, feature_ranges)):
                base_sample[0, i] = (min_val + max_val) / 2
            
            base_prediction = st.session_state.best_model.predict(base_sample)[0]
            
            # Create reverse engineering chart
            fig_re = reverse_engineering_chart(
                st.session_state.best_model, 
                st.session_state.ml_feature_names, 
                feature_ranges, 
                base_prediction, 
                feature_to_vary
            )
            
            st.plotly_chart(fig_re, use_container_width=True)
        
        # Button to go to reverse engineering page
        if st.button("🧠 Go to AI Reverse Engineering", type="primary"):
            st.session_state.page = "🧠 AI Reverse Engineering"
            st.experimental_rerun()
"""
    
    # Find a good place to insert the reverse engineering section
    overall_model_insights = "# Overall Model Insights"
    if overall_model_insights in content:
        # Insert reverse engineering section after overall model insights
        content = content.replace(overall_model_insights, overall_model_insights + "\n\n                " + reverse_engineering_section)
    
    # Write the enhanced content back to the file
    with open(enhanced_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Enhanced version created: {enhanced_file}")
    return True

def launch_enhanced_app(theme="light"):
    """Launch the enhanced GeoMetrix Pro application
    
    Args:
        theme (str): Theme to use, either "light" or "dark"
    """
    
    # Create enhanced version
    if not create_enhanced_version():
        print("❌ Failed to create enhanced version.")
        return False
    
    print(f"🚀 Launching Enhanced GeoMetrix Pro with {theme} theme...")
    
    # Kill any existing Streamlit processes
    if os.name == 'nt':  # Windows
        os.system("taskkill /f /im streamlit.exe 2>nul")
    else:  # Unix/Linux/Mac
        os.system("pkill -f streamlit")
    
    time.sleep(1)
    
    # Launch Streamlit app with enhanced configuration
    try:
        # Set environment variables for better appearance
        env = os.environ.copy()
        env["STREAMLIT_THEME"] = theme
        env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
        env["GEOMETRIX_THEME"] = theme
        
        # Launch Streamlit app - open browser automatically
        process = subprocess.Popen(
            ["streamlit", "run", "Geometallurgy101_enhanced.py", "--server.port", "8501", 
             "--server.headless", "false"],  # Let Streamlit open the browser
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # Wait a moment for the app to start
        time.sleep(3)
        
        # Don't open browser manually - Streamlit will do it
        
        print("✅ GeoMetrix Pro launched successfully!")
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

def parse_arguments():
    """Parse command line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Launch enhanced GeoMetrix Pro")
    parser.add_argument("--theme", choices=["light", "dark"], default="light", 
                        help="Choose theme: light or dark (default: light)")
    
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_arguments()
    launch_enhanced_app(theme=args.theme)
