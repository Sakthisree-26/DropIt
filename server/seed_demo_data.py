#!/usr/bin/env python3
"""
Demo Data Seeder for Garbycle
Creates realistic Chennai-based pickup locations for demo presentation
"""

import uuid
import json
import sys

# Chennai coordinates (14 locations across the city)
CHENNAI_DEMO_BOOKINGS = [
    {"lat": 13.0827, "lon": 80.2707, "area": "T Nagar"},
    {"lat": 13.0524, "lon": 80.2506, "area": "Guindy"},
    {"lat": 13.0569, "lon": 80.2425, "area": "Adyar"},
    {"lat": 13.0475, "lon": 80.2824, "area": "Mylapore"},
    {"lat": 13.0358, "lon": 80.2453, "area": "Velachery"},
    {"lat": 13.0121, "lon": 80.2345, "area": "Palavakkam"},
    {"lat": 13.0878, "lon": 80.2785, "area": "Anna Nagar"},
    {"lat": 13.1067, "lon": 80.0969, "area": "Ambattur"},
    {"lat": 13.1185, "lon": 80.2874, "area": "Kilpauk"},
    {"lat": 13.0543, "lon": 80.1768, "area": "Porur"},
    {"lat": 13.0475, "lon": 80.2350, "area": "Kotturpuram"},
    {"lat": 13.0338, "lon": 80.2574, "area": "Thiruvanmiyur"},
    {"lat": 13.0199, "lon": 80.2571, "area": "Neelankarai"},
    {"lat": 13.1143, "lon": 80.2348, "area": "Vadapalani"},
]

# E-waste items for variety
E_WASTE_ITEMS = [
    {"category": "Mobile", "brand": "Samsung Galaxy S20", "condition": "Working", "estimate": "₹2,400"},
    {"category": "Laptop", "brand": "Dell Inspiron", "condition": "Broken Screen", "estimate": "₹3,200"},
    {"category": "PCB", "weight_kg": 2.5, "type": "Motherboard", "estimate": "₹1,800"},
    {"category": "Television", "brand": "LG 32-inch", "size": "32 inch", "estimate": "₹2,800"},
    {"category": "Washing Machine", "brand": "Whirlpool", "condition": "Motor Issue", "estimate": "₹4,500"},
    {"category": "Keyboard", "brand": "Logitech Mechanical", "condition": "Keys Missing", "estimate": "₹600"},
    {"category": "Mouse", "brand": "HP Wireless", "condition": "Good", "estimate": "₹400"},
    {"category": "Printer", "brand": "Canon", "condition": "Ink Dried", "estimate": "₹1,200"},
    {"category": "Mobile", "brand": "iPhone 11", "condition": "Cracked Back", "estimate": "₹8,500"},
    {"category": "Tablet", "brand": "Samsung Tab", "condition": "Screen Issue", "estimate": "₹2,400"},
    {"category": "Router", "brand": "TP-Link", "condition": "Working", "estimate": "₹800"},
    {"category": "Speaker", "brand": "JBL", "condition": "Battery Dead", "estimate": "₹1,000"},
    {"category": "Smartwatch", "brand": "Fitbit", "condition": "Strap Broken", "estimate": "₹1,500"},
    {"category": "Headphones", "brand": "Sony WH-1000XM3", "condition": "One Side Dead", "estimate": "₹2,200"},
]

def seed_demo_data():
    """Generate demo bookings for Garbycle presentation"""
    print("🌱 Generating Garbycle Demo Data...")
    print("=" * 60)
    
    bookings_created = []
    total_value = 0
    
    for i, location in enumerate(CHENNAI_DEMO_BOOKINGS):
        booking_id = str(uuid.uuid4())
        item = E_WASTE_ITEMS[i % len(E_WASTE_ITEMS)]
        
        # Extract numeric value for total calculation
        value_str = item['estimate'].replace('₹', '').replace(',', '')
        value = int(value_str)
        total_value += value
        
        booking_data = {
            "id": booking_id,
            "user_id": f"demo-user-{i+1:02d}",
            "user_name": f"User {i+1}",
            "center_id": "eco-recycle-center-chennai",
            "items": item,
            "status": "PENDING",
            "location": {
                "lat": location["lat"],
                "lon": location["lon"],
                "area": location["area"]
            },
            "estimated_value": item['estimate'],
            "created_at": "2026-03-07T10:00:00Z",
            "qr_code": f"GARBYCLE-{booking_id[:8].upper()}"
        }
        
        bookings_created.append(booking_data)
        print(f"   ✅ Booking #{i+1:02d}: {location['area']:20s} | {item['category']:15s} | {item['estimate']}")
    
    # Save to JSON file
    output_file = 'demo_bookings.json'
    with open(output_file, 'w') as f:
        json.dump(bookings_created, f, indent=2)
    
    print("=" * 60)
    print(f"🎉 Created {len(bookings_created)} demo bookings!")
    print(f"💰 Total Estimated Value: ₹{total_value:,}")
    print(f"📄 Saved to: {output_file}")
    print()
    print("📍 Coverage Area: Chennai Metropolitan")
    print("🚚 Recycler: EcoRecycle Center")
    print()
    print("💡 DEMO TIPS:")
    print("   • Use these QR codes for scanning demo")
    print("   • Locations span across Chennai for TSP optimization")
    print("   • Average distance between pickups: 2-5 km")
    print()
    
    return bookings_created

def print_qr_codes(bookings):
    """Print QR codes for quick reference during demo"""
    print("🔖 QR CODES FOR DEMO:")
    print("-" * 60)
    for i, booking in enumerate(bookings[:5], 1):  # First 5 for demo
        print(f"{i}. {booking['location']['area']:20s} → {booking['qr_code']}")
    print("-" * 60)
    print()

if __name__ == "__main__":
    try:
        bookings = seed_demo_data()
        print_qr_codes(bookings)
        
        print("✨ Demo data is ready for your presentation!")
        print("   Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000")
        print()
        
    except Exception as e:
        print(f"❌ Error generating demo data: {e}")
        sys.exit(1)
