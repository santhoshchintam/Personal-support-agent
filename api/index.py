import os
import sys
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional

# Add the API directory to system path for imports
API_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(API_DIR)

from config import GEMINI_API_KEY, COLLECTION_NAME
from classifier import classify_customer_persona
from rag_pipeline import LocalRAGPipeline
from generator import generate_adaptive_response
from escalator import check_escalation_needed, generate_handoff_report

app = FastAPI(title="Persona-Adaptive Support Agent API", docs_url="/api/docs", openapi_url="/api/openapi.json")

# Configure CORS so Next.js can call our endpoints during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Resolve ChromaDB absolute path relative to the api directory itself
CHROMA_DB_PATH = os.path.abspath(os.path.join(API_DIR, "..", "chroma_db"))

class ChatRequest(BaseModel):
    query: str
    api_key: Optional[str] = None
    threshold: Optional[float] = 0.40
    top_k: Optional[int] = 3

class ChunkResponse(BaseModel):
    text: str
    source: str
    score: float

class ChatResponse(BaseModel):
    response: str
    persona: str
    confidence: float
    reasoning: str
    escalated: bool
    escalation_reason: str
    handoff_summary: Optional[str] = None
    retrieved_chunks: List[ChunkResponse]

@app.get("/api/status")
def get_status():
    """Returns database status and document count."""
    try:
        pipeline = LocalRAGPipeline(db_dir=CHROMA_DB_PATH)
        count = pipeline.collection.count()
        return {
            "status": "healthy",
            "chunks_count": count,
            "database_path": CHROMA_DB_PATH
        }
    except Exception as e:
        return {
            "status": "warning",
            "error": str(e),
            "database_path": CHROMA_DB_PATH
        }

@app.post("/api/chat", response_model=ChatResponse)
def post_chat(payload: ChatRequest):
    """Processes support request query through RAG pipeline, Persona Classifier, and Escalation engine."""
    # 1. Verify API Key
    key = payload.api_key if payload.api_key else GEMINI_API_KEY
    if not key:
        raise HTTPException(
            status_code=400, 
            detail="Gemini API Key is not configured. Please supply an API key in the UI sidebar settings."
        )

    try:
        # 2. Classify customer persona
        classification = classify_customer_persona(payload.query, api_key=key)
        persona = classification.get("persona", "Frustrated User")
        confidence = classification.get("confidence", 0.5)
        reasoning = classification.get("reasoning", "Fallback persona classification.")

        # 3. Retrieve grounding documents from database
        pipeline = LocalRAGPipeline(db_dir=CHROMA_DB_PATH, api_key=key)
        retrieved_chunks = pipeline.retrieve_context(payload.query, top_k=payload.top_k)

        # 4. Check for escalation criteria
        is_escalated, escalation_reason = check_escalation_needed(
            payload.query, 
            retrieved_chunks, 
            confidence_threshold=payload.threshold
        )

        # 5. Generate response or compile human handoff ticket
        handoff_str = None
        if is_escalated:
            handoff_data = generate_handoff_report(payload.query, persona, retrieved_chunks, escalation_reason)
            import json
            handoff_str = json.dumps(handoff_data, indent=2)
            response_text = (
                "I apologize, but I am unable to locate the precise solution to your request. "
                "I have logged a detailed ticket and am connecting you with a live human support specialist."
            )
        else:
            response_text = generate_adaptive_response(payload.query, persona, retrieved_chunks, api_key=key)

        # Map response chunks to Schema
        formatted_chunks = [
            ChunkResponse(text=c["text"], source=c["source"], score=c["score"])
            for c in retrieved_chunks
        ]

        return ChatResponse(
            response=response_text,
            persona=persona,
            confidence=confidence,
            reasoning=reasoning,
            escalated=is_escalated,
            escalation_reason=escalation_reason,
            handoff_summary=handoff_str,
            retrieved_chunks=formatted_chunks
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
