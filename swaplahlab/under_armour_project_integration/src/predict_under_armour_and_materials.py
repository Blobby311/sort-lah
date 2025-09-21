import os
import argparse
import re
import time
import json
from pathlib import Path
from typing import List, Tuple, Optional

import cv2
import numpy as np
from PIL import Image
import torch
from torchvision import transforms, models

# Optional OCR
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except Exception:
    TESSERACT_AVAILABLE = False

# Optional boto3 for S3
try:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError
    BOTO3_AVAILABLE = True
except Exception:
    BOTO3_AVAILABLE = False


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = Path(os.getenv('UA_MODELS_DIR', PROJECT_ROOT / 'models'))


device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# -------------------------
# Brand model
# -------------------------

def load_brand_classifier(model_path: str):
    checkpoint = torch.load(model_path, map_location=device)
    classes = None
    if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
        model_state = checkpoint['model_state_dict']
        classes = checkpoint.get('classes')
    else:
        model_state = checkpoint
    if classes is None:
        classes = ['not_under_armour', 'under_armour']

    model = models.resnet18(pretrained=False)
    model.fc = torch.nn.Linear(model.fc.in_features, len(classes))
    model.load_state_dict(model_state)
    model.to(device)
    model.eval()
    return model, classes


def predict_brand(image: Image.Image, model, classes: List[str]) -> Tuple[str, float]:
    tx = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406],[0.229, 0.224, 0.225])
    ])
    x = tx(image.convert('RGB')).unsqueeze(0).to(device)
    with torch.no_grad():
        logits = model(x)
        probs = torch.softmax(logits, dim=1)
        conf, idx = torch.max(probs, dim=1)
        return classes[idx.item()], conf.item()


def predict_brand_on_bgr(bgr: np.ndarray, model, classes: List[str]) -> Tuple[str, float]:
    pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    return predict_brand(pil, model, classes)


# -------------------------
# OCR + Materials + Recyclability
# -------------------------

MATERIAL_PATTERNS = [
    r"(?i)(\d{1,3})\s*%\s*(polyester)",
    r"(?i)(\d{1,3})\s*%\s*(cotton)",
    r"(?i)(\d{1,3})\s*%\s*(nylon|polyamide)",
    r"(?i)(\d{1,3})\s*%\s*(elastane|spandex|lycra)",
    r"(?i)(\d{1,3})\s*%\s*(viscose|rayon)",
    r"(?i)(\d{1,3})\s*%\s*(acrylic)",
    r"(?i)(\d{1,3})\s*%\s*(wool)",
    r"(?i)(polyester)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(cotton)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(nylon|polyamide)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(elastane|spandex|lycra)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(viscose|rayon)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(acrylic)[^\n\r\d]{0,10}(\d{1,3})\s*%",
    r"(?i)(wool)[^\n\r\d]{0,10}(\d{1,3})\s*%",
]


def parse_materials(text: str) -> List[Tuple[str, int]]:
    found: List[Tuple[str, int]] = []
    for pat in MATERIAL_PATTERNS:
        for m in re.finditer(pat, text):
            g1, g2 = m.group(1), m.group(2)
            if g1.isdigit():
                pct = int(g1)
                name = g2.lower()
            else:
                name = g1.lower()
                pct = int(g2)
            if name in ("elastane", "spandex", "lycra"):
                name = "elastane"
            if name in ("viscose", "rayon"):
                name = "viscose"
            if name in ("nylon", "polyamide"):
                name = "nylon"
            found.append((name, pct))
    merged = {}
    for name, pct in found:
        merged[name] = max(pct, merged.get(name, 0))
    return sorted([(k, v) for k, v in merged.items()], key=lambda x: -x[1])


