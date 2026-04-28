#!/usr/bin/env python3
"""
Quick test to verify 30-second mouse idle threshold is working in retrained model
"""

import sys
sys.path.insert(0, './ml_model')
from predict import load_model, predict_single

print("=" * 80)
print("Testing 30-Second Mouse Idle Threshold - Retrained Model")
print("=" * 80)

model = load_model('./ml_model/model.pkl')
if not model:
    print("ERROR: Could not load model")
    sys.exit(1)

print("\nTest Cases:")
print("-" * 80)

# Test 1: 15 seconds idle, low activity - should NOT trigger overload with 30s threshold
test1 = predict_single(model, 2, 10, 15, 4, 1)
print(f"\nTest 1: Idle=15s, Keystrokes=2, Switches=4")
print(f"  Expected: NORMAL (15 < 30)")
print(f"  Got: {test1['label']}")
print(f"  Result: {'PASS' if test1['label'] == 'Normal' else 'FAIL'}")

# Test 2: 30 seconds idle, low activity - boundary, should NOT trigger
test2 = predict_single(model, 2, 10, 30, 4, 1)
print(f"\nTest 2: Idle=30s, Keystrokes=2, Switches=4")
print(f"  Expected: NORMAL (30 is not > 30)")
print(f"  Got: {test2['label']}")
print(f"  Result: {'PASS' if test2['label'] == 'Normal' else 'FAIL'}")

# Test 3: 35 seconds idle, low activity - should trigger overload
test3 = predict_single(model, 2, 10, 35, 4, 1)
print(f"\nTest 3: Idle=35s, Keystrokes=2, Switches=4")
print(f"  Expected: OVERLOAD (35 > 30)")
print(f"  Got: {test3['label']}")
print(f"  Result: {'PASS' if test3['label'] == 'Overloaded' else 'FAIL'}")

# Test 4: 45 seconds idle, low activity - should trigger overload
test4 = predict_single(model, 3, 20, 45, 5, 1)
print(f"\nTest 4: Idle=45s, Keystrokes=3, Switches=5")
print(f"  Expected: OVERLOAD (45 > 30)")
print(f"  Got: {test4['label']}")
print(f"  Result: {'PASS' if test4['label'] == 'Overloaded' else 'FAIL'}")

# Test 5: 50 seconds idle BUT high activity - should NOT trigger
test5 = predict_single(model, 20, 100, 50, 1, 1)
print(f"\nTest 5: Idle=50s, Keystrokes=20, Switches=1 (HIGH activity)")
print(f"  Expected: NORMAL (keystrokes not < 5)")
print(f"  Got: {test5['label']}")
print(f"  Result: {'PASS' if test5['label'] == 'Normal' else 'FAIL'}")

print("\n" + "=" * 80)
print("SUMMARY: New model.pkl trained with 30-second threshold")
print("=" * 80)
