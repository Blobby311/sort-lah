#!/usr/bin/env python3
"""
Training Data Collection Script for SwapLah! Brand Detection

This script helps collect and organize training images for AWS Rekognition Custom Labels.
It can download images from various sources and organize them for training.

Usage:
    python collect-training-data.py --brand "Under Armour" --count 50
    python collect-training-data.py --brand "Nike" --count 30
"""

import os
import requests
import json
import argparse
from pathlib import Path
from urllib.parse import urlparse
import time
import random

class TrainingDataCollector:
    def __init__(self, base_dir="training-dataset"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        
        # User agents for web scraping
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def create_brand_structure(self, brand_name):
        """Create directory structure for a brand"""
        brand_dir = self.base_dir / brand_name.lower().replace(" ", "-")
        brand_dir.mkdir(exist_ok=True)
        
        # Create subdirectories for different logo types
        subdirs = [
            "primary-logo",
            "text-logo", 
            "monogram-logo",
            "variations",
            "on-products"
        ]
        
        for subdir in subdirs:
            (brand_dir / subdir).mkdir(exist_ok=True)
        
        return brand_dir
    
    def download_image(self, url, filename):
        """Download an image from URL"""
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            with open(filename, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Downloaded: {filename}")
            return True
            
        except Exception as e:
            print(f"✗ Failed to download {url}: {e}")
            return False
    
    def collect_under_armour_images(self, count=50):
        """Collect Under Armour training images"""
        print(f"Collecting {count} Under Armour images...")
        
        brand_dir = self.create_brand_structure("Under Armour")
        
        # Sample URLs for Under Armour logos (replace with actual sources)
        sample_urls = [
            # These are example URLs - replace with actual image sources
            "https://example.com/ua-logo-1.jpg",
            "https://example.com/ua-logo-2.jpg",
            # Add more URLs here
        ]
        
        # For demonstration, create placeholder files
        for i in range(min(count, 20)):  # Limit to 20 for demo
            filename = brand_dir / "primary-logo" / f"ua-logo-{i+1:03d}.jpg"
            
            # Create a placeholder file (replace with actual download)
            with open(filename, 'w') as f:
                f.write(f"# Placeholder for Under Armour logo {i+1}")
            
            print(f"✓ Created placeholder: {filename}")
            time.sleep(0.1)  # Rate limiting
    
    def collect_nike_images(self, count=30):
        """Collect Nike training images"""
        print(f"Collecting {count} Nike images...")
        
        brand_dir = self.create_brand_structure("Nike")
        
        # Sample Nike logo variations
        nike_variations = [
            "swoosh-logo",
            "nike-text",
            "air-jordan",
            "just-do-it"
        ]
        
        for variation in nike_variations:
            var_dir = brand_dir / variation
            var_dir.mkdir(exist_ok=True)
            
            for i in range(count // len(nike_variations)):
                filename = var_dir / f"nike-{variation}-{i+1:03d}.jpg"
                
                with open(filename, 'w') as f:
                    f.write(f"# Placeholder for Nike {variation} {i+1}")
                
                print(f"✓ Created placeholder: {filename}")
    
    def collect_adidas_images(self, count=30):
        """Collect Adidas training images"""
        print(f"Collecting {count} Adidas images...")
        
        brand_dir = self.create_brand_structure("Adidas")
        
        # Adidas logo variations
        adidas_variations = [
            "three-stripes",
            "trefoil",
            "adidas-text",
            "impossible-is-nothing"
        ]
        
        for variation in adidas_variations:
            var_dir = brand_dir / variation
            var_dir.mkdir(exist_ok=True)
            
            for i in range(count // len(adidas_variations)):
                filename = var_dir / f"adidas-{variation}-{i+1:03d}.jpg"
                
                with open(filename, 'w') as f:
                    f.write(f"# Placeholder for Adidas {variation} {i+1}")
                
                print(f"✓ Created placeholder: {filename}")
    
    def create_manifest(self, brand_name):
        """Create manifest file for AWS Rekognition"""
        brand_dir = self.base_dir / brand_name.lower().replace(" ", "-")
        manifest_file = brand_dir / "manifest.json"
        
        manifest = {
            "version": "1.0",
            "images": []
        }
        
        # Collect all image files
        for img_file in brand_dir.rglob("*.jpg"):
            if img_file.is_file():
                manifest["images"].append({
                    "image": str(img_file.relative_to(self.base_dir)),
                    "annotations": [
                        {
                            "class_id": brand_name.lower().replace(" ", "-"),
                            "class_name": brand_name
                        }
                    ]
                })
        
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"✓ Created manifest: {manifest_file}")
        return manifest_file
    
    def validate_dataset(self, brand_name):
        """Validate the collected dataset"""
        brand_dir = self.base_dir / brand_name.lower().replace(" ", "-")
        
        print(f"\nValidating {brand_name} dataset...")
        
        # Count images by category
        categories = {}
        total_images = 0
        
        for subdir in brand_dir.iterdir():
            if subdir.is_dir():
                img_count = len(list(subdir.glob("*.jpg")))
                categories[subdir.name] = img_count
                total_images += img_count
        
        print(f"Total images: {total_images}")
        for category, count in categories.items():
            print(f"  {category}: {count} images")
        
        # Check for minimum requirements
        if total_images < 10:
            print("⚠️  Warning: Less than 10 images. Consider collecting more.")
        elif total_images >= 50:
            print("✓ Good: 50+ images collected.")
        else:
            print("✓ Adequate: 10-49 images collected.")
        
        return total_images
    
    def generate_upload_script(self, brand_name):
        """Generate script to upload to S3"""
        brand_dir = self.base_dir / brand_name.lower().replace(" ", "-")
        script_file = brand_dir / "upload-to-s3.sh"
        
        script_content = f"""#!/bin/bash
# Upload {brand_name} training data to S3

BUCKET_NAME="your-rekognition-training-bucket"
BRAND_NAME="{brand_name.lower().replace(' ', '-')}"

echo "Uploading {brand_name} training data..."

# Upload images
aws s3 sync . s3://$BUCKET_NAME/$BRAND_NAME/ --exclude "*.sh" --exclude "*.json"

# Upload manifest
aws s3 cp manifest.json s3://$BUCKET_NAME/$BRAND_NAME/

echo "Upload complete!"
echo "S3 path: s3://$BUCKET_NAME/$BRAND_NAME/"
"""
        
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        # Make executable
        os.chmod(script_file, 0o755)
        
        print(f"✓ Created upload script: {script_file}")
        return script_file

def main():
    parser = argparse.ArgumentParser(description="Collect training data for brand detection")
    parser.add_argument("--brand", required=True, help="Brand name to collect data for")
    parser.add_argument("--count", type=int, default=50, help="Number of images to collect")
    parser.add_argument("--validate", action="store_true", help="Validate existing dataset")
    
    args = parser.parse_args()
    
    collector = TrainingDataCollector()
    
    if args.validate:
        collector.validate_dataset(args.brand)
        return
    
    # Collect images based on brand
    if args.brand.lower() in ["under armour", "underarmour", "ua"]:
        collector.collect_under_armour_images(args.count)
    elif args.brand.lower() == "nike":
        collector.collect_nike_images(args.count)
    elif args.brand.lower() == "adidas":
        collector.collect_adidas_images(args.count)
    else:
        print(f"Brand '{args.brand}' not supported yet.")
        return
    
    # Create manifest
    collector.create_manifest(args.brand)
    
    # Generate upload script
    collector.generate_upload_script(args.brand)
    
    # Validate dataset
    collector.validate_dataset(args.brand)
    
    print(f"\n✓ Training data collection complete for {args.brand}!")
    print(f"Next steps:")
    print(f"1. Replace placeholder files with actual images")
    print(f"2. Run the upload script to upload to S3")
    print(f"3. Create AWS Rekognition Custom Labels project")
    print(f"4. Train the model with your data")

if __name__ == "__main__":
    main()
