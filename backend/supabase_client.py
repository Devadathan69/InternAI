import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

url: str = os.getenv("SUPABASE_URL", "")
key: str = os.getenv("SUPABASE_KEY", "")

# Only initialize if present to avoid immediate crash
supabase: Client = create_client(url, key) if url and key else None
