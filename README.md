# ClauseVault: Contract & Obligation Tracker

ClauseVault is a full-stack web app for freelancers and small businesses to turn contract text into a practical obligation dashboard. Users can paste a contract, review extracted payment terms, deliverables, deadlines, renewal or termination clauses, risks, and ask contract questions grounded in retrieved clauses.

It is designed to demonstrate RAG-style retrieval, API-first backend engineering, structured outputs, citations, guardrails, persistence, exports, automated tests, and a polished React user experience.

## Real Use Case

A freelancer receives a client agreement and wants to quickly understand:

- When payment is due
- What deliverables are expected
- What happens if either party terminates
- Whether renewal or notice periods exist
- Which clauses create practical risk
- What questions should be clarified before signing

ClauseVault turns that contract into a structured dashboard and source-grounded Q&A flow.

## Features

- Contract paste/upload-style input
- Clause chunking and local keyword retrieval
- Obligation extraction with source citations
- Payment term extraction
- Renewal and termination tracking
- Practical risk flags
- Contract Q&A grounded in retrieved clauses
- Markdown summary export
- PDF summary export
- Saved contract history
- Mock provider by default so it works without API keys
- Optional OpenAI provider via environment variables
- SQLite persistence
- Pytest backend tests
- React/Vite frontend
- GitHub Actions CI

## Architecture

```mermaid
flowchart TD
    A[Contract Text] --> B[FastAPI Ingestion API]
    B --> C[Chunking Service]
    C --> D[SQLite Clause Store]
    E[Analyze or Ask Request] --> F[Retriever]
    D --> F
    F --> G[Prompt Template]
    G --> H[Mock or OpenAI Provider]
    H --> I[Structured Contract Output]
    I --> J[Guardrails]
    J --> K[React Dashboard]
    J --> L[Markdown / PDF Export]
```

## Tech Stack

- Frontend: React, Vite, TypeScript
- Backend: Python, FastAPI
- Database: SQLite via SQLAlchemy
- Retrieval: local keyword overlap over contract chunks
- Provider layer: mock by default, optional OpenAI
- Validation: Pydantic
- Testing: Pytest
- CI/CD: GitHub Actions
- Export: Markdown and PDF

## API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check API status and active provider |
| `POST` | `/api/contracts` | Create, index, and analyze a contract |
| `GET` | `/api/contracts` | List saved contracts |
| `GET` | `/api/contracts/{id}` | Get latest contract analysis |
| `POST` | `/api/contracts/{id}/analyze` | Re-run analysis |
| `POST` | `/api/contracts/{id}/retrieve` | Retrieve relevant clauses |
| `POST` | `/api/contracts/{id}/ask` | Ask a grounded contract question |
| `GET` | `/api/contracts/{id}/export.md` | Export Markdown summary |
| `GET` | `/api/contracts/{id}/export.pdf` | Export PDF summary |

## Run Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API docs:

```text
http://127.0.0.1:8000/docs
```

## Run Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Frontend:

```text
http://127.0.0.1:5177
```

## Run Tests

```powershell
cd backend
python -m pytest -q
```

## Mock Mode vs OpenAI Mode

Default local mode:

```env
AI_PROVIDER=mock
OPENAI_API_KEY=
```

Optional OpenAI mode:

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your_key_here
```

If OpenAI is not configured, ClauseVault continues using the deterministic mock provider.

## Example Contract Question

```json
{
  "question": "When is payment due?",
  "top_k": 5
}
```

Example answer:

```json
{
  "answer": "Payment is due within 15 days of invoice receipt. [Payment Terms, contract-1-chunk-1]",
  "citations": ["[Payment Terms, contract-1-chunk-1]"]
}
```

## Future Improvements

- File upload for `.txt`, `.md`, `.docx`, and PDF contracts
- Calendar reminders for renewal and payment deadlines
- Multi-user accounts and contract workspaces
- Stronger vector retrieval with embeddings
- Clause comparison across contract versions
- More advanced PDF report formatting

