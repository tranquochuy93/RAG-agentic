# RAG-agentic

A multi-language RAG where an agent decides what to search for before it answers.
`api/` is FastAPI with Haystack. Text, metadata, vectors and the keyword index are in Elasticsearch.

There is no login, so run it on your own machine only.

## Run

```bash
docker compose up -d --build
cd api && uv run uvicorn app.main:app --port 8001
```

http://localhost:8001/health shows whether the API can reach Elasticsearch.

## Check

```bash
cd api && uv run pytest && uv run mypy app tests && uv run ruff check .
```
