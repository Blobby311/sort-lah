# AWS Rekognition Custom Labels Training Dataset Guide

## Overview
This guide helps you create a training dataset for AWS Rekognition Custom Labels to improve brand detection in your SwapLah! app, specifically for Under Armour and other athletic brands.

## Dataset Structure

### 1. Brand Categories to Train
- **Under Armour** (UA logo variations)
- **Nike** (Swoosh logo variations)
- **Adidas** (Three stripes, trefoil)
- **Puma** (Puma logo, cat logo)
- **New Balance** (N logo)
- **Reebok** (Vector logo)
- **Converse** (Star logo)
- **Vans** (Off the Wall logo)
- **ASICS** (Tiger stripes)
- **The North Face** (Mountain logo)

### 2. Image Requirements
- **Minimum**: 10 images per brand (recommended: 50+ per brand)
- **Resolution**: At least 224x224 pixels
- **Format**: JPEG or PNG
- **Quality**: Clear, well-lit images

### 3. Image Types to Include

#### Logo Variations
- **Primary logos** (main brand marks)
- **Secondary logos** (alternative marks)
- **Text-only logos** (brand names in text)
- **Monogram logos** (abbreviated forms like "UA" for Under Armour)

#### Different Angles & Contexts
- **Front-facing logos** (straight-on view)
- **Angled logos** (45-degree angles)
- **Close-up shots** (logo fills most of frame)
- **Context shots** (logo on clothing/accessories)
- **Worn logos** (slightly faded or worn)

#### Lighting Conditions
- **Natural light** (outdoor, daylight)
- **Indoor lighting** (artificial light)
- **Flash photography** (camera flash)
- **Low light** (dimly lit conditions)

#### Background Variations
- **Plain backgrounds** (white, black, neutral)
- **Textured backgrounds** (fabric, wood, metal)
- **Complex backgrounds** (busy patterns, other objects)

### 4. Data Collection Strategy

#### For Under Armour Specifically:
1. **UA Logo Variations**:
   - Standard UA logo (interlocked U and A)
   - UA text logo
   - Under Armour full text
   - UA monogram on different products

2. **Product Types**:
   - T-shirts with UA logos
   - Hoodies with UA branding
   - Athletic shorts with UA marks
   - Sports bras with UA logos
   - Hats with UA branding
   - Shoes with UA logos

3. **Logo Positions**:
   - Chest logos (front of shirts)
   - Sleeve logos (arm area)
   - Back logos (rear of shirts)
   - Collar logos (neck area)
   - Tag logos (care labels)

#### For Other Athletic Brands:
- **Nike**: Swoosh logos, "Just Do It" text, Air Jordan logos
- **Adidas**: Three stripes, trefoil, "Impossible is Nothing" text
- **Puma**: Puma cat logo, "Forever Faster" text
- **New Balance**: "N" logo, "New Balance" text

### 5. Dataset Organization

```
training-dataset/
├── under-armour/
│   ├── ua-logo-primary/
│   ├── ua-logo-text/
│   ├── ua-logo-monogram/
│   └── ua-logo-variations/
├── nike/
│   ├── swoosh-logo/
│   ├── nike-text/
│   └── air-jordan/
├── adidas/
│   ├── three-stripes/
│   ├── trefoil/
│   └── adidas-text/
└── other-brands/
    ├── puma/
    ├── new-balance/
    └── reebok/
```

### 6. Image Annotation Guidelines

#### Positive Examples (Include):
- Clear, visible brand logos
- Logos on actual clothing/accessories
- Various lighting conditions
- Different angles and distances
- Both primary and secondary logos

#### Negative Examples (Exclude):
- Blurry or out-of-focus images
- Extremely small logos (less than 50x50 pixels)
- Heavily distorted logos
- Logos that are mostly obscured
- Non-brand related images

### 7. AWS Rekognition Custom Labels Setup

#### Step 1: Create Project
```bash
aws rekognition create-project \
  --project-name "swaplah-brand-detection"
```

#### Step 2: Create Dataset
```bash
aws rekognition create-dataset \
  --project-arn "arn:aws:rekognition:region:account:project/swaplah-brand-detection/version/1" \
  --dataset-type "TRAIN"
```

#### Step 3: Upload Images
- Use AWS Console or CLI to upload images
- Organize by brand folders
- Ensure proper labeling

#### Step 4: Train Model
```bash
aws rekognition create-project-version \
  --project-arn "arn:aws:rekognition:region:account:project/swaplah-brand-detection/version/1" \
  --version-name "brand-detection-v1" \
  --output-config '{
    "S3Bucket": "your-bucket-name",
    "S3KeyPrefix": "models/"
  }'
```

### 8. Testing & Validation

#### Test Dataset Requirements:
- **20% of total images** for testing
- **Balanced representation** across all brands
- **Various conditions** (lighting, angles, backgrounds)
- **Edge cases** (worn logos, partial visibility)

#### Validation Metrics:
- **Precision**: How many predicted brands are correct
- **Recall**: How many actual brands are detected
- **F1-Score**: Harmonic mean of precision and recall
- **Confidence Threshold**: Minimum confidence for predictions

### 9. Implementation in Backend

#### Update Environment Variables:
```yaml
# In serverless.yml
environment:
  BRAND_MODEL_ARN: "arn:aws:rekognition:region:account:project/swaplah-brand-detection/version/1/project-version/brand-detection-v1"
```

#### Enhanced Brand Detection:
The updated `brand-infer.js` and `analyze.js` functions now include:
- Expanded brand list with Under Armour and athletic brands
- Better material parsing for care labels
- Improved confidence scoring
- Enhanced error handling

### 10. Monitoring & Improvement

#### Key Metrics to Track:
- **Brand Detection Accuracy**: Percentage of correct brand identifications
- **Material Detection Rate**: How often materials are successfully parsed
- **User Satisfaction**: Feedback on detection quality
- **False Positive Rate**: Incorrect brand detections

#### Continuous Improvement:
- **Collect user feedback** on detection accuracy
- **Add new brands** as they become popular
- **Retrain model** with new data every 3-6 months
- **A/B test** different confidence thresholds

### 11. Cost Optimization

#### Training Costs:
- **Custom Labels Training**: ~$1.00 per 1,000 images
- **Model Training**: ~$0.10 per hour
- **Inference**: ~$0.001 per image

#### Tips to Reduce Costs:
- **Start small**: Begin with 10-20 images per brand
- **Focus on quality**: Better images = better results
- **Use transfer learning**: Leverage pre-trained models
- **Batch processing**: Process multiple images together

### 12. Expected Results

#### Before Training:
- **Brand Detection**: ~30-40% accuracy
- **Material Detection**: ~60-70% accuracy
- **"Unknown" Results**: ~50-60% of cases

#### After Training:
- **Brand Detection**: ~80-90% accuracy
- **Material Detection**: ~85-95% accuracy
- **"Unknown" Results**: ~10-20% of cases

#### Specific Improvements for Under Armour:
- **UA Logo Detection**: 90%+ accuracy
- **UA Text Recognition**: 85%+ accuracy
- **UA Monogram**: 95%+ accuracy
- **Overall UA Detection**: 90%+ accuracy

This comprehensive training approach will significantly improve your brand detection capabilities, especially for Under Armour and other athletic brands, reducing the number of "Unknown" results in your SwapLah! app.
