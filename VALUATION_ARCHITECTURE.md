# E-Waste Valuation Engine — Architecture Audit & Improvement Roadmap

---

## PART 1 — WHAT IS ACTUALLY IMPLEMENTED RIGHT NOW

### Layer 0 — Image Upload & Classification (MobileNetV2)
**File:** `server/MLService.py`

**What's real:**
- A full MobileNetV2 model is initialized using PyTorch with ImageNet pretrained weights
- The classifier head is replaced with a 10-class head matching your e-waste categories: Battery, Keyboard, Microwave, Mobile, Mouse, PCB, Player, Printer, Television, Washing Machine
- If `final_model.pth` (fine-tuned weights) exists → uses trained softmax predictions
- If weights are missing → falls back to **prototype mode**: computes cosine-similarity embeddings from images in your `data/train/` folder and classifies by nearest prototype
- If prototype build also fails → **mock mode**: deterministic hash of image byte length picks a class (purely fake)
- An ambiguity resolver exists that uses image aspect ratio to break Mobile vs. Microwave ties

**What is NOT implemented here:**
- No physical damage detection using the ML model — damage analysis is done with raw pixel heuristics (see below)
- No severity scoring (low/medium/severe) from the model
- No damage percentage output from a trained model

---

### Layer 1 — Damage Detection
**File:** `server/main.py` → `analyze_defects()` function (lines ~242–290)

**This is almost entirely hardcoded heuristics — NOT ML:**

| Check | Method | Threshold (hardcoded) |
|---|---|---|
| Screen crack detection | Edge strength via `ImageFilter.FIND_EDGES` | `edge_strength > 0.20` |
| Dark patch / burn detection | Dark pixel ratio from histogram | `dark_ratio > 0.38` |
| Low clarity / unknown condition | Grayscale contrast std-dev | `contrast < 26` |

**Damage multipliers are fixed constants:**
```python
# Screen crack → applies 65% reduction at 45% weight → multiplier ~0.707
reduction = 0.65
screen_weight = 0.45

# Dark patches → applies 30% reduction at 35% weight → multiplier ~0.895
reduction = 0.30
board_weight = 0.35
```

**There is NO:**
- ML-based damage classifier
- Low / Medium / Severe damage tier classification
- Damage percentage output
- Region-specific damage detection (screen vs. body vs. ports)

---

### Layer 2 — Device Specs Inference (Groq API)
**File:** `server/valuation_service.py` → `infer_specs_with_llm()`

**This IS partially implemented but has a critical flaw:**

```python
model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
```

The **default model name is wrong** — `"openai/gpt-oss-120b"` is not a valid Groq model. Groq's actual models are `llama3-70b-8192`, `mixtral-8x7b-32768`, `gemma2-9b-it` etc.

**What the current Groq call does:**
- Sends: category + top ML predictions + user clarifications (brand, model, years)
- Asks for: RAM, storage, battery_health, condition, confidence_note as JSON
- Returns: Those inferred values merged with user's manual inputs

**What it does NOT do:**
- Does NOT fetch real-world specs for a specific model from a knowledge base
- Does NOT know "iPhone 13 Pro Max has 6GB RAM, 128/256/512GB storage" — it just infers generically
- Does NOT use the brand + model + years to fetch a specific device profile with accurate specs

**Fallback (if no API key or Groq fails):** `_fallback_inferred_specs()` — purely hardcoded:
```python
# If model name contains "pro", "ultra", "max", "plus":
return {"ram": "8", "storage": "256", "battery_health": "82"}
# Otherwise:
return {"ram": "6", "storage": "128", "battery_health": "78"}
```
This is 100% hardcoded guessing.

---

### Layer 3 — Baseline Price Lookup
**File:** `server/device_catalog.json`

**Entirely hardcoded.** A static JSON file with fixed ₹ ranges per category and a tiny list of specific models:

```json
"Mobile": {
  "default": { "min": 2500, "max": 12000 },
  "models": {
    "iphone 11": { "min": 11000, "max": 18000 },
    "iphone 12": { "min": 18000, "max": 32000 },
    "samsung galaxy s20": { "min": 9000, "max": 18000 }
    // only 7 phones defined. everything else hits default.
  }
}
```

Only 7 specific phone models exist in the catalog. Any device not in this list (Galaxy S24, iPhone 15, Pixel 8, Redmi 12, etc.) falls to the categorical default range. This is the **most impactful hardcoded bottleneck** in the entire system.

