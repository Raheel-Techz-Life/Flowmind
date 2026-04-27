# ML Model Quick Start Guide

## 📊 Complete Workflow

### Step 1: Collect Activity Data

Make sure your Flowmind system is running and collecting data:

```bash
# Terminal 1: Start FastAPI backend
cd backend
python main.py

# The server runs at http://127.0.0.1:8000
```

Use the Chrome extension to collect activity data by:
- Browsing normally with the extension active
- Let it run for at least 5-10 minutes to collect diverse samples
- Visit different websites to capture varied behavior patterns

**Check collected data:**
- Go to http://127.0.0.1:8000/docs
- Try the `/data` endpoint to see all logged activity
- Or use `/data/summary` for statistics

### Step 2: Install ML Model Dependencies

```bash
cd ml_model
pip install -r requirements.txt
```

### Step 3: Train the Model

```bash
cd ml_model
python train_model.py
```

**Output:**
```
============================================================
  🧠 Flowmind Cognitive Load ML Model Training
============================================================
✅ Connected to database: ../backend/flowmind.db
✅ Loaded 125 records from database

📊 Label Distribution:
  Normal (0): 95 (76.0%)
  Overloaded (1): 30 (24.0%)

✅ Model Training Complete!
  Accuracy: 0.88

💾 Model saved successfully!
  Path: ./model.pkl
```

### Step 4: Use the Model for Predictions

#### Option A: Test with Examples
```bash
python predict.py
```

#### Option B: Interactive Mode
```bash
python predict.py --interactive
```

#### Option C: Use in Python Code
```python
import joblib
import pandas as pd

# Load model
model = joblib.load('ml_model/model.pkl')

# Make prediction
data = pd.DataFrame({
    'keystrokes': [10],
    'scroll_speed': [100.0],
    'mouse_idle_time': [8],
    'tab_switches': [2],
    'tab_active': [1]
})

prediction = model.predict(data)[0]  # 0 = Normal, 1 = Overloaded
confidence = model.predict_proba(data)[0]
print(f"Prediction: {prediction}, Confidence: {max(confidence):.2%}")
```

## 🎯 Understanding the Model

### Cognitive Overload Criteria

The model detects overload when ALL three conditions are met:

1. **Low Typing Activity** (`keystrokes < 5`)
   - Suggests stuck or thinking
   - Not actively typing

2. **High Mouse Idle Time** (`mouse_idle_time > 30`)
   - Mouse hasn't moved for >10 seconds
   - User is frozen or distracted

3. **Frequent Tab Switching** (`tab_switches > 3`)
   - Switching contexts rapidly
   - Sign of multitasking or confusion

**Example Scenario:**
- User browses Wikipedia
- Quickly switches between 5 tabs
- Doesn't type anything for 15 seconds
- Doesn't move mouse for 12 seconds
- → Prediction: 🔴 **OVERLOADED**

### Accuracy Metrics

- **Accuracy**: Overall correctness (e.g., 88% = 88 out of 100 correct)
- **Precision**: When model says "overloaded", how often is it right?
- **Recall**: How many actual overload cases does the model catch?
- **F1-Score**: Balance between precision and recall

## 📈 Improving Model Performance

### Issue: Low Accuracy

**Solutions:**
1. Collect more data (aim for 500+ samples)
2. Ensure balanced dataset (~50% normal, ~50% overloaded)
3. Adjust overload thresholds in `train_model.py`

### Issue: Too Many False Positives

**Solutions:**
1. Increase thresholds (e.g., `keystrokes < 3`, `mouse_idle_time > 15`)
2. Add more features (typing speed, scroll smoothness)
3. Collect more "normal" samples

### Issue: Too Many False Negatives

**Solutions:**
1. Decrease thresholds (e.g., `keystrokes < 8`, `mouse_idle_time > 5`)
2. Add penalty weight for missed overload cases
3. Collect more edge cases

## 🔧 Customization

