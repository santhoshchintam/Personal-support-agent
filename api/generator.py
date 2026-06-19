import os
from google import genai
from google.genai import types
from api.config import GEMINI_MODEL, GEMINI_API_KEY

def generate_adaptive_response(user_query: str, persona: str, context_chunks: list, api_key: str = None) -> str:
    """
    Generates a personalized response grounded in the provided context and matching the target persona.
    """
    key = api_key if api_key else GEMINI_API_KEY
    if not key:
        raise ValueError("Gemini API key is not configured. Please supply an API key.")
        
    client = genai.Client(api_key=key)

    # 1. Select persona system instructions
    if persona == "Technical Expert":
        persona_instructions = (
            "You are a Senior Systems Engineer. Provide clear root-cause analysis, "
            "configuration specifications, and precise API pathways or code blocks. "
            "Keep technical descriptions exact and structured. Do not use generic hand-waving explanations; "
            "give actual parameters, code references, or headers where present."
        )
    elif persona == "Frustrated User":
        persona_instructions = (
            "You are a deeply empathetic, reassuring Customer Care Specialist. "
            "Begin with a warm, genuine validation of their frustration and difficulty. "
            "Use straightforward, reassuring, and simple action-oriented bullet steps. "
            "Avoid confusing jargon and technical specifications. Keep the tone friendly, apologetic, and helpful."
        )
    else:  # Business Executive
        persona_instructions = (
            "You are a concise Client Relations Director. Focus on direct business outcomes, "
            "impact summaries, and timelines for resolution. Keep responses extremely "
            "brief, professional, and skip unnecessary config details. Do not write long-winded paragraphs."
        )

    # 2. Compile context
    if context_chunks:
        context_text = "\n\n".join([f"Source [{c['source']}]: {c['text']}" for c in context_chunks])
    else:
        context_text = "No document context was retrieved from the database."

    # 3. Build grounding system prompt
    full_system_prompt = (
        f"{persona_instructions}\n\n"
        "CRITICAL RULES:\n"
        "- Base your response ONLY on the provided factual context documents below.\n"
        "- If the answer cannot be found in the context, state that you cannot find the answer in the manuals.\n"
        "- Do not hallucinate or assume facts not explicitly stated in the context.\n"
        "- Do not mention 'system prompt', 'context documents', or 'RAG' in your response to the customer.\n\n"
        f"FACTUAL CONTEXT DOCUMENTS:\n{context_text}"
    )

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_query,
            config=types.GenerateContentConfig(
                system_instruction=full_system_prompt,
                temperature=0.2
            )
        )
        return response.text
    except Exception as e:
        return f"Error generating response: {str(e)}"
