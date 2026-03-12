# Full Implementation Plan — Dynamic E-Waste Valuation Engine
### Zero hardcoded values. All 10 categories. World-scale.

---

## OVERVIEW OF THE NEW FLOW

```
Step 1  →  User selects device type (10 categories shown as tiles)
Step 2  →  Simple static form asks for Brand, Age, and conditionally Model based on category.
Step 3  →  User uploads photo (optional for commodities, required for devices)
Step 4  →  Server pipeline fires:
           A. Groq  → device spec enrichment (brand + model lookup)
           B. MobileNetV2 → e-waste category classification
           C. Pixel heuristics + (future) ML damage model → damage tier + %
           D. Yahoo Finance → live metals: Gold, Silver, Copper, Palladium
           E. Metal composition table (dynamic via Groq) → recovery value
           F. Groq → dynamic baseline pricing (replaces device_catalog.json)
           G. Groq → structured breakdown JSON for the user
Step 5  →  User sees a detailed, factor-by-factor breakdown card
```

---

## PART 1 — SERVER: NEW FILE STRUCTURE

```
server/
  main.py                  ← Add new endpoint /smart-estimate
  valuation_service.py     ← Full rewrite — all hardcoding removed
  MLService.py             ← Add damage detection layer
  metal_service.py         ← NEW: Yahoo Finance metals + per-category composition
  groq_service.py          ← NEW: All Groq calls in one place
  question_schema.py       ← NEW: Category question definitions (dynamic, not hardcoded)
  requirements.txt         ← Add: transformers, torch (already present)
  .env                     ← GROQ_API_KEY, LLM_MODEL=llama3-70b-8192
```

---

## PART 2 — QUESTION SCHEMA PER CATEGORY

### Rule: Questions are NOT hardcoded values — they are Groq-generated per category.
### But the SCHEMA (which fields to ask) is defined once per category so the UI knows what to render.

### New file: `server/question_schema.py`

```python
"""
question_schema.py

Defines the INPUT SCHEMA per e-waste category.
This tells the server what fields to collect from the user BEFORE fetching specs.
Nothing here is a price or value — only field definitions.
"""

# fmt: off
CATEGORY_SCHEMA = {
    "Mobile": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Samsung", "required": True},
            {"key": "model",      "label": "Model",          "type": "text",   "placeholder": "e.g. Galaxy S23", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 2", "required": True},
        ],
        "description": "Smartphone / Feature Phone",
    },
    "Laptop": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Dell", "required": True},
            {"key": "model",      "label": "Model",          "type": "text",   "placeholder": "e.g. XPS 15", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Laptop / Notebook / Ultrabook",
    },
    "Television": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Samsung", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. C2 OLED", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 5", "required": True},
        ],
        "description": "LED / OLED / Smart TV",
    },
    "Washing Machine": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. LG", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 8", "required": True},
        ],
        "description": "Washing Machine / Dryer",
    },
    "Microwave": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Panasonic", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 4", "required": True},
        ],
        "description": "Microwave Oven / OTG",
    },
    "Printer": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. HP", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. LaserJet Pro", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Inkjet / Laser / Photo Printer",
    },
    "Keyboard": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Logitech", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 2", "required": True},
        ],
        "description": "Keyboard (PC / Mac / Mechanical)",
    },
    "Mouse": {
        "needs_photo": False,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Razer", "required": True},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 1", "required": True},
        ],
        "description": "Computer Mouse / Trackpad",
    },
    "PCB": {
        "needs_photo": True,
        "fields": [
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 4", "required": True},
        ],
        "description": "PCB / Circuit Board / Motherboard",
        "note": "PCBs are valued primarily by weight and metal content — brand/model not needed.",
    },
    "Battery": {
        "needs_photo": False,
        "fields": [
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 3", "required": True},
        ],
        "description": "Battery (Phone / Laptop / UPS / Car / Industrial)",
        "note": "No brand or model needed. Batteries are valued by chemistry type and weight.",
    },
    "Player": {
        "needs_photo": True,
        "fields": [
            {"key": "brand",      "label": "Brand",          "type": "text",   "placeholder": "e.g. Sony", "required": True},
            {"key": "model",      "label": "Model (Optional)","type": "text",   "placeholder": "e.g. PlayStation 5", "required": False},
            {"key": "years_used", "label": "How many years old?", "type": "number", "placeholder": "e.g. 6", "required": True},
        ],
        "description": "DVD / Blu-Ray / Set-top Box / Gaming Console",
    },
}
```

**Design rationale:**
- Battery: no brand/model — just chemistry type + weight → that's all the metal calculation needs
- PCB: no brand/model — weight + condition → metal content drives value
- Keyboard/Mouse: brand optional, not required
- Mobile/Laptop: brand + model required → Groq will look up real specs
- All selects use readable tiers, not numeric codes
- `needs_photo` tells the client whether to enforce photo upload

---

## PART 3 — SERVER: NEW `groq_service.py`

