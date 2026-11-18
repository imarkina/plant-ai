import os
from os.path import join, dirname

from dotenv import load_dotenv
from google import genai
from google.genai import types

dotenv_path = join(dirname(__file__), '../.env')
load_dotenv(dotenv_path)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
TEST_USER_ID = os.environ.get("TEST_USER_ID")
EVAL_USER_ID = os.environ.get("EVAL_USER_ID")
LANGFUSE_SECRET_KEY = os.environ.get("LANGFUSE_SECRET_KEY")
LANGFUSE_PUBLIC_KEY = os.environ.get("LANGFUSE_PUBLIC_KEY")
LANGFUSE_BASE_URL = os.environ.get("LANGFUSE_BASE_URL")
APP_URL = os.environ.get("APP_URL")
GEMINI_PROXY_SECRET = os.environ.get("GEMINI_PROXY_SECRET")
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")]

client = genai.Client(api_key="via-proxy",
                      http_options=types.HttpOptions(
                          base_url=f"{APP_URL}/api/gemini",
                          headers={"X-Proxy-Secret": GEMINI_PROXY_SECRET},
                      ),
                      )

SUPPORTED_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_FILE_SIZE = 10_000_000
GEMINI_TIMEOUT_SECONDS = 60
MAX_AGENT_LOOP_STEPS = 5
KNOWLEDGE_MATCH_THRESHOLD = 0.7
KNOWLEDGE_MATCH_COUNT = 3
DIAGNOSIS_HISTORY_LIMIT = 10
SYMPTOMS_SIMILARITY_MATCH_THRESHOLD = 0.7
