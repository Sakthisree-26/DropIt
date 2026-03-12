from fastapi import FastAPI, Request, Query, HTTPException, UploadFile, File, Body, Form
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
import math
import time
import io
import os
import json
from datetime import datetime, timezone
import httpx
from PIL import Image, ImageStat, ImageFilter
from pathlib import Path
from dotenv import load_dotenv
from database import get_db
from MLService import classifier
from LogisticsService import optimize_route
from uuid import UUID
from valuation_service import (
    generate_questions_with_llm,
    get_baseline_value,
    compute_clarification_multiplier,
    generate_explanation_with_llm,
    infer_specs_with_llm,
)

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

app = FastAPI(title="E-Waste Platform API", description="NEO-BRUTALISM ENABLED.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LocationInput(BaseModel):
    lat: float
    lon: float

class OptimizeRouteRequest(BaseModel):
    locations: List[LocationInput] = Field(..., min_items=2, max_items=15, description="UP TO 15 LOCATIONS FOR THE TSP ROUTE")

class BookingRequest(BaseModel):
    user_id: str
    center_id: str
    items: dict

class ClarificationAnswers(BaseModel):
    brand: Optional[str] = None
    model: Optional[str] = None
    ram: Optional[str] = None
    storage: Optional[str] = None
    years_used: Optional[str] = None
    condition: Optional[str] = None
    battery_health: Optional[str] = None

class PickupLocation(BaseModel):
    lat: float
    lon: float
    area: Optional[str] = None

class PickupItem(BaseModel):
    id: str
    area: str
    lat: float
    lon: float
    category: str
    estimated_value: str
    status: str = "PENDING"

MARKET_CACHE = {"ts": 0.0, "data": None}

def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c

async def fetch_geoapify_centers(lat: float, lon: float, radius: float):
    api_key = os.getenv("GEOAPIFY_API_KEY", "")
    if not api_key:
        raise ValueError("GEOAPIFY_API_KEY missing")

    url = (
        "https://api.geoapify.com/v2/places"
        f"?categories=service.recycling"
        f"&filter=circle:{lon},{lat},{int(radius)}"
        f"&bias=proximity:{lon},{lat}"
        "&limit=20"
        f"&apiKey={api_key}"
    )

    features = []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
            features = payload.get("features", [])
    except Exception:
        features = []
    centers = []
    for feature in features:
        props = feature.get("properties", {})
        center_lat = props.get("lat")
        center_lon = props.get("lon")
        if center_lat is None or center_lon is None:
            continue

        name = props.get("name") or props.get("address_line1") or "RECYCLING CENTER"
        address = props.get("formatted") or props.get("address_line2") or "ADDRESS NOT AVAILABLE"
        centers.append({
            "id": str(props.get("place_id") or props.get("datasource", {}).get("raw", {}).get("osm_id") or name),
            "name": name,
            "address": address,
            "distance": distance_m(lat, lon, float(center_lat), float(center_lon)),
            "lat": float(center_lat),
            "lon": float(center_lon),
        })

    centers.sort(key=lambda x: x["distance"])

    if centers:
        return centers

    # If category lookup is sparse, do text-based live search around current coordinates
    search_terms = ["e-waste recycling center", "electronics recycling", "recycling center", "scrap dealer"]
    seen = set()

    async with httpx.AsyncClient(timeout=10.0) as client:
        for term in search_terms:
            search_url = (
                "https://api.geoapify.com/v1/geocode/search"
                f"?text={term}"
                f"&filter=circle:{lon},{lat},{int(radius)}"
                f"&bias=proximity:{lon},{lat}"
                "&limit=10"
                f"&apiKey={api_key}"
            )
            try:
                response = await client.get(search_url)
                response.raise_for_status()
                search_payload = response.json()
                for feature in search_payload.get("features", []):
                    props = feature.get("properties", {})
                    center_lat = props.get("lat")
                    center_lon = props.get("lon")
                    if center_lat is None or center_lon is None:
                        continue

                    name = props.get("name") or props.get("address_line1") or "RECYCLING CENTER"
                    address = props.get("formatted") or props.get("address_line2") or "ADDRESS NOT AVAILABLE"
                    searchable = f"{name} {address}".lower()
                    keywords = ["recycl", "e-waste", "ewaste", "scrap", "electronic", "metal"]
                    if not any(keyword in searchable for keyword in keywords):
                        continue
                    key = f"{name}-{center_lat}-{center_lon}"
                    if key in seen:
                        continue
                    seen.add(key)

                    centers.append({
                        "id": str(props.get("place_id") or key),
                        "name": name,
                        "address": address,
                        "distance": distance_m(lat, lon, float(center_lat), float(center_lon)),
                        "lat": float(center_lat),
                        "lon": float(center_lon),
                    })
            except Exception:
                continue

    centers.sort(key=lambda x: x["distance"])
    return centers

def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))

