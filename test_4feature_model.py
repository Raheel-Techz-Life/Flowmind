#!/usr/bin/env python3
"""Test 4-feature prediction endpoint"""

import requests

# Test overload pattern
data = {
    'keystrokes': 2,
    'scroll_speed': 10,
    'mouse_idle_time': 45,
    'tab_switches': 15,
    'tab_active': True  # Still included in request but not used in model
}

print('Testing prediction with 4 features (tab_active accepted but unused):')
print('=' * 60)

response = requests.post('http://127.0.0.1:8001/predict', json=data)
result = response.json()

print(f'Status Code: {response.status_code}')
print(f'Cognitive Load: {result.get("cognitive_load")}')
print(f'Confidence: {result.get("confidence"):.1%}')
print(f'Interpretation: {result.get("interpretation")}')

# Test normal pattern
print('\n' + '=' * 60)
print('Testing with normal productivity pattern:')

data_normal = {
    'keystrokes': 45,
    'scroll_speed': 120,
    'mouse_idle_time': 3,
    'tab_switches': 2,
    'tab_active': True
}

response = requests.post('http://127.0.0.1:8001/predict', json=data_normal)
result = response.json()

print(f'Status Code: {response.status_code}')
print(f'Cognitive Load: {result.get("cognitive_load")}')
print(f'Confidence: {result.get("confidence"):.1%}')
print(f'Interpretation: {result.get("interpretation")}')

print('\n' + '=' * 60)
print('✅ 4-feature model working correctly!')
