# Development Setup

Requirements:

- Python 3.12+
- Node.js 22+
- Docker Desktop for PostgreSQL/pgvector

Commands:

```powershell
python -m pytest
python scripts/run_demo.py
uvicorn app.main:app --app-dir backend --reload
```

Optional Docker:

```powershell
docker compose up --build
```

