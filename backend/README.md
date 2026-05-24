# ClauseVault Backend

FastAPI backend for ClauseVault. It stores contracts, chunks clauses, retrieves relevant text, extracts obligations, answers contract questions with citations, and exports Markdown/PDF summaries.

## Run

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Swagger: `http://127.0.0.1:8000/docs`

## Test

```powershell
python -m pytest -q
```

