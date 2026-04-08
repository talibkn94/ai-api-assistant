# AI API Assistant 🚀

A local AI-powered assistant that indexes your backend repository and lets developers ask natural-language questions about the codebase.

## Architecture

```
Developer Question
       ↓
   Chat UI (OpenWebUI :3000)
       ↓
   AI API (FastAPI :8000)
       ↓
   Vector DB Search (Qdrant :6333)
       ↓
   Repository Code (./repo)
       ↓
   LLM generates answer (Ollama + DeepSeek)
```

## Prerequisites

| Tool | Purpose | Install |
|------|---------|---------|
| Python 3.10+ | Application runtime | [python.org](https://www.python.org/downloads/) |
| Docker Desktop | Runs Qdrant & OpenWebUI | [docker.com](https://www.docker.com/products/docker-desktop/) |
| Ollama | Runs local LLM | [ollama.com](https://ollama.com/download) |
| Git | Repository management | [git-scm.com](https://git-scm.com/) |

## Quick Start

### 1. Setup Python environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Start external services
```powershell
# Start Qdrant vector database
docker run -d -p 6333:6333 qdrant/qdrant

# Pull & start DeepSeek model
ollama pull deepseek-coder
ollama run deepseek-coder
```

### 3. Clone your repository
```powershell
git clone https://bitbucket.org/your-org/backend.git repo
```

### 4. Index the repository
```powershell
python index_repo.py
# Or with custom path:
python index_repo.py --repo-path ./my-repo
```

### 5. Start the AI API server
```powershell
# Option A: Direct
uvicorn main:app --reload

# Option B: Using startup script
.\start.ps1
```

### 6. Test it
```
GET  http://localhost:8000/health
GET  http://localhost:8000/ask?question=How to call playlist API
POST http://localhost:8000/chat  {"question": "Show me the login endpoint"}
```

### 7. (Optional) Start Chat UI
```powershell
docker run -d -p 3000:8080 ghcr.io/open-webui/open-webui:main
# Open http://localhost:3000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check & status |
| `GET` | `/ask?question=...` | Ask via query parameter |
| `POST` | `/chat` | Ask via JSON body |
| `POST` | `/reindex` | Re-index the repository |
| `GET` | `/docs` | Swagger UI (auto-generated) |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `QDRANT_HOST` | `localhost` | Qdrant server host |
| `QDRANT_PORT` | `6333` | Qdrant server port |
| `COLLECTION_NAME` | `repo_index` | Vector collection name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `deepseek-coder` | LLM model name |
| `REPO_PATH` | `./repo` | Path to repository |

## Project Structure

```
ai-api-assistant/
├── main.py            # FastAPI backend server
├── index_repo.py      # Repository indexer script
├── requirements.txt   # Python dependencies
├── start.ps1          # Windows startup script
├── .env.example       # Environment config template
├── .gitignore
├── repo/              # Your cloned repository (git-ignored)
├── storage/           # Index metadata (git-ignored)
└── venv/              # Python virtual environment (git-ignored)
```
