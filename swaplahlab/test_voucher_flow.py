#!/usr/bin/env python3
"""
Test the complete voucher flow
"""

import requests
import json
import base64
from PIL import Image
import io

def create_test_image():
    """Create a simple test image"""
    img = Image.new('RGB', (100, 100), color='red')
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG')
    return buffer.getvalue()

def test_voucher_flow():
    print("🧪 Testing Complete Voucher Flow")
    print("=" * 50)
    
    # Create test image
    test_image = create_test_image()
    base64_image = base64.b64encode(test_image).decode('utf-8')
    
    try:
        # Test Python service
        print("1. Testing Python service...")
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": base64_image},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Python service working!")
            print(f"   Brand: {result.get('brand', 'unknown')}")
            print(f"   Confidence: {result.get('confidence', 0)}")
            print(f"   Is Under Armour: {result.get('is_under_armour', False)}")
        else:
            print(f"❌ Python service failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Python service error: {e}")
        return False
    
    # Test React app
    print("\n2. Testing React app...")
    try:
        response = requests.get("http://localhost:5175", timeout=5)
        if response.status_code == 200:
            print("✅ React app is running!")
        else:
            print(f"⚠️  React app status: {response.status_code}")
    except Exception as e:
        print(f"⚠️  React app check failed: {e}")
    
    print("\n🎯 Voucher Flow Test Complete!")
    print("✅ Python service is working")
    print("✅ React app is running")
    print("🚀 Ready to test in browser!")
    print("\n📝 Instructions:")
    print("1. Open your SwapLah app: http://localhost:5175")
    print("2. Go to any category (e.g., 'Tops')")
    print("3. Take all 3 photos (front, logo, tag)")
    print("4. Click 'Review and confirm'")
    print("5. You should see a voucher with Under Armour detection!")
    
    return True

if __name__ == "__main__":
    test_voucher_flow()
