"""
Repository Indexer for AI API Assistant
========================================
Reads source code files from a local repository,
generates embeddings, and stores them in Qdrant vector database.

Usage:
    python index_repo.py                    # Index ./repo directory
    python index_repo.py --repo-path /path  # Index custom directory
    python index_repo.py --collection myapp # Use custom collection name
"""

import argparse
import os
import sys
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from llama_index.core import (
    SimpleDirectoryReader,
    StorageContext,
    VectorStoreIndex,
    Settings,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "repo_index")
REPO_PATH = os.getenv("REPO_PATH", "./repo")
EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# File extensions to index
SUPPORTED_EXTENSIONS = [
    ".java", ".py", ".js", ".ts", ".jsx", ".tsx",
    ".xml", ".yml", ".yaml", ".json", ".properties",
    ".md", ".txt", ".html", ".css", ".scss",
    ".sql", ".graphql", ".proto",
    ".sh", ".bat", ".ps1",
    ".gradle", ".kt", ".scala",
    ".go", ".rs", ".rb", ".php",
    ".env.example", ".cfg", ".ini", ".toml",
]


def create_qdrant_client() -> QdrantClient:
    """Create and return a Qdrant client."""
    print(f"... Connecting to Qdrant at {QDRANT_HOST}:{QDRANT_PORT}...")
    try:
        client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
        # Quick health check
        client.get_collections()
        print("[OK] Connected to Qdrant successfully")
        return client
    except Exception as e:
        print(f"[ERROR] Failed to connect to Qdrant: {e}")
        print("   Make sure Qdrant is running: docker run -d -p 6333:6333 qdrant/qdrant")
        sys.exit(1)


def load_documents(repo_path: str):
    """Load documents from the repository directory."""
    if not os.path.isdir(repo_path):
        print(f"[ERROR] Repository path not found: {repo_path}")
        print("   Clone your repository first:")
        print("   git clone <your-repo-url> repo")
        sys.exit(1)

    print(f"[DIR] Loading documents from: {repo_path}")

    # Build list of extensions to include
    required_exts = SUPPORTED_EXTENSIONS

    try:
        reader = SimpleDirectoryReader(
            input_dir=repo_path,
            required_exts=required_exts,
            recursive=True,
            exclude_hidden=True,
            filename_as_id=True,
        )
        documents = reader.load_data()
        print(f"[DOCS] Loaded {len(documents)} documents")
        return documents
    except Exception as e:
        print(f"[ERROR] Error loading documents: {e}")
        sys.exit(1)


def index_documents(documents, client: QdrantClient, collection_name: str):
    """Create vector index from documents and store in Qdrant."""
    print(f"... Setting up embedding model: {EMBED_MODEL_NAME}")
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)

    # Configure global settings
    Settings.embed_model = embed_model
    Settings.chunk_size = 1024
    Settings.chunk_overlap = 200

    # Node parser for splitting documents
    node_parser = SentenceSplitter(chunk_size=1024, chunk_overlap=200)

    # Setup Qdrant vector store
    print(f"... Creating Qdrant collection: {collection_name}")
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=collection_name,
    )
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Build index
    print("... Building vector index (this may take a while)...")
    start_time = time.time()

    index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        node_parser=node_parser,
        show_progress=True,
    )

    elapsed = time.time() - start_time
    print(f"... Indexing completed in {elapsed:.1f} seconds")

    # Persist storage context (metadata, not vectors — those are in Qdrant)
    print("... Persisting index metadata to ./storage ...")
    index.storage_context.persist(persist_dir="./storage")

    return index


def main():
    parser = argparse.ArgumentParser(description="Index a code repository for AI search")
    parser.add_argument(
        "--repo-path",
        default=REPO_PATH,
        help=f"Path to the repository to index (default: {REPO_PATH})",
    )
    parser.add_argument(
        "--collection",
        default=COLLECTION_NAME,
        help=f"Qdrant collection name (default: {COLLECTION_NAME})",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("START: AI API Assistant - Repository Indexer")
    print("=" * 60)

    # Step 1: Connect to Qdrant
    client = create_qdrant_client()

    # Step 2: Load documents
    documents = load_documents(args.repo_path)

    if not documents:
        print("[WARN] No documents found to index.")
        sys.exit(0)

    # Step 3: Index documents
    index_documents(documents, client, args.collection)

    print("=" * 60)
    print("[OK] Repository indexed successfully!")
    print(f"   Collection: {args.collection}")
    print(f"   Storage:    ./storage")
    print("=" * 60)


if __name__ == "__main__":
    main()