async def fetch_yahoo_last_close(symbol: str) -> Optional[float]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1d"
    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
        result = payload.get("chart", {}).get("result", [])
        if not result:
            return None
        closes = result[0].get("indicators", {}).get("quote", [{}])[0].get("close", [])
        closes = [value for value in closes if value is not None]
        if not closes:
            return None
        return float(closes[-1])

async def get_market_factors():
    now = time.time()
    if MARKET_CACHE["data"] and (now - MARKET_CACHE["ts"]) < 300:
        return MARKET_CACHE["data"]

    usd_inr = 83.0
    copper_usd_lb = 4.1
    crude_usd_barrel = 76.0
    source = "fallback"

    try:
        usd_val = await fetch_yahoo_last_close("USDINR=X")
        copper_val = await fetch_yahoo_last_close("HG=F")
        crude_val = await fetch_yahoo_last_close("CL=F")

        if usd_val:
            usd_inr = usd_val
        if copper_val:
            copper_usd_lb = copper_val
        if crude_val:
            crude_usd_barrel = crude_val
        source = "yahoo_finance"
    except Exception:
        source = "fallback"

    fuel_price_inr_l = (crude_usd_barrel * usd_inr / 159.0) * 1.32
    market_multiplier = clamp(copper_usd_lb / 4.1, 0.85, 1.25)

    data = {
        "USD_INR": round(usd_inr, 4),
        "COPPER_USD_LB": round(copper_usd_lb, 4),
        "CRUDE_USD_BARREL": round(crude_usd_barrel, 4),
        "FUEL_PRICE_INR_L": round(fuel_price_inr_l, 2),
        "MARKET_MULTIPLIER": round(market_multiplier, 4),
        "SOURCE": source,
        "UPDATED_AT": datetime.now(timezone.utc).isoformat(),
    }

    MARKET_CACHE["ts"] = now
    MARKET_CACHE["data"] = data
    return data

def analyze_defects(image_bytes: bytes, classification: str):
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        gray = image.convert("L")
        stat = ImageStat.Stat(gray)
        histogram = gray.histogram()

        total_pixels = max(1, gray.size[0] * gray.size[1])
        dark_ratio = sum(histogram[:35]) / total_pixels
        contrast = stat.stddev[0]
        edge_map = gray.filter(ImageFilter.FIND_EDGES)
        edge_strength = ImageStat.Stat(edge_map).mean[0] / 255.0

        logs = []
        multiplier = 1.0

        if classification in {"Mobile", "Television", "Player"} and edge_strength > 0.20:
            reduction = 0.65
            screen_weight = 0.45
            multiplier *= (1.0 - reduction * screen_weight)
            logs.append(f"Detected: Display Crack. Applying {int(reduction * 100)}% reduction to Screen component.")

        if dark_ratio > 0.38:
            reduction = 0.30
            board_weight = 0.35
            multiplier *= (1.0 - reduction * board_weight)
            logs.append(f"Detected: Heavy dark patches. Applying {int(reduction * 100)}% reduction to Logic Board component.")

        if contrast < 26:
            reduction = 0.10
            multiplier *= (1.0 - reduction)
            logs.append(f"Detected: Low visual clarity. Applying {int(reduction * 100)}% confidence safety reduction.")

        if not logs:
            logs.append("Detected: No major visual defects. Applying 0% component reduction.")

        return {
            "defect_multiplier": round(clamp(multiplier, 0.35, 1.0), 4),
            "defect_log": logs,
            "metrics": {
                "edge_strength": round(edge_strength, 4),
                "dark_ratio": round(dark_ratio, 4),
                "contrast": round(contrast, 2),
            }
        }
    except Exception:
        return {
            "defect_multiplier": 0.95,
            "defect_log": ["Detected: Visual scan issue. Applying 5% uncertainty reduction."],
            "metrics": {}
        }