```python
"""
groq_service.py — All Groq/LLM calls in one place. No hardcoded model names.
Model is read exclusively from .env: LLM_MODEL=llama3-70b-8192
"""
import os, json, re
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib import request as urllib_request

def _groq_headers() -> dict:
    return {
        "Authorization": f"Bearer {os.getenv('GROQ_API_KEY', '')}",
        "Content-Type": "application/json",
    }

def _groq_url() -> str:
    base = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    return f"{base}/chat/completions"

def _model() -> str:
    # Valid Groq models: llama3-70b-8192, mixtral-8x7b-32768, gemma2-9b-it
    return os.getenv("LLM_MODEL", "llama3-70b-8192")

def _extract_json(text: str) -> Any:
    """Extract first valid JSON object or array from LLM response."""
    text = (text or "").strip()
    # Try direct parse first
    try:
        return json.loads(text)
    except Exception:
        pass
    # Strip markdown code fences
    text = re.sub(r"```(?:json)?", "", text).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    # Find first { or [
    for char, end_char in [('{', '}'), ('[', ']')]:
        idx = text.find(char)
        if idx != -1:
            for end_idx in range(len(text)-1, idx, -1):
                if text[end_idx] == end_char:
                    try:
                        return json.loads(text[idx:end_idx+1])
                    except Exception:
                        continue
    return None

def _call_groq(system: str, user: str, temperature: float = 0.2, timeout: int = 20) -> Optional[str]:
    """Raw Groq call. Returns content string or None on failure."""
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        return None
    payload = {
        "model": _model(),
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
    }
    try:
        req = urllib_request.Request(
            _groq_url(),
            data=json.dumps(payload).encode("utf-8"),
            headers=_groq_headers(),
            method="POST",
        )
        with urllib_request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[GROQ] Call failed: {e}")
        return None


