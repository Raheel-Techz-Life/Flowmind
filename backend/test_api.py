#!/usr/bin/env python3
"""
Test script for Flowmind FastAPI backend
Run this to test the API endpoints
"""

import requests
import json
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def test_health():
    """Test health check endpoint"""
    print_header("1. Testing Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_track_activity():
    """Test activity tracking endpoint"""
    print_header("2. Testing Activity Tracking")
    try:
        data = {
            "keystrokes": 45,
            "scroll_speed": 150.25,
            "mouse_idle_time": 2,
            "tab_switches": 3,
            "tab_active": True,
            "timestamp": datetime.now().isoformat() + "Z"
        }
        
        response = requests.post(f"{BASE_URL}/track", json=data)
        print(f"Status: {response.status_code}")
        print(f"Request: {json.dumps(data, indent=2)}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 201
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_get_data():
    """Test data retrieval endpoint"""
    print_header("3. Testing Data Retrieval")
    try:
        response = requests.get(f"{BASE_URL}/data?limit=5")
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total Records: {data['total_records']}")
        print(f"Retrieved: {len(data['data'])} records")
        if data['data']:
            print(f"First Record: {json.dumps(data['data'][0], indent=2, default=str)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_get_summary():
    """Test summary statistics endpoint"""
    print_header("4. Testing Summary Statistics")
    try:
        response = requests.get(f"{BASE_URL}/data/summary")
        print(f"Status: {response.status_code}")
        print(f"Summary: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_bulk_insert():
    """Test multiple activity insertions"""
    print_header("5. Testing Bulk Insert (10 records)")
    try:
        success_count = 0
        for i in range(10):
            data = {
                "keystrokes": 30 + (i * 5),
                "scroll_speed": 100.0 + (i * 10),
                "mouse_idle_time": 1 + (i % 5),
                "tab_switches": i % 3,
                "tab_active": i % 2 == 0,
                "timestamp": datetime.now().isoformat() + "Z"
            }
            response = requests.post(f"{BASE_URL}/track", json=data)
            if response.status_code == 201:
                success_count += 1
        
        print(f"✅ Successfully inserted {success_count}/10 records")
        return success_count == 10
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("  🧪 Flowmind FastAPI Backend Test Suite")
    print("="*60)
    
    # Check if server is running
    try:
        requests.get(f"{BASE_URL}/health", timeout=2)
    except:
        print("\n❌ Error: Cannot connect to {BASE_URL}")
        print("Make sure the FastAPI server is running:")
        print("  python main.py")
        print("  or")
        print("  uvicorn main:app --reload")
        return
    
    # Run tests
    results = {
        "Health Check": test_health(),
        "Activity Tracking": test_track_activity(),
        "Data Retrieval": test_get_data(),
        "Summary Statistics": test_get_summary(),
        "Bulk Insert": test_bulk_insert(),
    }
    
    # Print summary
    print_header("Test Summary")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n{'='*60}")
    print(f"Results: {passed}/{total} tests passed")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
