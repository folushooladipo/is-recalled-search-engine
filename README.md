# is-recalled Backend
Python-based backend for the is-recalled-app

## Tech Stack
- Python 3.13+.
- [FastAPI](https://fastapi.tiangolo.com/)
- [Google Gemini](https://ai.google.dev/gemini-api/docs/quickstart)
- [Qdrant](https://qdrant.tech/) - Vector database for semantic search.
- [Milvus](https://milvus.io/) - Alternative vector database for semantic search.
- [Docker](https://www.docker.com/) and [docker-compose](https://docs.docker.com/compose/): for local development. You can create local Postgres and Milvus databases by installing Docker Desktop and running `docker-compose up` in the root of the directory.

## Setup Instructions
- `source ./.venv/bin/activate`
- Create a `.env` file with the following environment variables:
  ```
  GOOGLE_API_KEY=your_google_api_key_here
  DEFAULT_PG_DATABASE=postgres
  RECALL_DATA_PG_DATABASE=recall_data
  PG_HOST=localhost
  PG_PORT=5432
  PG_USERNAME=postgres
  PG_PASSWORD=postgres
  MILVUS_HOST=localhost
  MILVUS_PORT=19530
  ```
- Use docker-compose to start local Postgres and Milvus databases:
```bash
docker-compose up
```

## Sample curl Requests
- Get a list of recalls:
```bash
curl "http://localhost:8000/api/v1/recalls?limit=2"
```
- Save a recall notice from a known recall publisher:
```bash
curl "http://localhost:8000/api/v1/recall" \
  -H 'Content-Type: application/json' \
  -X POST \
-d '{"url": "https://www.gov.uk/product-safety-alerts-reports-recalls/product-safety-report-charger-supplied-with-chentiaxia-electric-wrench-2506-0128"}'
```
- Search recalls using Qdrant or Milvus (semantic search):
```bash
curl "http://localhost:8000/api/v1/recall/search/smart" \
  -H 'Content-Type: application/json' \
  -X POST \
-d '{"query": "electric tool safety", "limit": 3}'
```
