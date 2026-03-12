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
# CALL 3: Generate structured user-facing breakdown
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