---

### Layer 4 — Market Factor Adjustment (Yahoo Finance)
**File:** `server/main.py` → `get_market_factors()` and `fetch_yahoo_last_close()`

**This IS live and working:**
- Fetches `USDINR=X` (USD/INR exchange rate)
- Fetches `HG=F` (Copper futures, USD/lb)
- Fetches `CL=F` (Crude oil futures, USD/barrel)
- Computes fuel price in INR/litre from crude
- Computes `MARKET_MULTIPLIER = clamp(copper_price / 4.1, 0.85, 1.25)` — anchored to $4.10/lb baseline
- 5-minute cache to avoid hammering Yahoo
- Falls back to hardcoded defaults if Yahoo fails

**What is NOT implemented:**
- No individual metal pricing per device (a phone has gold, silver, palladium, copper — a PCB has different ratios)
- No per-category metal composition table
- No "recyclable metal value" computed separately from "resale value"
- No hazardous material / e-waste disposal cost factored in
- The market multiplier only varies ±25% and is purely copper-driven. Gold price (XAU) matters far more for phones.

---

### Layer 5 — Final Price Formula
**File:** `server/main.py` → `/estimate-price` endpoint (~line 623–650)

```
adjusted_value = midpoint × (confidence_multiplier × market_multiplier × defect_multiplier × clarification_multiplier)
```

| Factor | Source | Range |
|---|---|---|
| `midpoint` | catalog JSON lookup | Fixed ₹ value |
| `confidence_multiplier` | ML confidence score | 0.75 → 1.20 |
| `market_multiplier` | Yahoo Finance (copper) | 0.85 → 1.25 |
| `defect_multiplier` | Pixel heuristics | 0.35 → 1.00 |
| `clarification_multiplier` | Years used + condition | 0.40 → 1.40 |

**Hardcoded depreciation formula:**
```python
multiplier *= max(0.5, 1.0 - (0.08 * years_used))
# 8% depreciation per year, capped at 50% total
```

---

### Layer 6 — LLM Explanation Generation
**File:** `server/valuation_service.py` → `generate_explanation_with_llm()`

This IS implemented — sends the full valuation payload to Groq and asks for a 3-bullet explanation. Falls back to a static sentence if no API key.

---

## PART 2 — WHAT IS HARDCODED (SUMMARY TABLE)

| Component | Current State | Impact |
|---|---|---|
| Device baseline prices | Static JSON, 7 phones + category defaults | HIGH — most devices get wrong baseline |
| Depreciation rate | 8%/year flat for all categories | MEDIUM — phones depreciate faster, TVs slower |
| Damage thresholds | Magic numbers (0.20, 0.38, 26) on pixels | HIGH — unreliable, produces false positives |
| Damage multipliers | Fixed (0.65/0.45, 0.30/0.35) | MEDIUM — no severity gradation |
| Fallback specs | "pro/max" = 8GB RAM else 6GB | HIGH — ignores actual device spec |
| Groq model name | `"openai/gpt-oss-120b"` (INVALID) | CRITICAL — Groq calls likely failing silently |
| Metal composition per device | Not implemented | MEDIUM — market factor is one-size-fits-all |
| Condition multipliers | 4 fixed tiers (1.15/1.0/0.85/0.7) | LOW — reasonable approximation |

---

## PART 3 — PROPOSED TARGET ARCHITECTURE

```
USER INPUT
  ├── Photo upload
  ├── Brand + Model (text)
  └── Years old

        │
        ▼
┌────────────────────────────────────┐
│  LAYER A: GROQ SPEC ENRICHMENT     │
│  Model: llama3-70b-8192            │
│  Input: brand + model + years      │
│  Output: RAM, storage, CPU,        │
│    camera MP, battery mAh,         │
│    release year, MSRP, market tier │
│    (budget/mid/flagship)           │
└────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────┐
│  LAYER B: ML VISUAL PIPELINE       │
│  B1 — MobileNetV2 Classification   │
│    → Category (10 classes)         │
│    → Confidence score              │
│  B2 — Damage Detection             │
│    → Fine-tuned MobileNetV3-Small  │
│    → Classes: None/Low/Med/Severe  │
│    → Damage percentage (0-100%)    │
│    → Affected regions (screen,     │
│       body, ports, battery cover)  │
└────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────┐
│  LAYER C: METAL VALUE ENGINE       │
│  C1 — Yahoo Finance                │
│    → XAU (Gold), XAG (Silver)      │
│    → HG=F (Copper), PA=F (Palladium│
│    → USDINR=X                      │
│  C2 — Per-category composition     │
│    → Device type → metal weights   │
│    → Compute raw material value    │
│  C3 — Wastage + disposal cost      │
│    → Subtract handling/transport   │
└────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────┐
│  LAYER D: FINAL VALUATION ENGINE   │
│  D1 — Groq dynamic baseline        │
│    (replaces static catalog JSON)  │
│  D2 — Apply all multipliers        │
│  D3 — Groq generates full          │
│    user-facing breakdown           │
└────────────────────────────────────┘
        │
        ▼
STRUCTURED RESPONSE TO USER
  ├── Final estimate (₹X,XXX)
  ├── Device profile card
  ├── Damage assessment card
  ├── Metal value card
  └── Factor-by-factor breakdown
```

