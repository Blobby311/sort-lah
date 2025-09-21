#!/usr/bin/env python3
"""
Quick test of Under Armour detection
"""

import requests
import base64
from pathlib import Path

def test_detection():
    """Test the detection service"""
    
    # Test image path
    test_image = Path("under_armour_project_integration/data/brand/under_armour/528x840.jpg")
    
    if not test_image.exists():
        print("❌ Test image not found!")
        return
    
    # Read and encode image
    with open(test_image, "rb") as f:
        image_data = f.read()
        base64_image = base64.b64encode(image_data).decode('utf-8')
    
    # Test the service
    try:
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": base64_image},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Detection successful!")
            print(f"🎯 Brand: {result.get('brand', 'Unknown')}")
            print(f"📊 Confidence: {result.get('confidence', 0):.2f}")
            print(f"🏷️  Is Under Armour: {result.get('is_under_armour', False)}")
            
            if result.get('materials'):
                print("🧵 Materials:")
                for mat in result['materials']:
                    print(f"   - {mat['pct']}% {mat['name']}")
        else:
            print(f"❌ Service error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to service. Make sure it's running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🧪 Testing Under Armour Detection Service...")
    test_detection()
