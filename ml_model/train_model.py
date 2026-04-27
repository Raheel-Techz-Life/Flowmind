"""
Flowmind ML Model Training Script
Reads behavioral data from SQLite database, creates cognitive load labels,
and trains a Random Forest classifier to predict cognitive overload.
"""

import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import joblib
import os
from datetime import datetime

# Configuration
DB_PATH = '../backend/flowmind.db'
MODEL_OUTPUT_PATH = './model.pkl'
SCALER_OUTPUT_PATH = './scaler.pkl'

def connect_database():
    """Connect to SQLite database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        print(f"✅ Connected to database: {DB_PATH}")
        return conn
    except sqlite3.Error as e:
        print(f"❌ Database connection error: {e}")
        return None

def load_data(conn):
    """Load activity data from database"""
    try:
        query = """
        SELECT keystrokes, scroll_speed, mouse_idle_time, tab_switches, tab_active
        FROM activity_logs
        """
        df = pd.read_sql_query(query, conn)
        print(f"✅ Loaded {len(df)} records from database")
        return df
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return None

def create_labels(df):
    """
    Create cognitive load labels based on activity patterns
    
    Overloaded (1) if:
    - keystrokes < 5 (very low typing activity)
    - AND mouse_idle_time > 30 (mouse hasn't moved for 30+ seconds)
    - AND tab_switches > 3 (switching tabs frequently)
    
    Otherwise Normal (0)
    """
    conditions = (
        (df['keystrokes'] < 5) & 
        (df['mouse_idle_time'] > 30) & 
        (df['tab_switches'] > 3)
    )
    
    df['cognitive_load_label'] = conditions.astype(int)
    
    overloaded_count = (df['cognitive_load_label'] == 1).sum()
    normal_count = (df['cognitive_load_label'] == 0).sum()
    
    print(f"\n📊 Label Distribution:")
    print(f"  Normal (0): {normal_count} ({normal_count/len(df)*100:.1f}%)")
    print(f"  Overloaded (1): {overloaded_count} ({overloaded_count/len(df)*100:.1f}%)")
    
    return df

def preprocess_data(df):
    """Prepare data for model training"""
    # Handle missing values
    df = df.fillna(df.mean(numeric_only=True))
    
    # Separate features and labels
    X = df[['keystrokes', 'scroll_speed', 'mouse_idle_time', 'tab_switches', 'tab_active']]
    y = df['cognitive_load_label']
    
    print(f"\n📈 Data Preprocessing:")
    print(f"  Features shape: {X.shape}")
    print(f"  Labels shape: {y.shape}")
    print(f"  Feature columns: {list(X.columns)}")
    
    return X, y

def train_model(X, y):
    """Train Random Forest classifier"""
    print(f"\n🤖 Training Random Forest Classifier...")
    
    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"  Training set size: {len(X_train)}")
    print(f"  Testing set size: {len(X_test)}")
    
    # Create and train Random Forest model
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced'
    )
    
    model.fit(X_train, y_train)
    
    # Make predictions
    y_pred = model.predict(X_test)
    
    # Evaluate model
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"\n✅ Model Training Complete!")
    print(f"  Accuracy: {accuracy:.4f}")
    
    # Print classification report
    print(f"\n📋 Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['Normal', 'Overloaded']))
    
    # Print confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print(f"\n🔀 Confusion Matrix:")
    print(f"  True Negatives:  {cm[0][0]}")
    print(f"  False Positives: {cm[0][1]}")
    print(f"  False Negatives: {cm[1][0]}")
    print(f"  True Positives:  {cm[1][1]}")
    
    # Feature importance
    feature_importance = pd.DataFrame(
        model.feature_importances_,
        index=X.columns,
        columns=['importance']
    ).sort_values('importance', ascending=False)
    
    print(f"\n🎯 Feature Importance:")
    for feature, importance in feature_importance.iterrows():
        print(f"  {feature}: {importance['importance']:.4f}")
    
    return model, accuracy, feature_importance

def save_model(model, output_path):
    """Save trained model using joblib"""
    try:
        joblib.dump(model, output_path)
        file_size = os.path.getsize(output_path) / 1024  # KB
        print(f"\n💾 Model saved successfully!")
        print(f"  Path: {output_path}")
        print(f"  Size: {file_size:.2f} KB")
        return True
    except Exception as e:
        print(f"❌ Error saving model: {e}")
        return False

def load_and_test_model(model_path, X_sample):
    """Load saved model and make predictions"""
    try:
        loaded_model = joblib.load(model_path)
        print(f"\n✅ Model loaded successfully from {model_path}")
        
        # Make sample predictions
        if len(X_sample) > 0:
            predictions = loaded_model.predict(X_sample.head())
            probabilities = loaded_model.predict_proba(X_sample.head())
            
            print(f"\n🔮 Sample Predictions:")
            for idx, (pred, proba) in enumerate(zip(predictions, probabilities)):
                label = "🔴 Overloaded" if pred == 1 else "🟢 Normal"
                print(f"  Sample {idx+1}: {label} (confidence: {max(proba):.2%})")
        
        return loaded_model
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return None

def main():
    """Main execution flow"""
    print("=" * 60)
    print("  🧠 Flowmind Cognitive Load ML Model Training")
    print("=" * 60)
    
    # Step 1: Connect to database
    conn = connect_database()
    if conn is None:
        return False
    
    # Step 2: Load data
    df = load_data(conn)
    if df is None or len(df) == 0:
        print("❌ No data to train on. Start tracking activity first!")
        conn.close()
        return False
    
    # Step 3: Create labels
    df = create_labels(df)
    
    # Step 4: Check if we have enough samples of both classes
    if (df['cognitive_load_label'] == 1).sum() < 2 or (df['cognitive_load_label'] == 0).sum() < 2:
        print("⚠️  Warning: Not enough samples for balanced training")
        print("   Continue tracking activity to collect more data")
    
    # Step 5: Preprocess data
    X, y = preprocess_data(df)
    
    # Step 6: Train model
    model, accuracy, feature_importance = train_model(X, y)
    
    # Step 7: Save model
    save_model(model, MODEL_OUTPUT_PATH)
    
    # Step 8: Test saved model
    load_and_test_model(MODEL_OUTPUT_PATH, X)
    
    # Close database connection
    conn.close()
    
    print("\n" + "=" * 60)
    print("  ✨ Training Complete!")
    print("=" * 60)
    print(f"\nNext steps:")
    print(f"1. Use model.pkl for real-time predictions")
    print(f"2. Integrate with backend API via /predict endpoint")
    print(f"3. Continue collecting activity data to improve model accuracy")
    print()
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