def assess_recyclability(materials: List[Tuple[str, int]]) -> Tuple[str, str]:
    if not materials:
        return "unknown", "No materials detected"
    total_pct = sum(p for _, p in materials)
    top_name, top_pct = materials[0]
    if total_pct < 80 and top_pct < 80:
        return "unknown", "Low-confidence OCR; try a tighter label crop"
    if len(materials) == 1 or top_pct >= 95:
        if top_name in {"cotton","polyester","nylon","wool","viscose","acrylic"}:
            return "recyclable", f"High single-fiber content (~{top_pct}% {top_name})"
    names = {n for n,_ in materials}
    elastane_pct = next((p for n,p in materials if n == 'elastane'), 0)
    if {"cotton","polyester"}.issubset(names):
        if elastane_pct <= 5:
            return "limited", "Cotton/polyester blends are harder to recycle"
        else:
            return "not_recyclable", "High elastane in blend reduces recyclability"
    if 'nylon' in names and ('cotton' in names or 'polyester' in names):
        return "limited", "Mixed synthetic/natural fibers; limited options"
    if elastane_pct >= 10:
        return "not_recyclable", "Elastane >=10% typically not recyclable"
    if elastane_pct > 0:
        return "limited", "Low elastane content; limited recycling"
    if len(materials) >= 2:
        return "limited", "Mixed fibers; specialized processes required"
    return "unknown", "Insufficient information"


def enhance_for_ocr(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, d=7, sigmaColor=50, sigmaSpace=50)
    th = cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,10)
    inv = cv2.bitwise_not(th)
    return inv if np.count_nonzero(inv) > np.count_nonzero(th) else th


def ocr_materials_from_image(bgr: np.ndarray, tess_path: Optional[str] = None) -> Tuple[List[Tuple[str,int]], str]:
    if not TESSERACT_AVAILABLE:
        return [], "pytesseract not installed"
    if tess_path:
        pytesseract.pytesseract.tesseract_cmd = tess_path
    pre = enhance_for_ocr(bgr)
    pil_img = Image.fromarray(pre)
    config = '--oem 3 --psm 6 -l eng'
    try:
        text = pytesseract.image_to_string(pil_img, config=config)
    except Exception as e:
        return [], f"OCR error: {e}"
    materials = parse_materials(text)
    return materials, text


def contains_under_armour(text: str) -> bool:
    t = re.sub(r"[^a-z]", "", text.lower())
    return ("underarmour" in t) or ("underarmor" in t)


def detect_logo_in_bgr(bgr: np.ndarray, logo_ctx) -> Tuple[bool, int]:
    orb, bf, tpl_des = logo_ctx
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    kp, des = orb.detectAndCompute(gray, None)
    if des is None or len(kp) < 8:
        return False, 0
    matches = bf.knnMatch(tpl_des, des, k=2)
    good = [m for m,n in matches if m.distance < 0.75*n.distance]
    return (len(good) >= 25), len(good)


def create_logo_ctx(template_path: Optional[str]):
    if not template_path or not os.path.isfile(template_path):
        return None
    tpl = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return None
    orb = cv2.ORB_create(nfeatures=1500)
    kp, des = orb.detectAndCompute(tpl, None)
    if des is None:
        return None
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    return (orb, bf, des)


def load_bgr_from_path_or_s3(path_or_s3: str) -> Optional[np.ndarray]:
    if path_or_s3.lower().startswith('s3://'):
        if not BOTO3_AVAILABLE:
            print("[Error] boto3 not available")
            return None
        without = path_or_s3[5:]
        parts = without.split('/', 1)
        if len(parts) != 2:
            print(f"[Error] Invalid S3 URI: {path_or_s3}")
            return None
        bucket, key = parts
        try:
            s3 = boto3.client('s3')
            obj = s3.get_object(Bucket=bucket, Key=key)
            data = np.frombuffer(obj['Body'].read(), np.uint8)
            return cv2.imdecode(data, cv2.IMREAD_COLOR)
        except (BotoCoreError, ClientError) as e:
            print(f"[Error] Failed to load from S3: {e}")
            return None
    else:
        if not os.path.isfile(path_or_s3):
            print(f"[Error] Image not found: {path_or_s3}")
            return None
        img = cv2.imread(path_or_s3)
        if img is None:
            print(f"[Error] Failed to read image: {path_or_s3}")
        return img


# -------------------------
# Webcam interactive
# -------------------------

