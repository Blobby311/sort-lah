# Under Armour Integration for SwapLah!

This integration adds real-time Under Armour brand detection and material analysis to your SwapLah! app using your trained PyTorch model.

## 🚀 Quick Start

### Option 1: Use the Startup Scripts

**Windows:**
```bash
start_services.bat
```

**Mac/Linux:**
```bash
./start_services.sh
```

### Option 2: Manual Setup

1. **Install Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the Under Armour Service:**
   ```bash
   python local_ua_service.py --port 8000
   ```

3. **Start the React App:**
   ```bash
   npm run dev
   ```

## 🔧 How It Works

### Architecture
```
Camera Photo → Base64 → Python Service → PyTorch Model → Brand Detection
     ↓
Material Analysis → OCR → Recyclability Assessment
```

### Components

1. **`local_ua_service.py`** - Python HTTP server that runs your trained model
2. **`under_armour_service.py`** - Core Python service for brand detection
3. **Updated `api.ts`** - Frontend integration that calls the Python service
4. **Enhanced `brand-infer.js`** - Backend integration for production

### Detection Flow

1. **User takes photo** in Step 2 (Logo shot)
2. **Image is converted** to base64
3. **Python service** processes the image with your trained model
4. **Brand detection** returns Under Armour confidence score
5. **Material analysis** extracts fabric composition from care labels
6. **Results displayed** in the "Brand guess" section

## 📊 What Gets Detected

### Brand Detection
- **Under Armour logos** (trained model)
- **UA text** (OCR fallback)
- **Confidence scores** (0-100%)

### Material Analysis
- **Cotton, Polyester, Nylon, Spandex, etc.**
- **Percentage composition** from care labels
- **Recyclability assessment**

### Example Results
```json
{
  "brand": "under_armour",
  "confidence": 0.92,
  "is_under_armour": true,
  "materials": [
    {"name": "cotton", "pct": 60},
    {"name": "polyester", "pct": 35},
    {"name": "spandex", "pct": 5}
  ],
  "recyclability": {
    "label": "limited",
    "reason": "Cotton/polyester blends are harder to recycle"
  }
}
```

## 🎯 Testing

### Test with Sample Images
```bash
# Test the Python service directly
python local_ua_service.py --image "path/to/under_armour_image.jpg" --json

# Test with base64
python local_ua_service.py --base64 "base64_encoded_image" --json
```

### Test in Browser
1. Open http://localhost:5173
2. Go to any category (clothing, pants, shoes, accessories)
3. Take a photo in Step 2 (Logo shot)
4. Watch for "Brand guess: Under Armour" with confidence percentage

## 🔧 Configuration

### Model Path
The service looks for your trained model at:
```
under_armour_project_integration/models/under_armour_classifier.pth
```

### Service Port
Default: `8000` (change in `local_ua_service.py`)

### Frontend Integration
The frontend calls: `http://localhost:8000/detect`

## 🚀 Production Deployment

### Option 1: AWS Lambda
1. Package the Python service as a Lambda function
2. Update the API endpoint in `api.ts`
3. Deploy with your existing serverless backend

### Option 2: Docker Container
1. Create a Dockerfile for the Python service
2. Deploy to ECS or similar container service
3. Update API endpoints accordingly

### Option 3: EC2 Instance
1. Deploy Python service to EC2
2. Use nginx as reverse proxy
3. Update frontend to call production endpoint

## 📈 Performance

### Expected Performance
- **Brand Detection**: ~200-500ms per image
- **Material Analysis**: ~300-800ms per image
- **Total Processing**: ~500-1300ms per image

### Optimization Tips
1. **Resize images** before sending to Python service
2. **Cache model** in memory (already implemented)
3. **Use GPU** if available (set `device = 'cuda'`)
4. **Batch processing** for multiple images

## 🐛 Troubleshooting

### Common Issues

1. **"Module not found" errors**
   ```bash
   pip install -r requirements.txt
   ```

2. **"Model not found" error**
   - Check that `under_armour_classifier.pth` exists in the models folder
   - Verify the model was trained correctly

3. **"Connection refused" error**
   - Make sure Python service is running on port 8000
   - Check firewall settings

4. **"CORS error" in browser**
   - The Python service includes CORS headers
   - Make sure you're calling from the correct origin

### Debug Mode
```bash
# Run Python service with debug output
python local_ua_service.py --port 8000 --debug
```

## 📝 API Reference

### POST /detect
**Request:**
```json
{
  "image": "base64_encoded_image_data"
}
```

**Response:**
```json
{
  "brand": "under_armour",
  "confidence": 0.92,
  "is_under_armour": true,
  "materials": [
    {"name": "cotton", "pct": 60},
    {"name": "polyester", "pct": 35}
  ],
  "recyclability": {
    "label": "limited",
    "reason": "Mixed materials reduce recyclability"
  },
  "ocr_text": "60% Cotton 35% Polyester 5% Spandex"
}
```

## 🎉 Success!

Once everything is running, you should see:

1. **Real-time Under Armour detection** in Step 2 of the wizard
2. **Confidence percentages** for brand detection
3. **Material composition** from care labels
4. **Recyclability assessment** for sustainability scoring

Your SwapLah! app now has advanced AI-powered brand detection using your custom-trained Under Armour model! 🚀
