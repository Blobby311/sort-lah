#!/usr/bin/env python3
"""
Quick test of the Python service
"""

import requests
import json

def test_service():
    try:
        # Test with a simple request
        response = requests.post(
            "http://localhost:8000/detect",
            json={"image": "test"},
            timeout=5
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_service()
