# is-recalled Backend
Python-based backend for the is-recalled-app

## Tech Stack
- Python 3.13+.
- [FastAPI](https://fastapi.tiangolo.com/)
- [Google Gemini](https://ai.google.dev/gemini-api/docs/quickstart)
- [Qdrant](https://qdrant.tech/) - Vector database for semantic search.
- [Milvus](https://milvus.io/) - Alternative vector database for semantic search.
- [OpenTelemetry](https://opentelemetry.io/) - Observability and distributed tracing.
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
  
  # Optional: OpenTelemetry configuration
  OTEL_SERVICE_NAME=is-recalled-backend
  OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318/v1/traces
  OTEL_RESOURCE_ATTRIBUTES=service.name=is-recalled-backend,service.version=0.1.0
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

## OpenTelemetry Observability

The application is instrumented with OpenTelemetry to provide distributed tracing. The smart search endpoint is fully instrumented to track:

- **Request-level spans** for the `/api/v1/recall/search/smart` endpoint
- **Embedding generation spans** to track AI embedding creation time
- **Vector database search spans** for both Qdrant and Milvus operations
- **Search attributes** including query text, result counts, and database selection

### Traced Operations

The smart search endpoint captures the following traces:

1. **search_recalls** - Main endpoint span
   - Attributes: query, limit, database selection (qdrant/milvus)
   
2. **qdrant_search / milvus_search** - Database-specific search spans
   - Attributes: query, limit, results count
   
3. **qdrant_get_embedding / milvus_get_embedding** - AI embedding generation
   - Attributes: text length, embedding dimension
   
4. **qdrant_vector_search / milvus_vector_search** - Vector database operations
   - Attributes: database type, search parameters, result counts

### Setup

To enable OpenTelemetry tracing, configure the following environment variables in your `.env` file:

```bash
OTEL_SERVICE_NAME=is-recalled-backend
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318/v1/traces
```

For local development with a Jaeger instance, you can run:
```bash
docker run -d -p 4317:4317 -p 4318:4318 -p 16686:16686 jaegertracing/all-in-one:latest
```

Then access the Jaeger UI at `http://localhost:16686` to view your traces.
