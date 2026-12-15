# 📖 SmartGrid Sentinel — Complete Knowledge Base

> **Version:** v1.3.1 | **Stack:** Python · FastAPI · Supabase · Scikit-learn · Leaflet · Vanilla JS  
> **Purpose:** AI-powered electricity theft detection platform for utility companies

---

## Table of Contents

1. [What is SmartGrid Sentinel?](#1-what-is-smartgrid-sentinel)
2. [The Problem It Solves](#2-the-problem-it-solves)
3. [How the System Works — Big Picture](#3-how-the-system-works--big-picture)
4. [Technology Stack](#4-technology-stack)
5. [Project File Structure](#5-project-file-structure)
6. [Database — Tables & Schema](#6-database--tables--schema)
7. [Backend — Python Modules](#7-backend--python-modules)
8. [API Endpoints](#8-api-endpoints)
9. [AI / ML Engine](#9-ai--ml-engine)
10. [Satellite Detection Engine](#10-satellite-detection-engine)
11. [Blockchain Evidence Ledger](#11-blockchain-evidence-ledger)
12. [Tract Theft Tracking](#12-tract-theft-tracking)
13. [IoT Data Simulator](#13-iot-data-simulator)
14. [Dashboard — 8 Pages Explained](#14-dashboard--8-pages-explained)
15. [How to Run the Project](#15-how-to-run-the-project)
16. [Environment Variables](#16-environment-variables)
17. [Data Flow — End to End](#17-data-flow--end-to-end)
18. [Key Design Decisions](#18-key-design-decisions)

---

## 1. What is SmartGrid Sentinel?

**SmartGrid Sentinel** is an **AI-powered electricity theft detection system** designed for utility companies (electricity boards, distribution companies). It monitors electricity consumers, detects suspicious patterns, and generates tamper-proof forensic evidence — all accessible through a real-time web dashboard.

### Core Capabilities
| Capability | Description |
|---|---|
| 🤖 **AI Risk Scoring** | Multi-model ML ensemble scores every consumer 0–100 for theft risk |
| 📡 **Satellite Cross-reference** | NASA VIIRS nighttime light data vs meter readings |
| ⚡ **Tract Energy Balance** | Tracks power loss across transmission lines |
| ⛓️ **Blockchain Evidence** | SHA-256 hash-chain seals forensic records permanently |
| 🧪 **Simulation Lab** | Interactive tool to simulate any theft scenario |
| 🌐 **Live Dashboard** | 8-page web dashboard with Leaflet/Esri GIS maps, minimal `252px` 8-module sidebar, Usage Graphs, `⌘K` Quick Jump, 4 Color Plates, Dark/Light mode, and landing DOSS menu |

---

## 2. The Problem It Solves

**Electricity theft** costs utilities billions of dollars per year. Common theft methods include:

- **Meter bypass** — wiring around the meter so consumption isn't recorded
- **Meter tampering** — reversing or slowing the meter disk
- **Illegal connections** — tapping the line before the meter
- **Meter reading fraud** — bribing meter readers

Traditional detection relies on periodic manual inspections — slow, expensive, and easy to evade.

**SmartGrid Sentinel** automates detection by:
1. Continuously analyzing meter reading patterns with ML
2. Cross-checking ground consumption vs. NASA satellite nighttime radiance
3. Monitoring energy balance across entire transmission tracts
4. Sealing all evidence in a blockchain for court-admissible records

---

## 3. How the System Works — Big Picture

```
Smart Meters / IoT  →  Supabase DB  →  FastAPI Backend  →  Dashboard
       ↓                                      ↓
  meter_readings               ┌─────────────┴──────────────┐
  (voltage, current,           │                            │
   power_factor, kWh)     ML Engine               Satellite Engine
                          (RF + GBM +              (NASA VIIRS data
                           Autoencoder)             or simulator)
                               ↓                            ↓
                          risk_scores          satellite_observations
                               ↓                            ↓
                          Evidence Ledger ← Blockchain hash-chain
                          (chain_blocks)
```

### Step-by-Step Flow
1. **Data comes in**: Smart meter readings (or IoT simulator) → `meter_readings` table
2. **ML scores it**: Every consumer is scored by 3 AI models → `risk_scores` table
3. **Satellite checks it**: NASA VIIRS radiance vs kWh usage → `satellite_observations` table
4. **Tract monitors it**: Energy balance across transmission lines → `tract_readings` table
5. **Human reviews it**: Dashboard shows ranked priority queue of suspicious consumers
6. **Evidence sealed**: Investigator seals a case → blockchain hash-chain → `chain_blocks` table
7. **Verification**: Anyone can verify a sealed case hash has not been tampered with

---

## 4. Technology Stack

### Backend
| Layer | Technology |
|---|---|
| **Web Framework** | FastAPI 0.111.0 (Python) |
| **ASGI Server** | Uvicorn (`uvicorn[standard]==0.29.0`) |
| **Database** | Supabase (PostgreSQL hosted) |
| **DB Client** | `supabase-py` ≥ 2.0 (thread-local client pooling) |
| **ML** | Scikit-learn (RandomForest, GradientBoosting, MLPRegressor) |
| **Data Processing** | Pandas, NumPy |
| **Model Persistence** | Joblib |
| **HTTP Client** | HTTPX (async Groq REST API), Requests (sync NASA EarthData) |
| **AI Reports, Notice Picker & Chat** | Groq API via `app/gemini_ai.py` (`DEFAULT_GROQ_MODEL = "groq/compound"`, configurable `GROQ_MODEL`, `_to_clean_str()` list normalization) |

### Frontend (Dashboard)
| Layer | Technology |
|---|---|
| **Structure** | Vanilla HTML5 (8 pages under `/ui/`) |
| **Styles** | Vanilla CSS (`shared.css` — 2,923 lines) |
| **Logic** | Vanilla JavaScript (`shared.js` — 978 lines + per-page modules) |
| **Maps & Charts** | Leaflet 1.9.4 + `leaflet.heat` + Esri ArcGIS tiles + Chart.js |
| **Appearance** | Dark (default) / Light mode + 4 live Color Plates (`Aurora Emerald`, `Obsidian Cyber`, `Evening Sunset`, `Abyssal Copper`) |

### Infrastructure
| Service | Purpose |
|---|---|
| **Supabase** | 10-table PostgreSQL database + REST API |
| **NASA EarthData LAADS DAAC** | VIIRS VNP46A1 nighttime radiance data |
| **Groq API** | LLM for FIR-ready forensic reports & interactive copilot chat |

---

## 5. Project File Structure

```text
smartgrid-sentinel/
│
├── app/                        ← Backend Python package
│   ├── main.py                 ← FastAPI app, 43 route handlers / 41 OpenAPI paths (2,455 lines) + parallel _dir_cache & /ui/ no-store
│   ├── database.py             ← Supabase queries, bulk telemetry & models across 10 tables (883 lines)
│   ├── ml_engine.py            ← 3-model AI ensemble (RF + GBM + Autoencoder)
│   ├── features.py             ← 9-feature engineering from meter readings (date-anchored)
│   ├── satellite.py            ← NASA VIIRS detection engine, Earthdata Cloud auth helpers & fusion (486 lines)
│   ├── blockchain.py           ← SHA-256 hash-chain evidence ledger
│   ├── tract_engine.py         ← Transmission line energy balance analysis
│   ├── iot_simulator.py        ← Synthetic meter, tract, and satellite seeder (322 lines)
│   ├── day_night_classifier.py ← Zero-schema Daytime / Nighttime / 24x7 theft classifier + V/I helper (283 lines)
│   ├── terms_doc.py            ← Pure-Python A4 PDF & Word (.docx) rulebook generator (432 lines)
│   └── gemini_ai.py            ← Async Groq LLM reporter, Notice Clause Picker & chat copilot (304 lines)
│
├── dashboard/                  ← Frontend (mounted at /ui/)
│   ├── landing.html            ← Platform Showcase (default /: Live Radar, subtle 3D tilt, 4-layer explorer, DOSS nav, tester)
│   ├── index.html              ← Command Center (compact hero KPIs, priority queue, module deck)
│   ├── consumer.html           ← Consumer Risk Monitor (Leaflet/Esri map, scoring, AI report, async-safe seal)
│   ├── tract.html              ← Tract Theft Tracker (energy balance flow, reading simulator, async-safe seal)
│   ├── satellite.html          ← Satellite Analysis (theme-aware Night VIIRS Leaflet map, on-demand orbital scans)
│   ├── consumers.html          ← Consumers & Notices (1,000-meter directory, Monthly grid, Terms PDF/Word & AI notices)
│   ├── evidence.html           ← Evidence Ledger (SHA-256 verification, 8-block chain preview, seal tract/consumer)
│   ├── simulate.html           ← Theft Simulation Lab (9 sliders, Day/Night card, Usage graphs, Groq AI report & chat)
│   ├── shared.css              ← Minimal elevated design system (Dark/Light + 4 Plates, clean 252px sidebar — 2,923 lines)
│   ├── shared.js               ← Shared chrome (`FEATURE_LOGOS`, `brand-logo.png`, `openPrintableDossier`, Plates, DOSS menu, Ctrl+K/B)
│   ├── brand-logo.png          ← Custom 512x512 PNG brand emblem & browser tab favicon across all 8 HTML pages + dossiers & notices
│   └── favicon.svg             ← Compatibility architectural vector SVG icon kept on disk
│
├── data/
│   └── models/                 ← Saved ML model files
│       └── ensemble.joblib     ← Trained AI ensemble
│
├── supabase_migration.sql      ← Run ONCE to create all 10 DB tables
├── requirements.txt            ← All Python dependencies
├── .env                        ← Secret keys (NOT committed to git)
├── .env.example                ← Template for environment setup
│
├── import_csv_data.py          ← CSV -> Supabase importer + ML retrainer
├── seed_sat_final.py           ← Resilient satellite data seeder (retry logic)
├── reseed.py / reseed_fast.py  ← Consumer + meter reading reseeders
├── batch_score.py              ← Bulk AI scoring script
├── verify.py                   ← Blockchain verification script
├── check_connections.py        ← Live API key verifier (Supabase service + publishable, Groq AI, NASA Earthdata Cloud)
├── check_nasa.py               ← NASA EarthData token JWT/Earthdata Cloud asset + simulator diagnostic
├── check_health.py             ← System health checker (44 checks across deps, DB, ML, modules & 12 dashboard assets)
├── check_pipeline.py           ← End-to-end live API pipeline test suite
├── dashboard_fix.py            ← UTF-8 / emoji symbol cleanup utility for simulate.html
│
├── KNOWLEDGE.md                ← This file
├── PRD.md                      ← Product Requirements Document
├── README.md                   ← Setup and usage guide
└── SYSTEM_DESIGN.md            ← System design, workflows, API map & DB schema
```

---

## 6. Database — Tables & Schema

All data lives in **Supabase PostgreSQL**. There are **10 tables** total:

### `consumers` — Electricity customers
```
consumer_code       TEXT PRIMARY KEY    e.g. "CONS-0001"
name                TEXT                consumer's name
zone                TEXT                geographic zone (A, B, C...)
latitude            DOUBLE PRECISION    GPS latitude
longitude           DOUBLE PRECISION    GPS longitude
transformer_id      TEXT                which transformer serves them
contracted_load_kw  DOUBLE PRECISION    sanctioned/allowed load in kW
```

### `meter_readings` — Raw smart meter data
```
id              BIGSERIAL PRIMARY KEY
consumer_code   TEXT (FK → consumers)
timestamp       TIMESTAMPTZ
voltage         DOUBLE PRECISION    volts
current         DOUBLE PRECISION    amperes
power_factor    DOUBLE PRECISION    0.0 – 1.0
kwh             DOUBLE PRECISION    units consumed in this reading period
temperature     DOUBLE PRECISION    ambient temperature
```

### `transformer_loads` — Substation input power
```
id              BIGSERIAL PRIMARY KEY
transformer_id  TEXT
timestamp       TIMESTAMPTZ
input_kwh       DOUBLE PRECISION    total energy supplied by this transformer
```

### `risk_scores` — AI ensemble output
```
consumer_code       TEXT (FK → consumers)
timestamp           TIMESTAMPTZ
rf_score            DOUBLE PRECISION    Random Forest (0–100)
xgb_score           DOUBLE PRECISION    Gradient Boosting (0–100)
autoencoder_score   DOUBLE PRECISION    Anomaly detection (0–100)
ensemble_score      DOUBLE PRECISION    Weighted average (0–100)
risk_band           TEXT                Normal / Suspicious / High Risk / Critical
explanation         TEXT                Human-readable explanation of why score is high
```

### `evidence_records` — Sealed theft cases
```
case_id             TEXT PRIMARY KEY    e.g. "CASE-CONS0023-20260910"
consumer_code       TEXT (FK)
timestamp           TIMESTAMPTZ
risk_score          DOUBLE PRECISION
detection_type      TEXT                "ML Ensemble" / "Satellite" / "Hybrid"
ai_model_version    TEXT
evidence_hash       TEXT                SHA-256 hash of evidence data
block_index         INTEGER             Position in the blockchain
status              TEXT                OPEN / SEALED / VERIFIED
```

### `satellite_observations` — NASA VIIRS cross-reference
```
consumer_code   TEXT (FK → consumers)
timestamp       TIMESTAMPTZ
satellite_date  TEXT                    date of satellite pass
radiance        DOUBLE PRECISION        nW/cm²/sr nighttime light intensity
cloud_cover_pct DOUBLE PRECISION        0–100% (high = unreliable reading)
expected_kwh    DOUBLE PRECISION        computed from radiance formula
actual_kwh      DOUBLE PRECISION        from meter reading
mismatch_pct    DOUBLE PRECISION        (expected-actual)/expected × 100
satellite_score DOUBLE PRECISION        0–100 satellite theft risk score
mismatch_status TEXT                    Normal / Suspicious / High Risk / Critical
data_source     TEXT                    "NASA" or "SIMULATED"
fused_score     DOUBLE PRECISION        ML ensemble + satellite blended score
```

### `supply_nodes` — Electrical substations/feeders
```
node_code     TEXT PRIMARY KEY    e.g. "NODE-A1"
name          TEXT
zone          TEXT
latitude      DOUBLE PRECISION
longitude     DOUBLE PRECISION
capacity_kw   DOUBLE PRECISION    maximum supply capacity
```

### `transmission_tracts` — Wire segments substation → meter
```
tract_code          TEXT PRIMARY KEY
supply_node_code    TEXT (FK → supply_nodes)
consumer_code       TEXT (FK → consumers)
length_km           DOUBLE PRECISION
expected_loss_pct   DOUBLE PRECISION    normal technical loss e.g. 5%
active              INTEGER             1 = active
```

### `tract_readings` — Daily tract energy balance logs
```
id                  BIGSERIAL PRIMARY KEY
tract_code          TEXT (FK → transmission_tracts)
timestamp           TIMESTAMPTZ
supply_kwh          DOUBLE PRECISION    power injected at feeder head
received_kwh        DOUBLE PRECISION    power billed at consumer meter
technical_loss_kwh  DOUBLE PRECISION    expected resistive line loss
theft_kwh           DOUBLE PRECISION    unexplained kWh delta
theft_pct           DOUBLE PRECISION    theft_kwh / supply_kwh × 100
status              TEXT                Normal / Suspicious / High Risk / Critical
```

### `chain_blocks` — Blockchain hash-chain
```
index           INTEGER PRIMARY KEY    sequential: 0, 1, 2, 3...
timestamp       TEXT
data            TEXT                   JSON-encoded evidence payload
previous_hash   TEXT                   hash of block[index-1]
hash            TEXT                   SHA-256(this block's full content)
```

---

## 7. Backend — Python Modules

### `app/main.py` (2,455 lines)
- Defines ALL **43 FastAPI route handlers** across **42 URL paths** (`GET /` redirect to `/ui/landing.html`, `/health`, and 41 `/api/*` operations — **41** documented OpenAPI paths, **42** OpenAPI operations)
- Mounts `dashboard/` at `/ui` with `_no_cache_ui` middleware (`Cache-Control: no-store`, strips `etag` / `last-modified`)
- `_collect_directory_profiles()` uses parallel `ThreadPoolExecutor(max_workers=6)` over thread-local Supabase queries + a 45-second `_dir_cache` (invalidated on notice/score/tract mutations via `_invalidate_dir_cache()`)
- On server startup (`lifespan`): loads ML model synchronously → seeds DB & auto-scores missing consumers in a background thread

- `app/main.py` also houses `_build_transformer_clusters()` for **Transformer Theft-Ring Clustering** (`GET /api/transformers/clusters`, `GET /api/transformers/{transformer_id}/cluster`): groups consumers by `transformer_id`, computes `unaccounted_kwh = input_kwh - metered_sum - 0.05 * input_kwh`, and assigns `RING DETECTED` (`flagged >= 2` and `avg_risk_score >= 42.0` or `unaccounted_pct >= 12.0`), `ELEVATED` (`flagged >= 1` or `avg_risk_score >= 28.0`), or `NORMAL`.

### `app/database.py` (883 lines)
- All Supabase CRUD and bulk query helpers (`get_latest_transformer_loads_bulk`, `get_latest_meter_kwh_bulk`, `get_latest_meter_telemetry_bulk`, `get_tract_by_consumer`, batched `.in_()` queries inside `get_avg_kwh_for_transformer()`, etc.) across **10 tables**
- Pydantic models: `Consumer`, `MeterReading`, `RiskScore`, `EvidenceRecord`, `SatelliteObservation`, `TransmissionTract`, `TractReading`
- `_get_supabase()` — thread-local Supabase client pool (`threading.local()`) avoiding shared HTTP/2 connection races across worker threads
- Anchored history queries (`get_tract_readings`, `get_satellite_history`) bound lookback windows to the latest stored reading timestamp instead of wall-clock time
- `init_db()` — ensures seeded consumers, supply nodes, and tracts on first run

### `app/day_night_classifier.py` (283 lines)
- **Zero-schema-change** temporal classifier sorting every active anomaly (and `/api/simulate` scenario) into **`Daytime Thief`**, **`Nighttime Thief`**, **`24x7 Continuous Bypass`**, or **`Compliant`** (`compliant`, `day`, `night`, `continuous`)
- `get_tract_weekday_sunday_stats(db)` — compares Mon–Sat weekday feeder deficit vs. Sunday deficit per tract (`weekday_theft_pct` vs `sunday_theft_pct`)
- `classify_theft_schedule(...)` & `compute_vi_mismatch(...)` — blends weekday/Sunday deltas, NASA VIIRS night mismatch, `night_current_ratio`, Ohm's Law V/I discrepancy, inductive `power_factor_avg`, and Autoencoder flags to emit `day_score`, `night_score`, `recommended_raid_window`, and diagnostic bullets

### `app/terms_doc.py` (432 lines)
- Pure-Python standard-library (`zlib`, `zipfile`, `xml.sax.saxutils`) document builder consuming `get_detection_terms()`
- `build_terms_pdf(terms)` — renders multi-page styled A4 PDF (`%PDF-1.4`) served inline at `GET /api/terms/pdf`
- `build_terms_docx(terms)` — builds complete Word `.docx` OOXML archive served at `GET /api/terms/docx`

### `app/ml_engine.py`
- `load_or_train_ensemble()` — loads `ensemble.joblib` or trains fresh from synthetic data
- `score_consumer(features_dict)` — returns `{rf_score, xgb_score, autoencoder_score, ensemble_score}`
- `generate_synthetic_dataset(n=4000)` — creates balanced training set
- Model file: `data/models/ensemble.joblib`

### `app/features.py`
Extracts **9 engineered features** from raw meter readings for the ML model:
1. `avg_kwh_7d` — recent 7-day average
2. `avg_kwh_prior_30d` — 30-day historical baseline
3. `pct_drop_recent_vs_baseline` — sudden drop = theft signal
4. `night_current_ratio` — high night current without billing = bypass
5. `voltage_current_mismatch` — electrical inconsistency = tamper
6. `power_factor_avg` — distorted PF = bypass/tamper
7. `power_factor_std` — unstable PF = illegal connection
8. `load_vs_contracted_ratio` — using far less than contracted
9. `transformer_loss_share` — excess unexplained line loss

### `app/satellite.py` (486 lines)
- `analyse_consumer_satellite(lat, lon, date, actual_kwh, contracted_load_kw, is_theft_sim)`
- `fuse_scores(ensemble_score, satellite_score, satellite_confidence=1.0)` → 60% ML + 40% satellite weighted by cloud confidence (`1 - cloud_cover_pct/100`)
- `classify_mismatch(pct)` → Normal / Suspicious / High Risk / Critical
- `explain_mismatch(...)` → human-readable explanation bullets
- `decode_nasa_jwt(token)`, `discover_vnp46a1_asset_url()`, `validate_nasa_token(token)` → decode NASA EarthData JWT claims/expiry and verify Bearer auth (`Range: bytes=0-0`) against protected CMR `VNP46A1` Earthdata Cloud `.h5` assets (used by `check_connections.py` and `check_nasa.py`)
- Fallback: deterministic harmonic VIIRS simulator (`data_source="SIMULATED"`) when tokens are absent or LAADS v2 returns `0` granules post-cloud migration

### `app/blockchain.py`
- `add_block(evidence_hash, metadata)` → appends new block to `chain_blocks`
- `verify_chain()` → validates entire chain integrity
- `verify_evidence(block_index, current_evidence)` → VERIFIED or TAMPERED
- Hash function: `SHA256(index + timestamp + data + previous_hash)`

### `app/tract_engine.py`
- `analyze_reading(tract_code, supply_kwh, received_kwh, length_km, expected_loss_pct)`
- Formula: `theft_kwh = supply_kwh - received_kwh - technical_loss_kwh`
- `aggregate_tract_history(readings)` → trends over time

### `app/iot_simulator.py`
- `run_seed(db, consumers)` → generates 35 days of meter, tract, and satellite readings
- 20% of consumers get realistic theft patterns
- Timestamps anchored to reading time (not server time)

### `app/gemini_ai.py` (304 lines)
- Async `httpx` client calling Groq's OpenAI-compatible REST endpoint (`DEFAULT_GROQ_MODEL = "groq/compound"`, runtime `.env` lookup)
- Built-in `429` `Retry-After` backoff and fallback chain (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`)
- `generate_case_report(context)` → FIR-ready investigation report used by `/api/ai/report` (`consumer.html` & `simulate.html`)
- `recommend_notice_classification(profile, fallback)` → chooses Sec 135 / Sec 126 / Compliance Clearance + tailored legal reason via Groq JSON output (`_to_clean_str()` normalizes Groq list/dict `reason` responses cleanly into strings)
- `chat_with_assistant(messages, context)` → interactive multi-turn copilot used by `/api/ai/chat` (`simulate.html`)

---

## 8. API Endpoints (43 Route Handlers / 41 OpenAPI Paths)

### Consumer, Directory, Monthly Monitoring & Risk Scoring
| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/consumers` | List all consumers |
| GET | `/api/consumers/directory` | Parallel-cached 1,000-consumer directory (`status_filter`, `zone`, `schedule`, `search`, `limit`) |
| GET | `/api/consumers/{code}/readings` | Meter reading history |
| GET | `/api/consumers/{code}/monthly` | Per-consumer calendar-month supply, metered usage, voltage/PF & theft breakdown |
| GET | `/api/monitoring/monthly` | Grid-wide & per-substation monthly supply/consumption/theft rollup (`zone`, `node_code`) |
| POST | `/api/consumers/{code}/ai-notice-recommend` | Groq AI + ML telemetry selector for statutory notice section & legal reason |
| POST | `/api/consumers/{code}/notice` | Dispatch & persist official theft / clearance notice (`data/notices.json`, `201`) |
| GET | `/api/notices` | List dispatched notices (newest first) |
| GET | `/api/score/{code}` | Run + store AI ensemble score + Day/Night schedule classification |
| GET | `/api/day-night/summary` | Grid-wide Daytime, Nighttime & 24x7 Bypass counts + top suspects |
| GET | `/api/detection-terms` | Authoritative ML, tract, VIIRS, ring, Day/Night & legal notice rules |
| GET | `/api/terms/pdf` | Stream official Terms & Parameters A4 PDF rulebook (`terms_doc.py`) |
| GET | `/api/terms/docx` | Download official Terms & Parameters Word `.docx` rulebook (`terms_doc.py`) |
| GET | `/api/risk/heatmap` | Consumer GPS + risk scores for Leaflet map |
| GET | `/api/priority-queue` | Inspection list (highest risk first) |
| POST | `/api/simulate` | Score hypothetical 9-feature parameters + Day/Night schedule (stateless) |
| GET | `/api/transformers/clusters` | Spatial transformer theft-ring clusters & deficit stats |
| GET | `/api/transformers/{transformer_id}/cluster` | Detailed peer cluster for one distribution transformer |

### AI Assistant (Groq LLM)
| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/ai/status` | Check Groq key & configured model availability |
| POST | `/api/ai/report` | Generate FIR-ready theft investigation report |
| POST | `/api/ai/chat` | Interactive multi-turn forensic copilot chat |

### Satellite
| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/satellite/scan` | Batch satellite scan across consumers |
| GET | `/api/satellite/heatmap` | Consumer GPS + latest satellite mismatches |
| GET | `/api/satellite/{code}` | Single consumer latest satellite analysis |
| POST | `/api/satellite/scan/{code}` | On-demand fresh VIIRS scan & fused score update |
| GET | `/api/satellite/{code}/history` | Anchored satellite radiance vs meter history |

### Tracts & Supply
| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/supply-nodes` | All substation supply nodes |
| GET | `/api/tracts` | All tracts + latest readings |
| POST | `/api/tracts` | Create a new transmission tract (`201`) |
| GET | `/api/tracts/alerts` | Tracts exceeding Suspicious loss threshold |
| GET | `/api/tracts/{tract_code}` | Single tract detail + anchored 30-day history |
| GET | `/api/tracts/{tract_code}/balance` | Latest tract energy-balance calculation |
| POST | `/api/tracts/{tract_code}/reading` | Ingest a live tract reading (`201`) |
| POST | `/api/tracts/{tract_code}/evidence` | Seal tract evidence into blockchain (`201`) |

### Evidence / Blockchain
| Method | Endpoint | What it does |
|---|---|---|
| POST | `/api/evidence/{code}` | Seal consumer evidence → add to `chain_blocks` |
| GET | `/api/evidence/verify/{case_id}` | Re-hash + verify case integrity (`VERIFIED`/`TAMPERED`) |
| POST | `/api/evidence/tamper-test` | Non-destructive SHA-256 tamper simulation |
| GET | `/api/evidence` | List all sealed evidence records |
| GET | `/api/blockchain/chain` | Full hash chain (all blocks) |
| GET | `/api/blockchain/blocks` | Latest N blocks from `chain_blocks` |

### System & Root
| Method | Endpoint | What it does |
|---|---|---|
| GET | `/` | Redirects to `/ui/landing.html` |
| GET | `/api/dashboard/summary` | Command-center & sidebar KPI summary |
| GET | `/health` | Server, ML ensemble & blockchain liveness probe |
| GET | `/docs` | Swagger interactive API docs |

---

## 9. AI / ML Engine

### Three Models Combined

#### Model 1: Random Forest (`rf_score`)
- Supervised classification on 9 features
- Trained on 4,000 synthetic samples
- Strong at: non-linear patterns, feature importance, resistant to overfitting

#### Model 2: Gradient Boosting (`xgb_score`)
- Supervised classification (GBM; swap to XGBoost by installing `xgboost`)
- Strong at: sequential/cumulative consumption patterns, high precision

#### Model 3: Autoencoder (`autoencoder_score`)
- **Unsupervised anomaly detection** using MLPRegressor
- Learns to reconstruct "normal" meter patterns
- High reconstruction error = anomaly = potential novel theft method
- Catches patterns the labeled training data NEVER saw

### Ensemble Formula
```
ensemble = 0.35 × rf + 0.35 × xgb + 0.30 × autoencoder
```

### Risk Bands
| Score Range | Band | Color |
|---|---|---|
| `< 30.0` | Normal | 🟢 Green |
| `30.0 – 59.9` | Suspicious | 🟡 Yellow |
| `60.0 – 79.9` | High Risk | 🟠 Orange |
| `>= 80.0` | Critical | 🔴 Red |

### Day Thief vs. Night Thief Schedule Classifier (`app/day_night_classifier.py`)
- Evaluates already-collected feeder, VIIRS, and meter features (**zero DB schema migration**):
  - **Daytime Thief (`day`)**: Mon–Sat weekday feeder deficit exceeds Sunday deficit, inductive PF `< 0.84`, or daytime feeder deficit occurs while NASA VIIRS nighttime signal stays Normal → recommends **Weekday Daytime Raid (10:30 AM – 4:30 PM)**.
  - **Nighttime Thief (`night`)**: NASA VIIRS night radiance mismatch `!= Normal` or `night_current_ratio > 0.34` → recommends **Nighttime Vigilance Patrol (9:30 PM – 2:30 AM)**.
  - **24x7 Continuous Bypass (`continuous`)**: Both `day_score >= 38` and `night_score >= 34` (or Critical ML + High/Critical feeder loss) → immediate disconnection & raid.
  - **Compliant (`compliant`)**: Consumer within normal tolerance on both AI Ensemble (`< 30`) and Tract Balance (`< 3.0%`).

---

## 10. Satellite Detection Engine

### Core Hypothesis
> **High nighttime radiance + Low kWh recorded = Meter bypass**

### Data Source
- **NASA VIIRS VNP46A1** — Daily nighttime radiance, 500m resolution
- Unit: `nW/cm²/sr`
- Free from NASA EarthData (requires free account + token in `.env`)
- **Auto-fallback to simulator** if no token is set

### Detection Formula
```
expected_kwh = 0.45 × radiance + 1.20
mismatch_pct = (expected_kwh − actual_kwh) / expected_kwh × 100
```

### Mismatch → Status
| Mismatch % | Status |
|---|---|
| < 15% | Normal |
| 15 – 35% | Suspicious |
| 35 – 60% | High Risk |
| ≥ 60% | Critical |

### Score Fusion
```
fused_score = 0.60 × ml_ensemble_score + 0.40 × satellite_score
```
Cloud cover >80% = observation flagged as unreliable.

---

## 11. Blockchain Evidence Ledger

### Why Blockchain?
Utility companies need **court-admissible evidence** that was not altered after sealing. A normal database row can be edited by any admin. A hash-chain makes tampering mathematically detectable.

### Block Structure
```json
{
  "index": 42,
  "timestamp": "2026-09-10T03:21:00Z",
  "data": {
    "case_id": "CASE-CONS0023-20260910",
    "consumer_code": "CONS-0023",
    "ensemble_score": 87.4,
    "detection_type": "Hybrid ML+Satellite"
  },
  "previous_hash": "d7e4a1b2c3...",
  "hash": "SHA256(index + timestamp + data + previous_hash)"
}
```

### Properties
- **Genesis block** (index 0): `previous_hash = "0" × 64`
- **Append-only**: no deletes, no edits
- **Self-referential**: each block's hash covers the previous block's hash
- **Cascade failure**: changing block N invalidates blocks N+1, N+2, ...

### Verification Workflow
1. Retrieve original block from `chain_blocks` table
2. Re-compute evidence hash from current data
3. If `computed_hash == stored_hash` → **VERIFIED ✅**
4. If different → **TAMPERED ❌**

### Live Tamper Attack Simulator, Usage Graphs & Printable FIR Dossier
- **Non-Destructive Tamper Simulation (`POST /api/evidence/tamper-test`):** `_reconstruct_case_payload()` rebuilds the exact payload sealed at creation time (`THEFT-*` consumer cases or `TRACT-*` feeder cases), verifies the untouched SHA-256 hash matches `sealed_hash` (`original_verified: true`), applies a reversible field mutation in memory (`tampered_risk_score` or `tampered_theft_kwh` / `tampered_status`), and proves the mutated SHA-256 breaks (`tampered_verified: false`) without editing Supabase rows.
- **Printable Court / Field-Inspection FIR Dossiers & Theft Notices (`openPrintableDossier()`, `openPrintableNotice()`, `buildReportUsageGraphSvg()` in `dashboard/shared.js`):** Launches clean print-ready sheets featuring `/ui/brand-logo.png`, embedded **Consumer Electricity Usage Graphs** (Last 30 readings + 30d/7d dashed baselines, monthly Supplied/Consumed/Deficit bar charts, or simulated 30d→7d step charts), deterministic `15x15` SVG verification matrix (`_buildVerificationMatrixSvg()`), Day/Night Schedule card, 5-model score grid, all 9 engineered electrical signals, Groq FIR Markdown / legal notice terms, and SHA-256 block receipt.

---

## 12. Tract Theft Tracking

### What is a Tract?
A tract = one segment of wire from a supply substation to a consumer's meter.

### Energy Balance
```
supply_kwh          = energy injected at the substation
received_kwh        = energy recorded at the consumer meter
technical_loss_kwh  = length_km × expected_loss_factor  (normal wire loss)
theft_kwh           = supply_kwh − received_kwh − technical_loss_kwh
theft_pct           = theft_kwh / supply_kwh × 100
```

### Tract Status Bands
| Theft % | Status |
|---|---|
| `< 3.0%` | Normal |
| `3.0% – 9.9%` | Suspicious |
| `10.0% – 19.9%` | High Risk |
| `>= 20.0%` | Critical |

---

## 13. IoT Data Simulator

Since real smart meters aren't connected, the simulator generates **realistic synthetic data**.

### Theft Pattern Injection (20% of consumers)
- kWh drops 40–70% suddenly (theft start)
- Power factor distorted: 0.5–0.7 (normal: 0.85–0.98)
- High night current ratio
- Voltage-current mismatch present
- Transformer loss share elevated

### Seeder Scripts
| Script | What it does |
|---|---|
| `reseed.py` | Re-seeds 1,000 consumers + meter readings + tracts |
| `reseed_fast.py` | Faster version with fewer readings |
| `seed_sat_final.py` | Seeds satellite observations with retry + exponential backoff |
| `batch_score.py` | Runs AI ensemble on all consumers in bulk |

---

## 14. Dashboard — 8 Pages Explained

All 8 pages share `shared.css` + `shared.js` + `brand-logo.png` (`favicon.svg` kept on disk for compatibility):
- **Upper-Right Interactive Appearance Switcher:** Dark (default) / Light toggle plus **4 live Color Combination Plates** (**Aurora Emerald** default, **Obsidian Cyber**, **Evening Sunset**, **Abyssal Copper**) persisted via `localStorage`.
- **Clean Header + Landing-Only DOSS Mega-Menu:** `landing.html` renders `brand-logo.png` + interactive `Modules`, `Detection`, and `Forensics` DOSS dropdowns (with official Terms PDF/Word links placed cleanly in the footer); inner workspace pages keep an uncluttered `62px` bar with single-line truncated titles, `⌘K` Quick Jump palette (`Ctrl+K`), live `API` status pill, `Plates`, Dark/Light toggle, and refresh timer — with no redundant `Terms & Parameters` shortcut in navbars or sidebars (`data-doc="terms-pdf"` removed).
- **Minimal Full-Height `252px` 8-Module Left Sidebar (across 7 inner workspace pages):** Evenly distributed rows filling full viewport height with `brand-logo.png` top emblem and custom `FEATURE_LOGOS` emblems (`Home` + 7 feature workspaces), concise 1-line descriptions, crisp `3px` `var(--accent)` active indicator bar, compact lower `Grid Telemetry` card (`Nodes`, `Critical`, `Cases`, `⌘K Jump`, `↻ Sync`), bottom `BLOCKCHAIN OK · N blocks` pill, and smooth `Ctrl+B` / `«` / `◧` collapse toggle.

### ✨ `landing.html` — Platform Showcase Homepage (default `/`)
- **Live Zone Radar Preview (`#miniRadar`)** with `All | Threats | Substations` live filter pills, subtle conic radar sweep, hover inspection tooltips, and click-to-map navigation
- **Minimal Hero, Motion & Fusion Showcase:** Clean `--hero-grad` ambient hero headline, subtle cursor-driven **3D perspective tilt** on radar & module cards (honoring `prefers-reduced-motion`), staggered reveal animations (`data-reveal`), interactive **Multi-Signal Fusion Showcase (`#fusionShowcase`)** with live SVG flow + `POST /api/simulate` scenario tabs, and minimal architectural footer (with `/api/terms/pdf` & `/api/terms/docx` rulebook links)
- **Interactive 4-Stage Pipeline Explorer** & **6-Module Operational Deck**
- **Inline `POST /api/simulate` Quick Tester** to score electrical signals directly from the homepage

### 🏠 `index.html` — Command Center
- **Compact summary hero** with live `API`, `ML`, and `BLOCKCHAIN` status indicators
- **Live Day Thief vs. Night Thief strip** (`GET /api/day-night/summary`) linking directly into filtered queues on `consumers.html?schedule=day|night|continuous`
- **Risk band breakdown** and quick-launch module deck across detection layers
- **Priority inspection queue** (`/api/priority-queue`) ranked highest-to-lowest risk

### 👤 `consumer.html` — Consumer Risk Monitor
- **Interactive Leaflet + `leaflet.heat` GIS Map** powered by watermark-free **Esri ArcGIS** basemap tiles (`Dark/Light Canvas`, `World Imagery Satellite`, `Cyber Grid`), supply-node overlays, **`🔗 Rings`** spatial Transformer Theft-Ring cluster lines (`/api/transformers/clusters`), and GPS auto-tour mode
- **Click-to-score, Day/Night Schedule & Peer Accomplices:** RF score, GBM score, Autoencoder score, weighted Ensemble score, `buildDayNightScheduleCard()`, Peer Cluster card (`TXF-XX` siblings), and 9-feature explanation
- **Groq AI Investigation Report, Embedded Usage Graphs, Printable FIR Dossier & Seal:** Formal FIR modal (`POST /api/ai/report`) & one-click **Printable FIR Dossier** (`openPrintableDossier()`), both embedding `buildReportUsageGraphSvg()` consumer electricity trends & verification matrix SVG, plus async-safe **"Seal Evidence"** (`POST /api/evidence/{code}`)

### 👥 `consumers.html` — Consumers, Monthly Monitoring & Theft Notices
- **1,000-Consumer Directory & `#1 Highest Theft` Spotlight:** Backed by parallel `ThreadPoolExecutor` queries + 45s `_dir_cache` (`GET /api/consumers/directory`), filter tabs (`All | Normal | Alert | Monthly | Notices`), Zone filter & Day/Night schedule selector
- **Per-Consumer & Grid Monthly Electricity Monitoring:** Calendar-month supply/consumption/voltage/PF/theft breakdown (`GET /api/consumers/{code}/monthly` & `GET /api/monitoring/monthly`)
- **Notice Terms Card, Why Thief or Not Matrix & 🤖 AI Auto-Picker:** Collapsible rule card with **📄 PDF** (`/api/terms/pdf`) & **📝 Word** (`/api/terms/docx`) downloads, Groq + ML statutory clause classifier (`POST /api/consumers/{code}/ai-notice-recommend`), persistent JSON ledger (`data/notices.json`, `GET /api/notices`), and **Printable Notice PDF** (`openPrintableNotice()`) with embedded consumer usage graphs

### ⚡ `tract.html` — Tract Theft Tracker
- **Animated energy flow diagram** (substation → technical loss → consumer meter)
- **Tract list** ranked by theft %, with node filter & alerts view
- **Anchored 30-day trend sparkline**, live reading simulator (`POST /api/tracts/{tract_code}/reading`), and async-safe **Seal Tract Evidence** button

### 🛰️ `satellite.html` — Satellite Analysis
- **Interactive Leaflet Night VIIRS Heatmap** with Esri imagery, night mode filter, and theme-aware map background (`var(--surface-2)`)
- **On-demand orbital scans** (`POST /api/satellite/scan/{code}` with error toast recovery & empty-observation `!dRes.ok` **Run Live Satellite Scan** fallback) and bulk divergence table
- **Anchored 35-day radiance chart** (`NASA` / `SIMULATED`), cloud-cover confidence indicator, and fused risk score

### ⛓️ `evidence.html` — Evidence Ledger
- **Clean KPI header** + **Generate Consumer Evidence**, **Verify Evidence Integrity** (`GET /api/evidence/verify/{case_id}` & `?verify=` URL auto-check), non-destructive **Tamper Attack Simulator** (`POST /api/evidence/tamper-test`), and themed **Seal Tract Evidence** (`#sealTractBtn`)
- **Recent Block Chain Strip** showing the latest **8** sealed blocks (`limit=8`, unlimited blocks persisted in `chain_blocks`) + latest 25 sealed evidence case cards (`VERIFIED` / `TAMPERED`)

### 🧪 `simulate.html` — Theft Simulation Lab & AI Copilot
- **9 interactive telemetry sliders** + pre-set theft scenarios (Normal / PF Manipulation / Meter Bypass / Illegal Hook) + live **Day/Night Schedule Classifier** card (`buildDayNightScheduleCard()`) scoring via `POST /api/simulate`
- **Wired Groq AI Copilot, FIR Modal & Printable Dossier with Usage Graphs:** `checkGroqStatus()` (`GET /api/ai/status`), `generateGroqReport()` (`POST /api/ai/report`) & `openPrintableDossier()` print export embedding simulated 30d→7d usage SVGs, plus multi-turn `sendAiChat()` (`POST /api/ai/chat`) with Markdown rendering and XSS sanitization

---

## 15. How to Run the Project

### Prerequisites
- Python 3.10+
- Supabase account (free tier)
- (Optional) Groq API key (AI reports & chat copilot)
- (Optional) NASA EarthData account (live VIIRS satellite data)

### Step 1 — Create Database
1. Go to [supabase.com](https://supabase.com) → New project
2. SQL Editor → paste `supabase_migration.sql` → Run (creates all 10 tables)
3. Copy your **Project URL** and **Service Role Key**

### Step 2 — Configure `.env`
```bash
cp .env.example .env
# Fill in your Supabase credentials (+ GROQ_API_KEY / GROQ_MODEL / NASA_EARTHDATA_TOKEN)
```

### Step 3 — Install & Run
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Step 4 — Open Dashboard
```text
http://127.0.0.1:8000
```

Server loads `ensemble.joblib`, starts FastAPI (`GET /` → `/ui/landing.html`, `/ui/*` mounted with `Cache-Control: no-store`), and background-seeds 1,000 consumers + 35 days of telemetry if empty.

### All Dashboard URLs
| Page | URL |
|---|---|
| Platform Showcase (Homepage) | `http://127.0.0.1:8000` (or `/ui/landing.html`) |
| Command Center | `http://127.0.0.1:8000/ui/index.html` |
| Consumer Risk Monitor | `http://127.0.0.1:8000/ui/consumer.html` |
| Consumers & Notices | `http://127.0.0.1:8000/ui/consumers.html` |
| Tract Theft Tracker | `http://127.0.0.1:8000/ui/tract.html` |
| Satellite Analysis | `http://127.0.0.1:8000/ui/satellite.html` |
| Evidence Ledger | `http://127.0.0.1:8000/ui/evidence.html` |
| Simulation Lab & AI Chat | `http://127.0.0.1:8000/ui/simulate.html` |
| Terms Rulebook (PDF / Word) | `http://127.0.0.1:8000/api/terms/pdf` · `/api/terms/docx` |
| API Docs (Swagger) | `http://127.0.0.1:8000/docs` |

---

## 16. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `SUPABASE_URL` | ✅ Yes | Your Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | ✅ Yes | Full database service role key |
| `MODEL_DIR` | Optional | Directory for `ensemble.joblib` (default: `./data/models`) |
| `NASA_EARTHDATA_TOKEN` | Optional | Live VIIRS nighttime radiance fetch |
| `GROQ_API_KEY` | Optional | Groq REST key for AI FIR reports & chat copilot |
| `GROQ_MODEL` | Optional | Model ID override (`.env.example` & `DEFAULT_GROQ_MODEL`: `groq/compound`; fallback `openai/gpt-oss-20b` / `openai/gpt-oss-120b`) |

> Without NASA token: VIIRS simulator runs automatically  
> Without Groq key: AI reports & chat return a graceful configuration message without disrupting core detection

---

## 17. Data Flow — End to End

```
── STARTUP ──────────────────────────────────────────────────────────
  load_or_train_ensemble()   → loads data/models/ensemble.joblib
  init_db()                  → seeds consumers + tracts if empty
  run_seed()                 → generates 35 days meter readings
  Auto-score all consumers   → writes to risk_scores table
  Server ready at :8000

── SCORING REQUEST ──────────────────────────────────────────────────
  Browser → GET /api/score/{code}
         → features.py: extract 9 features from meter_readings
         → ml_engine.py: RF + GBM + Autoencoder → ensemble_score
         → satellite.py: NASA/SIM → satellite_score → fused_score
         → Supabase: write to risk_scores + satellite_observations
         → JSON response to browser

── EVIDENCE SEALING ─────────────────────────────────────────────────
  Browser → POST /api/evidence/{code}
         → reads latest risk_score from Supabase
         → blockchain.py: compute hash → add_block()
         → Supabase: write to chain_blocks + evidence_records
         → JSON response with case_id + block_index

── VERIFICATION ─────────────────────────────────────────────────────
  Browser → GET /api/evidence/verify/{case_id}
         → reads original block from chain_blocks
         → recomputes hash from current data
         → if match → VERIFIED; if mismatch → TAMPERED
```

---

## 18. Key Design Decisions

| Decision | Reason |
|---|---|
| **Supabase** over SQLite | Cloud-hosted, REST API, free tier, no local DB server |
| **Vanilla JS** (no framework) | No build step, instant load, zero runtime dependencies |
| **Synthetic data generator** | Demo-ready without needing real utility company data |
| **Exponential backoff in seeder** | Handles Supabase free tier network instability |
| **Timestamps from reading time** | Avoids empty dashboard (not anchored to server boot time) |
| **3-model ensemble** | RF+GBM for known patterns; Autoencoder for novel theft |
| **60/40 ML/Satellite fusion** | ML is primary signal; satellite is cross-validation |
| **Blockchain in Supabase** | No external blockchain infra needed; tamper-proof via hashes |
| **Dark mode + 4 Color Plates default** | Upper-right appearance selector with `Aurora Emerald` default, 3 alternate plates, and Light/Dark toggle |
| **localStorage appearance state** | Both Color Plate and Dark/Light theme persist across all 8 pages |
| **Thread-local Supabase clients** | `_get_supabase()` isolates HTTP clients per worker thread (`threading.local()`) |
| **Parallel bulk directory cache** | `_collect_directory_profiles()` uses `ThreadPoolExecutor(max_workers=6)` + 45s `_dir_cache` invalidated on mutations |
| **Zero-schema Day/Night classifier** | Derives weekday/Sunday, VIIRS night & V/I signals from existing telemetry with zero DB schema changes |
| **Pure-Python PDF / DOCX exports** | `app/terms_doc.py` generates court/compliance rulebooks (`zlib` + `zipfile`) without LibreOffice/WeasyPrint |
| **No-store `/ui/*` middleware** | Prevents stale HTML/CSS/JS caching during live UI updates |
| **Zero-key Esri + Leaflet maps** | Replaces deprecated CARTO basemaps with theme-aware Esri Canvas / Imagery + `leaflet.heat` |
| **Minimal elevated chrome** | Clean `252px` 8-module sidebar, `⌘K` Quick Jump, landing-only DOSS dropdowns, PDF/Word links inside Notice Terms & footer, and clutter-free workspaces without scanlines |
| **Groq `429` backoff + model fallback** | Automatic `Retry-After` retry, `_to_clean_str()` list normalization, and model fallback keep AI reports, Notice Picker & chat resilient |
| **Resilient seeder (retry)** | Survives transient network drops on Supabase free tier |

---

*Last updated: December 2026 | SmartGrid Sentinel v1.3.1*
