# Flowmind ML Model - Cognitive Load Predictor

A machine learning model that predicts user cognitive overload based on behavioral data (keystrokes, scroll speed, mouse idle time, and tab switches).

## Overview

The model uses a **Random Forest classifier** to predict whether a user is in a state of cognitive overload based on their activity patterns. This can be used to trigger interventions, recommendations, or focus-assist features.

## Features

- 🤖 **Random Forest Classifier** - Robust ensemble learning model
- 📊 **Behavioral Analysis** - Analyzes keystrokes, scrolling, mouse movement, and tab switching
- 🏷️ **Automatic Labeling** - Cognitive load labels based on activity patterns
- 📈 **Comprehensive Metrics** - Accuracy, precision, recall, F1-score, confusion matrix
- 🎯 **Feature Importance** - Shows which behaviors matter most
- 💾 **Model Persistence** - Save and load trained models using joblib

## Installation

### 1. Install Dependencies

```bash
cd ml_model
pip install -r requirements.txt
```

### 2. Collect Activity Data

Make sure you have activity data in the backend database:

```bash
# Start the FastAPI backend
cd backend
python main.py

# Or use uvicorn with reload
uvicorn main:app --reload
```

Browse normally with the Chrome extension active to collect behavioral data. The `/track` endpoint will save data to `flowmind.db`.

### 3. Train the Model

```bash
cd ml_model
python train_model.py
```

**Example Output:**
```
============================================================
  🧠 Flowmind Cognitive Load ML Model Training
============================================================
✅ Connected to database: ../backend/flowmind.db
✅ Loaded 125 records from database

📊 Label Distribution:
  Normal (0): 95 (76.0%)
  Overloaded (1): 30 (24.0%)

📈 Data Preprocessing:
  Features shape: (125, 5)
  Labels shape: (125,)
  Feature columns: ['keystrokes', 'scroll_speed', 'mouse_idle_time', 'tab_switches', 'tab_active']

🤖 Training Random Forest Classifier...
  Training set size: 100
  Testing set size: 25

✅ Model Training Complete!
  Accuracy: 0.8800

📋 Classification Report:
              precision    recall  f1-score   support
      Normal       0.86      0.96      0.91        18
  Overloaded       0.80      0.58      0.67         7

🎯 Feature Importance:
  mouse_idle_time: 0.3845
  tab_switches: 0.2601
  keystrokes: 0.1956
  scroll_speed: 0.1248
  tab_active: 0.0350

💾 Model saved successfully!
  Path: ./model.pkl
  Size: 245.32 KB

✅ Model loaded successfully from ./model.pkl

🔮 Sample Predictions:
  Sample 1: 🟢 Normal (confidence: 89.45%)
  Sample 2: 🔴 Overloaded (confidence: 78.92%)
```

## Cognitive Overload Detection Rules

The model labels activity as **overloaded (1)** when ALL of these conditions are met:

```
keystrokes < 5              → Very low typing activity
AND
mouse_idle_time > 30        → Mouse hasn't moved for >30 seconds
AND
tab_switches > 3            → Frequent tab switching
```

Otherwise, the activity is labeled as **normal (0)**.

This combination suggests the user is:
- Not actively typing (stuck/thinking)
- Not moving the mouse (frozen/distracted)
- Frequently switching contexts (multitasking/lost)

## Model Architecture

### Random Forest Configuration
- **n_estimators**: 100 trees
- **max_depth**: 10 (prevents overfitting)
- **min_samples_split**: 5
- **min_samples_leaf**: 2
- **class_weight**: 'balanced' (handles imbalanced dataset)

### Input Features
1. **keystrokes** - Number of keypresses in the period
2. **scroll_speed** - Speed of scrolling (pixels/second)
3. **mouse_idle_time** - Seconds since last mouse movement
4. **tab_switches** - Total tab focus changes
5. **tab_active** - Is the tab currently active (1/0)

### Output
- **0** = Normal state
- **1** = Cognitively overloaded

## File Structure

```
ml_model/
├── train_model.py           # Main training script
├── model.pkl                # Trained model (created after training)
├── requirements.txt         # Python dependencies
├── README.md               # This file
└── predictions.py          # (Optional) Inference script
```

## Usage Examples

### Example 1: Train on Collected Data

```bash
python train_model.py
```

### Example 2: Make Predictions (Python)

