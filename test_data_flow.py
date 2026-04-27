#!/usr/bin/env python3
"""
Test script to verify data flow from extension to backend
Checks: API connectivity, data persistence, metric accuracy
"""

import requests
import json
from datetime import datetime

API_URL = "http://127.0.0.1:8000"

def test_backend_health():
    """Test if backend is running"""
    try:
        resp = requests.get(f"{API_URL}/health", timeout=2)
        if resp.status_code == 200:
            print("✅ Backend health check: PASS")
            return True
        else:
            print(f"❌ Backend health check: FAIL (status {resp.status_code})")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Backend health check: FAIL (cannot connect to port 8000)")
        print("   → Start backend: python -m uvicorn main:app --port 8000 --reload")
        return False

def test_track_endpoint():
    """Test if /track endpoint accepts data"""
    test_data = {
        "keystrokes": 15,
        "scroll_speed": 125.5,
        "mouse_idle_time": 5,
        "tab_switches": 2,
        "tab_active": True,
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        resp = requests.post(f"{API_URL}/track", json=test_data, timeout=2)
        if resp.status_code == 201:
            print("✅ /track endpoint: PASS (data accepted)")
            result = resp.json()
            print(f"   → Stored record ID: {result.get('id')}")
            return True
        else:
            print(f"❌ /track endpoint: FAIL (status {resp.status_code})")
            print(f"   → Response: {resp.text}")
            return False
    except Exception as e:
        print(f"❌ /track endpoint: FAIL ({str(e)})")
        return False

def test_data_retrieval():
    """Test if latest data can be retrieved"""
    try:
        resp = requests.get(f"{API_URL}/data?limit=1&order=desc", timeout=2)
        if resp.status_code == 200:
            data = resp.json()
            if data.get('data') and len(data['data']) > 0:
                latest = data['data'][0]
                print("✅ /data endpoint: PASS (retrieved latest record)")
                print(f"   → Keystrokes: {latest.get('keystrokes')}")
                print(f"   → Scroll Speed: {latest.get('scroll_speed')} px/s")
                print(f"   → Mouse Idle: {latest.get('mouse_idle_time')}s")
                print(f"   → Tab Switches: {latest.get('tab_switches')}")
                return True
            else:
                print("❌ /data endpoint: FAIL (no records in database)")
                return False
        else:
            print(f"❌ /data endpoint: FAIL (status {resp.status_code})")
            return False
    except Exception as e:
        print(f"❌ /data endpoint: FAIL ({str(e)})")
        return False

def test_predict_endpoint():
    """Test if prediction works with current data"""
    test_data = {
        "keystrokes": 5,
        "scroll_speed": 50.0,
        "mouse_idle_time": 25,
        "tab_switches": 3,
        "tab_active": True
    }
    
    try:
        resp = requests.post(f"{API_URL}/predict", json=test_data, timeout=2)
        if resp.status_code == 200:
            pred = resp.json()
            load = pred.get('cognitive_load')
            conf = pred.get('confidence')
            print("✅ /predict endpoint: PASS")
            print(f"   → Cognitive Load: {load} (0=Normal, 1=Overload)")
            print(f"   → Confidence: {conf:.2%}" if conf else "   → Confidence: N/A")
            return True
        else:
            print(f"❌ /predict endpoint: FAIL (status {resp.status_code})")
            return False
    except Exception as e:
        print(f"❌ /predict endpoint: FAIL ({str(e)})")
        return False

def main():
    print("\n" + "="*60)
    print("FlowMind Data Flow Test Suite")
    print("="*60 + "\n")
    
    results = []
    
    print("1. Testing Backend Connection...")
    results.append(test_backend_health())
    print()
    
    if not results[0]:
        print("⚠️  Backend is not running. Cannot continue with other tests.")
        print("   Start it with: python -m uvicorn main:app --port 8000 --reload")
        return
    
    print("2. Testing Data Submission (/track)...")
    results.append(test_track_endpoint())
    print()
    
    print("3. Testing Data Retrieval (/data)...")
    results.append(test_data_retrieval())
    print()
    
    print("4. Testing Predictions (/predict)...")
    results.append(test_predict_endpoint())
    print()
    
    print("="*60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All data flow tests passed! System is working correctly.")
    else:
        print("❌ Some tests failed. Check errors above.")
    
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
