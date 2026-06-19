import os
from google import genai
import chromadb
from pypdf import PdfReader
from api.config import (
    GEMINI_API_KEY, 
    EMBEDDING_MODEL, 
    CHROMA_DB_DIR, 
    COLLECTION_NAME, 
    CHUNK_SIZE, 
    CHUNK_OVERLAP, 
    TOP_K
)

# Try importing standard LangChain splitters, fallback if not available
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
    except ImportError:
        # Custom lightweight implementation of RecursiveCharacterTextSplitter as robust fallback
        class RecursiveCharacterTextSplitter:
            def __init__(self, chunk_size=400, chunk_overlap=40):
                self.chunk_size = chunk_size
                self.chunk_overlap = chunk_overlap

            def split_text(self, text):
                chunks = []
                start = 0
                while start < len(text):
                    end = min(start + self.chunk_size, len(text))
                    chunks.append(text[start:end])
                    if end == len(text):
                        break
                    start = end - self.chunk_overlap
                return chunks

class LocalRAGPipeline:
    def __init__(self, db_dir=None, api_key=None):
        self.key = api_key if api_key else GEMINI_API_KEY
        if not self.key:
            # We allow empty initialization for UI setup before key input,
            # but calls to API will raise an error later.
            self.client = None
        else:
            self.client = genai.Client(api_key=self.key)
            
        self.db_dir = db_dir if db_dir else CHROMA_DB_DIR
        self.chroma_client = chromadb.PersistentClient(path=self.db_dir)
        
        # Configure the collection to use Cosine distance: similarity = 1 - distance
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    def update_api_key(self, api_key: str):
        """Update the API key and client dynamically in Streamlit sessions."""
        self.key = api_key
        self.client = genai.Client(api_key=api_key)

    def get_embedding(self, text: str) -> list:
        """Helper to call Gemini Embedding model."""
        if not self.client:
            raise ValueError("Gemini Client not initialized. Please set API Key.")
            
        response = self.client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text
        )
        return response.embeddings[0].values

    def parse_pdf(self, file_path: str) -> str:
        """Extract all text page-by-page from a PDF document."""
        reader = PdfReader(file_path)
        pdf_text = ""
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pdf_text += f"\n--- Page {i+1} ---\n{text}\n"
        return pdf_text

    def parse_document(self, file_path: str) -> str:
        """Determines document type and extracts clean text content."""
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return self.parse_pdf(file_path)
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()

    def ingest_document(self, doc_name: str, content: str, chunk_size=None, chunk_overlap=None):
        """Split document and add chunks to the Chroma DB collection."""
        size = chunk_size if chunk_size else CHUNK_SIZE
        overlap = chunk_overlap if chunk_overlap else CHUNK_OVERLAP
        
        splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
        chunks = splitter.split_text(content)

        # Ingest each chunk with its embedding
        for idx, chunk in enumerate(chunks):
            # Clean up whitespace
            chunk = chunk.strip()
            if not chunk:
                continue
                
            embedding = self.get_embedding(chunk)
            chunk_id = f"{doc_name}_chunk_{idx}"

            self.collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                metadatas=[{"source": doc_name, "chunk_index": idx}],
                documents=[chunk]
            )
            
    def ingest_data_folder(self, data_folder="data", chunk_size=None, chunk_overlap=None):
        """Iterates and ingests all files inside the specified data directory."""
        if not os.path.exists(data_folder):
            print(f"Data folder '{data_folder}' does not exist.")
            return
            
        for file_name in os.listdir(data_folder):
            file_path = os.path.join(data_folder, file_name)
            if os.path.isfile(file_path) and not file_name.startswith('.'):
                print(f"Ingesting file: {file_name}...")
                content = self.parse_document(file_path)
                self.ingest_document(file_name, content, chunk_size, chunk_overlap)

    def retrieve_context(self, query: str, top_k: int = None) -> list:
        """Perform semantic similarity search and return relevant context chunks with scores."""
        k = top_k if top_k else TOP_K
        query_vector = self.get_embedding(query)

        # Count total elements in collection to avoid requesting more than available
        count = self.collection.count()
        if count == 0:
            return []
            
        n_results = min(k, count)

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=n_results
        )

        retrieved_items = []
        if results and results['documents'] and len(results['documents'][0]) > 0:
            for i in range(len(results['documents'][0])):
                # Distance metrics for 'cosine' space is cosine distance (1 - cosine_similarity).
                # Similarity score = 1.0 - distance.
                dist = results['distances'][0][i] if results['distances'] else 0.0
                sim_score = 1.0 - dist
                
                retrieved_items.append({
                    "text": results['documents'][0][i],
                    "source": results['metadatas'][0][i]['source'],
                    "score": round(max(0.0, min(1.0, sim_score)), 4)
                })
                
        # Sort by similarity score descending
        retrieved_items.sort(key=lambda x: x["score"], reverse=True)
        return retrieved_items

    def reset_database(self):
        """Clears all records in the ChromaDB collection."""
        count = self.collection.count()
        if count > 0:
            # Delete by matching any character (using ID prefix or bulk deletion)
            all_ids = self.collection.get()["ids"]
            if all_ids:
                self.collection.delete(ids=all_ids)
        print("ChromaDB vector store cleared.")