def load_demo_pickups():
    demo_file = Path(__file__).resolve().parent / "demo_bookings.json"
    if not demo_file.exists():
        return []

    try:
        with open(demo_file, "r", encoding="utf-8") as file:
            data = json.load(file)

        pickups = []
        for row in data:
            location = row.get("location", {})
            items = row.get("items", {})
            pickups.append({
                "id": row.get("id"),
                "area": location.get("area", "Unknown"),
                "lat": location.get("lat"),
                "lon": location.get("lon"),
                "category": items.get("category", "Unknown"),
                "estimated_value": row.get("estimated_value", "₹0"),
                "status": row.get("status", "PENDING"),
            })
        return [p for p in pickups if p.get("lat") is not None and p.get("lon") is not None]
    except Exception:
        return []

def route_distance_km(points: List[dict]) -> float:
    if len(points) < 2:
        return 0.0
    total = 0.0
    for idx in range(len(points) - 1):
        total += distance_m(points[idx]["lat"], points[idx]["lon"], points[idx + 1]["lat"], points[idx + 1]["lon"]) / 1000
    return round(total, 3)

def nearest_neighbor_route(points: List[dict]) -> List[dict]:
    if len(points) <= 2:
        return points

    remaining = points[1:]
    route = [points[0]]

    while remaining:
        current = route[-1]
        nearest_index = min(
            range(len(remaining)),
            key=lambda idx: distance_m(current["lat"], current["lon"], remaining[idx]["lat"], remaining[idx]["lon"])
        )
        route.append(remaining.pop(nearest_index))

    return route

