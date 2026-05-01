# AI Visibility Intelligence API

A simplified AI visibility + search intelligence pipeline as a RESTful Flask API.

## Features

- `POST /api/v1/profiles` register a business profile
- `POST /api/v1/profiles/{profile_uuid}/run` runs a 3-agent pipeline (discovery -> scoring -> recommendations)
- `GET /api/v1/profiles/{profile_uuid}/queries` list discovered queries with filtering + pagination
- `GET /api/v1/profiles/{profile_uuid}/recommendations` list content recommendations
- `POST /api/v1/queries/{query_uuid}/recheck` re-run scoring for a single query
- `GET /docs` Swagger UI
- `GET /openapi.json` OpenAPI 3.0 spec

## Architecture

- Flask app factory: `app.create_app()`
- Blueprints under `app/api`
- SQLAlchemy models under `app/models`
- Agents under `app/agents`
- Pipeline orchestrator under `app/services/pipeline.py`

### AI Provider

This implementation uses **OpenAI GPT-4o** for Agent 1 (Query Discovery) and Agent 3 (Content Recommendations).

### Real third-party data (search volume + competition + visibility)

Agent 2 uses **DataForSEO** for:

- search volume + competition proxy: `keywords_data/google_ads/search_volume/live`
- visibility proxy: checks if the target domain appears in Google organic top 20 using `serp/google/organic/live/advanced`

This SERP visibility is used as a pragmatic proxy for “appearing in AI answers”.

If you enable `ALLOW_MOCK_SERVICES=1`, the project will use deterministic mocked outputs for the LLM and DataForSEO so the application can run without credentials. For assessment-compliant runs, keep `ALLOW_MOCK_SERVICES=0` and provide real API credentials.

### Opportunity score formula

Implemented in `app/utils/scoring.py` as a [0,1] score combining:

- log-normalized search volume
- inverse competitive difficulty
- visibility gap (not visible => higher)
- commercial intent heuristic (best/vs/pricing/etc.)

## Setup (local)

1. Create venv and install dependencies

```bash
python -m venv .venv
. .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Create `.env` from `.env.example` and fill:

- `OPENAI_API_KEY`
- `DATAFORSEO_LOGIN` / `DATAFORSEO_PASSWORD`

If you do not have credentials yet, you can run in mock mode:

- set `ALLOW_MOCK_SERVICES=1`

3. Run migrations

```bash
set FLASK_APP=wsgi.py  # PowerShell: $env:FLASK_APP="wsgi.py"
flask db init
flask db migrate -m "init"
flask db upgrade
```

4. Run the API

```bash
python wsgi.py
```

### API Docs (Swagger)

- Swagger UI: `http://localhost:5000/docs`
- OpenAPI JSON: `http://localhost:5000/openapi.json`

## Setup (Docker Compose)

```bash
docker-compose up --build
```

If you want to run Docker without credentials, set `ALLOW_MOCK_SERVICES=1` in your `.env`.

For Docker + Postgres, set your `.env` database URL to:

`DATABASE_URL=postgresql://app:app@db:5432/ai_visibility`

### API Docs (Swagger)

Once the containers are running:

- Swagger UI: `http://localhost:5000/docs`
- OpenAPI JSON: `http://localhost:5000/openapi.json`

## Notes / tradeoffs

- Authentication is intentionally out of scope.
- The pipeline is synchronous (per assessment guidance).
- Agent 2 is designed to be resilient per-query (one failure does not abort scoring of other queries).

## Testing

Tests focus on agent JSON validation by mocking the LLM.

```bash
pytest
```
