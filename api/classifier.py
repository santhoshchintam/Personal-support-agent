import os
import json
from google import genai
from google.genai import types
from api.config import GEMINI_MODEL, GEMINI_API_KEY

def classify_customer_persona(user_message: str, api_key: str = None) -> dict:
    """
    Analyzes the user's message and classifies it into one of the three target personas:
    1. 'Technical Expert': Uses jargon, asks about APIs/code/configs.
    2. 'Frustrated User': Uses emotional language, exclamation marks, or mentions urgency.
    3. 'Business Executive': Focuses on business impact, ROI, timelines, and brevity.
    
    Returns a dictionary with 'persona', 'confidence', and 'reasoning'.
    """
    # Use supplied key or fallback to config key
    key = api_key if api_key else GEMINI_API_KEY
    if not key:
        raise ValueError("Gemini API key is not configured. Please supply an API key.")
        
    client = genai.Client(api_key=key)

    system_instruction = (
        "You are an advanced classification engine. Your task is to analyze the "
        "sentiment, vocabulary, and tone of an incoming support message and classify "
        "it into exactly one of three customer personas:\n"
        "1. 'Technical Expert': Uses jargon, asks about APIs/code/configs.\n"
        "2. 'Frustrated User': Uses emotional language, exclamation marks, or mentions urgency.\n"
        "3. 'Business Executive': Focuses on business impact, ROI, timelines, and brevity.\n\n"
        "Provide your evaluation strictly in the requested JSON structure."
    )

    # Define structured schema output using JSON schema
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "persona": {
                "type": "STRING",
                "enum": ["Technical Expert", "Frustrated User", "Business Executive"]
            },
            "confidence": {"type": "NUMBER"},
            "reasoning": {"type": "STRING"}
        },
        "required": ["persona", "confidence", "reasoning"]
    }

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1
            )
        )
        return json.loads(response.text)
    except Exception as e:
        # Graceful fallback in case of API errors
        return {
            "persona": "Frustrated User",  # Safe default fallback for UI
            "confidence": 0.5,
            "reasoning": f"Classifier call failed: {str(e)}"
        }
