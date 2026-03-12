"""Full integration test - runs against live server on port 8001"""
import urllib.request, urllib.parse, urllib.error
import json, sys

BASE = "http://localhost:8001"
PASS = []; FAIL = []

def ok(name): PASS.append(name); print(f"  \u2705  {name}")
def fail(name, reason): FAIL.append(name); print(f"  \u274c  {name}: {reason}")

def get(path):
    with urllib.request.urlopen(f"{BASE}{path}", timeout=15) as r:
        return r.status, json.loads(r.read())

def post_json(path, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(f"{BASE}{path}", data=body,
          headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, json.loads(r.read())

def post_multipart(path, fields, file_bytes, file_field="file", filename="test.jpg"):
    boundary = "TestBoundary99887766"
    body = b""
    for k, v in fields.items():
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
            f"{v}\r\n"
        ).encode()
    body += (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode()
    body += file_bytes + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE}{path}", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read())

# Minimal valid 1x1 JPEG
TINY_JPEG = bytes([
    0xFF,0xD8,0xFF,0xE0,0x00,0x10,0x4A,0x46,0x49,0x46,0x00,0x01,0x01,0x00,0x00,0x01,
    0x00,0x01,0x00,0x00,0xFF,0xDB,0x00,0x43,0x00,0x08,0x06,0x06,0x07,0x06,0x05,0x08,
    0x07,0x07,0x07,0x09,0x09,0x08,0x0A,0x0C,0x14,0x0D,0x0C,0x0B,0x0B,0x0C,0x19,0x12,
    0x13,0x0F,0x14,0x1D,0x1A,0x1F,0x1E,0x1D,0x1A,0x1C,0x1C,0x20,0x24,0x2E,0x27,0x20,
    0x22,0x2C,0x23,0x1C,0x1C,0x28,0x37,0x29,0x2C,0x30,0x31,0x34,0x34,0x34,0x1F,0x27,
    0x39,0x3D,0x38,0x32,0x3C,0x2E,0x33,0x34,0x32,0xFF,0xC0,0x00,0x0B,0x08,0x00,0x01,
    0x00,0x01,0x01,0x01,0x11,0x00,0xFF,0xC4,0x00,0x1F,0x00,0x00,0x01,0x05,0x01,0x01,
    0x01,0x01,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x02,0x03,0x04,
    0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0xFF,0xC4,0x00,0xB5,0x10,0x00,0x02,0x01,0x03,
    0x03,0x02,0x04,0x03,0x05,0x05,0x04,0x04,0x00,0x00,0x01,0x7D,0x01,0x02,0x03,0x00,
    0x04,0x11,0x05,0x12,0x21,0x31,0x41,0x06,0x13,0x51,0x61,0x07,0x22,0x71,0x14,0x32,
    0x81,0x91,0xA1,0x08,0x23,0x42,0xB1,0xC1,0x15,0x52,0xD1,0xF0,0x24,0x33,0x62,0x72,
    0x82,0x09,0x0A,0x16,0x17,0x18,0x19,0x1A,0x25,0x26,0x27,0x28,0x29,0x2A,0x34,0x35,
    0x36,0x37,0x38,0x39,0x3A,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4A,0x53,0x54,0x55,
    0x56,0x57,0x58,0x59,0x5A,0x63,0x64,0x65,0x66,0x67,0x68,0x69,0x6A,0x73,0x74,0x75,
    0x76,0x77,0x78,0x79,0x7A,0x83,0x84,0x85,0x86,0x87,0x88,0x89,0x8A,0x92,0x93,0x94,
    0x95,0x96,0x97,0x98,0x99,0x9A,0xA2,0xA3,0xA4,0xA5,0xA6,0xA7,0xA8,0xA9,0xAA,0xB2,
    0xB3,0xB4,0xB5,0xB6,0xB7,0xB8,0xB9,0xBA,0xC2,0xC3,0xC4,0xC5,0xC6,0xC7,0xC8,0xC9,
    0xCA,0xD2,0xD3,0xD4,0xD5,0xD6,0xD7,0xD8,0xD9,0xDA,0xE1,0xE2,0xE3,0xE4,0xE5,0xE6,
    0xE7,0xE8,0xE9,0xEA,0xF1,0xF2,0xF3,0xF4,0xF5,0xF6,0xF7,0xF8,0xF9,0xFA,0xFF,0xDA,
    0x00,0x08,0x01,0x01,0x00,0x00,0x3F,0x00,0xFB,0xDB,0xFF,0xD9
])

print("\n=== E-Waste Platform Full Integration Test ===\n")

# 1. Health
print("[1] Health check")
try:
    s, d = get("/")
    if s == 200 and "STATUS" in d: ok("GET /")
    else: fail("GET /", f"status={s}")
except Exception as e: fail("GET /", str(e))

# 2. ML Status
print("[2] ML status")
try:
    s, d = get("/ml/status")
    if s == 200: ok(f"GET /ml/status  mode={d.get('MODE', d.get('mode','?'))}")
    else: fail("GET /ml/status", f"status={s}")
except Exception as e: fail("GET /ml/status", str(e))

# 3. Market factors
print("[3] Market factors")
try:
    s, d = get("/market-factors")
    inner = d.get("DATA", {})
    if s == 200 and "USD_INR" in inner:
        ok(f"GET /market-factors  USDINR={inner['USD_INR']}  src={inner.get('SOURCE','?')}")
    else: fail("GET /market-factors", str(d)[:120])
except Exception as e: fail("GET /market-factors", str(e))

# 4. Estimate questions
print("[4] Estimate questions  (image -> ML -> Groq questions)")
try:
    s, d = post_multipart("/estimate-questions", {}, TINY_JPEG, file_field="file")
    qs = d.get("QUESTIONS", [])
    cat = d.get("CLASSIFICATION", "?")
    if s == 200 and len(qs) >= 3:
        ok(f"POST /estimate-questions  {cat}  {len(qs)} questions")
    else: fail("POST /estimate-questions", f"status={s}  qs={len(qs)}  keys={list(d.keys())}")
except Exception as e: fail("POST /estimate-questions", str(e))

# 5. Estimate price  (brand/model/years -> single ₹ value)
print("[5] Estimate price  (brand+model+years -> single rupee value)")
try:
    clr = json.dumps({"brand": "Apple", "model": "iPhone 12", "years_used": "2", "condition": "good"})
    s, d = post_multipart("/estimate-price", {"clarifications": clr}, TINY_JPEG, file_field="file")
    price = (d.get("ESTIMATED_PRICE") or d.get("estimated_price")
             or d.get("ESTIMATED_VALUE") or d.get("ADJUSTED_VALUE"))
    cat   = d.get("CATEGORY") or d.get("category") or d.get("CLASSIFICATION")
    inf   = d.get("INFERRED_SPECS") or d.get("inferred_specs") or {}
    if s == 200 and price:
        ok(f"POST /estimate-price  {price}  ({cat})  inferred={list(inf.keys()) if inf else 'none'}")
    else: fail("POST /estimate-price", f"status={s}  keys={list(d.keys())}")
except Exception as e: fail("POST /estimate-price", str(e))

# 6. Nearby centers
print("[6] Nearby centers")
try:
    s, d = get("/centers/nearby?lat=13.0827&lon=80.2707&radius=15000")
    centers = d.get("centers", d.get("CENTERS", []))
    src = d.get("source", d.get("SOURCE", "?"))
    if s == 200 and isinstance(centers, list):
        ok(f"GET /centers/nearby  {len(centers)} centers  src={src}")
    else: fail("GET /centers/nearby", f"status={s}  keys={list(d.keys())}")
except Exception as e: fail("GET /centers/nearby", str(e))

# 7. Location search
print("[7] Location search")
try:
    s, d = get("/location/search?query=Chennai")
    if s == 200:
        ok(f"GET /location/search  lat={d.get('DATA',{}).get('lat','?')}")
    else: fail("GET /location/search", f"status={s}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    if e.code == 400 and "GEOAPIFY" in body.upper():
        ok("GET /location/search  (GEOAPIFY_API_KEY not set — acceptable in local dev)")
    else: fail("GET /location/search", f"HTTP {e.code}: {body[:120]}")
except Exception as e: fail("GET /location/search", str(e))

# 8. Pickups today
print("[8] Pickups today")
try:
    s, d = get("/pickups/today")
    pickups = d.get("PICKUPS", d.get("pickups", []))
    if s == 200: ok(f"GET /pickups/today  {len(pickups)} pickups")
    else: fail("GET /pickups/today", f"status={s}")
except Exception as e: fail("GET /pickups/today", str(e))

# 9. Route compare
print("[9] Route compare  (before/after optimisation)")
try:
    locs = [
        {"lat": 13.0827, "lon": 80.2707},
        {"lat": 13.0600, "lon": 80.2500},
        {"lat": 13.0950, "lon": 80.2600},
        {"lat": 13.0700, "lon": 80.2900},
    ]
    s, d = post_json("/route/compare", {"locations": locs})
    saved = d.get("DISTANCE_SAVED_KM", "?")
    pct   = d.get("SAVINGS_PERCENT", "?")
    base  = d.get("BASELINE_DISTANCE_KM", "?")
    opt   = d.get("OPTIMIZED_DISTANCE_KM", "?")
    if s == 200:
        ok(f"POST /route/compare  baseline={base}km  optimized={opt}km  saved={saved}km ({pct}%)")
    else: fail("POST /route/compare", f"status={s}  keys={list(d.keys())}")
except Exception as e: fail("POST /route/compare", str(e))

# 10. Create booking
print("[10] Create booking")
booking_id = None
try:
    s, d = post_json("/bookings", {
        "user_id": "test_user_01",
        "center_id": "center_01",
        "items": {"Mobile": 1}
    })
    booking_id = d.get("BOOKING_ID")
    qr = d.get("QR_DATA", "")
    if s == 200 and booking_id:
        ok(f"POST /bookings  id={booking_id[:8]}...  QR={'set' if qr else 'missing'}")
    else: fail("POST /bookings", f"status={s}  keys={list(d.keys())}")
except Exception as e: fail("POST /bookings", str(e))

# 11. Scan booking
print("[11] Scan booking via QR")
if booking_id:
    try:
        s, d = post_json(f"/bookings/{booking_id}/scan", {})
        status_val = d.get("STATUS", "?")
        if s == 200 and status_val == "COMPLETED":
            ok(f"POST /bookings/{{id}}/scan  STATUS={status_val}")
        else: fail("POST /bookings/{id}/scan", f"status={s}  STATUS={status_val}")
    except Exception as e: fail("POST /bookings/{id}/scan", str(e))
else:
    fail("POST /bookings/{id}/scan", "skipped - no booking_id from step 10")

# Summary
total = len(PASS) + len(FAIL)
print(f"\n{'=' * 46}")
print(f"  RESULT : {len(PASS)} / {total} passed")
if FAIL:
    print(f"  FAILED : {', '.join(FAIL)}")
else:
    print("  ALL TESTS PASSED")
print(f"{'=' * 46}\n")
sys.exit(0 if not FAIL else 1)