### Change Overload Detection Rules

Edit `train_model.py`:

```python
def create_labels(df):
    conditions = (
        (df['keystrokes'] < 5) &        # ← Change this
        (df['mouse_idle_time'] > 30) &  # ← Or this (30 second threshold)
        (df['tab_switches'] > 3)        # ← Or this
    )
    df['cognitive_load_label'] = conditions.astype(int)
    return df
```

### Add More Features

Edit `train_model.py` and `predict.py`:

```python
# Add features like:
# - Time of day
# - Day of week
# - Application type
# - Typing speed
# - Scroll smoothness
```

## 📦 File Structure

```
ml_model/
├── train_model.py          # Train the model
├── predict.py              # Make predictions
├── model.pkl               # Trained model (created after training)
├── requirements.txt        # Dependencies
└── README.md              # Full documentation
```

## ⚡ Common Commands

```bash
# Install dependencies
pip install -r ml_model/requirements.txt

# Train model
python ml_model/train_model.py

# Make test predictions
python ml_model/predict.py

# Interactive prediction
python ml_model/predict.py --interactive
```

## 🚀 Integration with Backend

### Add Prediction Endpoint

Add to `backend/main.py`:

```python
import joblib

# Load model at startup
model = joblib.load('./ml_model/model.pkl')

@app.post("/predict")
async def predict_cognitive_load(data: ActivityData, db: Session = Depends(get_db)):
    """Predict cognitive load from activity data"""
    import pandas as pd
    
    sample = pd.DataFrame([{
        'keystrokes': data.keystrokes,
        'scroll_speed': data.scroll_speed,
        'mouse_idle_time': data.mouse_idle_time,
        'tab_switches': data.tab_switches,
        'tab_active': data.tab_active
    }])
    
    prediction = model.predict(sample)[0]
    probability = model.predict_proba(sample)[0]
    
    return {
        'prediction': int(prediction),
        'label': 'overloaded' if prediction == 1 else 'normal',
        'confidence': float(max(probability)),
        'probabilities': {
            'normal': float(probability[0]),
            'overloaded': float(probability[1])
        }
    }
```

Then test at: http://127.0.0.1:8000/docs → `/predict`

## 📊 Data Requirements

- **Minimum**: 50 samples (but 100+ recommended)
- **Balance**: Try to have both normal and overloaded samples
- **Diversity**: Different websites, different times, different users

## 🎓 Learning Resources

- [Random Forests - scikit-learn](https://scikit-learn.org/stable/modules/ensemble.html#forest)
- [Cognitive Load Theory](https://en.wikipedia.org/wiki/Cognitive_load)
- [User Activity Monitoring](https://en.wikipedia.org/wiki/Activity_monitor)
- [Machine Learning Basics](https://developers.google.com/machine-learning/crash-course)

## 💡 Tips

1. **Start Simple**: Begin with the default model, collect data, then optimize
2. **Monitor Metrics**: Watch accuracy, precision, recall - don't optimize one at the expense of others
3. **A/B Test**: Try different threshold values and compare results
4. **Iterate**: Collect more data, retrain, evaluate, repeat
5. **Validate**: Test on real user sessions to verify predictions match felt experience

## ❓ Troubleshooting

| Error | Solution |
|-------|----------|
| "Model not found" | Run `python train_model.py` first |
| "No data to train" | Collect activity data with extension for 5+ min |
| "Low accuracy" | More data + balanced samples needed |
| "Import error pandas" | Run `pip install -r requirements.txt` |

## 🎉 Next Steps

1. ✅ Collect activity data (5-10 minutes)
2. ✅ Train model (`python train_model.py`)
3. ✅ Test predictions (`python predict.py`)
4. ⬜ Add `/predict` endpoint to backend
5. ⬜ Display predictions in browser/extension
6. ⬜ Trigger interventions on detected overload

---

Questions? See the full [README.md](README.md) for comprehensive documentation.
