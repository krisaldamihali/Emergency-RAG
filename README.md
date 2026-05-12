# RAG-Powered Emergency Response System

A professional, high-performance Retrieval-Augmented Generation (RAG) system designed to provide immediate, documented instructions for emergency response and first aid.

## Features

- **Bilingual Support**: Specifically tuned for English and Albanian emergency documentation.
- **State-of-the-Art RAG**: Uses Google Gemini for embeddings and LLM generation.
- **Fast Retrieval**: Powered by FAISS for lightning-fast similarity search.
- **Session Memory**: Maintains conversation context for follow-up questions.
- **Premium UI**: Modern, responsive dark-mode interface with glassmorphism aesthetics.
- **Source Transparency**: Every answer includes the source documents used for generation.

## Project Structure

```text
├── app/                  # Backend Flask application
│   ├── routes/           # API endpoints
│   ├── services/         # Core RAG logic (Embedder, Retriever, Generator)
│   └── utils/            # Document loading and chunking utilities
├── data/                 # Raw markdown documents
├── frontend/             # UI Templates and Static files
├── scripts/              # Ingestion pipeline scripts
├── vector_store/         # FAISS index and metadata
├── run.py                # Application entry point
└── requirements.txt      # Python dependencies
```

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file based on `.env.example` and add your Google API Key:
```env
GOOGLE_API_KEY=your_actual_key_here
```

### 3. Build the Vector Index
Run the ingestion script to process the documents in the `data/` folder:
```bash
python scripts/ingest.py
```

### 4. Run the Application
```bash
python run.py
```
Access the system at `http://localhost:5000`.

## Documentation
The system is grounded in official emergency procedures. It will only answer based on the provided context to ensure safety and accuracy.
