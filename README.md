# is-recalled Backend
Python-based backend for the is-recalled-app

## Tech Stack
- Python 3.12. v3.13+ doesn't work with Datastax's `cassandra-driver` package.
- [FastAPI](https://fastapi.tiangolo.com/)
- [Cassandra](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/cassandra-quickstart.html)
- [Google Gemini](https://ai.google.dev/gemini-api/docs/quickstart)
- [Docker](https://www.docker.com/) and [docker-compose](https://docs.docker.com/compose/): for now, mostly intended for local development. Helps to create a local Cassandra cluster by installing Docker Desktop and running `docker-compose up` in the root of the directory.

## Setup Instructions
- `source ./.venv/bin/activate`
- Download and setup a local Cassandra cluster. Or just use docker-compose locally and run:
```bash
docker-compose up
```

## Sample curl Requests
- Get a list of recalls:
```bash
curl "http://localhost:8000/api/v1/recalls?limit=2"
```
- Save a recall notice from a a known recall publisher:
```bash
curl "http://localhost:8000/api/v1/recall" \
  -H 'Content-Type: application/json' \
  -X POST \
-d '{"url": "https://www.gov.uk/product-safety-alerts-reports-recalls/product-safety-report-charger-supplied-with-chentiaxia-electric-wrench-2506-0128"}'
```
