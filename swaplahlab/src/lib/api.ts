const BASE = import.meta.env.VITE_API_URL || "https://0u70kqzu1k.execute-api.ap-southeast-1.amazonaws.com";
const PYTHON_SERVICE_URL = "http://localhost:8000";

export async function createSession() {
  console.log("🔍 createSession called");
  console.log("📊 Using AWS API:", BASE);
  
  const r = await fetch(`${BASE}/session`, { method: "POST" });
  return r.json();
}
export async function getUploadUrls(sessionId: string, names: string[]) {
  console.log("🔍 getUploadUrls called");
  console.log("🌐 Using AWS API for upload URLs:", `${BASE}/upload-url`);
  
  const r = await fetch(`${BASE}/upload-url`, {
    method: "POST", 
    headers: { "Content-Type":"application/json" },
    body: JSON.stringify({ sessionId, files: names })
  });
  return r.json();
}
export async function uploadBlobPresigned(url: string, blob: Blob, _fields?: Record<string,string>) {
  if (url.startsWith("mock://")) return;

  // NEW: support both presigned POST (multipart) and PUT
  if (_fields && Object.keys(_fields).length) {
    const form = new FormData();
    for (const [k, v] of Object.entries(_fields)) form.append(k, v);
    form.append("file", blob);
    const res = await fetch(url, { method: "POST", body: form });
    if (!res.ok) throw new Error("Upload failed");
    return;
  }

  const res = await fetch(url, { method: "PUT", body: blob, headers: { "Content-Type": "image/jpeg" } });
  if (!res.ok) throw new Error("Upload failed");
}

// NEW: infer brand right after taking the logo shot
export async function inferBrandFromLogo(sessionId: string, blob: Blob) {
  // Always try local Under Armour service first
  try {
    console.log("🔍 Attempting Under Armour detection...");
    const uaResult = await detectUnderArmourLocal(blob);
    console.log("🎯 Under Armour detection result:", uaResult);
    
    if (uaResult && uaResult.is_under_armour) {
      return {
        pickedBrand: "Under Armour",
        candidates: [{ brand: "Under Armour", confidence: uaResult.confidence * 100, source: "python-model" }]
      };
    } else if (uaResult && uaResult.brand) {
      return {
        pickedBrand: uaResult.brand,
        candidates: [{ brand: uaResult.brand, confidence: uaResult.confidence * 100, source: "python-model" }]
      };
    }
  } catch (e) {
    console.log("❌ Local UA service error:", e);
  }
  
  if (!BASE) {
    return {
      pickedBrand: "Unknown",
      candidates: [{ brand: "Unknown", confidence: 0, source: "no-detection" }]
    };
  }
  // 1) get a single presigned URL for the logo snapshot
  const pres = await getUploadUrls(sessionId, ["brand-logo.jpg"]);
  const u = pres.urls[0];

  // 2) upload the image to S3
  await uploadBlobPresigned(u.url, blob, (u as any).fields);

  // 3) ask backend to infer brand based on that S3 key
  const r = await fetch(`${BASE}/brand-infer`, {
    method: "POST",
    headers: { "Content-Type":"application/json" },
    body: JSON.stringify({ key: u.key })
  });
  if (!r.ok) throw new Error("brand-infer failed");
  return r.json(); // { pickedBrand, candidates: [...] }
}

// NEW: Local Under Armour detection using Python service
export async function detectUnderArmourLocal(blob: Blob) {
  try {
    console.log(`🔍 Calling Python service at ${PYTHON_SERVICE_URL}/detect`);
    
    // Convert blob to base64
    const base64 = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const result = reader.result as string;
        // Remove data:image/jpeg;base64, prefix
        const base64Data = result.split(',')[1];
        resolve(base64Data);
      };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });

    console.log(`📸 Image converted to base64 (${base64.length} chars)`);

    // Call local Python service
    const response = await fetch(`${PYTHON_SERVICE_URL}/detect`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ image: base64 })
    });

    console.log(`📡 Response status: ${response.status}`);

    if (!response.ok) {
      const errorText = await response.text();
      console.error(`❌ HTTP error ${response.status}: ${errorText}`);
      throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
    }

    const result = await response.json();
    console.log(`✅ Detection result:`, result);
    return result;
  } catch (error) {
    console.error('❌ Error calling local Under Armour service:', error);
    throw error;
  }
}

export async function analyze(payload: any) {
  console.log("🚀 Starting analyze function...");
  console.log("📊 Payload:", { 
    hasShots: !!payload.shots, 
    shotsLength: payload.shots?.length,
    selfReport: payload.selfReport 
  });
  
  console.log("🌐 Using AWS API for analysis:", `${BASE}/analyze`);
  const r = await fetch(`${BASE}/analyze`, {
    method: "POST", 
    headers: { "Content-Type":"application/json" },
    body: JSON.stringify(payload)
  });
  return r.json();
}
