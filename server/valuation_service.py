import asyncio
from typing import Dict, Any, Optional

from MLService import classifier, E_WASTE_CLASSES
from groq_service import fetch_device_specs, fetch_metal_composition, generate_breakdown
from metal_service import get_metal_prices_inr

# ═══════════════════════════════════════════════════════════════════════════════
# BRAND / MODEL → CATEGORY MAPPING
# When the user explicitly tells us "Samsung Galaxy S21", we KNOW it's a Mobile
# regardless of what ML says. This overrides ML misclassification.
# ═══════════════════════════════════════════════════════════════════════════════

# Lowercase brand keywords → most likely category
BRAND_CATEGORY_HINTS = {
    # Mobile phone brands
    "samsung": "Mobile", "apple": "Mobile", "iphone": "Mobile", "oneplus": "Mobile",
    "xiaomi": "Mobile", "redmi": "Mobile", "poco": "Mobile", "realme": "Mobile",
    "oppo": "Mobile", "vivo": "Mobile", "google": "Mobile", "pixel": "Mobile",
    "motorola": "Mobile", "nokia": "Mobile", "huawei": "Mobile", "honor": "Mobile",
    "nothing": "Mobile", "iqoo": "Mobile", "tecno": "Mobile", "infinix": "Mobile",
    "asus rog phone": "Mobile", "sony xperia": "Mobile",
    # Laptop brands (these are also mobile brands, resolved via model keywords)
    "dell": "Laptop", "hp": "Laptop", "lenovo": "Laptop", "acer": "Laptop",
    "asus": "Laptop", "msi": "Laptop", "microsoft surface": "Laptop",
    "macbook": "Laptop", "thinkpad": "Laptop",
}

# Lowercase model keywords that strongly indicate a specific category
MODEL_CATEGORY_KEYWORDS = {
    # Mobile indicators
    "galaxy s": "Mobile", "galaxy a": "Mobile", "galaxy m": "Mobile",
    "galaxy z": "Mobile", "galaxy note": "Mobile", "galaxy f": "Mobile",
    "iphone": "Mobile", "pixel": "Mobile", "nord": "Mobile", "note": "Mobile",
    "redmi note": "Mobile", "poco": "Mobile", "realme": "Mobile",
    "moto g": "Mobile", "moto edge": "Mobile", "xperia": "Mobile",
    "s21": "Mobile", "s22": "Mobile", "s23": "Mobile", "s24": "Mobile", "s25": "Mobile",
    "s20": "Mobile", "a54": "Mobile", "a53": "Mobile", "a52": "Mobile",
    "a14": "Mobile", "a15": "Mobile", "a34": "Mobile", "a35": "Mobile",
    "f23": "Mobile", "f25": "Mobile", "m34": "Mobile", "m54": "Mobile",
    # Laptop indicators
    "xps": "Laptop", "inspiron": "Laptop", "latitude": "Laptop",
    "pavilion": "Laptop", "envy": "Laptop", "spectre": "Laptop",
    "ideapad": "Laptop", "yoga": "Laptop", "legion": "Laptop",
    "thinkpad": "Laptop", "macbook": "Laptop", "vivobook": "Laptop",
    "zenbook": "Laptop", "surface": "Laptop", "nitro": "Laptop",
    "predator": "Laptop", "rog": "Laptop", "tuf": "Laptop",
    # Television indicators
    "smart tv": "Television", "oled": "Television", "qled": "Television",
    "bravia": "Television", "nanocell": "Television", "crystal uhd": "Television",
    # Washing Machine indicators
    "front load": "Washing Machine", "top load": "Washing Machine",
    "fully automatic": "Washing Machine", "semi automatic": "Washing Machine",
    # Gaming console / Player indicators
    "playstation": "Player", "xbox": "Player", "nintendo": "Player",
    "ps5": "Player", "ps4": "Player", "switch": "Player",
    # Printer indicators
    "laserjet": "Printer", "inkjet": "Printer", "deskjet": "Printer",
    "officejet": "Printer", "pixma": "Printer", "ecotank": "Printer",
}

