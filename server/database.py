import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("⚠️  WARNING: SUPABASE_URL or SUPABASE_KEY is missing from environment variables.")

# Initialize the supabase client only if the credentials are provided
if SUPABASE_URL and SUPABASE_KEY:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
else:
    # A mocked client or None can be used if you just want to run without DB
    supabase = None

def get_db():
    if not supabase:
        raise ValueError("DATABASE CONNECTION NOT INITIALIZED! FIX YOUR .ENV 💥")
    return supabase
