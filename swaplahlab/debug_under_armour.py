#!/usr/bin/env python3
"""
Debug script for Under Armour detection
"""

import requests
import json
import base64
from pathlib import Path

def debug_service():
    print("🔍 Debugging Under Armour Detection Service")
    print("=" * 50)
    
    # Test 1: Check if service is running
    print("1. Testing service connection...")
    try:
        response = requests.get("http://localhost:8000", timeout=5)
        print(f"   GET request status: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("   ❌ Service not running on port 8000")
        print("   💡 Start it with: python local_ua_service.py --port 8000")
        return
    except Exception as e:
        print(f"   ⚠️  Service running but GET not supported: {e}")
    
    # Test 2: Test POST endpoint
    print("\n2. Testing POST /detect endpoint...")
    try:
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": "test"},
            timeout=10
        )
        print(f"   POST request status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Response: {json.dumps(result, indent=2)}")
        else:
            print(f"   Error response: {response.text}")
    except Exception as e:
        print(f"   ❌ POST request failed: {e}")
        return
    
    # Test 3: Test with real image
    print("\n3. Testing with real Under Armour image...")
    test_image = Path("under_armour_project_integration/data/brand/under_armour/528x840.jpg")
    
    if test_image.exists():
        try:
            with open(test_image, "rb") as f:
                image_data = f.read()
                base64_image = base64.b64encode(image_data).decode('utf-8')
            
            response = requests.post(
                "http://localhost:8000/detect",
                json={"image": base64_image},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                print("   ✅ Real image test successful!")
                print(f"   Brand: {result.get('brand', 'Unknown')}")
                print(f"   Confidence: {result.get('confidence', 0):.2f}")
                print(f"   Is Under Armour: {result.get('is_under_armour', False)}")
            else:
                print(f"   ❌ Real image test failed: {response.status_code}")
                print(f"   Error: {response.text}")
        except Exception as e:
            print(f"   ❌ Real image test error: {e}")
    else:
        print("   ⚠️  Test image not found, skipping real image test")
    
    # Test 4: Check React app
    print("\n4. Checking React app...")
    for port in [5173, 5174, 5175]:
        try:
            response = requests.get(f"http://localhost:{port}", timeout=2)
            print(f"   ✅ React app running on port {port}")
            break
        except:
            continue
    else:
        print("   ❌ React app not running")
        print("   💡 Start it with: npm run dev")
    
    print("\n🎯 Debug Summary:")
    print("   - Check the console output above for any ❌ errors")
    print("   - If service is working, the issue might be in the frontend")
    print("   - Open browser dev tools (F12) and check Console tab for errors")

if __name__ == "__main__":
    debug_service()
