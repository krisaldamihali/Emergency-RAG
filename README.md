# RAG-Powered Emergency Response System

Retrieval-Augmented Generation (RAG) application for emergency response and first-aid guidance. The app reads local markdown documents, builds a FAISS vector index, and answers questions using Google Gemini with source-backed context.

## Features

- English and Albanian emergency-response support
- Google Gemini embeddings and response generation
- FAISS-based semantic search
- Session memory for follow-up questions
- Flask API with a simple web interface
- Source-aware answers based on documents in `data/`

## Project Structure

```text
.
|-- app/                 # Flask backend
|   |-- routes/          # API endpoints
|   |-- services/        # RAG, retrieval, generation, memory
|   `-- utils/           # Document loading and chunking
|-- data/                # Local markdown documents, ignored by Git
|-- frontend/            # HTML, CSS, and JavaScript UI
|-- scripts/             # Ingestion scripts
|-- vector_store/        # Generated FAISS index, ignored by Git
|-- run.py               # Application entry point
|-- requirements.txt     # Python dependencies
`-- .env.example         # Environment variable template
```

## Requirements

- Python 3.10+
- Google AI / Gemini API key

## Setup

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux, macOS, or WSL:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your local environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Then edit `.env` and set your API key:

```env
GOOGLE_API_KEY=your_google_api_key_here
```

## Prepare Documents

Add emergency-response markdown files inside `data/`.

The `data/` folder is ignored by Git, so local knowledge-base files will not be committed accidentally.

## Build the Vector Index

Run ingestion after adding or changing documents:

```bash
python scripts/ingest.py
```

This creates the FAISS index and metadata inside `vector_store/`.

## Run the App

```bash
python run.py
```

Open:

```text
http://localhost:5000
```

## API Endpoints

Health check:

```http
GET /api/health
```

Ask a question:

```http
POST /api/ask
Content-Type: application/json

{
  "question": "What should I do during a kitchen fire?",
  "session_id": "demo-session",
  "top_k": 5
}
```

Clear a chat session:

```http
POST /api/clear
Content-Type: application/json

{
  "session_id": "demo-session"
}
```

## Notes

- `.env`, `data/`, `venv/`, and `vector_store/` are ignored by Git.
- Re-run `python scripts/ingest.py` whenever the documents in `data/` change.
- The system should be used as an informational assistant, not as a replacement for emergency services or professional medical advice.
