-- Enable PostGIS extension for geo-spatial features
CREATE EXTENSION IF NOT EXISTS postgis;

-- Centers table
CREATE TABLE IF NOT EXISTS public.centers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    location GEOMETRY(Point, 4326) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for spatial queries
CREATE INDEX IF NOT EXISTS centers_location_idx ON public.centers USING GIST (location);

-- Bookings table
CREATE TABLE IF NOT EXISTS public.bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    center_id UUID REFERENCES public.centers(id),
    items JSONB NOT NULL,
    status TEXT DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'CONFIRMED', 'COMPLETED', 'CANCELLED')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- RPC Function to find nearby centers
CREATE OR REPLACE FUNCTION get_nearby_centers(
    user_lat DOUBLE PRECISION,
    user_lon DOUBLE PRECISION,
    max_distance_meters DOUBLE PRECISION DEFAULT 10000
)
RETURNS TABLE (
    id UUID,
    name TEXT,
    address TEXT,
    distance DOUBLE PRECISION
)
LANGUAGE sql
AS $$
  SELECT 
    c.id,
    c.name,
    c.address,
    ST_Distance(c.location::geography, ST_SetSRID(ST_MakePoint(user_lon, user_lat), 4326)::geography) AS distance
  FROM public.centers c
  WHERE ST_DWithin(
    c.location::geography,
    ST_SetSRID(ST_MakePoint(user_lon, user_lat), 4326)::geography, 
    max_distance_meters
  )
  ORDER BY distance ASC;
$$;
