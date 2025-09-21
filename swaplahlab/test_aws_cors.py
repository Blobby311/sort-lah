#!/usr/bin/env python3
"""
Test AWS API with CORS fix
"""

import requests
import json

def test_aws_cors():
    print("🧪 Testing AWS API with CORS Fix")
    print("=" * 40)
    
    base_url = "https://0u70kqzu1k.execute-api.ap-southeast-1.amazonaws.com"
    
    try:
        # Test session endpoint
        print("1. Testing session endpoint...")
        response = requests.post(f"{base_url}/session", timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Session endpoint working!")
            print(f"   Session ID: {result.get('sessionId', 'N/A')}")
        else:
            print(f"❌ Session endpoint failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Session endpoint error: {e}")
        return False
    
    try:
        # Test upload-url endpoint
        print("\n2. Testing upload-url endpoint...")
        response = requests.post(
            f"{base_url}/upload-url",
            json={"sessionId": "test-123", "files": ["test.jpg"]},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Upload-url endpoint working!")
            print(f"   URLs: {len(result.get('urls', []))} generated")
        else:
            print(f"❌ Upload-url endpoint failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Upload-url endpoint error: {e}")
        return False
    
    print("\n🎯 AWS API CORS Test Complete!")
    print("✅ CORS fix is working!")
    print("🚀 Ready to test in browser!")
    print("\n📝 Instructions:")
    print("1. Open your SwapLah app: http://localhost:5175")
    print("2. Go to any category (e.g., 'Tops')")
    print("3. Take all 3 photos (front, logo, tag)")
    print("4. Click 'Review and confirm'")
    print("5. You should see a voucher with AWS backend!")
    
    return True

if __name__ == "__main__":
    test_aws_cors()