---

## PART 4 — DETAILED IMPLEMENTATION PLAN

### Fix 1 — Correct the Groq Model Name (CRITICAL, 5 minutes)

**File:** `server/valuation_service.py` and `.env`

Change the default model:
```python
# WRONG (current):
model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")

# CORRECT:
model = os.getenv("LLM_MODEL", "llama3-70b-8192")
```

And in `.env`:
```
GROQ_API_KEY=your_key_here
LLM_MODEL=llama3-70b-8192
LLM_BASE_URL=https://api.groq.com/openai/v1
```

---

### Fix 2 — Groq Spec Enrichment (Layer A)

Replace the current vague `infer_specs_with_llm` call with a structured spec-fetch prompt:

```python
async def fetch_device_specs_with_groq(brand: str, model: str, years_used: int) -> Dict[str, Any]:
    """
    Ask Groq to return precise real-world specs for a known device model.
    Falls back to inferred specs if model is unrecognized.
    """
    prompt = f"""
You are a device specification database. For the device below, return EXACT known specs as JSON.
If you are not sure about a specific field, use null.

Device: {brand} {model}
Years used by user: {years_used}

Return this exact JSON structure:
{{
  "display_name": "Samsung Galaxy S21",
  "release_year": 2021,
  "msrp_inr": 69999,
  "market_segment": "flagship",
  "ram_gb": 8,
  "storage_gb": 128,
  "cpu": "Snapdragon 888",
  "battery_mah": 4000,
  "camera_mp": 64,
  "estimated_current_resale_inr": 28000,
  "depreciation_rate_per_year": 0.18,
  "known_issues": ["battery drain after 2 years"],
  "confidence": "high"
}}

Only return the JSON object. No explanation.
"""
```

This completely replaces the static `device_catalog.json` for known devices.

---

### Fix 3 — ML Damage Detection (Layer B2)

The current `analyze_defects()` pixel heuristic must be augmented. Recommended approach:

**Option A — Fast (no retraining, adds fine-tuned model):**
Use a pre-trained damage detection model from HuggingFace:
- `microsoft/resnet-50` fine-tuned on crack/damage datasets
- Or `google/vit-base-patch16-224` fine-tuned on surface defect detection

```python
from transformers import pipeline

damage_classifier = pipeline(
    "image-classification",
    model="grebennikovlev/swin-tiny-patch4-window7-224-finetuned-surface-crack-detection"
)

def detect_damage_ml(image_bytes: bytes) -> dict:
    image = Image.open(io.BytesIO(image_bytes))
    results = damage_classifier(image)
    # Map to: none / low / medium / severe
    # Compute damage_percentage from confidence scores
```

**Option B — Train your own (best long-term):**
Add a damage annotation folder to your existing dataset structure:
```
data/train/
  Mobile_undamaged/
  Mobile_cracked_screen/
  Mobile_body_damage/
  Mobile_severe/
```
Train a second MobileNetV3-Small classifier on top of your existing pipeline.

**Output schema (target):**
```json
{
  "damage_level": "medium",
  "damage_percentage": 35,
  "affected_regions": ["screen", "back_panel"],
  "damage_multiplier": 0.72,
  "confidence": 0.84
}
```

---

### Fix 4 — Yahoo Finance Metal Value Engine (Layer C)

**Add these tickers to `get_market_factors()`:**
```python
gold_usd_oz    = await fetch_yahoo_last_close("GC=F")    # Gold futures
silver_usd_oz  = await fetch_yahoo_last_close("SI=F")    # Silver futures
palladium_usd  = await fetch_yahoo_last_close("PA=F")    # Palladium futures
```

