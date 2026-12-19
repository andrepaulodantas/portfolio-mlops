# PulseML

End-to-end MLOps model registry, experiment tracker, and drift monitor for production machine learning systems.

![PulseML dashboard](docs/screenshot.png)

PulseML is a portfolio project by **André Paulo Dantas de Araújo**. It combines a FastAPI control plane, a SQLite catalog, a statistical drift engine, and a Next.js operations dashboard.

## Architecture

```mermaid
flowchart LR
    UI[Next.js dashboard] -->|REST and SSE| API[FastAPI]
    API --> Registry[Model registry service]
    API --> Experiments[Experiment tracker]
    API --> Drift[Drift monitor]
    Registry --> DB[(SQLite catalog)]
    Experiments --> DB
    Drift --> Engine[PSI and KS engine]
    Engine --> DB
    Seed[Seeded experiments and telemetry] --> DB
```

The dashboard talks to FastAPI through a Next.js rewrite. Live drift simulations stream per-feature PSI and Kolmogorov-Smirnov scores from the backend while a batch is scored against the Production model.

## Key features

- Register model families and inspect versions in `Staging`, `Production`, and `Archived`.
- Promote a challenger to Production and automatically archive the incumbent serving version.
- Roll back Production to the most recent archived candidate.
- Compare experiment runs by hyperparameter and by accuracy, F1, ROC-AUC, and P95 latency.
- Compute Population Stability Index and two-sample KS statistics with NumPy and SciPy.
- Trigger a live drift batch and watch feature alerts update as each score is published.
- Persist registry state, runs, and drift telemetry in SQLite with realistic seed data.

## Tech stack

| Layer | Technology |
| --- | --- |
| API | Python 3.11+, FastAPI, SQLAlchemy, Pydantic |
| Drift engine | NumPy, SciPy |
| Persistence | SQLite |
| Dashboard | Next.js App Router, TypeScript, Tailwind CSS, Recharts |
| Quality | pytest, ESLint, Next.js production build |
| Delivery | Docker Compose, GitHub Actions, `scripts/start.sh` |

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Service health check |
| `GET` | `/api/overview` | Fleet KPIs and latest drift summary |
| `GET` | `/api/models` | List registered models and versions |
| `GET` | `/api/models/{model_id}` | Fetch one registered model |
| `POST` | `/api/models/{model_id}/versions/{version_id}/promote` | Move a version to Staging, Production, or Archived |
| `POST` | `/api/models/{model_id}/rollback` | Restore the previous Production version |
| `GET` | `/api/experiments` | List experiments and runs |
| `GET` | `/api/experiments/{experiment_id}` | Fetch one experiment |
| `POST` | `/api/experiments/compare` | Compare selected runs |
| `GET` | `/api/drift/latest` | Latest PSI and KS batch |
| `GET` | `/api/drift/history` | Drift history for charts |
| `POST` | `/api/drift/simulate` | Score a live batch against Production |
| `GET` | `/api/drift/simulate/stream` | Stream per-feature drift scores |

Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

## Local setup

Requirements: Python 3.11+, Node.js 22+, and npm.

```bash
git clone <repository-url>
cd portfolio-mlops
./scripts/start.sh
```

The startup script creates `backend/.venv`, installs backend and frontend dependencies, and launches both services:

- Dashboard: [http://127.0.0.1:3000](http://127.0.0.1:3000)
- API: [http://127.0.0.1:8000](http://127.0.0.1:8000)

### Manual startup

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

### Tests and production build

```bash
cd backend
source .venv/bin/activate
pytest -q

cd ../frontend
npm run lint
npm run build
```

### Docker Compose

```bash
docker compose up --build
```

## Project layout

```text
backend/app/api          HTTP routers
backend/app/services     Registry, experiments, seed data, drift engine
backend/app/models       SQLAlchemy models and Pydantic schemas
backend/tests            API and drift-engine tests
frontend/                Next.js dashboard
scripts/start.sh         Multi-service local startup
docs/screenshot.png      Dashboard screenshot
```

## Author

André Paulo Dantas de Araújo
