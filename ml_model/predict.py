"""
Flowmind Model Inference Script
Use this to make predictions on new data using the trained model.
"""

import joblib
import pandas as pd
import sys
import os

MODEL_PATH = './model.pkl'

def load_model(model_path):
    """Load the trained model"""
    try:
        model = joblib.load(model_path)
        print(f"✅ Model loaded from {model_path}")
        return model
    except FileNotFoundError:
        print(f"❌ Model not found at {model_path}")
        print(f"   Run 'python train_model.py' to train a model first")
        return None
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return None

def predict_single(model, keystrokes, scroll_speed, mouse_idle_time, tab_switches, tab_active):
    """Make prediction for a single activity sample"""
    data = pd.DataFrame({
        'keystrokes': [keystrokes],
        'scroll_speed': [scroll_speed],
        'mouse_idle_time': [mouse_idle_time],
        'tab_switches': [tab_switches],
        'tab_active': [tab_active]
    })
    
    prediction = model.predict(data)[0]
    probability = model.predict_proba(data)[0]
    
    return {
        'prediction': int(prediction),
        'label': 'Overloaded' if prediction == 1 else 'Normal',
        'confidence': float(max(probability)),
        'probabilities': {
            'normal': float(probability[0]),
            'overloaded': float(probability[1])
        }
    }

def predict_batch(model, data_df):
    """Make predictions on multiple samples"""
    predictions = model.predict(data_df)
    probabilities = model.predict_proba(data_df)
    
    results = []
    for pred, proba in zip(predictions, probabilities):
        results.append({
            'prediction': int(pred),
            'label': 'Overloaded' if pred == 1 else 'Normal',
            'confidence': float(max(proba)),
            'probabilities': {
                'normal': float(proba[0]),
                'overloaded': float(proba[1])
            }
        })
    
    return results

def interactive_prediction(model):
    """Interactive prediction mode"""
    print("\n🔮 Interactive Prediction Mode")
    print("Enter activity metrics to predict cognitive load")
    print("Type 'quit' to exit\n")
    
    while True:
        try:
            print("-" * 50)
            user_input = input("\nEnter 'example' for sample data, or 'quit' to exit: ").strip().lower()
            
            if user_input == 'quit':
                break
            elif user_input == 'example':
                # Show example predictions
                examples = [
                    {
                        'name': 'Normal User',
                        'data': {'keystrokes': 45, 'scroll_speed': 150.5, 'mouse_idle_time': 2, 'tab_switches': 1, 'tab_active': 1}
                    },
                    {
                        'name': 'Overloaded User',
                        'data': {'keystrokes': 2, 'scroll_speed': 50.0, 'mouse_idle_time': 15, 'tab_switches': 5, 'tab_active': 1}
                    },
                    {
                        'name': 'Moderate Activity',
                        'data': {'keystrokes': 25, 'scroll_speed': 100.0, 'mouse_idle_time': 5, 'tab_switches': 2, 'tab_active': 1}
                    }
                ]
                
                for example in examples:
                    result = predict_single(model, **example['data'])
                    print(f"\n📊 {example['name']}:")
                    print(f"  Input: Keystrokes={example['data']['keystrokes']}, "
                          f"Idle Time={example['data']['mouse_idle_time']}s, "
                          f"Tab Switches={example['data']['tab_switches']}")
                    print(f"  Prediction: {result['label']}")
                    print(f"  Confidence: {result['confidence']:.2%}")
                    print(f"  Normal: {result['probabilities']['normal']:.2%}, "
                          f"Overloaded: {result['probabilities']['overloaded']:.2%}")
            else:
                # Get user input
                print("\nEnter activity metrics:")
                keystrokes = float(input("  Keystrokes: "))
                scroll_speed = float(input("  Scroll Speed (px/s): "))
                mouse_idle_time = float(input("  Mouse Idle Time (seconds): "))
                tab_switches = int(input("  Tab Switches: "))
                tab_active = int(input("  Tab Active (0 or 1): "))
                
                result = predict_single(model, keystrokes, scroll_speed, mouse_idle_time, tab_switches, tab_active)
                
                print(f"\n✨ Prediction Result:")
                print(f"  Status: {result['label']}")
                print(f"  Confidence: {result['confidence']:.2%}")
                print(f"  Normal: {result['probabilities']['normal']:.2%}")
                print(f"  Overloaded: {result['probabilities']['overloaded']:.2%}")
                
        except ValueError:
            print("❌ Invalid input. Please enter numeric values.")
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    """Main execution"""
    if len(sys.argv) > 1 and sys.argv[1] == '--interactive':
        # Interactive mode
        model = load_model(MODEL_PATH)
        if model is not None:
            interactive_prediction(model)
    else:
        # Test mode with examples
        print("=" * 60)
        print("  🔮 Flowmind Cognitive Load Predictor")
        print("=" * 60)
        
        model = load_model(MODEL_PATH)
        if model is None:
            return False
        
        # Test examples
        print("\n📊 Testing Predictions:\n")
        
        test_cases = [
            {
                'name': '✅ Normal User (Active)',
                'data': {
                    'keystrokes': 45,
                    'scroll_speed': 150.5,
                    'mouse_idle_time': 2,
                    'tab_switches': 1,
                    'tab_active': 1
                }
            },
            {
                'name': '❌ Overloaded User (Stuck)',
                'data': {
                    'keystrokes': 2,
                    'scroll_speed': 50.0,
                    'mouse_idle_time': 15,
                    'tab_switches': 5,
                    'tab_active': 1
                }
            },
            {
                'name': '⚠️ Moderate Activity',
                'data': {
                    'keystrokes': 25,
                    'scroll_speed': 100.0,
                    'mouse_idle_time': 5,
                    'tab_switches': 2,
                    'tab_active': 1
                }
            },
            {
                'name': '⚠️ Edge Case (Low Activity)',
                'data': {
                    'keystrokes': 3,
                    'scroll_speed': 25.0,
                    'mouse_idle_time': 12,
                    'tab_switches': 4,
                    'tab_active': 0
                }
            }
        ]
        
        for test_case in test_cases:
            result = predict_single(model, **test_case['data'])
            
            print(f"{test_case['name']}")
            print(f"  Prediction: {result['label']} ({result['confidence']:.1%} confidence)")
            print(f"  Probabilities: Normal={result['probabilities']['normal']:.1%}, "
                  f"Overloaded={result['probabilities']['overloaded']:.1%}\n")
        
        print("=" * 60)
        print("💡 Run with --interactive flag for interactive mode:")
        print("   python predict.py --interactive")
        print("=" * 60)
        
        return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
