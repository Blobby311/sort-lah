const { randomUUID } = require("crypto");
const {
  RekognitionClient,
  DetectLabelsCommand,
  DetectCustomLabelsCommand,
  DetectTextCommand,
} = require("@aws-sdk/client-rekognition");
const {
  TextractClient,
  DetectDocumentTextCommand,
} = require("@aws-sdk/client-textract");
const { DynamoDBClient, PutItemCommand } = require("@aws-sdk/client-dynamodb");

const rek = new RekognitionClient({});
const tex = new TextractClient({});
const ddb = new DynamoDBClient({});

const BUCKET = process.env.UPLOADS_BUCKET;
const TABLE_ITEMS = process.env.TABLE_ITEMS;
const TABLE_VOUCHERS = process.env.TABLE_VOUCHERS;
const BRAND_MODEL_ARN = process.env.BRAND_MODEL_ARN || null;

const KNOWN_BRANDS = [
  // Luxury brands
  "Gucci","Louis Vuitton","LV","Prada","Chanel","Balenciaga","Dior","YSL","Hermes","Burberry",
  // Athletic/Sport brands
  "Nike","Adidas","Puma","New Balance","Under Armour","UA","Reebok","Converse","Vans","ASICS",
  "Mizuno","Brooks","Saucony","Salomon","The North Face","Patagonia","Columbia","Arc'teryx",
  // Fast fashion & mainstream
  "Zara","Uniqlo","H&M","Gap","Old Navy","Banana Republic","Forever 21","Urban Outfitters",
  "American Eagle","Hollister","Abercrombie","Aeropostale","Express","Guess","Tommy Hilfiger",
  // Accessories & bags
  "Coach","Kate Spade","Fossil","Michael Kors","Tory Burch","Longchamp","MCM","Furla",
  // Regional brands
  "Padini","Giordano","Cotton On","Levi's","Supreme","Carhartt","Dickies","Champion",
  "Stussy","Bape","Off-White","Fear of God","Essentials","Yeezy","Travis Scott"
];
const BRAND_TIERS = {
  TIER_A: ["Gucci","Louis Vuitton","Prada","Chanel","Balenciaga","Dior","Rolex","YSL","Hermes","Burberry","Off-White","Fear of God"],
  TIER_B: ["Nike","Adidas","Puma","New Balance","Under Armour","Reebok","Converse","Vans","ASICS","The North Face","Patagonia","Columbia","Arc'teryx","Zara","Uniqlo","H&M","Coach","Kate Spade","Fossil","Michael Kors","Tommy Hilfiger","Cotton On","Giordano","Padini","Levi's","Supreme","Carhartt","Champion","Stussy","Bape"],
  TIER_C: ["Gap","Old Navy","Banana Republic","Forever 21","Urban Outfitters","American Eagle","Hollister","Abercrombie","Aeropostale","Express","Guess","Dickies","Essentials"]
};
const MULT = { TIER_A: 1.6, TIER_B: 1.3, TIER_C: 1.0 };

exports.handler = async (event) => {
  try {
    const body = JSON.parse(event.body || "{}");
    const { sessionId, category, objects, selfReport, hintBrand } = body;
    if (!sessionId || !category || !Array.isArray(objects) || objects.length === 0) {
      return reply(400, { error: "sessionId, category, objects[] required" });
    }

    const frontKey = findByName(objects, ["front", "full"]) || objects[0]?.key;
    const logoKey  = findByName(objects, ["logo","brand"])  || objects[1]?.key || frontKey;
    const tagKey   = findByName(objects, ["tag","care","material","label"]) || objects[2]?.key || logoKey;

    // 1) Materials via Textract (care tag)
    const tagText = await readTagText(tagKey);
    const material = parseMaterial(tagText);

    // 2) Brand from Custom Labels (logo-only) + OCR fallback
    const fromLogo = await detectBrandLogo([logoKey, frontKey]); // {brand, confidence} | null
    const fromText = await ocrBrandFromImage(logoKey);           // string | null
    const hint = (hintBrand || "").trim() || null;

    let brand = hint || null;
    let brandSource = hint ? "hintBrand" : "unknown";
    if (fromLogo && (fromLogo.confidence || 0) >= 65) {
      brand = fromLogo.brand; brandSource = "logo-model";
    } else if (!brand && fromText) {
      brand = fromText; brandSource = "ocr-text";
    }

    // 3) Generic labels (for denim/leather bonus)
    const generic = await detectGenericLabels([frontKey, logoKey]);

    // 4) Scoring
    let base = 100;
    if (selfReport?.hole)   base -= 25;
    if (selfReport?.stain)  base -= 20;
    if (selfReport?.fading) base -= 15;

    let bonus = 0;
    if (material.leather || material.wool || material.silk) bonus += 10;
    if ((material.cotton || 0) >= 100 || generic.has("denim")) bonus += 5;
    else if ((material.cotton || 0) >= 60) bonus += 2;

    const tier = tierOf(brand);
    const finalScore = Math.min(160, Math.round((Math.max(10, base) + bonus) * MULT[tier]));
    const percent = scoreToVoucherPercent(finalScore);

    // 5) Persist
    const itemId = randomUUID();
    const code = "SWAP-" + Math.random().toString(36).slice(2, 8).toUpperCase();
    const expiresAt = new Date(Date.now() + 14 * 24 * 3600 * 1000).toISOString();

    await ddb.send(new PutItemCommand({
      TableName: TABLE_ITEMS,
      Item: {
        pk:        { S: itemId },
        sessionId: { S: sessionId },
        category:  { S: category },
        s3Keys:    { S: JSON.stringify(objects) },
        analysis:  { S: JSON.stringify({
                      brandFinal: brand, brandSource,
                      brandLogoCandidate: fromLogo, brandTextCandidate: fromText, hintBrand: hint,
                      materialsParsed: material, tagText,
                      genericLabels: [...generic]
                    }) },
        score:     { N: String(finalScore) },
        code:      { S: code },
        createdAt: { S: new Date().toISOString() },
      }
    }));
    await ddb.send(new PutItemCommand({
      TableName: TABLE_VOUCHERS,
      Item: {
        pk:        { S: code },
        percent:   { N: String(percent) },
        status:    { S: "active" },
        expiresAt: { S: expiresAt }
      }
    }));

    return reply(200, {
      itemId,
      brand,
      material,
      condition: selfReport || {},
      score: finalScore,
      voucher: { code, percent, expiresAt },
    });

  } catch (e) {
    console.error(e);
    return reply(500, { error: "analyze failed", details: String(e) });
  }
};

