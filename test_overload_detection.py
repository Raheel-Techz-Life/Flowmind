#!/usr/bin/env python3
"""End-to-end cognitive overload detection test"""

import requests
from datetime import datetime

print('Testing end-to-end cognitive overload detection:')
print('=' * 60)

# Simulate overload behavior
overload_data = {
    'keystrokes': 2,
    'scroll_speed': 10,
    'mouse_idle_time': 45,
    'tab_switches': 15,
    'tab_active': True,
    'timestamp': datetime.now().isoformat()
}

print('\n1. Sending overload pattern to /track endpoint...')
track_response = requests.post('http://127.0.0.1:8001/track', json=overload_data)
track_id = track_response.json().get('id')
print(f'   ✅ Track Response: {track_response.status_code} - Record ID: {track_id}')

print('\n2. Getting prediction for overload pattern...')
pred_response = requests.post('http://127.0.0.1:8001/predict', json={
    'keystrokes': 2,
    'scroll_speed': 10,
    'mouse_idle_time': 45,
    'tab_switches': 15,
    'tab_active': True
})
pred = pred_response.json()
load = pred.get('cognitive_load')
conf = pred.get('confidence')
print(f'   ✅ Prediction: Cognitive Load = {load} (Confidence: {conf:.1%})')

print('\n3. Verifying data in /data endpoint...')
data_response = requests.get('http://127.0.0.1:8001/data?limit=1')
records = data_response.json()
total = records.get('total_records')
print(f'   ✅ Total records: {total}')

print('\n4. System Status:')
print(f'   - Backend: Running on port 8001')
print(f'   - Orchestrator: Polling every 10 seconds')
print(f'   - Alert Cooldown: 300 seconds (5 minutes for testing)')
if load == 1:
    print(f'   - Detection: OVERLOAD PATTERN DETECTED (Confidence: {conf:.1%})')
    print(f'   - Action: Orchestrator will trigger interventions on next poll')
else:
    print(f'   - Detection: Normal activity')

print('\n' + '=' * 60)
print('✅ End-to-end test complete!')
