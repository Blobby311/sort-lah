#!/usr/bin/env python3
"""
Test current model and retrain if needed
"""

import os
import sys
from pathlib import Path
import json

# Add the under_armour_project_integration to Python path
project_root = Path(__file__).parent
ua_project_path = project_root / "under_armour_project_integration"
sys.path.insert(0, str(ua_project_path / "src"))

def test_current_model():
    """Test the current model with sample images"""
    
    print("🧪 Testing current Under Armour model...")
    
    # Test with sample Under Armour image
    test_image = ua_project_path / "data" / "brand" / "under_armour" / "528x840.jpg"
    
    if not test_image.exists():
        print("❌ Test image not found!")
        return False
    
    try:
        # Import the prediction function
        from predict_under_armour_and_materials import load_brand_classifier, predict_brand_on_bgr, load_bgr_from_path_or_s3
        import cv2
        import torch
        
        # Load model
        model_path = ua_project_path / "models" / "under_armour_classifier.pth"
        if not model_path.exists():
            print("❌ Model not found! Need to train first.")
            return False
        
        model, classes = load_brand_classifier(str(model_path))
        print(f"✅ Model loaded with classes: {classes}")
        
        # Test prediction
        bgr = load_bgr_from_path_or_s3(str(test_image))
        if bgr is None:
            print("❌ Failed to load test image")
            return False
        
        brand, confidence = predict_brand_on_bgr(bgr, model, classes)
        print(f"🎯 Prediction: {brand} (confidence: {confidence:.2f})")
        
        if brand == "under_armour" and confidence > 0.5:
            print("✅ Model is working well!")
            return True
        else:
            print("⚠️  Model needs improvement - confidence too low")
            return False
            
    except Exception as e:
        print(f"❌ Error testing model: {e}")
        return False

def count_training_data():
    """Count available training data"""
    
    data_root = ua_project_path / "data" / "brand"
    
    if not data_root.exists():
        print("❌ No training data found!")
        return 0, 0
    
    ua_count = 0
    not_ua_count = 0
    
    # Count Under Armour images
    ua_dir = data_root / "under_armour"
    if ua_dir.exists():
        ua_count = len([f for f in ua_dir.glob("*") if f.suffix.lower() in ['.jpg', '.jpeg', '.png']])
    
    # Count non-Under Armour images
    not_ua_dir = data_root / "not_under_armour"
    if not_ua_dir.exists():
        not_ua_count = len([f for f in not_ua_dir.glob("*") if f.suffix.lower() in ['.jpg', '.jpeg', '.png']])
    
    print(f"📊 Training data:")
    print(f"   Under Armour: {ua_count} images")
    print(f"   Not Under Armour: {not_ua_count} images")
    print(f"   Total: {ua_count + not_ua_count} images")
    
    return ua_count, not_ua_count

def main():
    print("🚀 Under Armour Model Test & Retrain")
    print("=" * 50)
    
    # Count training data
    ua_count, not_ua_count = count_training_data()
    
    if ua_count == 0 or not_ua_count == 0:
        print("❌ Need both Under Armour and non-Under Armour images!")
        print("📁 Please add images to:")
        print(f"   {ua_project_path / 'data' / 'brand' / 'under_armour'}")
        print(f"   {ua_project_path / 'data' / 'brand' / 'not_under_armour'}")
        return
    
    # Test current model
    model_working = test_current_model()
    
    if not model_working:
        print("\n🔄 Model needs retraining...")
        print("🚀 Starting training process...")
        
        # Run training
        os.system("python train_under_armour.py")
        
        print("\n🧪 Testing retrained model...")
        test_current_model()
    else:
        print("\n✅ Model is working well! No retraining needed.")
    
    print("\n🎯 Next steps:")
    print("1. Test the model in your SwapLah app")
    print("2. If working well, deploy to AWS using deploy_ua_to_aws.py")
    print("3. Update your frontend to use the AWS endpoint")

if __name__ == "__main__":
    main()
