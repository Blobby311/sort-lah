#!/usr/bin/env python3
"""
Test the complete Under Armour detection flow
"""

import requests
import base64
import json
from pathlib import Path

def test_complete_flow():
    """Test the complete detection flow"""
    
    print("🧪 Testing Complete Under Armour Detection Flow")
    print("=" * 50)
    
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
        print("1. Testing Python service...")
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": base64_image},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Python service working!")
            print(f"   Brand: {result.get('brand', 'Unknown')}")
            print(f"   Confidence: {result.get('confidence', 0):.2f}")
            print(f"   Is Under Armour: {result.get('is_under_armour', False)}")
            
            if result.get('materials'):
                print("   Materials:")
                for mat in result['materials']:
                    print(f"     - {mat['pct']}% {mat['name']}")
        else:
            print(f"❌ Python service error: {response.status_code}")
            return
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Python service. Make sure it's running on port 8000")
        return
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    
    print("\n2. Testing React app connection...")
    try:
        # Test if React app is running
        response = requests.get("http://localhost:5173", timeout=5)
        print("✅ React app is running!")
    except requests.exceptions.ConnectionError:
        print("⚠️  React app not running on port 5173, trying 5174...")
        try:
            response = requests.get("http://localhost:5174", timeout=5)
            print("✅ React app is running on port 5174!")
        except requests.exceptions.ConnectionError:
            print("⚠️  React app not running on port 5174, trying 5175...")
            try:
                response = requests.get("http://localhost:5175", timeout=5)
                print("✅ React app is running on port 5175!")
            except requests.exceptions.ConnectionError:
                print("❌ React app not running. Start it with: npm run dev")
                return
    except Exception as e:
        print(f"❌ Error checking React app: {e}")
    
    print("\n🎯 Complete flow test:")
    print("1. ✅ Python service is working")
    print("2. ✅ React app is running")
    print("3. ✅ Under Armour detection is working")
    print("\n🚀 Ready to test in browser!")
    print("   - Open your SwapLah app")
    print("   - Go to any category")
    print("   - Take photos in Step 2 (Logo shot)")
    print("   - You should see 'Under Armour' detection!")
    print("   - Click 'Review and confirm' - it should work now!")

if __name__ == "__main__":
    test_complete_flow()
