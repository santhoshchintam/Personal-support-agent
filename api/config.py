import os
from dotenv import load_dotenv

# Load local environment variables if available
load_dotenv()

# Gemini API Configurations
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# LLM Models
# Using standard gemini-2.5-flash by default as it is fast and supports structured JSON schema outputs
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "gemini-embedding-2")

# Vector Database Configurations
CHROMA_DB_DIR = os.environ.get("CHROMA_DB_DIR", "./chroma_db")
COLLECTION_NAME = "support_knowledge_base"

# Document Chunking Parameters
CHUNK_SIZE = 400
CHUNK_OVERLAP = 40
TOP_K = 3

# Escalation Configuration
# Standard cosine similarity distance translates differently. ChromaDB distance represents squared L2 or cosine distance.
# We will calibrate similarity thresholds accordingly.
ESCALATION_CONFIDENCE_THRESHOLD = 0.40

# Sensitive Topic Words for Prompt/Escalation Checks
SENSITIVE_KEYWORDS = [
    "billing", "refund", "chargeback", "duplicate charge", "unauthorized charge", 
    "payment failure", "credit card fraud", "legal action", "lawyer", "suing", "sue"
]