# Fallback resale ranges (INR) when Groq fails — keyed by (brand_lower, model_keyword)
# Samsung Galaxy S-series example values based on Indian second-hand market
KNOWN_RESALE_RANGES = {
    ("samsung", "s21"): {"min": 8000, "max": 14000, "note": "Samsung Galaxy S21 — Indian resale market avg"},
    ("samsung", "s22"): {"min": 12000, "max": 20000, "note": "Samsung Galaxy S22 — Indian resale market avg"},
    ("samsung", "s23"): {"min": 18000, "max": 28000, "note": "Samsung Galaxy S23 — Indian resale market avg"},
    ("samsung", "s24"): {"min": 28000, "max": 42000, "note": "Samsung Galaxy S24 — Indian resale market avg"},
    ("samsung", "a54"): {"min": 10000, "max": 16000, "note": "Samsung Galaxy A54 — Indian resale market avg"},
    ("samsung", "a53"): {"min": 8000, "max": 13000, "note": "Samsung Galaxy A53 — Indian resale market avg"},
    ("samsung", "a34"): {"min": 7000, "max": 12000, "note": "Samsung Galaxy A34 — Indian resale market avg"},
    ("apple", "iphone 15"): {"min": 40000, "max": 55000, "note": "iPhone 15 — Indian resale market avg"},
    ("apple", "iphone 14"): {"min": 30000, "max": 42000, "note": "iPhone 14 — Indian resale market avg"},
    ("apple", "iphone 13"): {"min": 22000, "max": 32000, "note": "iPhone 13 — Indian resale market avg"},
    ("apple", "iphone 12"): {"min": 16000, "max": 24000, "note": "iPhone 12 — Indian resale market avg"},
    ("apple", "iphone 11"): {"min": 12000, "max": 18000, "note": "iPhone 11 — Indian resale market avg"},
    ("oneplus", "12"): {"min": 25000, "max": 35000, "note": "OnePlus 12 — Indian resale market avg"},
    ("oneplus", "11"): {"min": 18000, "max": 26000, "note": "OnePlus 11 — Indian resale market avg"},
    ("oneplus", "nord"): {"min": 8000, "max": 14000, "note": "OnePlus Nord — Indian resale market avg"},
    ("xiaomi", "14"): {"min": 20000, "max": 30000, "note": "Xiaomi 14 — Indian resale market avg"},
    ("google", "pixel 8"): {"min": 20000, "max": 30000, "note": "Pixel 8 — Indian resale market avg"},
    ("google", "pixel 7"): {"min": 14000, "max": 22000, "note": "Pixel 7 — Indian resale market avg"},
}

# Fallback metal composition per category (from published e-waste research data)
FALLBACK_METAL_COMPOSITION = {
    "Mobile": {
        "gold_grams": 0.034, "silver_grams": 0.34, "copper_grams": 15.0,
        "palladium_grams": 0.015, "aluminum_grams": 3.0,
    },
    "Laptop": {
        "gold_grams": 0.2, "silver_grams": 1.0, "copper_grams": 100.0,
        "palladium_grams": 0.08, "aluminum_grams": 200.0,
    },
    "Television": {
        "gold_grams": 0.02, "silver_grams": 0.5, "copper_grams": 80.0,
        "palladium_grams": 0.01, "aluminum_grams": 300.0,
    },
    "Washing Machine": {
        "gold_grams": 0.005, "silver_grams": 0.1, "copper_grams": 500.0,
        "palladium_grams": 0.0, "aluminum_grams": 1500.0,
    },
    "Microwave": {
        "gold_grams": 0.005, "silver_grams": 0.1, "copper_grams": 200.0,
        "palladium_grams": 0.0, "aluminum_grams": 500.0,
    },
    "Keyboard": {
        "gold_grams": 0.002, "silver_grams": 0.02, "copper_grams": 5.0,
        "palladium_grams": 0.0, "aluminum_grams": 10.0,
    },
    "Mouse": {
        "gold_grams": 0.001, "silver_grams": 0.01, "copper_grams": 3.0,
        "palladium_grams": 0.0, "aluminum_grams": 5.0,
    },
    "Printer": {
        "gold_grams": 0.01, "silver_grams": 0.2, "copper_grams": 50.0,
        "palladium_grams": 0.005, "aluminum_grams": 100.0,
    },
    "PCB": {
        "gold_grams": 0.3, "silver_grams": 1.5, "copper_grams": 200.0,
        "palladium_grams": 0.1, "aluminum_grams": 50.0,
    },
    "Player": {
        "gold_grams": 0.01, "silver_grams": 0.2, "copper_grams": 30.0,
        "palladium_grams": 0.005, "aluminum_grams": 50.0,
    },
    "Battery": {
        "gold_grams": 0.0, "silver_grams": 0.0, "copper_grams": 10.0,
        "palladium_grams": 0.0, "aluminum_grams": 20.0,
    },
}