def run_webcam(model, classes, tess_path: Optional[str], logo_ctx, camera_index: int = 0, use_dshow: bool = True):
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW) if use_dshow else cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print("Could not open webcam.")
        return

    print("Press 'q' to quit | s=center brand | b=brand ROI | l=logo ROI | m=OCR label | a=auto (motion ROI)")
    last_brand = None
    last_conf = 0.0
    last_materials = None
    last_recy = None

    back_sub = cv2.createBackgroundSubtractorMOG2(history=400, varThreshold=32, detectShadows=False)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue
            disp = frame.copy()

            key = cv2.waitKey(1) & 0xFF
            if key == ord('s'):
                if model is not None:
                    H, W = frame.shape[:2]
                    cx0, cy0 = int(W*0.2), int(H*0.2)
                    cx1, cy1 = int(W*0.8), int(H*0.8)
                    roi = frame[cy0:cy1, cx0:cx1]
                    label, conf = predict_brand_on_bgr(roi, model, classes)
                    last_brand, last_conf = label, conf
                    print(f"Brand (center): {label} ({conf:.2f})")
                else:
                    print("[Info] No brand model loaded.")
            elif key == ord('b'):
                if model is not None:
                    r = cv2.selectROI("Select shirt region", frame, fromCenter=False, showCrosshair=True)
                    cv2.destroyWindow("Select shirt region")
                    x,y,w,h = map(int, r)
                    if w>0 and h>0:
                        roi = frame[y:y+h, x:x+w]
                        label, conf = predict_brand_on_bgr(roi, model, classes)
                        last_brand, last_conf = label, conf
                        print(f"[Brand ROI] {label} ({conf:.2f})")
                else:
                    print("[Info] No brand model loaded.")
            elif key == ord('l'):
                if logo_ctx is not None:
                    r = cv2.selectROI("Select logo region", frame, fromCenter=False, showCrosshair=True)
                    cv2.destroyWindow("Select logo region")
                    x,y,w,h = map(int, r)
                    if w>0 and h>0:
                        roi = frame[y:y+h, x:x+w]
                        detected, score = detect_logo_in_bgr(roi, logo_ctx)
                        if detected:
                            last_brand, last_conf = "under_armour (via logo)", min(1.0, score/50.0)
                            print(f"[Logo] Matched. Score={score}")
                        else:
                            print(f"[Logo] No match. Score={score}")
                else:
                    print("[Info] Provide --logo_template for logo matching.")
            elif key == ord('m'):
                r = cv2.selectROI("Select label region", frame, fromCenter=False, showCrosshair=True)
                cv2.destroyWindow("Select label region")
                x,y,w,h = map(int, r)
                if w>0 and h>0:
                    roi = frame[y:y+h, x:x+w]
                    materials, raw_text = ocr_materials_from_image(roi, tess_path)
                    if materials:
                        print("Materials detected:")
                        for name, pct in materials:
                            print(f" - {pct}% {name}")
                        recy_label, recy_reason = assess_recyclability(materials)
                        print(f"Recyclability: {recy_label} — {recy_reason}")
                        last_materials = materials
                        last_recy = (recy_label, recy_reason)
                    else:
                        print("No materials parsed. Raw OCR text:\n" + raw_text)
                    if contains_under_armour(raw_text):
                        last_brand, last_conf = "under_armour (via OCR)", 1.0
                        print("[Brand] Detected via OCR text")
            elif key == ord('a'):
                fg = back_sub.apply(frame)
                fg = cv2.medianBlur(fg, 5)
                fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, kernel, iterations=1)
                fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel, iterations=2)
                contours,_ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if contours:
                    c = max(contours, key=cv2.contourArea)
                    area = cv2.contourArea(c)
                    if area > 2000 and model is not None:
                        x,y,w,h = cv2.boundingRect(c)
                        x2,y2 = min(frame.shape[1], x+w), min(frame.shape[0], y+h)
                        roi = frame[max(0,y):y2, max(0,x):x2]
                        label, conf = predict_brand_on_bgr(roi, model, classes)
                        last_brand, last_conf = label, conf
                        cv2.rectangle(disp, (x,y),(x2,y2),(0,255,255),2)
                        print(f"[Auto ROI] {label} ({conf:.2f}) at {x},{y},{x2-x}x{y2-y}")
            elif key == ord('q'):
                break

            if last_brand is not None:
                cv2.putText(disp, f"Brand: {last_brand} ({last_conf:.2f})", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,0), 2)
            if last_materials is not None:
                y0 = 70
                cv2.putText(disp, "Materials:", (20, y0), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)
                y = y0 + 24
                for name, pct in last_materials[:4]:
                    cv2.putText(disp, f"- {pct}% {name}", (30, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,0), 2)
                    y += 22
                if last_recy:
                    cv2.putText(disp, f"Recyclability: {last_recy[0]}", (20, y+8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)

            H, W = disp.shape[:2]
            cx0, cy0 = int(W*0.2), int(H*0.2)
            cx1, cy1 = int(W*0.8), int(H*0.8)
            cv2.rectangle(disp, (cx0, cy0), (cx1, cy1), (255,255,0), 1)
            cv2.putText(disp, "Keys: s=center, b=ROI, l=logo, m=label OCR, a=auto, q=quit", (20, H-20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255,255,255), 1)
            cv2.imshow("UA Brand + Materials", disp)
    except KeyboardInterrupt:
        print("\n[Info] Interrupted. Closing webcam...")
    finally:
        cap.release()
        cv2.destroyAllWindows()


# -------------------------
# Headless JSON mode
# -------------------------

def main():
    parser = argparse.ArgumentParser(description="Under Armour brand + materials OCR")
    parser.add_argument('--model', default=str(MODELS_DIR / 'under_armour_classifier.pth'))
    parser.add_argument('--webcam', action='store_true')
    parser.add_argument('--camera_index', type=int, default=0)
    parser.add_argument('--no_dshow', action='store_true')
    parser.add_argument('--image', type=str)
    parser.add_argument('--s3_uri', type=str)
    parser.add_argument('--tesseract_path', type=str, default=None)
    parser.add_argument('--logo_template', type=str, default=None)
    parser.add_argument('--json_out', action='store_true')
    args = parser.parse_args()

    model = None
    classes = None
    try:
        if os.path.isfile(args.model):
            model, classes = load_brand_classifier(args.model)
        else:
            print(f"[Info] Brand model not found at {args.model}. OCR-only mode.")
    except Exception as e:
        print(f"[Info] Could not load brand model ({e}). OCR-only mode.")

    logo_ctx = create_logo_ctx(args.logo_template) if args.logo_template else None

    if args.json_out:
        source = args.s3_uri or args.image
        if not source:
            print(json.dumps({"error":"Provide --image or --s3_uri with --json_out"}))
            return
        bgr = load_bgr_from_path_or_s3(source)
        if bgr is None:
            print(json.dumps({"error":f"Failed to load image from {source}"}))
            return
        if args.tesseract_path:
            try:
                pytesseract.pytesseract.tesseract_cmd = args.tesseract_path
            except Exception:
                pass
        brand_label = None
        brand_conf = None
        if model is not None:
            brand_label, brand_conf = predict_brand_on_bgr(bgr, model, classes)
        materials, raw_text = ocr_materials_from_image(bgr, args.tesseract_path)
        recy_label, recy_reason = assess_recyclability(materials)
        if brand_label is None and contains_under_armour(raw_text):
            brand_label = "under_armour (via ocr)"
            brand_conf = 1.0
        logo_match = None
        if logo_ctx is not None:
            detected, score = detect_logo_in_bgr(bgr, logo_ctx)
            logo_match = {"detected": bool(detected), "score": int(score)}
            if detected and (brand_label is None or (brand_label and brand_label.startswith('not_'))):
                brand_label = "under_armour (via logo)"
                brand_conf = max(brand_conf or 0.0, min(1.0, score/50.0))
        result = {
            "brand": brand_label,
            "confidence": brand_conf,
            "materials": [{"name": n, "pct": p} for (n, p) in materials],
            "recyclability": {"label": recy_label, "reason": recy_reason},
            "ocr_text": raw_text,
            "logo": logo_match,
            "source": source,
        }
        print(json.dumps(result, ensure_ascii=False))
        return

    if args.webcam:
        run_webcam(model, classes, args.tesseract_path, logo_ctx, camera_index=args.camera_index, use_dshow=(not args.no_dshow))
    elif args.image:
        bgr = load_bgr_from_path_or_s3(args.image)
        if bgr is None:
            print("Failed to load image")
            return
        if model is not None:
            label, conf = predict_brand_on_bgr(bgr, model, classes)
            print(f"Brand: {label} ({conf:.2f})")
        materials, raw_text = ocr_materials_from_image(bgr, args.tesseract_path)
        if materials:
            print("Materials detected:")
            for name,pct in materials:
                print(f" - {pct}% {name}")
            recy_label, recy_reason = assess_recyclability(materials)
            print(f"Recyclability: {recy_label} — {recy_reason}")
        else:
            print("No materials parsed. Raw OCR text:\n" + raw_text)
    else:
        print("Please provide --webcam or --image <path>. For servers, use --json_out with --image or --s3_uri.")


if __name__ == '__main__':
    main()
