1️⃣ System Overview (Local Setup)

You will run 5 services locally.

Local Machine
│
├ Repository (your QA backend code)
├ Vector Database (Qdrant)
├ AI Backend API (FastAPI)
├ Local LLM (Ollama + DeepSeek model)
└ Chat UI (OpenWebUI)

Flow:

User Question
     ↓
Chat UI
     ↓
AI API
     ↓
Vector DB Search
     ↓
Repository Code
     ↓
LLM generates answer
2️⃣ Install Required Tools
Install Python

Check:

python3 --version

If not installed:

sudo apt update
sudo apt install python3 python3-pip
Install Git
sudo apt install git

Check:

git --version
Install Docker

Docker will run:

Qdrant

OpenWebUI

Install:

sudo apt install docker.io

Start docker:

sudo systemctl start docker

Test:

docker --version
3️⃣ Install Ollama (Local LLM)

Ollama allows you to run LLM locally.

Install:

curl https://ollama.ai/install.sh | sh

Check:

ollama --version
4️⃣ Download AI Model

Run:

ollama pull deepseek-coder

Start model:

ollama run deepseek-coder

Now your local AI model is running.

5️⃣ Start Vector Database (Qdrant)

Run with Docker:

docker run -p 6333:6333 qdrant/qdrant

Check:

http://localhost:6333

Now your vector DB is running.

6️⃣ Create Project Folder

Create workspace.

mkdir ai-api-assistant
cd ai-api-assistant
7️⃣ Clone Your Backend Repository

Example:

git clone https://bitbucket.org/company/backend.git repo

Now structure:

ai-api-assistant
│
├ repo
│   ├ controllers
│   ├ dto
│   ├ services
│
└ ai-system
8️⃣ Create Python Virtual Environment
python3 -m venv venv

Activate:

source venv/bin/activate
9️⃣ Install AI Libraries
pip install fastapi
pip install uvicorn
pip install langchain
pip install llama-index
pip install qdrant-client
pip install sentence-transformers
pip install ollama
🔟 Create Repository Indexer

Create file:

index_repo.py

Example code:

from llama_index import SimpleDirectoryReader
from llama_index import VectorStoreIndex

documents = SimpleDirectoryReader("./repo").load_data()

index = VectorStoreIndex.from_documents(documents)

index.storage_context.persist()

print("Repository indexed successfully")

Run:

python index_repo.py

Now your repository is indexed.

1️⃣1️⃣ Create AI Backend API

Create file:

main.py

Code:

from fastapi import FastAPI
from llama_index import load_index_from_storage

app = FastAPI()

index = load_index_from_storage("storage")

@app.get("/ask")
def ask(question: str):

    query_engine = index.as_query_engine()

    response = query_engine.query(question)

    return {"answer": str(response)}
1️⃣2️⃣ Start AI Server

Run:

uvicorn main:app --reload

Server running:

http://localhost:8000
1️⃣3️⃣ Test Query

Open browser:

http://localhost:8000/ask?question=How to call playlist API

AI will read repo and answer.

1️⃣4️⃣ Install Chat Interface

Run OpenWebUI.

docker run -p 3000:8080 ghcr.io/open-webui/open-webui:main

Open:

http://localhost:3000

Now you get ChatGPT-like interface.

1️⃣5️⃣ Connect Chat UI to AI API

Configure OpenWebUI endpoint:

http://localhost:8000/ask

Now FE developers can ask:

Give curl for login API
1️⃣6️⃣ Auto Repository Sync

Create cron job:

crontab -e

Add:

*/10 * * * * cd ai-api-assistant/repo && git pull origin QA

Then re-run indexer.

1️⃣7️⃣ Local System Folder Structure

Final structure:

ai-api-assistant
│
├ repo
│
├ venv
│
├ index_repo.py
│
├ main.py
│
└ storage
1️⃣8️⃣ Local Testing Workflow

1️⃣ Start Ollama

ollama run deepseek-coder

2️⃣ Start Qdrant

docker run -p 6333:6333 qdrant/qdrant

3️⃣ Start AI API

uvicorn main:app --reload

4️⃣ Open Chat UI

http://localhost:3000
1️⃣9️⃣ Example Question

Developer asks:

How to call create playlist API?

AI answer:

POST /api/v1/playlist

curl -X POST https://qa-api.site.com/api/v1/playlist \
-H "Content-Type: application/json" \
-d '{
"title":"Test Playlist"
}'
🚀 Result

You now have a local AI assistant trained on your repository.

Capabilities:

✔ Reads backend code
✔ Generates CURL
✔ Explains parameters
✔ Provides API usage