# Category-based fallback resale estimates (INR) — used when no brand-specific data exists
CATEGORY_DEFAULTS = {
    "Mobile": 8000,
    "Laptop": 15000,
    "Television": 5000,
    "Washing Machine": 4000,
    "Microwave": 2000,
    "Keyboard": 500,
    "Mouse": 300,
    "Printer": 2500,
    "PCB": 800,
    "Player": 1500,
    "Battery": 400,
}


def _resolve_category(ml_category: str, ml_confidence: float, brand: str, model: str) -> tuple:
    """
    Intelligently resolve the final category using BOTH ML prediction AND user input.
    Returns (final_category, final_confidence, override_reason).
    
    Logic:
    - If ML confidence is very high (>0.90) and matches user hints, trust ML.
    - If user brand/model strongly indicates a different category, override ML.
    - Brand+Model keywords always win for well-known devices.
    """
    brand_lower = brand.lower().strip()
    model_lower = model.lower().strip()
    combined = f"{brand_lower} {model_lower}"
    
    user_hint_category = None
    hint_source = None
    
    # 1. Check model keywords first (most specific)
    for keyword, cat in MODEL_CATEGORY_KEYWORDS.items():
        if keyword in model_lower or keyword in combined:
            user_hint_category = cat
            hint_source = f"model keyword '{keyword}'"
            break
    
    # 2. Check brand keywords if model didn't match
    if not user_hint_category:
        for brand_key, cat in BRAND_CATEGORY_HINTS.items():
            if brand_key in brand_lower or brand_key in combined:
                user_hint_category = cat
                hint_source = f"brand '{brand_key}'"
                break
    
    # 3. Decision logic
    if user_hint_category and user_hint_category != ml_category:
        # User input disagrees with ML — override ML
        print(f"🔄 [VALUATION] Category override: ML said '{ml_category}' ({ml_confidence:.2f}), "
              f"but user input ({hint_source}) indicates '{user_hint_category}'. Using user hint.")
        return user_hint_category, ml_confidence, f"Overridden from ML '{ml_category}' based on {hint_source}"
    
    if user_hint_category and user_hint_category == ml_category:
        # Both agree — high confidence
        return ml_category, ml_confidence, "ML and user input agree"
    
    # No user hint available — trust ML
    return ml_category, ml_confidence, "ML classification (no user brand/model override)"


def _lookup_known_resale(brand: str, model: str) -> Optional[dict]:
    """Look up known resale ranges from our hardcoded market data."""
    brand_lower = brand.lower().strip()
    model_lower = model.lower().strip()
    
    for (b, m), resale in KNOWN_RESALE_RANGES.items():
        if b in brand_lower and m in model_lower:
            return resale
    return None


def _get_fallback_metals(category: str) -> dict:
    """Return fallback metal composition for a category."""
    return FALLBACK_METAL_COMPOSITION.get(category, FALLBACK_METAL_COMPOSITION.get("Mobile", {}))


