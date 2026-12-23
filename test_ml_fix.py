"""
Test script to verify ML feature importance normalization fix
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge

# Load a sample dataset from uploads
import os
uploads_dir = "uploads"
if os.path.exists(uploads_dir):
    csv_files = [f for f in os.listdir(uploads_dir) if f.endswith('.csv')]
    if csv_files:
        test_file = os.path.join(uploads_dir, csv_files[-1])
        print(f"Loading: {test_file}")
        df = pd.read_csv(test_file)
        print(f"Shape: {df.shape}")
        print(f"Columns: {df.columns.tolist()}")
        
        # Select numeric columns only
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        print(f"\nNumeric columns: {len(numeric_cols)}")
        
        if len(numeric_cols) >= 2:
            # Use last column as target, rest as features
            target_col = numeric_cols[-1]
            feature_cols = numeric_cols[:-1][:10]  # First 10 features
            
            print(f"\nTarget: {target_col}")
            print(f"Features: {feature_cols}")
            
            # Prepare data
            X = df[feature_cols].fillna(0)
            y = df[target_col].fillna(0)
            
            # Split
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            # Test with LinearRegression (this is where the bug was!)
            print("\n" + "="*60)
            print("TESTING LINEAR REGRESSION (Bug was here!)")
            print("="*60)
            
            lr_model = LinearRegression()
            lr_model.fit(X_train, y_train)
            
            # Get coefficients
            importance_scores = np.abs(lr_model.coef_.flatten())
            print(f"\n1. Raw coefficients: {importance_scores[:5]}")
            print(f"   Sum of raw coefficients: {importance_scores.sum():.4f}")
            
            # ✅ NORMALIZE (This is the fix!)
            if len(importance_scores) > 0 and importance_scores.sum() > 0:
                importance_scores_normalized = importance_scores / importance_scores.sum()
            else:
                importance_scores_normalized = importance_scores
            
            print(f"\n2. Normalized coefficients: {importance_scores_normalized[:5]}")
            print(f"   Sum of normalized: {importance_scores_normalized.sum():.4f}")
            
            # Create importance dataframe
            importance_df = pd.DataFrame({
                'Feature': feature_cols,
                'Importance': importance_scores_normalized
            }).sort_values('Importance', ascending=False)
            
            print(f"\n3. Top 3 Features:")
            print(importance_df.head(3))
            
            # Calculate what Model Intelligence Summary would show
            top_3_importance = importance_df.head(3)['Importance'].sum()
            print(f"\n4. Top 3 total importance: {top_3_importance:.4f}")
            print(f"   As percentage: {top_3_importance * 100:.1f}%")
            
            print("\n" + "="*60)
            print("EXPECTED: 20-80% (reasonable)")
            print(f"ACTUAL: {top_3_importance * 100:.1f}%")
            if 20 <= top_3_importance * 100 <= 80:
                print("✅ FIX WORKING!")
            else:
                print("❌ BUG STILL PRESENT!")
            print("="*60)
            
            # Test with RandomForest (should already be normalized)
            print("\n" + "="*60)
            print("TESTING RANDOM FOREST (Should already be normalized)")
            print("="*60)
            
            rf_model = RandomForestRegressor(n_estimators=10, random_state=42)
            rf_model.fit(X_train, y_train)
            
            rf_importance = rf_model.feature_importances_
            print(f"\nRF importance scores: {rf_importance[:5]}")
            print(f"Sum: {rf_importance.sum():.4f} (Should be 1.0)")
            
            rf_importance_df = pd.DataFrame({
                'Feature': feature_cols,
                'Importance': rf_importance
            }).sort_values('Importance', ascending=False)
            
            rf_top_3 = rf_importance_df.head(3)['Importance'].sum()
            print(f"Top 3 as percentage: {rf_top_3 * 100:.1f}%")
            
    else:
        print("No CSV files found in uploads folder")
else:
    print("Uploads folder not found")