**Add a metal composition table per device category:**
```python
METAL_COMPOSITION_GRAMS = {
    "Mobile": {
        "gold": 0.034,       # ~0.034g per phone
        "silver": 0.35,
        "copper": 15.0,
        "palladium": 0.015,
        "plastic_kg": 0.04,
    },
    "PCB": {
        "gold": 0.28,
        "silver": 1.8,
        "copper": 130.0,
        "palladium": 0.09,
    },
    "Television": {
        "copper": 900.0,
        "plastic_kg": 3.5,
        "steel_kg": 2.0,
    },
    # ... per category
}

def compute_metal_value_inr(category: str, market_data: dict) -> dict:
    weights = METAL_COMPOSITION_GRAMS.get(category, {})
    gold_per_g   = (market_data["GOLD_USD_OZ"] * market_data["USD_INR"]) / 31.1
    silver_per_g = (market_data["SILVER_USD_OZ"] * market_data["USD_INR"]) / 31.1
    copper_per_g = (market_data["COPPER_USD_LB"] * market_data["USD_INR"]) / 453.6
    
    gold_value   = weights.get("gold", 0) * gold_per_g
    silver_value = weights.get("silver", 0) * silver_per_g
    copper_value = weights.get("copper", 0) * copper_per_g
    disposal_cost = 150  # ₹150 flat e-waste handling fee
    
    total_metal_value = gold_value + silver_value + copper_value - disposal_cost
    
    return {
        "gold_value_inr": round(gold_value),
        "silver_value_inr": round(silver_value),
        "copper_value_inr": round(copper_value),
        "disposal_cost_inr": disposal_cost,
        "net_metal_value_inr": round(max(0, total_metal_value)),
    }
```

---

### Fix 5 — Groq Dynamic Baseline (Replace device_catalog.json)

Instead of the static JSON file, use Groq to compute the current market resale range:

```python
async def get_dynamic_baseline(brand: str, model: str, category: str, specs: dict) -> dict:
    prompt = f"""
Current date: {datetime.now().strftime("%B %Y")}
Device: {brand} {model} ({category})
Specs: RAM {specs.get('ram_gb')}GB, Storage {specs.get('storage_gb')}GB

Based on Indian second-hand market (OLX, Cashify platform pricing),
what is the realistic resale price range in INR?

Return JSON only:
{{
  "min_inr": 18000,
  "max_inr": 32000,
  "market_note": "S21 has stable demand due to good camera",
  "price_source": "estimated_2024_india_market"
}}
"""
```

This replaces the 7-entry static catalog with dynamic LLM market knowledge that covers every device.

---

### Fix 6 — User-Facing Breakdown (UX)

The final `generate_explanation_with_llm` call should produce a structured breakdown, not just a 3-line paragraph.

**New prompt for breakdown generation:**
```python
prompt = f"""
You are a trusted e-waste valuation expert. The user just submitted their device for recycling.
Explain in a friendly, transparent way why we arrived at ₹{adjusted_value}.

Data:
- Device: {brand} {model} ({category})
- Specs: {specs}
- Damage level: {damage_level} ({damage_percentage}% damage detected)
- Years used: {years_used}
- Base market value: ₹{baseline_min} - ₹{baseline_max}
- Metal recovery value: ₹{metal_value}
- Market conditions: Gold ₹{gold_inr_g}/g, Copper ₹{copper_inr_g}/g
- All multipliers: {multiplier_breakdown}

Return a JSON object:
{{
  "headline": "Your Samsung Galaxy S21 is worth ₹26,400",
  "summary": "One paragraph plain English summary",
  "factors": [
    {{
      "title": "Device Recognition",
      "icon": "🔍",
      "detail": "We identified this as a Samsung Galaxy S21 — a flagship phone from Jan 2021 with 8GB RAM and 128GB storage.",
      "impact": "neutral"
    }},
    {{
      "title": "Physical Condition",
      "icon": "📱",
      "detail": "Our AI detected medium damage — likely screen micro-cracks. This reduces value by 28%.",
      "impact": "negative"
    }},
    {{
      "title": "Age Adjustment",
      "icon": "📅",
      "detail": "3 years old. Phones depreciate ~18%/year. Applied 46% age reduction.",
      "impact": "negative"
    }},
    {{
      "title": "Metal Recovery",
      "icon": "⚙️",
      "detail": "Contains ~0.034g gold (₹220), 0.35g silver (₹32), 15g copper (₹11). Net metal value: ₹263.",
      "impact": "positive"
    }},
    {{
      "title": "Live Market",
      "icon": "📈",
      "detail": "Current copper at $4.3/lb. Market 5% above baseline. USDINR at 83.4.",
      "impact": "positive"
    }}
  ],
  "final_note": "This estimate is accurate within ±15% of Cashify / OLX market prices."
}}
"""
```