async def valuate_device(image_bytes: bytes, user_inputs: dict) -> dict:
    """
    Orchestrates the entire end-to-end valuation pipeline bridging ML, Groq, and yfinance.
    
    Valuation Layers:
    1. SMART CLASSIFICATION - ML + user input hybrid (overrides misclassification)
    2. RESALE VALUE - Primary (from Groq device specs OR known market data)
    3. METAL RECOVERY - Floor value (gold, copper, etc. at live rates)
    4. CONDITION ADJUSTMENTS - Multiplier based on years used and condition
    """
    # 1. Evaluate image with MobileNet
    ml_result = classifier.predict(image_bytes)
    ml_category = ml_result["label"]
    ml_confidence = ml_result["confidence"]

    # Extract user-provided data with safe defaults
    brand = str(user_inputs.get("brand", "")).strip() or "Unknown"
    model = str(user_inputs.get("model", "")).strip() or "Unknown"
    try:
        years_used = int(user_inputs.get("years_used", 2))
    except (ValueError, TypeError):
        years_used = 2

    # ═══════════════════════════════════════════════════════════════════
    # SMART CATEGORY RESOLUTION — user input overrides ML if applicable
    # ═══════════════════════════════════════════════════════════════════
    category, confidence, override_reason = _resolve_category(
        ml_category, ml_confidence, brand, model
    )
    print(f"📋 [VALUATION] Final category: {category} | Reason: {override_reason}")

    # 2. Extract Device Specs via Groq (includes resale_range_inr!)
    device_specs = await fetch_device_specs(category, brand, model, years_used, user_inputs)
    
    # 3. Retrieve baseline Metal Composition via Groq
    metal_comp = await fetch_metal_composition(category, device_specs, user_inputs)
    
    # If Groq returned empty/zero metals, use our fallback data
    has_any_metal = any(
        metal_comp.get(field, 0) and metal_comp.get(field, 0) > 0
        for field in ["gold_grams", "silver_grams", "copper_grams", "palladium_grams", "aluminum_grams"]
    )
    if not has_any_metal:
        print(f"⚠️ [VALUATION] Groq returned zero metals. Using fallback composition for {category}.")
        metal_comp = _get_fallback_metals(category)
    
    # 4. Fetch Live Metal Rates from Yahoo Finance
    live_rates = await get_metal_prices_inr()
    
    # ═══════════════════════════════════════════════════════════════════
    # LAYER 1: RESALE VALUE (Primary estimate from market data)
    # ═══════════════════════════════════════════════════════════════════
    resale_range = device_specs.get("resale_range_inr", {})
    resale_min = resale_range.get("min") or 0
    resale_max = resale_range.get("max") or 0
    resale_source = "groq"
    
    # If Groq didn't give us a resale range, try our known market data
    if not (resale_min and resale_max):
        known_resale = _lookup_known_resale(brand, model)
        if known_resale:
            resale_min = known_resale["min"]
            resale_max = known_resale["max"]
            resale_source = "known_market_data"
            print(f"💰 [VALUATION] Using known resale range: ₹{resale_min}-₹{resale_max} ({known_resale.get('note', '')})")
    
    # Use midpoint of resale range as base, or fall back to category defaults
    if resale_min and resale_max:
        resale_value = (resale_min + resale_max) / 2
    else:
        resale_value = CATEGORY_DEFAULTS.get(category, 2000)
        resale_source = "category_default"
    
    # ═══════════════════════════════════════════════════════════════════
    # LAYER 2: METAL RECOVERY VALUE (Floor / Scrap value)
    # ═══════════════════════════════════════════════════════════════════
    metal_value = 0.0
    metal_items = []
    
    metal_map = {
        "gold_grams": "gold",
        "silver_grams": "silver", 
        "copper_grams": "copper",
        "palladium_grams": "palladium",
        "aluminum_grams": "aluminum",
    }
    
    for field, metal_key in metal_map.items():
        amount_g = metal_comp.get(field, 0.0)
        if not amount_g or amount_g <= 0:
            continue
        price_per_g = live_rates.get(metal_key, 0.0)
        if isinstance(price_per_g, dict):
            # Skip metadata entries
            continue
        value = amount_g * price_per_g
        metal_value += value
        if value > 0:
            metal_items.append({
                "name": metal_key.capitalize(),
                "amount": round(amount_g, 4),
                "value": round(value, 2)
            })
    
    # ═══════════════════════════════════════════════════════════════════
    # LAYER 3: CONDITION ADJUSTMENTS
    # ═══════════════════════════════════════════════════════════════════
    condition = str(user_inputs.get("condition", "good")).lower()
    
    # Condition multiplier
    condition_mult = 1.0
    if condition in ["excellent", "like new"]:
        condition_mult = 1.15
    elif condition in ["good"]:
        condition_mult = 1.0
    elif condition in ["fair"]:
        condition_mult = 0.85
    elif condition in ["poor", "damaged"]:
        condition_mult = 0.65
    
    # Age depreciation (8% per year, min 50%)
    age_mult = max(0.5, 1.0 - (0.08 * years_used))
    
    # Combined multiplier
    total_mult = condition_mult * age_mult
    
    # ═══════════════════════════════════════════════════════════════════
    # FINAL CALCULATION
    # ═══════════════════════════════════════════════════════════════════
    # Use resale value as primary, but never go below metal recovery value
    adjusted_resale = resale_value * total_mult
    final_value = max(adjusted_resale, metal_value)
    
    # Ensure reasonable minimums for large appliances
    if category in ["Washing Machine", "Television", "Microwave"] and final_value < 500:
        final_value = 500.0
    if category == "Mobile" and final_value < 1000:
        final_value = 1000.0
    if category == "Laptop" and final_value < 2000:
        final_value = 2000.0
        
    print(f"📊 [VALUATION] Final: ₹{int(final_value)} | Resale base: ₹{int(resale_value)} ({resale_source}) | "
          f"Metal: ₹{int(metal_value)} | Mult: {total_mult:.2f}")
    
    # 7. Generate beautiful explanation via Groq
    payload = {
        "category": category,
        "brand": brand,
        "model": model,
        "specs": device_specs,
        "metal_composition": metal_comp,
        "resale_value_inr": resale_value,
        "metal_value_inr": metal_value,
        "final_value_inr": final_value,
        "condition": condition,
        "years_used": years_used,
        "condition_multiplier": condition_mult,
        "age_multiplier": age_mult,
    }
    
    breakdown_res = await generate_breakdown(payload)
    
    # Extract string factors from complex breakdown
    factors = []
    for factor in breakdown_res.get("factors", []):
        if isinstance(factor, dict):
            f_str = f"{factor.get('title', 'Factor')}: {factor.get('detail', '')}"
            val_change = factor.get("value_change")
            if val_change:
                f_str += f" ({val_change})"
            factors.append(f_str)
        else:
            factors.append(str(factor))
    
    # Add our own transparent factors if Groq didn't provide enough
    if len(factors) < 2:
        factors = [
            f"Device: {brand} {model} ({category})",
            f"Base Market Value: ₹{int(resale_value)}",
            f"Condition ({condition}): {int(condition_mult * 100)}% of value",
            f"Age ({years_used} years): {int(age_mult * 100)}% retained",
            f"Metal Recovery Floor: ₹{int(metal_value)}",
        ]
            
    return {
        "estimate": str(int(final_value)),
        "currency": "INR",
        "category": category,
        "category_confidence": confidence,
        "breakdown": {
            "headline": breakdown_res.get("headline", f"Your {brand} {model} is worth ₹{int(final_value)}"),
            "summary": breakdown_res.get("summary", f"Based on {category} market rates, adjusted for {years_used} years of use and {condition} condition."),
            "factors": factors,
            "metal_breakdown": {
                "items": metal_items,
                "total_inr": round(metal_value, 2)
            }
        }
    }
