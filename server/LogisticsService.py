import os
import httpx

ROUTE_PLANNER_API_KEY = os.getenv("GEOAPIFY_API_KEY", "")

async def optimize_route(locations: list):
    """
    Optimizes a route given a list of locations using the Geoapify Route Planner API.
    locations: List of dictionaries with 'lat' and 'lon'.
    Returns an optimized list of coordinates or waypoints.
    """
    if not ROUTE_PLANNER_API_KEY:
        print("⚠️ [LOGISTICS] NO GEOAPIFY_API_KEY FOUND. RETURNING MOCK ROUTE.")
        return mock_optimize_route(locations)

    url = f"https://api.geoapify.com/v1/routing?waypoints={_format_waypoints(locations)}&mode=drive&apiKey={ROUTE_PLANNER_API_KEY}"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            # Extract coordinates from the first feature's geometry
            features = data.get("features", [])
            if not features:
                return []
            
            geometry = features[0].get("geometry", {})
            coordinates = geometry.get("coordinates", [])
            
            if not coordinates:
                return []
                
            # Flatten multi-line string segments into a single list of (lat, lon)
            flattened_route = []
            for segment in coordinates:
                for coord in segment:
                    # Geoapify returns [lon, lat]
                    flattened_route.append({"lat": coord[1], "lon": coord[0]})
                    
            return flattened_route
            
    except Exception as e:
        print(f"💥 [LOGISTICS] GEOAPIFY CALL FAILED: {e}. FALLING BACK TO MOCK.")
        return mock_optimize_route(locations)

def _format_waypoints(locations):
    # Format: lat,lon|lat,lon
    # Geoapify also accepts lon,lat in some places, but waypoints parameter uses lat,lon usually.
    return "|".join([f"{loc['lat']},{loc['lon']}" for loc in locations])

def mock_optimize_route(locations: list):
    """
    Mock TSP: just returns the locations in the order they were provided,
    maybe creating a fake dense polyline connecting them.
    """
    # Simply connect point A to point B in the array for the mock
    route = []
    for loc in locations:
         route.append({"lat": loc["lat"], "lon": loc["lon"]})
    return route
