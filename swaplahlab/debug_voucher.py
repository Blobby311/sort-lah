#!/usr/bin/env python3
"""
Debug voucher generation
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

def test_analysis_flow():
    print("🔍 Debugging Voucher Generation")
    print("=" * 40)
    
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
            print(f"✅ Python service response:")
            print(f"   Brand: {result.get('brand', 'unknown')}")
            print(f"   Confidence: {result.get('confidence', 0)}")
            print(f"   Is Under Armour: {result.get('is_under_armour', False)}")
            print(f"   Materials: {result.get('materials', [])}")
        else:
            print(f"❌ Python service failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Python service error: {e}")
        return False
    
    # Simulate the analyze function logic
    print("\n2. Simulating analyze function...")
    
    detectedBrand = "Unknown"
    detectedMaterials = {"cotton": 100}
    
    if result and result.get('brand'):
        detectedBrand = result['brand']
        if result.get('materials') and len(result['materials']) > 0:
            detectedMaterials = {}
            for mat in result['materials']:
                detectedMaterials[mat['name']] = mat['pct']
    
    score = 85 if detectedBrand == "under_armour" else 78
    percent = 25 if detectedBrand == "under_armour" else 20
    
    voucher = {
        "voucherId": "test-123",
        "code": "SWAPLAH-MOCK",
        "percent": percent,
        "expiresAt": "2025-10-05T00:00:00.000Z"
    }
    
    analysis_result = {
        "itemId": "test-item-123",
        "brand": detectedBrand,
        "material": detectedMaterials,
        "condition": {"faded": True, "stains": False},
        "score": score,
        "voucher": voucher
    }
    
    print(f"✅ Analysis result:")
    print(f"   Brand: {analysis_result['brand']}")
    print(f"   Materials: {analysis_result['material']}")
    print(f"   Score: {analysis_result['score']}")
    print(f"   Voucher: {analysis_result['voucher']['percent']}% OFF")
    print(f"   Code: {analysis_result['voucher']['code']}")
    
    print("\n🎯 Voucher generation test complete!")
    print("✅ The analysis flow should work correctly")
    print("💡 If you're still getting errors, check the browser console")
    
    return True

if __name__ == "__main__":
    test_analysis_flow()