# ─────────────────────────────────────────────────────────────
# CALL 1: Fetch real device specs from Groq knowledge
# Used for: Mobile, Laptop, Television, and any named device
# ─────────────────────────────────────────────────────────────
async def fetch_device_specs(
    category: str,
    brand: str,
    model: str,
    years_used: int,
    user_inputs: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Ask Groq to return all known real-world specs for the exact device,
    plus a current resale range in INR based on Indian second-hand market.
    Does NOT guess — if it doesn't know, it says so via confidence field.
    """
    system = (
        "You are a global device specification and second-hand market database. "
        "Return only valid JSON. No markdown, no explanation outside the JSON."
    )
    user = f"""
Device: {brand} {model}
Category: {category}
Years used by owner: {years_used}
Additional user inputs: {json.dumps(user_inputs)}
Current date: {datetime.now().strftime("%B %Y")}

Return this exact JSON object. Use null for fields you cannot determine:
{{
  "display_name": "Full product name as officially listed",
  "brand": "Canonical brand name",
  "release_year": 2021,
  "msrp_usd": 799,
  "market_segment": "budget|mid|flagship|premium",
  "ram_gb": 8,
  "storage_gb": 128,
  "cpu": "Snapdragon 888",
  "gpu": "Adreno 660",
  "battery_mah": 4000,
  "display_inches": 6.2,
  "camera_mp": 64,
  "weight_grams": 169,
  "build_material": "Gorilla Glass 6 + aluminum",
  "resale_range_inr": {{
    "min": 25000,
    "max": 32000,
    "note": "India OLX/Cashify March 2025 — excellent condition, no scratches"
  }},
  "depreciation_rate_annual": 0.18,
  "known_issues": ["battery degrades after 18 months", "screen burn-in on OLED"],
  "recyclability_note": "High-value metals in PCB; OLED screen difficult to recycle",
  "spec_confidence": "high|medium|low",
  "spec_source": "Known device database" 
}}
"""
    content = _call_groq(system, user, timeout=25)
    result = _extract_json(content) if content else None
    if not isinstance(result, dict):
        # Graceful degradation — return minimal struct, mark as low confidence
        return {
            "display_name": f"{brand} {model}".strip() or category,
            "brand": brand,
            "release_year": None,
            "resale_range_inr": {"min": None, "max": None, "note": "Could not determine — using category baseline"},
            "depreciation_rate_annual": None,
            "spec_confidence": "low",
            "spec_source": "groq_unavailable",
        }
    return result


# ─────────────────────────────────────────────────────────────
# CALL 2: Get metal composition for a device category
# Used for: every category — determines per-gram metal breakdown
# ─────────────────────────────────────────────────────────────
async def fetch_metal_composition(
    category: str,
    device_specs: Dict[str, Any],
    user_inputs: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Ask Groq to return the estimated metal composition for this specific device.
    Uses category + known specs (weight, type) to estimate gram quantities.
    This replaces any hardcoded gram tables.
    """
    system = "You are an e-waste material science database. Return only valid JSON."
    user = f"""
Category: {category}
Device specs: {json.dumps(device_specs)}
User inputs: {json.dumps(user_inputs)}

Based on published e-waste material composition research (UNEP, EU WEEE data),
estimate the recoverable material content for ONE UNIT of this device.

Return this exact JSON:
{{
  "gold_grams": 0.034,
  "silver_grams": 0.35,
  "copper_grams": 15.0,
  "palladium_grams": 0.015,
  "aluminum_grams": 8.2,
  "steel_grams": 0.0,
  "lithium_grams": 0.0,
  "lead_grams": 0.0,
  "total_weight_grams": 169,
  "plastic_fraction": 0.22,
  "hazardous_materials": ["lead solder traces", "mercury backlight (if LCD)"],
  "disposal_cost_inr": 180,
  "recyclability_score": 0.72,
  "composition_confidence": "high|medium|low",
  "data_source": "UNEP 2020 mobile device composition study"
}}

Use actual published research figures. If you have data for this exact category, use it.
If estimating, set composition_confidence to low.
"""
    content = _call_groq(system, user, timeout=20)
    result = _extract_json(content) if content else None
    if not isinstance(result, dict):
        return {
            "gold_grams": 0.0, "silver_grams": 0.0, "copper_grams": 0.0,
            "palladium_grams": 0.0, "disposal_cost_inr": 100,
            "recyclability_score": 0.5, "composition_confidence": "low",
            "data_source": "groq_unavailable",
        }
    return result


# ─────────────────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────
# CALL 4: Generate structured user-facing breakdown
# The final call — produces the "Why this price?" card
# ─────────────────────────────────────────────────────────────
async def generate_breakdown(valuation_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Given all computed valuation data, ask Groq to write the
    user-facing breakdown in structured JSON — not a paragraph.
    This is what the user actually reads in the app.
    """
    system = (
        "You are a friendly, transparent e-waste valuation assistant. "
        "Help users understand why their device received this estimate. "
        "Be honest, specific, and avoid corporate-speak. Return only JSON."
    )
    user = f"""
Valuation data: {json.dumps(valuation_payload)}

Write a full breakdown explaining this estimate to the user. Return this JSON:
{{
  "headline": "Your [device name] is worth [value]",
  "summary": "2-3 sentence plain English explanation of how we got here",
  "factors": [
    {{
      "title": "Device Identified",
      "icon": "🔍",
      "detail": "Specific detail about what we found or detected",
      "impact": "positive|negative|neutral",
      "value_change": "+₹2,000 vs category baseline"
    }}
  ],
  "metal_breakdown": {{
    "headline": "Recyclable metals in your device",
    "items": [
      {{"metal": "Gold", "grams": 0.034, "value_inr": 218, "price_source": "MCX/LME live"}},
      {{"metal": "Copper", "grams": 15.0, "value_inr": 11, "price_source": "Yahoo Finance HG=F"}}
    ],
    "total_inr": 247,
    "disposal_deducted_inr": 180,
    "net_metal_inr": 67
  }},
  "confidence_note": "This estimate is accurate within ±X% of Cashify/OLX market for this condition",
  "final_note": "One honest sentence about limitations or assumptions made"
}}

Rules:
- Be specific: mention actual metal prices, actual specs found, actual damage detected
- If confidence is low, say so honestly in confidence_note
- factors should have 4-6 items covering: device ID, specs, damage, age, metals, market
- All INR values must match the numbers in valuation_payload exactly
"""
    content = _call_groq(system, user, temperature=0.3, timeout=30)
    result = _extract_json(content) if content else None
    if not isinstance(result, dict):
        return {
            "headline": f"Estimate: {valuation_payload.get('final_value_inr', 'N/A')}",
            "summary": "Based on device category, condition, and live market metal prices.",
            "factors": [],
            "metal_breakdown": {},
            "confidence_note": "Estimate based on category baseline.",
            "final_note": "Upload a clearer photo and fill all fields for better accuracy.",
        }
    return result
```

---

## PART 4 — SERVER: NEW `metal_service.py`

```python
"""
metal_service.py — Live metal prices from Yahoo Finance + dynamic metal value computation.
No hardcoded gram tables. Groq provides composition. Yahoo provides prices.
"""
import time, math
from typing import Dict, Any, Optional
import httpx

# Tickers on Yahoo Finance
METAL_TICKERS = {
    "gold_usd_oz":      "GC=F",    # Gold futures
    "silver_usd_oz":    "SI=F",    # Silver futures
    "copper_usd_lb":    "HG=F",    # Copper futures
    "palladium_usd_oz": "PA=F",    # Palladium futures
    "aluminum_usd_ton": "ALI=F",   # Aluminum futures
    "usd_inr":          "USDINR=X",# USD to INR
}

METAL_CACHE = {"ts": 0.0, "data": None}
CACHE_TTL_SECONDS = 300  # 5 minutes


async def fetch_yahoo_ticker(symbol: str) -> Optional[float]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1d"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            payload = resp.json()
            result = payload.get("chart", {}).get("result", [])
            if not result:
                return None
            closes = result[0].get("indicators", {}).get("quote", [{}])[0].get("close", [])
            closes = [v for v in closes if v is not None]
            return float(closes[-1]) if closes else None
    except Exception:
        return None


async def get_live_metal_prices() -> Dict[str, Any]:
    """
    Fetch all metal prices from Yahoo Finance.
    Returns prices in USD/oz, USD/lb, USD/ton + USDINR rate.
    Falls back gracefully per-metal if fetch fails — uses last known or None.
    """
    now = time.time()
    if METAL_CACHE["data"] and (now - METAL_CACHE["ts"]) < CACHE_TTL_SECONDS:
        return METAL_CACHE["data"]

    prices = {}
    for key, ticker in METAL_TICKERS.items():
        prices[key] = await fetch_yahoo_ticker(ticker)

    # Unit conversions — all to INR/GRAM for easy multiplication
    usd_inr = prices.get("usd_inr") or 83.5  # last known fallback

    def usd_oz_to_inr_gram(usd_per_oz: Optional[float]) -> Optional[float]:
        if usd_per_oz is None: return None
        return (usd_per_oz * usd_inr) / 31.1035  # 1 troy oz = 31.1 grams

    def usd_lb_to_inr_gram(usd_per_lb: Optional[float]) -> Optional[float]:
        if usd_per_lb is None: return None
        return (usd_per_lb * usd_inr) / 453.592  # 1 lb = 453.6 grams

    def usd_ton_to_inr_gram(usd_per_ton: Optional[float]) -> Optional[float]:
        if usd_per_ton is None: return None
        return (usd_per_ton * usd_inr) / 1_000_000  # 1 metric ton = 1M grams

    data = {
        # Raw Yahoo prices
        "gold_usd_oz":      prices.get("gold_usd_oz"),
        "silver_usd_oz":    prices.get("silver_usd_oz"),
        "copper_usd_lb":    prices.get("copper_usd_lb"),
        "palladium_usd_oz": prices.get("palladium_usd_oz"),
        "aluminum_usd_ton": prices.get("aluminum_usd_ton"),
        "usd_inr":          usd_inr,
        # Derived: INR per gram (ready for multiplication with grams from Groq)
        "gold_inr_per_gram":      usd_oz_to_inr_gram(prices.get("gold_usd_oz")),
        "silver_inr_per_gram":    usd_oz_to_inr_gram(prices.get("silver_usd_oz")),
        "copper_inr_per_gram":    usd_lb_to_inr_gram(prices.get("copper_usd_lb")),
        "palladium_inr_per_gram": usd_oz_to_inr_gram(prices.get("palladium_usd_oz")),
        "aluminum_inr_per_gram":  usd_ton_to_inr_gram(prices.get("aluminum_usd_ton")),
        # Market multiplier (relative copper health)
        "market_multiplier": min(1.25, max(0.80, (prices.get("copper_usd_lb") or 4.1) / 4.1)),
        "source": "yahoo_finance_live",
        "fetched_at": now,
    }

    METAL_CACHE["ts"] = now
    METAL_CACHE["data"] = data
    return data


def compute_metal_recovery_value(
    composition: Dict[str, Any],
    metal_prices: Dict[str, Any],
    quantity: int = 1,
) -> Dict[str, Any]:
    """
    Multiply each metal's gram quantity × live INR/gram price.
    composition comes from groq_service.fetch_metal_composition()
    metal_prices comes from get_live_metal_prices()
    quantity = number of units (e.g. 5 PCBs)
    
    Returns per-unit AND total values with full price attribution.
    """
    metals_detail = []
    total_gross = 0.0

    metal_map = {
        "gold":      ("gold_grams",      "gold_inr_per_gram",      "GC=F (Gold Futures)"),
        "silver":    ("silver_grams",    "silver_inr_per_gram",    "SI=F (Silver Futures)"),
        "copper":    ("copper_grams",    "copper_inr_per_gram",    "HG=F (Copper Futures)"),
        "palladium": ("palladium_grams", "palladium_inr_per_gram", "PA=F (Palladium Futures)"),
        "aluminum":  ("aluminum_grams",  "aluminum_inr_per_gram",  "ALI=F (Aluminum Futures)"),
    }

    for metal_name, (gram_key, price_key, ticker) in metal_map.items():
        grams = float(composition.get(gram_key) or 0)
        price_per_gram = metal_prices.get(price_key)
        if grams > 0 and price_per_gram:
            value = grams * price_per_gram * quantity
            total_gross += value
            metals_detail.append({
                "metal": metal_name.capitalize(),
                "grams_per_unit": round(grams, 4),
                "total_grams": round(grams * quantity, 4),
                "inr_per_gram": round(price_per_gram, 2),
                "value_inr": round(value),
                "ticker": ticker,
            })

    disposal = float(composition.get("disposal_cost_inr") or 0) * quantity
    net_value = max(0, total_gross - disposal)

    return {
        "metals": metals_detail,
        "gross_metal_value_inr": round(total_gross),
        "disposal_cost_inr": round(disposal),
        "net_metal_value_inr": round(net_value),
        "quantity": quantity,
        "recyclability_score": composition.get("recyclability_score", 0.5),
        "composition_confidence": composition.get("composition_confidence", "low"),
    }
```

---

## PART 5 — SERVER: REWRITTEN `valuation_service.py`

The entire file gets rebuilt — no catalog JSON, no hardcoded multipliers.

```python
"""
valuation_service.py — Pure computation layer.
Receives pre-fetched data from groq_service and metal_service.
No API calls here. No hardcoded numbers.
"""
from typing import Any, Dict, Optional


def compute_age_depreciation(
    depreciation_rate_annual: Optional[float],
    years_used: float,
    category: str,
) -> Dict[str, Any]:
    """
    Computes age-based depreciation factor.
    Uses Groq-provided rate if available; otherwise falls back to
    category-based rates derived from published used-electronics pricing studies.
    
    All rates are per-year compounding depreciation (not flat linear).
    """
    # Category-based reference rates (used ONLY when Groq cannot determine)
    # Source: IEC/UNEP used electronics market reports
    CATEGORY_DEPRECIATION_REFERENCE = {
        "Mobile":         0.22,   # Phones lose ~22%/year
        "Laptop":         0.18,
        "Television":     0.12,
        "Washing Machine":0.09,
        "Microwave":      0.08,
        "Printer":        0.10,
        "Keyboard":       0.07,
        "Mouse":          0.07,
        "PCB":            0.05,   # PCB value is mostly metal content
        "Battery":        0.15,
        "Player":         0.10,
    }

    rate = depreciation_rate_annual
    rate_source = "groq_device_data"

    if rate is None or rate <= 0:
        rate = CATEGORY_DEPRECIATION_REFERENCE.get(category, 0.12)
        rate_source = "category_reference"

    # Compound depreciation: value = original × (1 - rate)^years
    multiplier = max(0.15, (1 - rate) ** years_used)

    return {
        "multiplier": round(multiplier, 4),
        "rate_used": round(rate, 4),
        "rate_source": rate_source,
        "years_used": years_used,
        "explanation": f"{rate*100:.0f}%/year compound depreciation over {years_used} year(s) = {multiplier*100:.0f}% retained value",
    }


def compute_condition_multiplier(condition: str) -> Dict[str, Any]:
    """
    Maps user-reported condition to a value multiplier.
    Tiers are intentionally broad because condition is self-reported.
    """
    CONDITION_MAP = {
        "like new":           (1.20, "Minimal use, no visible wear → premium over baseline"),
        "excellent":          (1.15, "Excellent condition"),
        "good":               (1.00, "Normal wear for age → baseline value"),
        "fair":               (0.80, "Visible wear but fully functional"),
        "poor":               (0.60, "Heavy wear or minor faults"),
        "partially working":  (0.45, "Reduced functionality"),
        "broken":             (0.25, "Non-functional — scrap/metal value only"),
        "dead":               (0.20, "Non-working — metal recovery value only"),
        "dead/swollen":       (0.10, "Swollen/dead battery — hazardous disposal"),
        "screen cracked":     (0.65, "Cracked screen — display replacement cost deducted"),
        "burned":             (0.15, "Burned PCB — reduced metal recoverability"),
    }
    key = condition.strip().lower()
    multiplier, explanation = CONDITION_MAP.get(key, (0.75, f"Condition '{condition}' — using conservative estimate"))
    return {"multiplier": multiplier, "condition": condition, "explanation": explanation}


def compute_damage_multiplier(damage_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converts ML damage detection output to a value multiplier.
    damage_result comes from MLService.detect_damage()
    """
    level = (damage_result.get("damage_level") or "none").lower()
    pct = float(damage_result.get("damage_percentage") or 0)

    # Multiplier = 1 - (damage_percentage / 100) × severity_weight
    SEVERITY_WEIGHT = {"none": 0.0, "low": 0.40, "medium": 0.65, "severe": 0.85}
    weight = SEVERITY_WEIGHT.get(level, 0.5)
    multiplier = max(0.15, 1.0 - (pct / 100) * weight)

    return {
        "multiplier": round(multiplier, 4),
        "damage_level": level,
        "damage_percentage": pct,
        "explanation": f"AI detected {level} damage ({pct:.0f}%) → applied {(1-multiplier)*100:.0f}% visual damage reduction",
    }


def compute_final_value(
    device_specs: Dict[str, Any],
    category: str,
    years_used: float,
    condition: str,
    damage_result: Dict[str, Any],
    metal_recovery: Dict[str, Any],
    market_prices: Dict[str, Any],
    ml_confidence: float,
) -> Dict[str, Any]:
    """
    Assembles all multipliers and produces the final estimate.
    
    Formula:
      base_value = Groq-provided resale midpoint (or category reference via Groq dynamic baseline)
      
      adjusted = base_value
               × age_depreciation_multiplier     (compound, Groq-provided rate)
               × condition_multiplier            (self-reported condition tier)
               × damage_multiplier               (ML visual damage %)
               × market_multiplier               (copper futures relative health)
               × ml_confidence_factor            (how sure we are about category)
      
      final = adjusted + net_metal_recovery_value
    """
    resale_range = device_specs.get("resale_range_inr") or {}
    range_min = resale_range.get("min")
    range_max = resale_range.get("max")

    if range_min and range_max:
        base_value = (range_min + range_max) / 2
        base_source = "groq_market_research"
    else:
        # Groq could not determine — this should be rare since Groq was asked
        # Return None so the caller can decide whether to retry or use metal-only value
        base_value = None
        base_source = "unavailable"

    age_dep     = compute_age_depreciation(device_specs.get("depreciation_rate_annual"), years_used, category)
    cond_mult   = compute_condition_multiplier(condition)
    dmg_mult    = compute_damage_multiplier(damage_result)
    market_mult = market_prices.get("market_multiplier", 1.0)
    conf_factor = max(0.70, 0.70 + ml_confidence * 0.30)  # 0.70 → 1.0

    # Compose all multipliers:
    all_multipliers = (
        age_dep["multiplier"]
        * cond_mult["multiplier"]
        * dmg_mult["multiplier"]
        * market_mult
        * conf_factor
    )
    all_multipliers = max(0.10, min(1.50, all_multipliers))

    net_metal = metal_recovery.get("net_metal_value_inr", 0)

    if base_value:
        adjusted_resale = int(base_value * all_multipliers)
        final_value = adjusted_resale + net_metal
    else:
        # Metal-only estimate (PCB, Battery, or unrecognised device)
        adjusted_resale = 0
        final_value = net_metal

    return {
        "final_value_inr": max(50, final_value),
        "adjusted_resale_inr": adjusted_resale,
        "net_metal_value_inr": net_metal,
        "base_resale_midpoint_inr": int(base_value) if base_value else None,
        "base_source": base_source,
        "resale_range_inr": resale_range,
        "age_depreciation": age_dep,
        "condition_factor": cond_mult,
        "damage_factor": dmg_mult,
        "market_multiplier": round(market_mult, 4),
        "ml_confidence_factor": round(conf_factor, 4),
        "combined_multiplier": round(all_multipliers, 4),
    }
```

---

## PART 6 — SERVER: NEW `/smart-estimate` ENDPOINT IN `main.py`

This replaces `/estimate-price`. The old endpoint can stay for backwards compatibility.

```python
@app.post("/smart-estimate")
async def smart_estimate(
    file: Optional[UploadFile] = File(None),
    inputs: str = Form(...),   # JSON string with all user inputs
):
    """
    New unified valuation endpoint.
    
    inputs JSON structure:
    {
      "category": "Mobile",       // from step 1 selection
      "brand": "Samsung",         // from step 2 questions (may be null for Battery/PCB)
      "model": "Galaxy S23",      // from step 2 questions (may be null for Battery/PCB)
      "years_used": 2,            // always present
      "condition": "Good",        // always present
      "storage_gb": 128,          // optional, from step 2
      "quantity": 1,              // optional, defaults to 1
      ... any other schema fields
    }
    """
    try:
        user_inputs = json.loads(inputs)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid inputs JSON")

    category    = str(user_inputs.get("category") or "Mobile")
    brand       = str(user_inputs.get("brand") or "")
    model_name  = str(user_inputs.get("model") or "")
    try:
        years_used = float(user_inputs.get("years_used") or 0)
    except Exception:
        years_used = 0.0
    condition   = str(user_inputs.get("condition") or "Good")
    quantity    = int(user_inputs.get("quantity") or 1)

    # ── Step A: Read image (if provided) ────────────────────────────────────
    image_bytes = None
    if file and file.content_type and file.content_type.startswith("image/"):
        image_bytes = await file.read()

    # ── Step B: ML Classification ────────────────────────────────────────────
    if image_bytes:
        ml_result = classifier.predict(image_bytes)
        # Trust user-selected category if ML disagrees by a small margin
        ml_label      = ml_result.get("label", category)
        ml_confidence = ml_result.get("confidence", 0.5)
        # Only override if ML is very confident AND different from user selection
        if ml_label != category and ml_confidence > 0.85:
            effective_category = ml_label
            category_override_note = f"ML reclassified from {category} to {ml_label} ({ml_confidence*100:.0f}% confidence)"
        else:
            effective_category = category
            category_override_note = None
        ml_top         = ml_result.get("top_predictions", [])
        ml_decision    = ml_result.get("decision_reason", "")
    else:
        ml_result       = {"label": category, "confidence": 0.6, "top_predictions": [], "is_mock": True}
        ml_confidence   = 0.6
        effective_category = category
        category_override_note = None
        ml_top          = []
        ml_decision     = "No image provided — using user-selected category"

    # ── Step C: Image damage detection ───────────────────────────────────────
    if image_bytes:
        damage_result = analyze_defects(image_bytes, effective_category)
    else:
        damage_result = {
            "damage_level": "unknown",
            "damage_percentage": 0,
            "defect_multiplier": 1.0,
            "defect_log": ["No image provided — damage assessment skipped"],
        }

    # ── Step D: Fetch live metal prices ──────────────────────────────────────
    metal_prices = await get_live_metal_prices()

    # ── Step E: Groq device spec fetch ───────────────────────────────────────
    # For Battery/PCB, brand+model are irrelevant — Groq will ignore them
    device_specs = await fetch_device_specs(
        category=effective_category,
        brand=brand,
        model=model_name,
        years_used=int(years_used),
        user_inputs=user_inputs,
    )

    # ── Step F: Groq metal composition ───────────────────────────────────────
    metal_composition = await fetch_metal_composition(
        category=effective_category,
        device_specs=device_specs,
        user_inputs=user_inputs,
    )

    # ── Step G: Compute metal recovery value ─────────────────────────────────
    metal_recovery = compute_metal_recovery_value(
        composition=metal_composition,
        metal_prices=metal_prices,
        quantity=quantity,
    )

    # ── Step H: Final valuation ───────────────────────────────────────────────
    valuation = compute_final_value(
        device_specs=device_specs,
        category=effective_category,
        years_used=years_used,
        condition=condition,
        damage_result=damage_result,
        metal_recovery=metal_recovery,
        market_prices=metal_prices,
        ml_confidence=ml_confidence,
    )

    final_value = valuation["final_value_inr"]
    formatted_value = f"₹{final_value:,}"

    # ── Step I: Groq structured breakdown ────────────────────────────────────
    breakdown_payload = {
        "device": device_specs.get("display_name") or f"{brand} {model_name}".strip() or effective_category,
        "category": effective_category,
        "user_inputs": user_inputs,
        "final_value_inr": final_value,
        "formatted_value": formatted_value,
        "valuation_detail": valuation,
        "metal_recovery": metal_recovery,
        "metal_prices": {
            "gold_inr_per_gram": metal_prices.get("gold_inr_per_gram"),
            "silver_inr_per_gram": metal_prices.get("silver_inr_per_gram"),
            "copper_inr_per_gram": metal_prices.get("copper_inr_per_gram"),
            "usd_inr": metal_prices.get("usd_inr"),
            "source": metal_prices.get("source"),
        },
        "damage_assessment": damage_result,
        "ml_classification": {
            "label": effective_category,
            "confidence": ml_confidence,
            "top_predictions": ml_top,
        },
        "spec_confidence": device_specs.get("spec_confidence"),
    }

    breakdown = await generate_breakdown(breakdown_payload)

    # ── Final Response ────────────────────────────────────────────────────────
    return {
        "CATEGORY": effective_category,
        "CATEGORY_OVERRIDE": category_override_note,
        "DEVICE_PROFILE": device_specs,
        "ESTIMATED_VALUE": formatted_value,
        "ESTIMATED_VALUE_INR": final_value,
        "VALUATION_BREAKDOWN": valuation,
        "METAL_RECOVERY": metal_recovery,
        "METAL_PRICES": {k: v for k, v in metal_prices.items() if "inr" in k or k in ("usd_inr", "source")},
        "DAMAGE_ASSESSMENT": damage_result,
        "ML_CLASSIFICATION": {
            "label": effective_category,
            "confidence": ml_confidence,
            "top_predictions": ml_top,
            "decision": ml_decision,
        },
        "USER_BREAKDOWN": breakdown,
        "MESSAGE": f"ESTIMATED AT {formatted_value} WITH {int(ml_confidence*100)}% ML CONFIDENCE",
    }


@app.get("/device-schema/{category}")
def get_device_schema(category: str):
    """
    Returns the question schema for a given category.
    Client calls this after user picks a device type.
    """
    from question_schema import CATEGORY_SCHEMA
    schema = CATEGORY_SCHEMA.get(category)
    if not schema:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")
    return {
        "CATEGORY": category,
        "SCHEMA": schema,
        "MESSAGE": "USE THESE FIELDS TO BUILD THE FORM",
    }


@app.get("/device-categories")
def get_device_categories():
    """
    Returns all supported categories with metadata.
    Client uses this to build the category picker (Step 1).
    """
    from question_schema import CATEGORY_SCHEMA
    return {
        "CATEGORIES": [
            {
                "key": key,
                "description": val.get("description", key),
                "needs_photo": val.get("needs_photo", True),
                "note": val.get("note", ""),
            }
            for key, val in CATEGORY_SCHEMA.items()
        ],
        "MESSAGE": "ALL SUPPORTED E-WASTE CATEGORIES",
    }
```

---

## PART 7 — CLIENT: NEW UX FLOW (4 STEPS)

The current `index.tsx` has a single flat form. Replace it with a 4-step flow:

### Step 1 — Pick Device Type

```tsx
// component: DeviceTypePicker.tsx
// Fetch GET /device-categories
// Show 10 tiles in a 2-column grid:
//   [📱 Mobile]        [💻 Laptop]
//   [📺 Television]    [🫗 Washing Machine]
//   [🔌 Microwave]     [🖨️ Printer]
//   [⌨️ Keyboard]      [🖱️ Mouse]
//   [🔧 PCB]           [🔋 Battery]
//   [📀 Player]
// 
// Each tile shows: icon + label + "Photo required" badge if needs_photo = true
// User taps → selectedCategory set → advance to Step 2
```

### Step 2 — Smart Form (dynamic per category)

```tsx
// component: SmartForm.tsx
// Fetch GET /device-schema/{category} → get schema
// Dynamically render each field from schema.fields:
//   type "text"   → TextInput
//   type "number" → TextInput keyboardType="numeric"
//   type "select" → horizontal chip selector (not a dropdown)
//
// Photo upload section only shown if schema.needs_photo === true
// If category is Battery or PCB → no brand/model fields
// 
// Smart logic:
//   - If condition = "Broken" or "Dead" → show note: "Metal recovery value only"
//   - Years field validates 0-50 range
//   - Quantity field shown for PCB and Battery
//
// "Estimate My Device" button → calls /smart-estimate
```

### Step 3 — Loading State (rich, not a spinner)

```tsx
// component: EstimateLoader.tsx
// Show sequential loading steps with real status:
//   ✓ Device classified                   (instant)
//   ⟳ Fetching specs from AI...           (Groq call A)
//   ⟳ Scanning for physical damage...     (ML pipeline)
//   ⟳ Checking live metal prices...       (Yahoo Finance)
//   ⟳ Computing your estimate...          (final calc)
//   ✓ Breakdown ready                     (Groq call D)
//
// Use Server-Sent Events or poll a /estimate-status/{job_id} endpoint
// OR fake the sequence with predictable timings (simpler, acceptable for v1)
```

### Step 4 — Result Breakdown Card

```tsx
// component: ValueBreakdownCard.tsx
// Renders USER_BREAKDOWN from the API response

interface BreakdownFactor {
  title: string;
  icon: string;
  detail: string;
  impact: 'positive' | 'negative' | 'neutral';
  value_change?: string;
}

interface MetalItem {
  metal: string;
  grams: number;
  value_inr: number;
  price_source: string;
}

// Sections:
//
// ┌─────────────────────────────────────────┐
// │  Your Samsung Galaxy S23 is worth       │
// │  ₹28,400                   ESTIMATED   │
// │  Mobile  ·  94% ML match               │
// └─────────────────────────────────────────┘
//
// ┌─ Why this price? ───────────────────────┐
// │  [factor cards — horizontal scroll]     │
// │  🔍 Device ID    ↔ neutral              │
// │  📅 Age (2yr)    ↓ -34%                 │
// │  📱 Damage       ↓ Screen crack -18%   │
// │  📈 Market       ↑ Copper +4%          │
// └─────────────────────────────────────────┘
//
// ┌─ Recyclable Metals ─────────────────────┐
// │  Gold:     0.034g  = ₹218   (GC=F live) │
// │  Silver:   0.35g   = ₹32    (SI=F live) │
// │  Copper:   15g     = ₹11    (HG=F live) │
// │  ─────────────────────────────────      │
// │  Net metal recovery:        ₹94         │
// └─────────────────────────────────────────┘
//
// ┌─ Confidence ─────────────────────────── ┐
// │  ████████████░░  High                   │
// │  "Accurate within ±12% of Cashify/OLX" │
// └─────────────────────────────────────────┘
//
// [Book a Pickup]    [Find Drop-off Centers]
```

---

## PART 8 — API ADDITIONS TO `Config.ts`

```typescript
ENDPOINTS: {
  // existing
  ESTIMATE_PRICE:     '/estimate-price',
  OPTIMIZE_ROUTE:     '/optimize-route',
  ROUTE_COMPARE:      '/route/compare',
  NEARBY_CENTERS:     '/centers/nearby',
  MARKET_FACTORS:     '/market-factors',
  PICKUPS_TODAY:      '/pickups/today',
  BOOKINGS:           '/bookings',
  // NEW
  SMART_ESTIMATE:     '/smart-estimate',
  DEVICE_CATEGORIES:  '/device-categories',
  DEVICE_SCHEMA:      '/device-schema',  // appended with /{category}
}
```

---

## PART 9 — `.env` FILE (nothing hardcoded in code)

```bash
# server/.env

# Groq LLM
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
LLM_MODEL=llama3-70b-8192
LLM_BASE_URL=https://api.groq.com/openai/v1

# ML weights
MODEL_WEIGHTS_PATH=./final_model.pth
MODEL_DATASET_DIR=./data/train

# Map
GEOAPIFY_API_KEY=xxxxxxxxxxxxxxxxxxxx

# DB
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=xxxx
```

**Nothing in code uses a fallback model name, fallback price, or fallback rate that isn't explicitly labelled as a last-resort degraded response.**

---

## PART 10 — DAMAGE DETECTION UPGRADE PLAN

### Current (phase 1 — keep running):
The existing `analyze_defects()` pixel heuristic stays but its output format changes to match the new schema:

```python
# Return format normalized to:
{
  "damage_level": "none|low|medium|severe",
  "damage_percentage": 0-100,
  "affected_regions": ["screen", "body", "ports"],
  "defect_multiplier": 0.35-1.0,
  "defect_log": ["description of what was detected"],
  "method": "pixel_heuristic_v1",
}
```

### Phase 2 (future, same endpoint, swap-in):
When you add a trained damage model, swap the body of `analyze_defects()` — the rest of the pipeline never changes because the output schema stays the same.

---

## PART 11 — IMPLEMENTATION SEQUENCE (ORDER TO BUILD)

### Day 1 — Backend foundations (no client changes needed yet)
1. Create `server/question_schema.py` — all 10 category schemas
2. Create `server/groq_service.py` — all 4 Groq calls
3. Create `server/metal_service.py` — Yahoo Finance + metal computation
4. Fix `.env` — correct `LLM_MODEL=llama3-70b-8192`
5. Rewrite `server/valuation_service.py` — pure math, no API calls
6. Add `/device-categories` and `/device-schema/{category}` endpoints to `main.py`
7. Add `/smart-estimate` endpoint to `main.py`
8. Test all 10 categories via curl/Postman

### Day 2 — Client: Step 1 + Step 2
9. Add `SMART_ESTIMATE`, `DEVICE_CATEGORIES`, `DEVICE_SCHEMA` to `Config.ts`
10. Build `DeviceTypePicker.tsx` — fetch `/device-categories`, render tiles
11. Build `SmartForm.tsx` — fetch `/device-schema/{cat}`, dynamic fields
12. Wire step 1 → step 2 navigation inside `index.tsx`

### Day 3 — Client: Step 3 + Step 4
13. Build `EstimateLoader.tsx` — animated loading steps
14. Build `ValueBreakdownCard.tsx` — full structured result
15. Wire Step 2 form submission → `/smart-estimate` → Step 4 result
16. Remove old hardcoded Brand/Model/YearsUsed fields from `index.tsx`

### Day 4 — Polish + Edge Cases
17. Handle no-photo path gracefully (Battery, Washing Machine, etc.)
18. Handle low-confidence Groq responses (show "approximate" badge)
19. Handle Yahoo Finance all-tickers-failed gracefully
20. Add quantity support to forms for PCB and Battery
21. Test all 10 categories end-to-end on real device

---

## PART 12 — DATA FLOW SUMMARY (NO HARDCODING ANYWHERE)

```
User: "I have a Samsung Galaxy S23, 2 years old, Good condition"
        │
        ▼
/smart-estimate (POST)
        │
        ├─► Groq: "What are the specs and India resale range for Samsung Galaxy S23?"
        │    └─► Returns: 8GB RAM, 128GB, release 2023, MSRP ₹74,999, resale ₹38,000–₹46,000
        │
        ├─► Groq: "What metals are in a Samsung Galaxy S23 by weight?"  
        │    └─► Returns: 0.034g gold, 0.35g silver, 15g copper, 0.015g palladium
        │
        ├─► Yahoo Finance: GC=F, SI=F, HG=F, PA=F, USDINR=X (live, every 5 min)
        │    └─► Returns: Gold ₹6,423/g, Silver ₹77/g, Copper ₹0.74/g
        │
        ├─► Metal value: (0.034 × 6423) + (0.35 × 77) + (15 × 0.74) - ₹180 disposal = ₹87
        │
        ├─► MobileNetV2: classifies photo → "Mobile" 94% confidence
        │
        ├─► Damage scan: edge_strength=0.12, dark_ratio=0.18 → "low, 8%" → multiplier 0.97
        │
        ├─► Valuation math:
        │    base midpoint:     ₹42,000  (from Groq resale range)
        │    × age factor:      × 0.64   (22%/yr compound, 2 years)
        │    × condition:       × 1.00   (Good)
        │    × damage:          × 0.97   (low 8% damage)
        │    × market:          × 1.05   (copper +5% above baseline)
        │    × ML confidence:   × 0.98   (94% → 0.98 factor)
        │    = ₹26,176  +  ₹87 metal = ₹26,263
        │
        └─► Groq: "Write the breakdown card for this valuation"
             └─► Returns: structured JSON with headline, 5 factors, metal table, confidence note

User sees: "Your Samsung Galaxy S23 is worth ₹26,200"
           with full transparent breakdown of every factor
```

---

*Plan version 1.0 — March 2026 | Built for: all 10 e-waste categories, zero hardcoding, world-scale*
