"""
AI API Assistant — FastAPI Backend
====================================
Provides REST API endpoints for querying an indexed code repository
using a local LLM (Ollama + DeepSeek) and vector search (Qdrant).

Endpoints:
    GET  /ask?question=...   → Query the AI (simple GET)
    POST /chat               → Query the AI (JSON body)
    GET  /health             → Health check
    POST /reindex            → Re-index the repository
"""

import os
import subprocess
import sys
from dotenv import load_dotenv
from contextlib import asynccontextmanager

# Load environment variables from .env file
load_dotenv()
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from llama_index.core import (
    StorageContext,
    VectorStoreIndex,
    Settings,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "repo_index")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "deepseek-coder")
EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
REPO_PATH = os.getenv("REPO_PATH", "./repo")

# Global state
query_engine = None


# ---------------------------------------------------------------------------
# Startup / Shutdown
# ---------------------------------------------------------------------------
def load_index():
    """Load the vector index from Qdrant + storage."""
    global query_engine

    print("... Loading embedding model...")
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)
    Settings.embed_model = embed_model

    print(f"... Connecting to Ollama LLM ({OLLAMA_MODEL}) at {OLLAMA_BASE_URL}...")
    llm = Ollama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        request_timeout=120.0,
        temperature=0.1,
    )
    Settings.llm = llm

    print(f"... Connecting to Qdrant at {QDRANT_HOST}:{QDRANT_PORT}...")
    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
    )

    # Build index from existing Qdrant collection
    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
    )

    # Create query engine with custom prompt
    query_engine = index.as_query_engine(
        similarity_top_k=5,
        streaming=False,
        system_prompt=(
            "You are an expert backend developer assistant. "
            "You have access to a code repository and must answer questions "
            "about the APIs, code structure, and usage. "
            "When asked about an API, provide the endpoint, HTTP method, "
            "request/response format, and a working cURL example. "
            "Always be specific and reference actual code from the repository."
        ),
    )

    print("[OK] Query engine ready!")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan handler — loads index on startup."""
    try:
        load_index()
    except Exception as e:
        print(f"[ERROR] Failed to load index on startup: {e}")
        print("   The server will start, but queries will fail until the index is loaded.")
        print("   Run 'python index_repo.py' first, then POST /reindex")
    yield


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="AI API Assistant",
    description="Ask questions about your backend repository using AI",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response Models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    source_nodes: Optional[list] = None


class HealthResponse(BaseModel):
    status: str
    index_loaded: bool
    model: str
    qdrant: str


class ReindexResponse(BaseModel):
    status: str
    message: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        index_loaded=query_engine is not None,
        model=OLLAMA_MODEL,
        qdrant=f"{QDRANT_HOST}:{QDRANT_PORT}",
    )


@app.get("/ask", response_model=ChatResponse)
async def ask_get(question: str = Query(..., description="Your question about the codebase")):
    """Ask a question via GET request (query parameter)."""
    return await _query(question)


@app.post("/chat", response_model=ChatResponse)
async def ask_post(request: ChatRequest):
    """Ask a question via POST request (JSON body)."""
    return await _query(request.question)


@app.post("/reindex", response_model=ReindexResponse)
async def reindex(background_tasks: BackgroundTasks):
    """Trigger re-indexing of the repository in the background."""
    background_tasks.add_task(_run_reindex)
    return ReindexResponse(
        status="accepted",
        message="Re-indexing started in the background. Check logs for progress.",
    )


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------
async def _query(question: str) -> ChatResponse:
    """Execute a query against the index."""
    if query_engine is None:
        raise HTTPException(
            status_code=503,
            detail="Index not loaded. Run 'python index_repo.py' first, then restart the server or POST /reindex.",
        )

    if not question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        print(f"[QUERY]: {question}")
        response = query_engine.query(question)

        # Extract source file info
        source_nodes = []
        if hasattr(response, "source_nodes"):
            for node in response.source_nodes:
                source_nodes.append({
                    "file": getattr(node.node, "metadata", {}).get("file_name", "unknown"),
                    "score": round(node.score, 4) if node.score else None,
                    "text_preview": node.node.text[:200] + "..." if len(node.node.text) > 200 else node.node.text,
                })

        print(f"[OK] Answer generated ({len(source_nodes)} sources)")
        return ChatResponse(
            answer=str(response),
            source_nodes=source_nodes,
        )

    except Exception as e:
        print(f"[ERROR] Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


def _run_reindex():
    """Run the indexer script and reload the index."""
    global query_engine
    try:
        print("... Starting re-index...")
        # Pull latest code
        if os.path.isdir(REPO_PATH):
            subprocess.run(
                ["git", "pull"],
                cwd=REPO_PATH,
                capture_output=True,
                text=True,
            )

        # Run indexer
        subprocess.run(
            [sys.executable, "index_repo.py", "--repo-path", REPO_PATH],
            capture_output=True,
            text=True,
            check=True,
        )

        # Reload index
        load_index()
        print("[OK] Re-index completed and index reloaded!")

    except Exception as e:
        print(f"[ERROR] Re-index failed: {e}")


# ---------------------------------------------------------------------------
# Run directly
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