def neo_brutalist_error(status_code: int, message: str, details: str = "NO FURTHER DETAILS."):
    return JSONResponse(
        status_code=status_code,
        content={
            "ERROR_CODE": status_code,
            "MESSAGE": f"💥 {message.upper()} 💥",
            "DEAL_WITH_IT": "YES",
            "DETAILS": details
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return neo_brutalist_error(
        422,
        "YOU MESSED UP THE REQUEST DATA! FIX IT RIGHT NOW!",
        str(exc.errors())
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return neo_brutalist_error(
        exc.status_code,
        str(exc.detail).upper(),
        "HTTP EXCEPTION DETECTED."
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return neo_brutalist_error(
        500,
        "SERVER BLEW UP! OUR BAD, OR MAYBE YOURS.",
        str(exc)
    )

@app.get("/")
def read_root():
    return {"STATUS": "SYSTEM ONLINE. READY TO RECYCLE SOME E-WASTE."}

@app.get("/ml/status")
def ml_status():
    return {
        "MODEL_MODE": classifier.mode,
        "IS_MOCK": classifier.is_mock,
        "NOTE": classifier.status_note,
        "MESSAGE": "MODEL READY" if not classifier.is_mock else "MODEL RUNNING IN LIMITED MODE"
    }

@app.get("/market-factors")
async def market_factors():
    factors = await get_market_factors()
    return {
        "DATA": factors,
        "MESSAGE": "LIVE MARKET FACTORS READY"
    }

@app.get("/location/search")
async def search_location(query: str = Query(..., min_length=3, description="City or pincode")):
    api_key = os.getenv("GEOAPIFY_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=400, detail="GEOAPIFY API KEY MISSING")

    url = (
        "https://api.geoapify.com/v1/geocode/search"
        f"?text={query}"
        "&limit=1"
        f"&apiKey={api_key}"
    )

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()

    features = payload.get("features", [])
    if not features:
        raise HTTPException(status_code=404, detail="LOCATION NOT FOUND")

    props = features[0].get("properties", {})
    return {
        "DATA": {
            "lat": props.get("lat"),
            "lon": props.get("lon"),
            "label": props.get("formatted", query),
        },
        "MESSAGE": "LOCATION FOUND"
    }

@app.get("/pickups/today")
def get_pickups_today():
    demo_pickups = load_demo_pickups()
    return {
        "DATA": demo_pickups,
        "MESSAGE": "TODAY'S SCHEDULED PICKUPS",
        "SOURCE": "demo_schedule"
    }

@app.post("/route/compare")
async def compare_route(request: OptimizeRouteRequest):
    loc_dicts = [{"lat": loc.lat, "lon": loc.lon} for loc in request.locations]
    optimized = await optimize_route(loc_dicts)
    baseline_distance = route_distance_km(loc_dicts)
    optimized_distance = route_distance_km(optimized) if optimized else baseline_distance

    if not optimized or optimized_distance >= baseline_distance:
        heuristic = nearest_neighbor_route(loc_dicts)
        heuristic_distance = route_distance_km(heuristic)
        if heuristic_distance < optimized_distance:
            optimized = heuristic
            optimized_distance = heuristic_distance

    distance_saved = max(0.0, baseline_distance - optimized_distance)
    savings_pct = (distance_saved / baseline_distance * 100) if baseline_distance > 0 else 0

    return {
        "BASELINE_ROUTE": loc_dicts,
        "OPTIMIZED_ROUTE": optimized,
        "BASELINE_DISTANCE_KM": baseline_distance,
        "OPTIMIZED_DISTANCE_KM": optimized_distance,
        "DISTANCE_SAVED_KM": round(distance_saved, 3),
        "SAVINGS_PERCENT": round(savings_pct, 2),
        "MESSAGE": "ROUTE COMPARISON READY"
    }

@app.post("/estimate-questions")
async def estimate_questions(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="INVALID FILE TYPE. WE ONLY ACCEPT IMAGES.")

    image_bytes = await file.read()
    prediction_data = classifier.predict(image_bytes)
    category = prediction_data.get("label", "Mobile")
    top_predictions = prediction_data.get("top_predictions", [])
    questions = await generate_questions_with_llm(category, top_predictions)

    return {
        "CLASSIFICATION": category,
        "TOP_PREDICTIONS": top_predictions,
        "CONFIDENCE": prediction_data.get("confidence", 0),
        "QUESTIONS": questions,
        "MESSAGE": "PLEASE ANSWER A FEW QUESTIONS FOR A TRUSTED VALUATION"
    }

@app.get("/centers/nearby")
async def get_nearby_centers(
    lat: float = Query(..., description="Latitude of user"),
    lon: float = Query(..., description="Longitude of user"),
    radius: float = Query(10000, description="Search radius in meters")
):
    # 1) Try DB (your own verified center records)
    try:
        supabase = get_db()
        response = supabase.rpc(
            "get_nearby_centers",
            {"user_lat": lat, "user_lon": lon, "max_distance_meters": radius}
        ).execute()

        centers = response.data or []
        normalized = []
        for center in centers:
            normalized.append({
                "id": center.get("id"),
                "name": center.get("name"),
                "address": center.get("address"),
                "distance": center.get("distance", 0),
                "lat": center.get("lat"),
                "lon": center.get("lon"),
            })

        if normalized:
            return {
                "DATA": normalized,
                "MESSAGE": "CENTERS FOUND FROM DATABASE.",
                "SOURCE": "database"
            }
    except Exception:
        pass

    # 2) Try real public places API around current location
    try:
        live_centers = await fetch_geoapify_centers(lat, lon, radius)
        if live_centers:
            return {
                "DATA": live_centers,
                "MESSAGE": "LIVE NEARBY CENTERS FETCHED VIA GEOAPIFY.",
                "SOURCE": "geoapify_live"
            }
    except Exception:
        pass

    # 3) Last-resort fallback around current location
    try:
        fallback = [
            {"id": "demo-1", "name": "GREEN CYCLE HUB", "address": "PRIMARY COLLECTION POINT", "lat": lat + 0.008, "lon": lon + 0.006},
            {"id": "demo-2", "name": "ECO SORT CENTER", "address": "AUTHORIZED E-WASTE UNIT", "lat": lat - 0.006, "lon": lon + 0.004},
            {"id": "demo-3", "name": "CITY RECOVERY POINT", "address": "MUNICIPAL DROP-OFF", "lat": lat + 0.004, "lon": lon - 0.007},
        ]

        centers_with_distance = []
        for center in fallback:
            center_distance = distance_m(lat, lon, center["lat"], center["lon"])
            if center_distance <= radius:
                centers_with_distance.append({
                    **center,
                    "distance": center_distance,
                })

        return {
            "DATA": centers_with_distance,
            "MESSAGE": "USING FALLBACK CENTERS. ENABLE DB OR GEOAPIFY FOR FULL LIVE RESULTS.",
            "SOURCE": "fallback"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"FAILED TO FETCH NEARBY CENTERS: {str(e)}")

@app.post("/estimate-price")
async def estimate_price(
    file: UploadFile = File(...),
    clarifications: Optional[str] = Form(None)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="INVALID FILE TYPE. WE ONLY ACCEPT IMAGES.")
    
    try:
        image_bytes = await file.read()
        
        clarification_data = {}
        if clarifications:
            try:
                clarification_data = json.loads(clarifications)
            except Exception:
                clarification_data = {}

        # Call the ML Service pipeline
        prediction_data = classifier.predict(image_bytes)
        prediction = prediction_data["label"]
        confidence = prediction_data.get("confidence", 0.0)
        top_predictions = prediction_data.get("top_predictions", [])
        decision_reason = prediction_data.get("decision_reason", "")
        
        # Smart override: Use brand/model to correct wrong predictions
        brand = str(clarification_data.get("brand", "") or "").lower()
        model = str(clarification_data.get("model", "") or "").lower()
        
        # Mobile/Phone brands
        if any(brand_name in brand for brand_name in ["samsung", "apple", "iphone", "xiaomi", "oppo", "vivo", "oneplus", "motorola", "nokia", "google", "pixel"]):
            if "galaxy" in model or "iphone" in model or "pixel" in model or "redmi" in model:
                prediction = "Mobile"
                confidence = max(0.95, confidence)
                decision_reason = f"Override: Brand '{brand}' + model '{model}' indicates Mobile device"
                
        # Laptop brands
        elif any(brand_name in brand for brand_name in ["dell", "hp", "lenovo", "asus", "acer", "apple", "macbook", "thinkpad"]):
            if "laptop" in model or "macbook" in model or "thinkpad" in model or "inspiron" in model:
                prediction = "Laptop"
                confidence = max(0.95, confidence)
                decision_reason = f"Override: Brand '{brand}' + model '{model}' indicates Laptop"
                
        # TV brands  
        elif any(brand_name in brand for brand_name in ["sony", "lg", "samsung", "panasonic", "tcl", "hisense"]):
            if "tv" in model or "oled" in model or "qled" in model or "smart" in model:
                prediction = "Television"
                confidence = max(0.95, confidence)
                decision_reason = f"Override: Brand '{brand}' + model '{model}' indicates TV"
        defect_data = analyze_defects(image_bytes, prediction)
        market_data = await get_market_factors()
        
        model_text = str(clarification_data.get("model", "") or "")
        inferred_specs = await infer_specs_with_llm(prediction, top_predictions, clarification_data)
        merged_clarifications = {
            **clarification_data,
            **{k: v for k, v in inferred_specs.items() if v not in [None, ""]}
        }
        baseline = get_baseline_value(prediction, model_text)
        band = (baseline.get("min", 1200), baseline.get("max", 6000))
        midpoint = (band[0] + band[1]) / 2

        confidence_multiplier = clamp(0.75 + confidence * 0.45, 0.75, 1.2)
        market_multiplier = market_data.get("MARKET_MULTIPLIER", 1.0)
        defect_multiplier = defect_data.get("defect_multiplier", 1.0)
        clarification_multiplier = compute_clarification_multiplier(merged_clarifications)

        ai_multiplier = clamp(confidence_multiplier * market_multiplier * defect_multiplier * clarification_multiplier, 0.35, 1.35)
        adjusted_value = int(max(50, midpoint * ai_multiplier))
        estimated_price = f"₹{adjusted_value:,}"
        confidence_pct = int(confidence * 100)
        rationale = [
            f"Category detected: {prediction}",
            f"Model confidence: {confidence_pct}%",
            f"Base category benchmark: ₹{band[0]:,} to ₹{band[1]:,}",
            f"Market feed: {market_data.get('SOURCE', 'fallback')} (USDINR {market_data.get('USD_INR')}, Copper {market_data.get('COPPER_USD_LB')})",
            "Final single estimate uses confidence, defect scan, inferred specs, and live market factor",
        ]
        if inferred_specs:
            rationale.append(f"AI inferred specs: {inferred_specs}")
        if decision_reason:
            rationale.append(f"Model decision: {decision_reason}")
        if confidence < 0.40:
            rationale.append("Low confidence: please upload a clearer image for better accuracy")

        llm_explanation = await generate_explanation_with_llm({
            "classification": prediction,
            "confidence": confidence,
            "clarifications": merged_clarifications,
            "midpoint": midpoint,
            "ai_multiplier": ai_multiplier,
            "adjusted_value": adjusted_value,
            "estimated_value": estimated_price,
            "defect_log": defect_data.get("defect_log", []),
            "market_source": market_data.get("SOURCE", "fallback"),
        })
        
        return {
            "CLASSIFICATION": prediction,
            "ESTIMATED_VALUE": estimated_price,
            "CONFIDENCE": confidence,
            "TOP_PREDICTIONS": top_predictions,
            "PRICE_RATIONALE": rationale,
            "DECISION_REASON": decision_reason,
            "ORIGINAL_VALUE": int(midpoint),
            "AI_MULTIPLIER": round(ai_multiplier, 4),
            "ADJUSTED_VALUE": adjusted_value,
            "CONFIDENCE_MULTIPLIER": round(confidence_multiplier, 4),
            "MARKET_MULTIPLIER": round(market_multiplier, 4),
            "DEFECT_MULTIPLIER": round(defect_multiplier, 4),
            "CLARIFICATION_MULTIPLIER": round(clarification_multiplier, 4),
            "DEFECT_LOG": defect_data.get("defect_log", []),
            "CLARIFICATIONS": clarification_data,
            "INFERRED_SPECS": inferred_specs,
            "MERGED_DEVICE_DETAILS": merged_clarifications,
            "LLM_EXPLANATION": llm_explanation,
            "MARKET_SOURCE": market_data.get("SOURCE", "fallback"),
            "MODEL_MODE": prediction_data.get("mode", "unknown"),
            "MESSAGE": f"IDENTIFIED AS {prediction.upper()} WITH {int(confidence * 100)}% CONFIDENCE.",
            "MOCK_MODE": prediction_data.get("is_mock", classifier.is_mock)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI BRAIN FART: {str(e)}")

@app.post("/optimize-route")
async def handle_optimize_route(request: OptimizeRouteRequest):
    try:
        # Convert Pydantic models to list of dicts
        loc_dicts = [{"lat": loc.lat, "lon": loc.lon} for loc in request.locations]
        
        # Call LogisticsService to get optimized route (TSP)
        route = await optimize_route(loc_dicts)
        
        if not route:
            raise HTTPException(status_code=400, detail="COULD NOT OPTIMIZE ROUTE. GEOAPIFY MIGHT BE ANGRY.")
            
        return {
            "DATA": route,
            "MESSAGE": "ROUTE OPTIMIZED. TIME TO DRIVE."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LOGISTICS FAILED: {str(e)}")

@app.post("/bookings")
def create_booking(request: BookingRequest):
    try:
        booking_id = str(uuid.uuid4())
        supabase = get_db()

        try:
            user_uuid = str(UUID(request.user_id))
        except Exception:
            user_uuid = "00000000-0000-0000-0000-000000000001"

        payload = {
            "id": booking_id,
            "user_id": user_uuid,
            "center_id": request.center_id,
            "items": request.items,
            "status": "CONFIRMED",
        }

        supabase.table("bookings").insert(payload).execute()
        
        return {
            "BOOKING_ID": booking_id,
            "QR_DATA": f"EWASTE-BOOKING-{booking_id}",
            "MESSAGE": "BOOKING CONFIRMED. QR CODE GENERATED.",
            "LIVE_MODE": True
        }
    except Exception as e:
        # Controlled fallback when DB is not configured
        booking_id = str(uuid.uuid4())
        return {
            "BOOKING_ID": booking_id,
            "QR_DATA": f"EWASTE-BOOKING-{booking_id}",
            "MESSAGE": f"BOOKING CREATED IN DEMO MODE: {str(e)}",
            "LIVE_MODE": False
        }

@app.post("/bookings/{booking_id}/scan")
def scan_booking(booking_id: str):
    try:
        supabase = get_db()
        supabase.table("bookings").update({"status": "COMPLETED"}).eq("id", booking_id).execute()
        return {
            "BOOKING_ID": booking_id,
            "STATUS": "COMPLETED",
            "ITEMS_ASSESSED": True,
            "MESSAGE": "QR SCANNED. ITEM RECEIVED.",
            "LIVE_MODE": True
        }
    except Exception as e:
        return {
            "BOOKING_ID": booking_id,
            "STATUS": "COMPLETED",
            "ITEMS_ASSESSED": True,
            "MESSAGE": f"DEMO SCAN MODE: {str(e)}",
            "LIVE_MODE": False
        }