// ---------- helpers ----------
function reply(status, body) {
  return { statusCode: status, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}
function findByName(objects, needles) {
  for (const o of objects) {
    const k = (o.key || "").toLowerCase();
    if (needles.some(n => k.includes(n))) return o.key;
  }
  return null;
}
async function readTagText(key) {
  try {
    const r = await tex.send(new DetectDocumentTextCommand({ Document: { S3Object: { Bucket: BUCKET, Name: key }}}));
    return (r.Blocks || []).filter(b => b.Text).map(b => b.Text).join(" ");
  } catch { return ""; }
}
function parseMaterial(text) {
  const out = {};
  const map = { 
    elastane:"spandex", rayon:"viscose", polyamide:"nylon", tencel:"lyocell",
    modal:"viscose", bamboo:"viscose", eucalyptus:"lyocell", cupro:"viscose"
  };
  
  // Enhanced regex patterns for better material detection
  const patterns = [
    // Standard percentage format: "100% Cotton"
    /(\d{1,3})%\s*(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)/ig,
    // Alternative format: "Cotton 100%"
    /(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)\s*(\d{1,3})%/ig,
    // Without percentage: "100% Cotton" or "Cotton"
    /(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)/ig
  ];
  
  for (const re of patterns) {
    let m;
    while ((m = re.exec(text || ""))) {
      let material = (m[1] || m[2] || "").toLowerCase();
      let percentage = parseInt(m[1] || m[2] || "100", 10);
      
      // Handle different pattern formats
      if (m[2] && !isNaN(parseInt(m[2], 10))) {
        material = m[1].toLowerCase();
        percentage = parseInt(m[2], 10);
      } else if (m[1] && isNaN(parseInt(m[1], 10))) {
        material = m[1].toLowerCase();
        percentage = 100; // Default if no percentage found
      }
      
      if (map[material]) material = map[material];
      out[material] = (out[material] || 0) + percentage;
    }
  }
  
  // Normalize percentages to not exceed 100%
  const total = Object.values(out).reduce((sum, val) => sum + val, 0);
  if (total > 100) {
    const factor = 100 / total;
    for (const key in out) {
      out[key] = Math.round(out[key] * factor);
    }
  }
  
  return out;
}
async function detectBrandLogo(keys) {
  if (!BRAND_MODEL_ARN) return null;
  let best = null;
  for (const key of keys) {
    if (!key) continue;
    const r = await rek.send(new DetectCustomLabelsCommand({
      ProjectVersionArn: BRAND_MODEL_ARN,
      Image: { S3Object: { Bucket: BUCKET, Name: key } },
      MinConfidence: 60,
    }));
    for (const l of (r.CustomLabels || [])) {
      if (!best || (l.Confidence || 0) > (best.confidence || 0)) best = { brand: l.Name, confidence: l.Confidence || 0 };
    }
  }
  return best;
}
async function ocrBrandFromImage(key) {
  try {
    const r = await rek.send(new DetectTextCommand({ Image: { S3Object: { Bucket: BUCKET, Name: key }}}));
    const text = (r.TextDetections || []).map(x => x.DetectedText).filter(Boolean).join(" ").toLowerCase();
    for (const b of KNOWN_BRANDS) if (text.includes(b.toLowerCase())) return b;
    return null;
  } catch { return null; }
}
async function detectGenericLabels(keys) {
  const set = new Set();
  for (const key of keys) {
    if (!key) continue;
    const r = await rek.send(new DetectLabelsCommand({
      Image: { S3Object: { Bucket: BUCKET, Name: key } },
      MaxLabels: 25, MinConfidence: 65
    }));
    (r.Labels || []).forEach(L => set.add((L.Name || "").toLowerCase()));
  }
  return set;
}
function tierOf(brand) {
  if (!brand) return "TIER_C";
  const b = brand.toLowerCase();
  if (BRAND_TIERS.TIER_A.some(x => b.includes(x.toLowerCase()))) return "TIER_A";
  if (BRAND_TIERS.TIER_B.some(x => b.includes(x.toLowerCase()))) return "TIER_B";
  return "TIER_C";
}
function scoreToVoucherPercent(s){
  if (s>=120) return 40;
  if (s>=95)  return 30;
  if (s>=70)  return 20;
  if (s>=50)  return 15;
  if (s>=35)  return 10;
  return 5;
}

