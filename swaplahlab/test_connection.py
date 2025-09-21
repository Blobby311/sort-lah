#!/usr/bin/env python3
"""
Test connection to Python service
"""

import requests
import json

def test_connection():
    print("🔍 Testing connection to Python service...")
    
    try:
        # Test basic connection
        response = requests.get("http://localhost:8000", timeout=5)
        print(f"✅ GET request successful: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Python service on port 8000")
        print("💡 Make sure to run: python local_ua_service.py --port 8000")
        return False
    except Exception as e:
        print(f"⚠️  GET request failed: {e}")
    
    try:
        # Test POST endpoint
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": "test"},
            timeout=5
        )
        print(f"✅ POST request successful: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"📊 Response: {json.dumps(result, indent=2)}")
            return True
        else:
            print(f"❌ POST request failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ POST request error: {e}")
        return False

if __name__ == "__main__":
    if test_connection():
        print("\n🎯 Python service is working correctly!")
        print("✅ Ready for frontend connection")
    else:
        print("\n❌ Python service has issues")
        print("💡 Check if the service is running on port 8000")
