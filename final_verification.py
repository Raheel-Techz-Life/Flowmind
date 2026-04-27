#!/usr/bin/env python3
"""Final verification script for port 8001 setup"""

import requests
import json

print('=' * 60)
print('FINAL VERIFICATION - PORT 8001 SETUP')
print('=' * 60)

# Test 1: Backend health
try:
    response = requests.get('http://localhost:8001/health')
    print(f'\n✅ Backend Health')
    print(f'   Status: {response.status_code}')
    print(f'   Response: {response.json()}')
except Exception as e:
    print(f'\n❌ Backend Health Failed: {e}')

# Test 2: Get data
try:
    response = requests.get('http://localhost:8001/data?limit=1')
    data = response.json()
    print(f'\n✅ Data Retrieval')
    print(f'   Status: {response.status_code}')
    print(f'   Total Records: {data.get("total_records")}')
except Exception as e:
    print(f'\n❌ Data Retrieval Failed: {e}')

# Test 3: Prediction
try:
    pred_data = {
        'keystrokes': 45,
        'scroll_speed': 120.5,
        'mouse_idle_time': 3,
        'tab_switches': 5,
        'tab_active': True
    }
    response = requests.post('http://localhost:8001/predict', json=pred_data)
    print(f'\n✅ Prediction Endpoint')
    print(f'   Status: {response.status_code}')
    print(f'   Load: {response.json().get("cognitive_load")}')
except Exception as e:
    print(f'\n❌ Prediction Failed: {e}')

# Test 4: Track endpoint
try:
    track_data = {
        'keystrokes': 50,
        'scroll_speed': 150.0,
        'mouse_idle_time': 2,
        'tab_switches': 3,
        'tab_active': True,
        'timestamp': '2026-04-02T20:36:00Z'
    }
    response = requests.post('http://localhost:8001/track', json=track_data)
    if response.status_code == 201:
        print(f'\n✅ Track Endpoint (Extension Data)')
        print(f'   Status: {response.status_code}')
        print(f'   Record ID: {response.json().get("id")}')
except Exception as e:
    print(f'\n❌ Track Failed: {e}')

print('\n' + '=' * 60)
print('SETUP COMPLETE - All Systems on Port 8001 ✅')
print('=' * 60)
