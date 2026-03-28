#!/usr/bin/env python3
"""Test the /predict endpoint"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_predict():
    """Test the predict endpoint with sample data"""
    
    # Test case 1: Normal activity
    print("\n=== Test 1: Normal Activity ===")
    normal_data = {
        "keystrokes": 25,
        "scroll_speed": 150,
        "mouse_idle_time": 2,
        "tab_switches": 1,
        "tab_active": True,
        "timestamp": "2024-01-01T10:00:00"
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=normal_data
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test case 2: Potential overload
    print("\n=== Test 2: Potential Overload ===")
    overload_data = {
        "keystrokes": 2,
        "scroll_speed": 50,
        "mouse_idle_time": 15,
        "tab_switches": 4,
        "tab_active": True,
        "timestamp": "2024-01-01T10:05:00"
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=overload_data
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test case 3: Mixed activity
    print("\n=== Test 3: Mixed Activity ===")
    mixed_data = {
        "keystrokes": 15,
        "scroll_speed": 100,
        "mouse_idle_time": 8,
        "tab_switches": 2,
        "tab_active": True,
        "timestamp": "2024-01-01T10:10:00"
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=mixed_data
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

if __name__ == "__main__":
    print("Testing /predict endpoint...")
    test_predict()