```python
import joblib
import pandas as pd

# Load the trained model
model = joblib.load('model.pkl')

# Prepare sample data
sample_data = pd.DataFrame({
    'keystrokes': [2],
    'scroll_speed': [50.5],
    'mouse_idle_time': [15],
    'tab_switches': [4],
    'tab_active': [1]
})

# Make prediction
prediction = model.predict(sample_data)[0]
probability = model.predict_proba(sample_data)[0]

print(f"Prediction: {prediction}")  # 1 = overloaded
print(f"Confidence: {max(probability):.2%}")
```

### Example 3: Real-time Integration with Backend

```python
# Add to backend main.py
from ml_model.train_model import load_and_test_model
import joblib

# Load model at startup
model = joblib.load('./ml_model/model.pkl')

@app.post('/predict')
def predict_cognitive_load(data: dict):
    """Predict cognitive load from activity data"""
    import pandas as pd
    
    sample = pd.DataFrame([data])
    prediction = model.predict(sample)[0]
    probability = model.predict_proba(sample)[0][prediction]
    
    return {
        'prediction': int(prediction),
        'label': 'overloaded' if prediction == 1 else 'normal',
        'confidence': float(probability)
    }
```

## Performance Metrics Explained

### Accuracy
Overall correctness of predictions. Higher is better (0-1 scale).

### Precision
When the model predicts "overloaded", how often is it correct?

### Recall
Of all actual overloaded cases, how many did the model catch?

### F1-Score
Harmonic mean of precision and recall. Balanced metric for imbalanced data.

### Confusion Matrix
- **True Negatives (TN)**: Correctly predicted normal
- **False Positives (FP)**: Predicted overloaded but was normal
- **False Negatives (FN)**: Missed overloaded cases
- **True Positives (TP)**: Correctly predicted overloaded

## Improving Model Accuracy

1. **Collect More Data**
   - Run the extension for longer periods
   - Capture diverse activity patterns
   - Aim for at least 500+ samples

2. **Collect Balanced Data**
   - Get roughly equal normal and overloaded samples
   - Current model works with ~20-80% imbalance

3. **Adjust Thresholds**
   - Modify the overload detection rules in `create_labels()`
   - Base thresholds on actual user research

4. **Feature Engineering**
   - Add time-of-day features
   - Add smoothed/rolling averages
   - Add keyboard speed metrics

5. **Hyperparameter Tuning**
   - Use GridSearchCV to find optimal parameters
   - Experiment with different max_depth values
   - Try different numbers of estimators

## Troubleshooting

### "No data to train on"
**Solution:** Run the Chrome extension and backend for several minutes to collect data.

```bash
# Backend running
cd backend
python main.py

# Then visit websites with the extension active
```

### "Not enough samples for balanced training"
**Solution:** Collect more activity data. Aim for at least 50+ samples, preferably 100+.

### Model Accuracy Too Low
**Solution:** 
1. Collect more diverse data
2. Adjust the overload detection thresholds
3. Try different model parameters
4. Engineer new features

## Next Steps

1. ✅ **Collect Baseline Data** - Run the extension to gather activity data
2. ✅ **Train Initial Model** - `python train_model.py`
3. ⬜ **Evaluate Performance** - Check accuracy metrics
4. ⬜ **Deploy to Backend** - Add `/predict` endpoint
5. ⬜ **Real-time Predictions** - Use model in the extension
6. ⬜ **A/B Testing** - Measure impact on user productivity

## Technical Stack

- **scikit-learn** - Machine learning framework
- **pandas** - Data manipulation and analysis
- **numpy** - Numerical computing
- **joblib** - Model serialization
- **sqlite3** - Database (built-in)

## Performance Characteristics

- **Training Time**: ~1-5 seconds (depends on data size)
- **Prediction Time**: <1ms per sample
- **Model Size**: ~200-300 KB

## References

- [scikit-learn Random Forest](https://scikit-learn.org/stable/modules/ensemble.html#forest)
- [Cognitive Load Theory](https://en.wikipedia.org/wiki/Cognitive_load#cite_note-Sweller-1988)
- [User Activity Monitoring](https://en.wikipedia.org/wiki/Activity_monitor)

## License

MIT License - Use freely in your projects

## Questions?

Check the main Flowmind README for overall project documentation and setup guides.
