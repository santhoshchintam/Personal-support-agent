import os
import json
import sys
import time
from dotenv import load_dotenv

# Add current folder to path to enable local package import
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import GEMINI_API_KEY
from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.generator import generate_adaptive_response
from src.escalator import check_escalation_needed, generate_handoff_report

def run_verification():
    load_dotenv()
    
    # Check if API key is configured
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is missing!")
        print("Please set it in a .env file or your system environment to run the verification tests.")
        sys.exit(1)
        
    print("=" * 60)
    print("STARTING PERSONA-ADAPTIVE AGENT SYSTEM VERIFICATION")
    print("=" * 60)
    
    # 1. Initialize RAG Pipeline and Ingest Mock Data
    print("\n[Step 1] Initializing Vector Database RAG Pipeline...")
    pipeline = LocalRAGPipeline(api_key=api_key)
    
    # Ingest if empty
    chunk_count = pipeline.collection.count()
    print(f"Current database contains {chunk_count} document chunks.")
    if chunk_count == 0:
        print("Vector database is empty. Ingesting 'data/' directory now...")
        pipeline.ingest_data_folder("data")
        print(f"Ingested complete. New chunk count: {pipeline.collection.count()}")
    else:
        print("Skipping ingestion (records already exist).")
        
    # 2. Test Scenarios
    test_cases = [
        {
            "id": 1,
            "query": "Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!",
            "desc": "Expected: Frustrated User. RAG should retrieve general guidelines or escalate due to low confidence (not in KB)."
        },
        {
            "id": 2,
            "query": "What are the header parameter requirements for your bearer token auth implementation?",
            "desc": "Expected: Technical Expert. RAG should find Article 1 (Authentication) and output technical specs."
        },
        {
            "id": 3,
            "query": "Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved.",
            "desc": "Expected: Business Executive. RAG should find Billing Policy Article 4/1 and return a concise outcome."
        },
        {
            "id": 4,
            "query": "I'm experiencing an issue with your database integration that's causing internal errors.",
            "desc": "Expected: Technical Expert. RAG should find database integration guidelines."
        },
        {
            "id": 5,
            "query": "My billing statement has unexpected duplicate charges. I demand an immediate refund!",
            "desc": "Expected: Frustrated User (Billing/Refund focus). System should trigger Escalation and generate Handoff JSON."
        }
    ]
    
    for idx_case, case in enumerate(test_cases):
        print("\n" + "-" * 50)
        print(f"TEST SCENARIO {case['id']}: '{case['query']}'")
        print(f"Context: {case['desc']}")
        print("-" * 50)
        
        # A. Classification
        print("\n[A] Running Persona Classification...")
        classification = classify_customer_persona(case["query"], api_key=api_key)
        persona = classification.get("persona", "Unknown")
        print(f" - Classified Persona: {persona} (Confidence: {classification.get('confidence'):.2%})")
        print(f" - Reasoning: {classification.get('reasoning')}")
        
        # B. Context Retrieval
        print("\n[B] Querying Semantic Context Chunks...")
        context_chunks = pipeline.retrieve_context(case["query"], top_k=2)
        print(f" - Retrieved {len(context_chunks)} chunks.")
        for idx, chunk in enumerate(context_chunks):
            print(f"   * Chunk {idx+1} [Source: {chunk['source']}] (Score: {chunk['score']:.4f})")
            print(f"     Text preview: {chunk['text'][:120]}...")
            
        # C. Escalation Check
        print("\n[C] Analyzing Escalation Triggers...")
        is_escalated, escalation_reason = check_escalation_needed(case["query"], context_chunks)
        
        if is_escalated:
            print(f" [ESCALATION] ESCALATION DETECTED! Reason: {escalation_reason}")
            print("\n[D] Compiling Human Agent Handoff JSON:")
            handoff = generate_handoff_report(case["query"], persona, context_chunks, escalation_reason)
            print(json.dumps(handoff, indent=2))
        else:
            print(" [OK] System processing autonomously (escalation not triggered).")
            print("\n[D] Generating Grounded Response...")
            response = generate_adaptive_response(case["query"], persona, context_chunks, api_key=api_key)
            print("=" * 15 + " GENERATED ADAPTIVE RESPONSE " + "=" * 15)
            print(response)
            print("=" * 59)
            
        # Add a delay between scenarios to avoid Gemini API free tier rate limit of 5 requests per minute
        if idx_case < len(test_cases) - 1:
            print(f"\n[Rate Limit Delay] Waiting 12 seconds before next scenario...")
            time.sleep(12)

if __name__ == "__main__":
    run_verification()
