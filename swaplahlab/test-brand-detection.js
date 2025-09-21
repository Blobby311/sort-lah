/**
 * Test script for enhanced brand detection
 * Run this to test the improved brand detection capabilities
 */

const testBrands = [
  "Under Armour",
  "Nike", 
  "Adidas",
  "Puma",
  "New Balance",
  "Reebok",
  "Converse",
  "Vans",
  "ASICS",
  "The North Face"
];

const testMaterials = [
  "100% Cotton",
  "Cotton 100%",
  "60% Cotton, 40% Polyester",
  "95% Cotton, 5% Spandex",
  "100% Polyester",
  "50% Wool, 50% Acrylic",
  "100% Leather",
  "80% Viscose, 20% Elastane",
  "100% Silk",
  "65% Cotton, 35% Rayon"
];

// Test brand tier classification
function testBrandTiers() {
  console.log("Testing Brand Tier Classification:");
  console.log("==================================");
  
  const BRAND_TIERS = {
    TIER_A: ["Gucci","Louis Vuitton","Prada","Chanel","Balenciaga","Dior","Rolex","YSL","Hermes","Burberry","Off-White","Fear of God"],
    TIER_B: ["Nike","Adidas","Puma","New Balance","Under Armour","Reebok","Converse","Vans","ASICS","The North Face","Patagonia","Columbia","Arc'teryx","Zara","Uniqlo","H&M","Coach","Kate Spade","Fossil","Michael Kors","Tommy Hilfiger","Cotton On","Giordano","Padini","Levi's","Supreme","Carhartt","Champion","Stussy","Bape"],
    TIER_C: ["Gap","Old Navy","Banana Republic","Forever 21","Urban Outfitters","American Eagle","Hollister","Abercrombie","Aeropostale","Express","Guess","Dickies","Essentials"]
  };
  
  const MULT = { TIER_A: 1.6, TIER_B: 1.3, TIER_C: 1.0 };
  
  testBrands.forEach(brand => {
    let tier = "TIER_C";
    if (BRAND_TIERS.TIER_A.some(b => brand.toLowerCase().includes(b.toLowerCase()))) {
      tier = "TIER_A";
    } else if (BRAND_TIERS.TIER_B.some(b => brand.toLowerCase().includes(b.toLowerCase()))) {
      tier = "TIER_B";
    }
    
    const multiplier = MULT[tier];
    console.log(`${brand}: ${tier} (${multiplier}x multiplier)`);
  });
}

// Test material parsing
function testMaterialParsing() {
  console.log("\nTesting Material Parsing:");
  console.log("=========================");
  
  function parseMaterial(text) {
    const out = {};
    const map = { 
      elastane:"spandex", rayon:"viscose", polyamide:"nylon", tencel:"lyocell",
      modal:"viscose", bamboo:"viscose", eucalyptus:"lyocell", cupro:"viscose"
    };
    
    const patterns = [
      /(\d{1,3})%\s*(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)/ig,
      /(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)\s*(\d{1,3})%/ig,
      /(cotton|polyester|wool|silk|leather|linen|nylon|acrylic|viscose|rayon|spandex|elastane|lyocell|tencel|polyamide|modal|bamboo|eucalyptus|cupro)/ig
    ];
    
    for (const re of patterns) {
      let m;
      while ((m = re.exec(text || ""))) {
        let material = (m[1] || m[2] || "").toLowerCase();
        let percentage = parseInt(m[1] || m[2] || "100", 10);
        
        if (m[2] && !isNaN(parseInt(m[2], 10))) {
          material = m[1].toLowerCase();
          percentage = parseInt(m[2], 10);
        } else if (m[1] && isNaN(parseInt(m[1], 10))) {
          material = m[1].toLowerCase();
          percentage = 100;
        }
        
        if (map[material]) material = map[material];
        out[material] = (out[material] || 0) + percentage;
      }
    }
    
    const total = Object.values(out).reduce((sum, val) => sum + val, 0);
    if (total > 100) {
      const factor = 100 / total;
      for (const key in out) {
        out[key] = Math.round(out[key] * factor);
      }
    }
    
    return out;
  }
  
  testMaterials.forEach(material => {
    const parsed = parseMaterial(material);
    console.log(`"${material}" -> ${JSON.stringify(parsed)}`);
  });
}

