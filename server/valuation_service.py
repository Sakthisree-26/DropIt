import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from urllib import request as urllib_request
import re

BASE_DIR = Path(__file__).resolve().parent
CATALOG_PATH = BASE_DIR / "device_catalog.json"


def _load_catalog() -> Dict[str, Any]:
    if not CATALOG_PATH.exists():
        return {}
    with open(CATALOG_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


CATALOG = _load_catalog()


def _extract_json_object(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
        return {}
    except Exception:
        pass

    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def get_baseline_value(category: str, model_name: Optional[str] = None) -> Dict[str, int]:
    category_data = CATALOG.get(category, {})
    default_range = category_data.get("default", {"min": 1200, "max": 6000})

    if not model_name:
        return default_range

    normalized_model = model_name.strip().lower()
    for known_model, value_range in category_data.get("models", {}).items():
        if known_model in normalized_model or normalized_model in known_model:
            return value_range

    return default_range


def get_fallback_questions(category: str) -> List[Dict[str, str]]:
    if category == "Mobile":
        return [
            {"key": "brand", "question": "What is the mobile brand?", "type": "text"},
            {"key": "model", "question": "What is the phone model?", "type": "text"},
            {"key": "ram", "question": "What is RAM (GB)?", "type": "text"},
            {"key": "storage", "question": "What is storage (GB)?", "type": "text"},
            {"key": "years_used", "question": "How many years used?", "type": "number"},
            {"key": "condition", "question": "Overall condition (good/fair/poor)?", "type": "text"},
        ]

    return [
        {"key": "brand", "question": "What is the brand?", "type": "text"},
        {"key": "model", "question": "What is the model?", "type": "text"},
        {"key": "years_used", "question": "How many years used?", "type": "number"},
        {"key": "condition", "question": "Overall condition (good/fair/poor)?", "type": "text"},
    ]


async def generate_questions_with_llm(category: str, top_predictions: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    api_key = os.getenv("GROQ_API_KEY", "")
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")

    if not api_key:
        return get_fallback_questions(category)

    prompt = (
        "Generate concise valuation clarification questions as JSON array. "
        "Each item must have key, question, type. "
        "Focus on used electronics resale. "
        f"Primary category: {category}. "
        f"Top predictions: {top_predictions}. "
        "Return only JSON array with 4-7 questions."
    )

    try:
        url = f"{base_url}/chat/completions"
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": "You output strict JSON only."},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        req = urllib_request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib_request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        content = data["choices"][0]["message"]["content"].strip()
        parsed = json.loads(content)
        if isinstance(parsed, list) and parsed:
            return parsed
        return get_fallback_questions(category)
    except Exception:
        return get_fallback_questions(category)


def compute_clarification_multiplier(clarifications: Dict[str, Any]) -> float:
    multiplier = 1.0

    years_used = 0
    try:
        years_used = float(clarifications.get("years_used", 0) or 0)
    except Exception:
        years_used = 0
    multiplier *= max(0.5, 1.0 - (0.08 * years_used))

    condition = str(clarifications.get("condition", "")).strip().lower()
    if condition in {"excellent", "like new"}:
        multiplier *= 1.15
    elif condition in {"good"}:
        multiplier *= 1.0
    elif condition in {"fair"}:
        multiplier *= 0.85
    elif condition in {"poor", "damaged"}:
        multiplier *= 0.7

    battery_health = clarifications.get("battery_health")
    try:
        if battery_health is not None:
            battery_health_num = float(battery_health)
            if battery_health_num >= 85:
                multiplier *= 1.05
            elif battery_health_num <= 70:
                multiplier *= 0.9
    except Exception:
        pass

    ram = clarifications.get("ram")
    try:
        if ram is not None and float(ram) >= 8:
            multiplier *= 1.05
    except Exception:
        pass

    return max(0.4, min(1.4, multiplier))


async def generate_explanation_with_llm(payload: Dict[str, Any]) -> str:
    api_key = os.getenv("GROQ_API_KEY", "")
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")

    if not api_key:
        return "Valuation uses model confidence, condition, years of use, and live market multiplier from Yahoo-linked factors."

    prompt = (
        "Write a short, trust-building explanation (3 bullet points max) for e-waste valuation. "
        "Mention key factors and avoid marketing fluff. "
        f"Data: {payload}"
    )

    try:
        url = f"{base_url}/chat/completions"
        req = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": "You are a concise valuation assistant."},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        request_obj = urllib_request.Request(
            url,
            data=json.dumps(req).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib_request.urlopen(request_obj, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return "Valuation uses model confidence, condition, years of use, and live market multiplier from Yahoo-linked factors."


def _fallback_inferred_specs(category: str, clarifications: Dict[str, Any]) -> Dict[str, Any]:
    years_used = clarifications.get("years_used", "")
    model = str(clarifications.get("model", "") or "").lower()

    if category == "Mobile":
        if any(token in model for token in ["pro", "ultra", "max", "plus"]):
            return {
                "ram": "8",
                "storage": "256",
                "battery_health": "82",
                "condition": "good",
                "note": "Fallback inference from premium model name pattern.",
            }
        return {
            "ram": "6",
            "storage": "128",
            "battery_health": "78",
            "condition": "good",
            "note": "Fallback inference from category baseline.",
        }

    if category in {"Laptop", "Keyboard", "Mouse", "PCB", "Printer", "Television", "Microwave", "Washing Machine", "Player"}:
        return {
            "condition": "good" if str(years_used).strip() in {"", "0", "1", "2"} else "fair",
            "note": "Fallback inference from category and age.",
        }

    return {
        "condition": "fair",
        "note": "Fallback inference due to limited inputs.",
    }


async def infer_specs_with_llm(
    category: str,
    top_predictions: List[Dict[str, Any]],
    clarifications: Dict[str, Any],
) -> Dict[str, Any]:
    api_key = os.getenv("GROQ_API_KEY", "")
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")

    if not api_key:
        return _fallback_inferred_specs(category, clarifications)

    prompt = (
        "Infer likely missing hardware details for resale valuation from minimal user input. "
        "Return JSON object only with keys: ram, storage, battery_health, condition, confidence_note. "
        "Keep values short plain strings. Do not add extra keys. "
        f"Category: {category}. "
        f"Top predictions: {top_predictions}. "
        f"User provided: {clarifications}. "
        "If uncertain, provide conservative values and mention uncertainty in confidence_note."
    )

    try:
        url = f"{base_url}/chat/completions"
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": "You output strict JSON object only."},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        req = urllib_request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib_request.urlopen(req, timeout=18) as response:
            data = json.loads(response.read().decode("utf-8"))

        content = data["choices"][0]["message"]["content"]
        inferred = _extract_json_object(content)
        if not inferred:
            return _fallback_inferred_specs(category, clarifications)

        cleaned = {
            "ram": str(inferred.get("ram", "")).strip(),
            "storage": str(inferred.get("storage", "")).strip(),
            "battery_health": str(inferred.get("battery_health", "")).strip(),
            "condition": str(inferred.get("condition", "")).strip().lower(),
            "confidence_note": str(inferred.get("confidence_note", "")).strip(),
        }
        if not cleaned["condition"]:
            cleaned["condition"] = "fair"
        return cleaned
    except Exception:
        return _fallback_inferred_specs(category, clarifications)
