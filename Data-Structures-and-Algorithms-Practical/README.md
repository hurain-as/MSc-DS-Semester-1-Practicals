# IntelliBiz

IntelliBiz is a local business-data analytics project. Upload a CSV, XLSX, or JSON table, inspect its schema and quality, then explore summaries, category comparisons, visualizations, record search and ranking, formula results, and budget optimisation. Analytics → Budget Optimiser uses 0/1 knapsack to select eligible individual records under a user-defined budget and maximize their value. Normalized datasets and cleaning history are saved in a local SQLite database at `data/intellibiz.sqlite3`, so they survive API restarts. The original uploaded file is not retained. This is a single local workspace; it has no login or multi-user isolation.

The website uses React, TypeScript, and Vite in `frontend/`; its local FastAPI service is in `intellibiz_backend/`. The separate terminal menu and Pygame visualizer are academic demonstrations and run independently from the website.

## Project layout

- `frontend/` — website pages, components, API client, and frontend tests.
- `intellibiz_backend/` — FastAPI routes, SQLite-backed local dataset storage, analytics services, and API documentation.
- `dsa_visualizer/` — standalone Pygame screens for DSA demonstrations.
- Root-level Python modules and `main.py` — shared algorithms and the separate terminal menu.
- `data/` — the supplied Superstore dataset; `frontend/public/samples/` contains the fictional upload example.
- `docs/reports/` — current implementation and phase-mapping reports; `docs/archive/` holds dated reports and screenshots.
- Root `test_*.py` files and `frontend/src/**/*.test.*` — automated tests.

## Setup (Windows PowerShell)

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-backend.txt
```

In a second terminal, install the frontend dependencies:

```powershell
cd frontend
npm install
```

Start the API from the project root:

```powershell
.venv\Scripts\python.exe -m uvicorn intellibiz_backend.app:app --reload
```

Start the website from `frontend/` in another terminal:

```powershell
npm run dev
```

Open `http://127.0.0.1:5173`. The API health endpoint is `http://127.0.0.1:8000/api/health`, and interactive API documentation is at `http://127.0.0.1:8000/docs`.

## Website pages

| Route | Page | Use |
|---|---|---|
| `/` | Dashboard | Selected dataset overview and evidence-based metrics. |
| `/workspace` | Data Workspace | Upload, preview, search, clean and switch datasets. |
| `/profile` | Data Profile | Inspect inferred fields and quality findings. |
| `/analytics` | Analytics Studio | Numeric summaries, formulas, hierarchy, ranking, charts, and Budget Optimiser. |
| `/insights` | Business Insights | Descriptive findings and observed row-supported relationships. |
| `/investigator` | Decision Investigator | Compare groups and optional subgroup totals or averages. |
| `/reports` | Reports | Prepare and request a profile summary CSV download. |
| `/library` | Dataset Library | Review datasets saved in the local workspace. |

The active dataset selector is in the shared top bar. Upload a dataset in Data Workspace first; the selected dataset then drives the other analytical pages. Unknown URLs show a not-found page with a path back to Dashboard.

## Separate demonstrations

From the project root, launch the text menu:

```powershell
.venv\Scripts\python.exe .\main.py
```

Launch the graphical demonstrations separately:

```powershell
.venv\Scripts\python.exe .\dsa_visualizer\main.py
```

The terminal menu and Pygame visualizer are standalone programs, separate from the website. Website users access analysis through business workflows such as record search, ranking, formula analysis, relationship exploration, and Budget Optimiser. No separate algorithm catalogue is part of the website.

## Checks

Run backend and graphical smoke tests from the root:

```powershell
.venv\Scripts\python.exe -m unittest discover -v
```

Run frontend checks from `frontend/`:

```powershell
npm run typecheck
npm test
npm run build
```

`npm test` uses one worker to keep the UI tests deterministic in Windows environments with constrained process spawning. The integration script requires a running API: `npm run test:integration`.

## Documentation

See the [complete project documentation](docs/PROJECT_DOCUMENTATION.md), the [current final audit](docs/functional-completion-checklist.md), the [implementation snapshot](docs/reports/INTELLIBIZ_FINAL_IMPLEMENTATION_AND_VERIFICATION_REPORT.md), and the [Phase 1–4 website map](docs/reports/INTELLIBIZ_PHASES_DSA_WEBSITE_USE_CASE_REPORT.md). Older audits and screenshots are grouped under [docs/archive](docs/archive/). Backend limits and API details are in [intellibiz_backend/README.md](intellibiz_backend/README.md) and [docs/dataset-workflow.md](docs/dataset-workflow.md).
