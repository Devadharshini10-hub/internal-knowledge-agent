# Internal Knowledge Agent

A multi-agent RAG system powered by LangGraph + Groq + FAISS.

## Quick Start

### 1. Create virtual environment
```
python -m venv venv
```

### 2. Activate it
- Windows: `venv\Scripts\activate`
- Mac/Linux: `source venv/bin/activate`

### 3. Install dependencies
```
pip install -r requirements.txt
```

### 4. Add your Groq API key
Copy `.env.example` to `.env` and add your key:
```
GROQ_API_KEY=your_key_here
```
Get a free key at: https://console.groq.com

### 5. Start the backend
```
uvicorn api:app --reload
```

### 6. Open the UI
Open `app_ui.html` in your browser.
Backend must be running at http://127.0.0.1:8000

## Agent Pipeline
Router → Retrieval/Tool → Synthesizer → Verifier

## Endpoints
- GET /ask — Simple RAG
- GET /ask-stream — Streaming RAG  
- GET /ask-agent — Full multi-agent pipeline

## Roles
- Employee: access to policies, docs, ticket status (PII redacted)
- Manager: full access including PII and on-call schedules
