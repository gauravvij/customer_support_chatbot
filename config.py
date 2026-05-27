"""
Configuration settings for the Customer Support Chat Agent.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.resolve()
DATA_DIR = PROJECT_ROOT / "data"
CHROMA_DB_PATH = DATA_DIR / "chroma_db"
LOGS_DIR = PROJECT_ROOT / "logs"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
CHATS_DIR = DATA_DIR / "chats"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
CHROMA_DB_PATH.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
SAMPLE_DATA_DIR.mkdir(exist_ok=True)
CHATS_DIR.mkdir(exist_ok=True)

# OpenRouter Configuration
def _load_openrouter_key():
    """Load API key from env var or config file."""
    key = os.getenv("OPENROUTER_API_KEY", "")
    if key:
        return key
    # Try config file
    config_path = Path.home() / ".config" / "openrouter" / "config"
    if config_path.exists():
        try:
            import json
            with open(config_path) as f:
                data = json.load(f)
                return data.get("api_key", "")
        except Exception:
            pass
    return ""

OPENROUTER_API_KEY = _load_openrouter_key()
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Model Configuration
# deepseek/deepseek-chat-v3-0324 is "DeepSeek V4 Flash" on OpenRouter
LLM_MODEL = "deepseek/deepseek-chat-v3-0324"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 1024

# Embedding Configuration
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 50

# Retrieval Configuration
TOP_K_RESULTS = 5
SIMILARITY_THRESHOLD = 0.7

# Logging Configuration
TRACE_LOG_FILE = LOGS_DIR / "llm_trace.jsonl"
