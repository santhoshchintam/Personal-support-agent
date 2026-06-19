import os
import json
import streamlit as st
from dotenv import load_dotenv

# Import our custom modules
from src.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    EMBEDDING_MODEL,
    CHROMA_DB_DIR,
    COLLECTION_NAME,
    ESCALATION_CONFIDENCE_THRESHOLD,
    TOP_K,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)
from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.generator import generate_adaptive_response
from src.escalator import check_escalation_needed, generate_handoff_report

# Page configuration
st.set_page_config(
    page_title="Persona-Adaptive Support Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for rich aesthetics (dark mode accent, glassmorphism, badge designs)
st.markdown("""
<style>
    /* Gradient Background and Dark Theme Accents */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #161b22 !important;
        border-right: 1px solid #30363d;
    }
    
    /* Header gradient text */
    .gradient-text {
        background: linear-gradient(135deg, #58a6ff, #bc8cff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }
    
    /* Glassmorphism containers */
    .glass-card {
        background: rgba(22, 27, 34, 0.7);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 15px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    
    /* Custom Badge for Personas */
    .persona-badge {
        display: inline-block;
        padding: 6px 12px;
        border-radius: 20px;
        font-size: 14px;
        font-weight: 700;
        margin-bottom: 10px;
        text-align: center;
    }
    
    .persona-tech {
        background-color: rgba(56, 139, 253, 0.2);
        color: #58a6ff;
        border: 1px solid #388bfd;
    }
    
    .persona-frustrated {
        background-color: rgba(248, 81, 73, 0.2);
        color: #f85149;
        border: 1px solid #f85149;
    }
    
    .persona-exec {
        background-color: rgba(210, 153, 34, 0.2);
        color: #d29922;
        border: 1px solid #d29922;
    }
    
    /* Escalation Banner */
    .escalation-banner {
        background-color: rgba(248, 81, 73, 0.15);
        color: #ff7b72;
        border: 1px solid rgba(248, 81, 73, 0.4);
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 20px;
        font-weight: bold;
    }
    
    /* Text inputs and buttons */
    .stTextInput>div>div>input {
        background-color: #0d1117;
        color: #c9d1d9;
        border: 1px solid #30363d;
    }
    
    .stButton>button {
        background: linear-gradient(135deg, #1f6feb, #388bfd);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        transition: 0.3s;
    }
    .stButton>button:hover {
        opacity: 0.9;
        transform: translateY(-1px);
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SESSION STATE SETUP -----------------

if "messages" not in st.session_state:
    st.session_state.messages = []

# Initialize config API Key in session state
if "api_key" not in st.session_state:
    st.session_state.api_key = GEMINI_API_KEY if GEMINI_API_KEY else ""

# State variables for last run diagnostics
if "last_classification" not in st.session_state:
    st.session_state.last_classification = None
if "last_retrievals" not in st.session_state:
    st.session_state.last_retrievals = []
if "last_escalation" not in st.session_state:
    st.session_state.last_escalation = None

# Initialize RAG Pipeline wrapper
@st.cache_resource
def get_rag_pipeline(api_key):
    try:
        return LocalRAGPipeline(api_key=api_key)
    except Exception as e:
        st.error(f"Failed to initialize ChromaDB: {e}")
        return None

# Load environment variable files automatically on startup
# We make sure data directory exists
os.makedirs("data", exist_ok=True)

# ----------------- SIDEBAR -----------------

st.sidebar.markdown("<h2 class='gradient-text'>Settings & Configuration</h2>", unsafe_allow_html=True)

# API Key Input
key_input = st.sidebar.text_input(
    "Gemini API Key",
    value=st.session_state.api_key,
    type="password",
    help="Enter your Google Gemini API Key. Overrides system key if provided."
)

if key_input != st.session_state.api_key:
    st.session_state.api_key = key_input
    # Clear cache resource so pipeline is re-instantiated with new API key
    st.cache_resource.clear()

# Models
st.sidebar.subheader("Selected LLMs")
selected_llm = st.sidebar.selectbox("LLM Model", [GEMINI_MODEL, "gemini-2.5-pro", "gemini-2.5-flash"], index=0)
selected_emb = st.sidebar.text_input("Embedding Model", value=EMBEDDING_MODEL, disabled=True)

# Threshold & Chunk parameters
st.sidebar.subheader("Parameters")
similarity_threshold = st.sidebar.slider(
    "Escalation Confidence Threshold",
    min_value=0.0,
    max_value=1.0,
    value=ESCALATION_CONFIDENCE_THRESHOLD,
    step=0.05,
    help="Min similarity score required. Lower scores trigger human handoff."
)

top_k_val = st.sidebar.slider(
    "Top K Retrieved Chunks",
    min_value=1,
    max_value=6,
    value=TOP_K,
    step=1
)

# RAG Pipeline initialization
pipeline = get_rag_pipeline(st.session_state.api_key) if st.session_state.api_key else None
if pipeline and st.session_state.api_key:
    pipeline.update_api_key(st.session_state.api_key)

# Database Statistics
st.sidebar.subheader("Vector Database Statistics")
if pipeline:
    try:
        count = pipeline.collection.count()
        st.sidebar.metric("Indexed Chunks Count", count)
    except Exception as e:
        st.sidebar.error("Error reading database statistics.")
        count = 0
else:
    st.sidebar.warning("Provide an API key to initialize the Vector Database.")
    count = 0

# Ingestion Controls
st.sidebar.subheader("Knowledge Ingestion")

# Upload new document file
uploaded_file = st.sidebar.file_uploader(
    "Upload document (.txt, .md, .pdf)",
    type=["txt", "md", "pdf"],
    help="Directly parse and store the file in the database."
)

if uploaded_file is not None and pipeline:
    if st.sidebar.button("Ingest Uploaded File"):
        with st.spinner("Processing document..."):
            try:
                # Save file to data folder
                file_path = os.path.join("data", uploaded_file.name)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                # Ingest into pipeline
                content = pipeline.parse_document(file_path)
                pipeline.ingest_document(uploaded_file.name, content)
                st.sidebar.success(f"Successfully ingested {uploaded_file.name}!")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"Failed to ingest: {e}")

col1, col2 = st.sidebar.columns(2)
with col1:
    if st.button("Re-Index Data", use_container_width=True, help="Re-index everything inside the 'data/' folder."):
        if pipeline:
            with st.spinner("Re-indexing..."):
                try:
                    pipeline.reset_database()
                    pipeline.ingest_data_folder("data")
                    st.success("Re-indexed knowledge base!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error during re-indexing: {e}")
        else:
            st.error("RAG pipeline not initialized. Verify your API key.")

with col2:
    if st.button("Clear Vector DB", use_container_width=True, help="Wipes all data from ChromaDB."):
        if pipeline:
            pipeline.reset_database()
            st.warning("Database Cleared!")
            st.rerun()
        else:
            st.error("RAG pipeline not initialized.")


# ----------------- MAIN INTERFACE -----------------

st.markdown("<h1 class='gradient-text' style='text-align: center; margin-bottom: 25px;'>🤖 Persona-Adaptive Customer Support Agent</h1>", unsafe_allow_html=True)

# Inform user if API key is missing
if not st.session_state.api_key:
    st.warning("⚠️ Google Gemini API key is missing. Please configure it in the sidebar settings to begin.")

# Create the two columns for main interface: Chat (left) and Diagnostics (right)
chat_col, diag_col = st.columns([5, 4])

with chat_col:
    st.markdown("<div class='glass-card'><h3>Support Chat Console</h3></div>", unsafe_allow_html=True)
    
    # Display conversation messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("escalated"):
                st.error("⚠️ This conversation has been escalated to a human agent.")
                if msg.get("handoff_summary"):
                    st.code(msg["handoff_summary"], language="json")

    # Chat Input
    if user_input := st.chat_input("How can I assist you today?"):
        if not st.session_state.api_key:
            st.error("Please enter a Gemini API Key in the sidebar first!")
        else:
            # Add user message to state
            st.session_state.messages.append({"role": "user", "content": user_input})
            
            with st.chat_message("user"):
                st.markdown(user_input)
                
            with st.chat_message("assistant"):
                with st.spinner("Analyzing your message..."):
                    try:
                        # 1. Classify the user persona
                        classification = classify_customer_persona(user_input, api_key=st.session_state.api_key)
                        persona = classification.get("persona", "Frustrated User")
                        st.session_state.last_classification = classification
                        
                        # 2. Retrieve document context from vector DB
                        retrieved = []
                        if pipeline:
                            retrieved = pipeline.retrieve_context(user_input, top_k=top_k_val)
                        st.session_state.last_retrievals = retrieved
                        
                        # 3. Check if escalation is required
                        is_escalated, escalation_reason = check_escalation_needed(
                            user_input, 
                            retrieved, 
                            confidence_threshold=similarity_threshold
                        )
                        
                        # 4. Generate response or escalate
                        if is_escalated:
                            handoff = generate_handoff_report(user_input, persona, retrieved, escalation_reason)
                            handoff_str = json.dumps(handoff, indent=2)
                            
                            response_text = (
                                "I apologize, but I am unable to locate the precise solution to your request. "
                                "I have logged a detailed ticket and am connecting you with a live human support specialist."
                            )
                            
                            st.session_state.last_escalation = handoff
                            st.error("⚠️ Handoff Triggered!")
                            st.markdown(response_text)
                            st.code(handoff_str, language="json")
                            
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": response_text,
                                "escalated": True,
                                "handoff_summary": handoff_str
                            })
                        else:
                            st.session_state.last_escalation = None
                            response_text = generate_adaptive_response(
                                user_input, 
                                persona, 
                                retrieved, 
                                api_key=st.session_state.api_key
                            )
                            st.markdown(response_text)
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": response_text,
                                "escalated": False
                            })
                            
                        # Force refresh diagnostics view
                        st.rerun()
                        
                    except Exception as e:
                        err_msg = str(e)
                        if "API key not valid" in err_msg or "API_KEY_INVALID" in err_msg or "INVALID_ARGUMENT" in err_msg or "api key" in err_msg.lower():
                            st.error(
                                "⚠️ **Invalid API Key**: The Google Gemini API Key you provided in the sidebar is not valid. "
                                "Please ensure you have copied the correct key (typically starting with `AIzaSy`) "
                                "from [Google AI Studio](https://aistudio.google.com/) and pasted it correctly."
                            )
                        else:
                            st.error(f"Error handling query: {err_msg}")

# ----------------- DIAGNOSTIC PANEL -----------------

with diag_col:
    st.markdown("<div class='glass-card'><h3>Real-time System Diagnostics</h3></div>", unsafe_allow_html=True)
    
    # 1. Classification Metrics Card
    if st.session_state.last_classification:
        classification = st.session_state.last_classification
        persona = classification.get("persona", "Unknown")
        confidence = classification.get("confidence", 0.0)
        reasoning = classification.get("reasoning", "")
        
        # Color coding badges based on persona
        if persona == "Technical Expert":
            badge_html = f"<div class='persona-badge persona-tech'>👤 {persona}</div>"
        elif persona == "Frustrated User":
            badge_html = f"<div class='persona-badge persona-frustrated'>👤 {persona}</div>"
        else:
            badge_html = f"<div class='persona-badge persona-exec'>👤 {persona}</div>"
            
        st.markdown(f"""
        <div class="glass-card">
            <h4>1. Persona Classification</h4>
            {badge_html}
            <p><b>Model Confidence:</b> {confidence:.2%}</p>
            <p><b>Reasoning justification:</b><br/>{reasoning}</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="glass-card">
            <h4>1. Persona Classification</h4>
            <p style='color: #8b949e;'>Submit a message to view persona classification diagnostics.</p>
        </div>
        """, unsafe_allow_html=True)

    # 2. RAG Retrieval Metrics Card
    if st.session_state.last_retrievals:
        retrieved = st.session_state.last_retrievals
        
        # Calculate max similarity score
        best_score = retrieved[0]["score"] if retrieved else 0.0
        
        st.markdown(f"""
        <div class="glass-card">
            <h4>2. RAG Retrieval Metrics</h4>
            <p><b>Maximum Cosine Similarity Score:</b> <span style='font-size: 18px; font-weight: bold; color: {'#58a6ff' if best_score >= similarity_threshold else '#f85149'}'>{best_score:.4f}</span></p>
            <p><b>Required Confidence Threshold:</b> {similarity_threshold:.2f}</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.expander("Show Retrieved Context Chunks", expanded=True):
            for i, chunk in enumerate(retrieved):
                st.markdown(f"""
                **Chunk {i+1}** (Source: `{chunk['source']}`)  
                *Similarity Score:* `{chunk['score']:.4f}`
                """)
                st.info(chunk["text"])
    else:
        st.markdown("""
        <div class="glass-card">
            <h4>2. RAG Retrieval Metrics</h4>
            <p style='color: #8b949e;'>Submit a message to see semantic search retrieval results.</p>
        </div>
        """, unsafe_allow_html=True)

    # 3. Escalation Check Details
    if st.session_state.last_escalation:
        handoff = st.session_state.last_escalation
        st.markdown(f"""
        <div class="escalation-banner">
            🚨 SYSTEM ESCALATED TO HUMAN AGENT<br/>
            <span style='font-size: 13px; font-weight: normal;'><b>Trigger Reason:</b> {handoff.get('escalation_reason', '')}</span>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("##### Handoff Ticket JSON Payload:")
        st.code(json.dumps(handoff, indent=2), language="json")
    else:
        st.markdown("""
        <div class="glass-card">
            <h4>3. Escalation & Ticket Status</h4>
            <p style='color: #56d364;'>✓ System processing autonomously.</p>
        </div>
        """, unsafe_allow_html=True)