// Test scoring algorithm
function testScoringAlgorithm() {
  console.log("\nTesting Scoring Algorithm:");
  console.log("=========================");
  
  const testCases = [
    { brand: "Under Armour", material: { cotton: 100 }, condition: { stain: false, hole: false, fading: false } },
    { brand: "Nike", material: { cotton: 60, polyester: 40 }, condition: { stain: true, hole: false, fading: false } },
    { brand: "Gucci", material: { leather: 100 }, condition: { stain: false, hole: false, fading: false } },
    { brand: "Unknown", material: { cotton: 80, spandex: 20 }, condition: { stain: false, hole: true, fading: true } }
  ];
  
  const BRAND_TIERS = {
    TIER_A: ["Gucci","Louis Vuitton","Prada","Chanel","Balenciaga","Dior","Rolex","YSL","Hermes","Burberry","Off-White","Fear of God"],
    TIER_B: ["Nike","Adidas","Puma","New Balance","Under Armour","Reebok","Converse","Vans","ASICS","The North Face","Patagonia","Columbia","Arc'teryx","Zara","Uniqlo","H&M","Coach","Kate Spade","Fossil","Michael Kors","Tommy Hilfiger","Cotton On","Giordano","Padini","Levi's","Supreme","Carhartt","Champion","Stussy","Bape"],
    TIER_C: ["Gap","Old Navy","Banana Republic","Forever 21","Urban Outfitters","American Eagle","Hollister","Abercrombie","Aeropostale","Express","Guess","Dickies","Essentials"]
  };
  
  const MULT = { TIER_A: 1.6, TIER_B: 1.3, TIER_C: 1.0 };
  
  function tierOf(brand) {
    if (!brand) return "TIER_C";
    const b = brand.toLowerCase();
    if (BRAND_TIERS.TIER_A.some(x => b.includes(x.toLowerCase()))) return "TIER_A";
    if (BRAND_TIERS.TIER_B.some(x => b.includes(x.toLowerCase()))) return "TIER_B";
    return "TIER_C";
  }
  
  function scoreToVoucherPercent(s) {
    if (s >= 120) return 40;
    if (s >= 95) return 30;
    if (s >= 70) return 20;
    if (s >= 50) return 15;
    if (s >= 35) return 10;
    return 5;
  }
  
  testCases.forEach(testCase => {
    let base = 100;
    if (testCase.condition?.hole) base -= 25;
    if (testCase.condition?.stain) base -= 20;
    if (testCase.condition?.fading) base -= 15;
    
    let bonus = 0;
    if (testCase.material.leather || testCase.material.wool || testCase.material.silk) bonus += 10;
    if ((testCase.material.cotton || 0) >= 100) bonus += 5;
    else if ((testCase.material.cotton || 0) >= 60) bonus += 2;
    
    const tier = tierOf(testCase.brand);
    const finalScore = Math.min(160, Math.round((Math.max(10, base) + bonus) * MULT[tier]));
    const percent = scoreToVoucherPercent(finalScore);
    
    console.log(`${testCase.brand}: Base=${base}, Bonus=${bonus}, Tier=${tier}, Score=${finalScore}, Voucher=${percent}%`);
  });
}

// Run all tests
console.log("SwapLah! Enhanced Brand Detection Test");
console.log("=====================================");

testBrandTiers();
testMaterialParsing();
testScoringAlgorithm();

console.log("\n✅ All tests completed!");
console.log("\nNext steps:");
console.log("1. Deploy the updated backend functions");
console.log("2. Set up AWS Rekognition Custom Labels project");
console.log("3. Collect training images using the Python script");
console.log("4. Train the model with your dataset");
console.log("5. Update BRAND_MODEL_ARN environment variable");