---

## PART 5 — WHAT IS CURRENTLY WORKING vs. WHAT IS NOT

### ✅ Working Right Now
| Feature | Status |
|---|---|
| MobileNetV2 e-waste classification (10 classes) | ✅ Working (prototype mode if no custom weights) |
| Yahoo Finance live data (copper, crude, USD/INR) | ✅ Working |
| Market multiplier application | ✅ Working |
| Groq LLM explanation generation | ✅ Working (if `GROQ_API_KEY` set) |
| Brand/model override of wrong ML predictions | ✅ Working |
| Clarification multiplier (years, condition, battery, RAM) | ✅ Working |
| Pixel heuristic damage detection | ✅ Working (but unreliable) |

### ❌ Not Implemented / Broken
| Feature | Status |
|---|---|
| Groq spec inference (correct model name) | ❌ **BROKEN** — wrong default model `openai/gpt-oss-120b` |
| ML-based damage severity (low/medium/severe) | ❌ Not implemented |
| Damage percentage output | ❌ Not implemented |
| Per-device dynamic baseline pricing | ❌ Not implemented — static JSON only |
| Gold/Silver/Palladium price integration | ❌ Not implemented |
| Per-category metal composition + recovery value | ❌ Not implemented |
| Structured breakdown JSON for UX | ❌ Not implemented — just 3 bullets |
| Disposal/wastage cost accounting | ❌ Not implemented |
| Device-specific depreciation rates | ❌ Flat 8%/year for all |

---

## PART 6 — PRIORITY ORDER FOR IMPLEMENTATION

### 🔴 Critical (fix today — breaking or zero-effort)
1. **Fix Groq model name** in `valuation_service.py` and `.env` → `llama3-70b-8192`  
2. **Add Gold + Silver to Yahoo Finance fetch** — 3 lines of code  
3. **Rewrite `infer_specs_with_llm` prompt** to ask for real device specs by name  

### 🟡 High Impact (1–2 days)
4. **Add metal composition table** per device category  
5. **Compute and return `metal_value_inr` breakdown** in API response  
6. **Rewrite LLM explanation prompt** to return structured JSON breakdown  
7. **Update client `recycler.tsx`** to render the structured breakdown card  

### 🟢 Medium Term (3–5 days)
8. **Add ML damage detection model** (HuggingFace pipeline or retrain)  
9. **Add per-category depreciation rates** (replace flat 8%/year)  
10. **Replace `device_catalog.json`** with Groq dynamic baseline queries  

### 🔵 Long Term (1–2 weeks)
11. **Train custom damage classifier** using annotated dataset  
12. **Add disposal cost engine** with per-category hazardous material fees  
13. **Add price confidence interval display** (min/max range, not just midpoint)  

---

## PART 7 — MINIMUM CODE CHANGES FOR MAXIMUM IMPROVEMENT

If you want the **single highest-ROI change**, it is this:

**In `valuation_service.py`, change line:**
```python
# FROM:
model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")

# TO:
model = os.getenv("LLM_MODEL", "llama3-70b-8192")
```

**And rewrite the `infer_specs_with_llm` prompt to:**
```python
prompt = (
    f"You are a device database. The user has: {brand} {model}, {years_used} years old, category {category}. "
    "Return JSON with: ram_gb (int), storage_gb (int), release_year (int), msrp_inr (int), "
    "estimated_resale_inr (int based on current India 2nd-hand market), "
    "depreciation_rate (float 0-1 per year), market_segment (budget/mid/flagship), "
    "known_issues (list of strings). Be precise for known devices. Use null for unknown fields."
)
```

This single change transforms the spec inference from "generic guessing" into "device-specific knowledge retrieval" — immediately improving accuracy for any recognized device model, at zero hardware or infrastructure cost.

---

*Document generated: March 2026 | Based on full codebase audit of MLService.py, valuation_service.py, main.py, device_catalog.json*
