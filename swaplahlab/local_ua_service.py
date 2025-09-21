#!/usr/bin/env python3
"""
Local Under Armour Detection Service
Simple HTTP server to test Under Armour detection
"""

import json
import base64
import tempfile
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import sys
from pathlib import Path

# Add the under_armour_project_integration to Python path
project_root = Path(__file__).parent
ua_project_path = project_root / "under_armour_project_integration"
sys.path.insert(0, str(ua_project_path / "src"))

try:
    from predict_under_armour_and_materials import (
        load_brand_classifier,
        predict_brand_on_bgr,
        ocr_materials_from_image,
        assess_recyclability,
        contains_under_armour
    )
    import cv2
    import numpy as np
    from PIL import Image
    import torch
except ImportError as e:
    print(f"Error importing required modules: {e}")
    print("Please install required dependencies:")
    print("pip install torch torchvision opencv-python pillow numpy")
    sys.exit(1)

class UnderArmourService:
    def __init__(self):
        self.model = None
        self.classes = None
        self.model_path = ua_project_path / "models" / "under_armour_classifier.pth"
        self.load_model()
    
    def load_model(self):
        """Load the trained Under Armour classifier model"""
        try:
            if self.model_path.exists():
                self.model, self.classes = load_brand_classifier(str(self.model_path))
                print(f"✅ Loaded Under Armour model with classes: {self.classes}")
            else:
                print(f"❌ Model not found at {self.model_path}")
                self.model = None
                self.classes = ['not_under_armour', 'under_armour']
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            self.model = None
            self.classes = ['not_under_armour', 'under_armour']
    
    def predict_from_base64(self, image_base64: str):
        """Predict brand and materials from base64 encoded image"""
        try:
            # Decode base64 image
            image_data = base64.b64decode(image_base64)
            
            # Convert to numpy array
            nparr = np.frombuffer(image_data, np.uint8)
            bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if bgr is None:
                return {"error": "Failed to decode image"}
            
            return self.predict_from_bgr(bgr)
            
        except Exception as e:
            return {"error": f"Error processing image: {str(e)}"}
    
    def predict_from_bgr(self, bgr):
        """Predict brand and materials from BGR image array"""
        try:
            result = {
                "brand": None,
                "confidence": None,
                "materials": [],
                "recyclability": {"label": "unknown", "reason": "No analysis performed"},
                "ocr_text": "",
                "is_under_armour": False
            }
            
            # Brand prediction
            if self.model is not None:
                try:
                    brand_label, brand_conf = predict_brand_on_bgr(bgr, self.model, self.classes)
                    result["brand"] = brand_label
                    result["confidence"] = float(brand_conf)
                    result["is_under_armour"] = brand_label == "under_armour"
                except Exception as e:
                    print(f"Brand prediction error: {e}")
            
            # OCR and materials detection
            try:
                materials, raw_text = ocr_materials_from_image(bgr, None)
                result["materials"] = [{"name": n, "pct": p} for (n, p) in materials]
                result["ocr_text"] = raw_text
                
                # Check for Under Armour in text
                if contains_under_armour(raw_text) and not result["is_under_armour"]:
                    result["brand"] = "under_armour (via ocr)"
                    result["confidence"] = 0.8
                    result["is_under_armour"] = True
                
                # Assess recyclability
                if materials:
                    recy_label, recy_reason = assess_recyclability(materials)
                    result["recyclability"] = {"label": recy_label, "reason": recy_reason}
                    
            except Exception as e:
                print(f"OCR/Materials error: {e}")
            
            return result
            
        except Exception as e:
            return {"error": f"Error in prediction: {str(e)}"}
    
    def predict_from_file(self, image_path: str):
        """Predict brand and materials from image file path"""
        try:
            import cv2
            bgr = cv2.imread(image_path)
            if bgr is None:
                return {"error": f"Failed to load image from {image_path}"}
            return self.predict_from_bgr(bgr)
        except Exception as e:
            return {"error": f"Error loading image: {str(e)}"}

# Global service instance
service = UnderArmourService()

class RequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/detect':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                if 'image' not in data:
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "No image provided"}).encode())
                    return
                
                result = service.predict_from_base64(data['image'])
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

def run_server(port=8000):
    server = HTTPServer(('localhost', port), RequestHandler)
    print(f"🚀 Under Armour Detection Service running on http://localhost:{port}")
    print("📡 Endpoint: POST /detect")
    print("📝 Send JSON: {\"image\": \"base64_encoded_image\"}")
    server.serve_forever()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8000, help='Port to run server on')
    parser.add_argument('--image', help='Path to image file for testing')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    args = parser.parse_args()
    
    if args.image:
        # Test mode - process single image
        result = service.predict_from_file(args.image)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"Brand: {result.get('brand', 'Unknown')}")
            print(f"Confidence: {result.get('confidence', 0):.2f}")
            print(f"Is Under Armour: {result.get('is_under_armour', False)}")
            if result.get('materials'):
                print("Materials:")
                for mat in result['materials']:
                    print(f"  - {mat['pct']}% {mat['name']}")
    else:
        # Server mode
        run_server(args.port)
