# Lab 13 Demo Guide — TON-IoT Research Console

Everything needed to demonstrate the project to the instructor.

## 1. What is running

| Piece | Technology | Where |
|---|---|---|
| Research notebook | Python, scikit-learn, LightGBM, XGBoost, CatBoost, SHAP | `TON_IoT_Research_Benchmark.ipynb` |
| Backend API | Flask 3 | `backend/app.py` — `/health`, `/schema`, `/predict` |
| Frontend | Angular 22 + TypeScript | `frontend/` — dev server on :4200 |
| Containers | Dockerfiles + Compose | `backend/Dockerfile`, `frontend/Dockerfile`, `compose.yaml` |
| CI | GitHub Actions | `.github/workflows/ci.yml`, `docker-build.yml` |
| Pages | Static Angular build | GitHub Pages at `/DevOps/` |
| Paper | LaTeX | `paper/main.tex` → `paper/main.pdf` |

## 2. Local demo (no Docker)

```powershell
# Terminal 1 — API
python -m pip install -r backend/requirements.txt
python -m pip install -r backend/requirements-models.txt
python backend/app.py

# Terminal 2 — UI
cd frontend
npm ci
npm start
```

Open http://localhost:4200 → **Load sample** → **Analyze flow**.
Direct API check: `Invoke-RestMethod http://127.0.0.1:5000/health`

## 3. Docker demo

```powershell
docker compose up --build -d
docker compose ps          # both containers Up, ports 4200/5000
docker compose logs -f     # optional
docker compose down        # stop
```

Open http://localhost:4200 — the containerized Angular dev server proxies
`/api` to the `backend` service (`frontend/proxy.conf.docker.json`).
`./backend/models` is mounted into the container, so a trained bundle is
picked up automatically.

## 4. GitHub demo

- Repo: https://github.com/MAbdullahFawad/DevOps
- Actions tab: `Research console CI` (pytest + Angular build) and
  `Full Stack Docker Build` (`docker compose build`) — both green.
- Pages: https://mabdullahfawad.github.io/DevOps/ — static frontend.

## 5. Architecture

```
 TON_IoT_Research_Benchmark.ipynb
   (trains 8 models, exports ton_iot_best_model.pkl + CSVs + figures)
        │  writes backend/models/, backend/test_payload.json, paper/figures/
        ▼
 ┌──────────────┐   /api/* (proxy.conf.docker.json)   ┌──────────────┐
 │  frontend/   │ ──────────────────────────────────► │  backend/    │
 │  Angular 22  │   GET /health /schema /sample       │  Flask 3     │
 │  :4200       │   POST /predict                     │  :5000       │
 └──────────────┘                                     └──────────────┘
        │                                                   │
        └── docker compose up --build  (Dockerfiles + compose.yaml)
        │
        ▼
 GitHub ── push ──► Actions: CI (pytest + ng build) ──► docker-build.yml
        │                                          └──► Pages (static UI)
        ▼
 paper/main.tex + generate_tables.py ──► tectonic ──► paper/main.pdf
```

## 6. Research demo

- Open `TON_IoT_Research_Benchmark.ipynb` — 8 models, binary + 10-class,
  per-class, calibration, SHAP, efficiency, bootstrap, publication figures.
- `paper/main.pdf` — compiled paper; `paper/figures/` — 300-dpi figures.
- Result CSVs at repo root: `final_results_table.csv`,
  `binary_model_comparison.csv`, `per_class_results.csv`,
  `class_weight_sensitivity.csv`, `compact_feature_crossmodel.csv`,
  `bootstrap_macro_f1.csv`, `feature_importance.csv`.

## 7. Talking points

- 8 model families compared under one stratified 80/20 protocol (seed 42).
- Identity-leakage audit removes IP/session fields before training.
- MITM (~0.5% of flows) is the hardest class — Macro-F1 reported, not just
  accuracy.
- New vs. prior work: +3 model families, class-weight sensitivity,
  cross-model compact features, paired bootstrap, deployment-cost profile.
- Everything reproducible: notebook → CSVs/figures → paper → API → UI →
  Docker → CI → Pages.
