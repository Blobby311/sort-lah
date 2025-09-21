#!/usr/bin/env python3
"""
Deploy Under Armour Detection Service to AWS Lambda
"""

import os
import json
import zipfile
import boto3
from pathlib import Path
import shutil

def create_lambda_package():
    """Create a deployment package for AWS Lambda"""
    
    print("📦 Creating Lambda deployment package...")
    
    # Create deployment directory
    deploy_dir = Path("lambda_deploy")
    if deploy_dir.exists():
        shutil.rmtree(deploy_dir)
    deploy_dir.mkdir()
    
    # Copy Python service
    shutil.copy("local_ua_service.py", deploy_dir / "lambda_handler.py")
    
    # Copy the under_armour_project_integration
    ua_project = Path("under_armour_project_integration")
    if ua_project.exists():
        shutil.copytree(ua_project, deploy_dir / "under_armour_project_integration")
    
    # Create requirements.txt for Lambda
    requirements = [
        "torch==1.9.0",
        "torchvision==0.10.0", 
        "opencv-python-headless==4.5.0",
        "Pillow==8.0.0",
        "numpy==1.21.0",
        "pytesseract==0.3.8"
    ]
    
    with open(deploy_dir / "requirements.txt", "w") as f:
        f.write("\n".join(requirements))
    
    # Create Lambda handler
    lambda_code = '''
import json
import base64
import sys
from pathlib import Path

# Add the under_armour_project_integration to Python path
sys.path.insert(0, '/var/task/under_armour_project_integration/src')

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
    print(f"Error importing modules: {e}")

class UnderArmourService:
    def __init__(self):
        self.model = None
        self.classes = None
        self.model_path = "/var/task/under_armour_project_integration/models/under_armour_classifier.pth"
        self.load_model()
    
    def load_model(self):
        try:
            if Path(self.model_path).exists():
                self.model, self.classes = load_brand_classifier(self.model_path)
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
        try:
            image_data = base64.b64decode(image_base64)
            nparr = np.frombuffer(image_data, np.uint8)
            bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if bgr is None:
                return {"error": "Failed to decode image"}
            
            return self.predict_from_bgr(bgr)
        except Exception as e:
            return {"error": f"Error processing image: {str(e)}"}
    
    def predict_from_bgr(self, bgr):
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
                
                if contains_under_armour(raw_text) and not result["is_under_armour"]:
                    result["brand"] = "under_armour (via ocr)"
                    result["confidence"] = 0.8
                    result["is_under_armour"] = True
                
                if materials:
                    recy_label, recy_reason = assess_recyclability(materials)
                    result["recyclability"] = {"label": recy_label, "reason": recy_reason}
                    
            except Exception as e:
                print(f"OCR/Materials error: {e}")
            
            return result
        except Exception as e:
            return {"error": f"Error in prediction: {str(e)}"}

# Global service instance
service = UnderArmourService()

def lambda_handler(event, context):
    """AWS Lambda handler"""
    try:
        # Handle CORS
        headers = {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'POST, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type'
        }
        
        if event.get('httpMethod') == 'OPTIONS':
            return {
                'statusCode': 200,
                'headers': headers,
                'body': json.dumps({'message': 'CORS preflight'})
            }
        
        # Parse request body
        if isinstance(event.get('body'), str):
            body = json.loads(event['body'])
        else:
            body = event.get('body', {})
        
        if 'image' not in body:
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({"error": "No image provided"})
            }
        
        # Process image
        result = service.predict_from_base64(body['image'])
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps(result)
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({"error": str(e)})
        }
'''
    
    with open(deploy_dir / "lambda_handler.py", "w") as f:
        f.write(lambda_code)
    
    # Create deployment zip
    zip_path = "under_armour_lambda.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(deploy_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(deploy_dir)
                zipf.write(file_path, arc_path)
    
    print(f"✅ Created deployment package: {zip_path}")
    return zip_path

def deploy_to_aws(zip_path):
    """Deploy the package to AWS Lambda"""
    
    print("🚀 Deploying to AWS Lambda...")
    
    # Initialize AWS clients
    lambda_client = boto3.client('lambda')
    iam_client = boto3.client('iam')
    
    # Create IAM role for Lambda
    role_name = "UnderArmourDetectionRole"
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "lambda.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }
        ]
    }
    
    try:
        # Create or get role
        try:
            role = iam_client.get_role(RoleName=role_name)
            role_arn = role['Role']['Arn']
        except iam_client.exceptions.NoSuchEntityException:
            role = iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(policy_document),
                Description="Role for Under Armour Detection Lambda"
            )
            role_arn = role['Role']['Arn']
            
            # Attach basic execution policy
            iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn='arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
            )
        
        # Create or update Lambda function
        function_name = "under-armour-detection"
        
        try:
            # Update existing function
            with open(zip_path, 'rb') as zip_file:
                lambda_client.update_function_code(
                    FunctionName=function_name,
                    ZipFile=zip_file.read()
                )
            print(f"✅ Updated Lambda function: {function_name}")
        except lambda_client.exceptions.ResourceNotFoundException:
            # Create new function
            with open(zip_path, 'rb') as zip_file:
                lambda_client.create_function(
                    FunctionName=function_name,
                    Runtime='python3.9',
                    Role=role_arn,
                    Handler='lambda_handler.lambda_handler',
                    Code={'ZipFile': zip_file.read()},
                    Description='Under Armour brand detection service',
                    Timeout=30,
                    MemorySize=1024
                )
            print(f"✅ Created Lambda function: {function_name}")
        
        # Get function URL
        try:
            url_config = lambda_client.create_function_url_config(
                FunctionName=function_name,
                AuthType='NONE',
                Cors={
                    'AllowCredentials': False,
                    'AllowHeaders': ['Content-Type'],
                    'AllowMethods': ['POST', 'OPTIONS'],
                    'AllowOrigins': ['*'],
                    'ExposeHeaders': [],
                    'MaxAge': 86400
                }
            )
            function_url = url_config['FunctionUrl']
            print(f"🌐 Function URL: {function_url}")
            print(f"📡 Endpoint: POST {function_url}")
            
            return function_url
            
        except lambda_client.exceptions.ResourceConflictException:
            # URL already exists, get it
            url_config = lambda_client.get_function_url_config(FunctionName=function_name)
            function_url = url_config['FunctionUrl']
            print(f"🌐 Function URL: {function_url}")
            return function_url
            
    except Exception as e:
        print(f"❌ Error deploying to AWS: {e}")
        return None

def main():
    print("🚀 Deploying Under Armour Detection to AWS...")
    
    # Create deployment package
    zip_path = create_lambda_package()
    
    # Deploy to AWS
    function_url = deploy_to_aws(zip_path)
    
    if function_url:
        print("\n✅ Deployment successful!")
        print(f"🌐 Your Under Armour detection service is now available at:")
        print(f"   {function_url}")
        print("\n📝 To use in your SwapLah app, update the API endpoint in:")
        print("   src/lib/api.ts")
        print("   Change the URL to your Lambda function URL")
    else:
        print("❌ Deployment failed!")

if __name__ == "__main__":
    main()
