# 🏗️ SmartGrid Sentinel — System Design & Workflow

> **Version:** 1.3.1 | **Status:** Production-Ready | **Updated:** December 2026

---

## Table of Contents

1. [High-Level Architecture Overview](#1-high-level-architecture-overview)
2. [Component Breakdown](#2-component-breakdown)
3. [Data Flow Diagrams](#3-data-flow-diagrams)
4. [Detection Layer Workflows](#4-detection-layer-workflows)
5. [API Endpoint Map](#5-api-endpoint-map)
6. [Database Schema & Relationships](#6-database-schema--relationships)
7. [ML Ensemble Pipeline](#7-ml-ensemble-pipeline)
8. [Blockchain Evidence Ledger Workflow](#8-blockchain-evidence-ledger-workflow)
9. [Dashboard Page Workflows](#9-dashboard-page-workflows)
10. [Startup & Initialization Flow](#10-startup--initialization-flow)
11. [Technology Stack Summary](#11-technology-stack-summary)
12. [Security Boundaries](#12-security-boundaries)

---

## 1. High-Level Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                                    │
│                                                                         │
│  ┌──────────────────┐  ┌────────────────────┐  ┌─────────────────────┐ │
│  │  Smart Meters    │  │  CSV Historical    │  │  NASA VIIRS API     │ │
│  │  (IoT Devices)   │  │  (2014-2016 data)  │  │  VNP46A1 Nighttime  │ │
│  └────────┬─────────┘  └────────┬───────────┘  └──────────┬──────────┘ │
└───────────┼─────────────────────┼────────────────────────┼─────────────┘
            │                     │                          │
            ▼                     ▼                          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    SUPABASE (PostgreSQL Cloud DB)                        │
│                                                                         │
│  consumers | meter_readings | transformer_loads | supply_nodes          │
│  transmission_tracts | tract_readings | satellite_observations          │
│  risk_scores | evidence_records | chain_blocks                          │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      FASTAPI BACKEND  (app/)                            │
│                                                                         │
│  ┌──────────────┐  ┌─────────────────┐  ┌───────────────────────────┐  │
│  │ features.py  │→ │  ml_engine.py   │→ │  Risk Score  0 - 100      │  │
│  └──────────────┘  └─────────────────┘  └───────────────────────────┘  │
│  ┌──────────────────────────────────┐   ┌───────────────────────────┐  │
│  │       tract_engine.py            │→  │  Theft kWh / Theft %      │  │
│  └──────────────────────────────────┘   └───────────────────────────┘  │
│  ┌──────────────────────────────────┐   ┌───────────────────────────┐  │
│  │          satellite.py            │→  │  Fused Risk Score         │  │
│  └──────────────────────────────────┘   └───────────────────────────┘  │
│  ┌──────────────────────────────────┐   ┌───────────────────────────┐  │
│  │          blockchain.py           │→  │  SHA-256 Evidence Block   │  │
│  └──────────────────────────────────┘   └───────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    DASHBOARD  (/ui/ -> dashboard/)                      │
│                                                                         │
│  landing.html    → Platform Showcase (Live Radar, scroll reveal, tester)│
│  index.html      → Command Center (KPI summary, priority queue, deck)   │
│  consumer.html   → Consumer Monitor (Leaflet/Esri map, score, evidence) │
│  tract.html      → Tract Tracker (energy balance, animated flow, alerts)│
│  satellite.html  → Satellite Analysis (Night VIIRS map, divergence)     │
│  consumer.html   → Risk Monitor, Leaflet Map, Day/Night & Theft-Ring Radar │
│  consumers.html  → Consumer Directory, Monthly Grid, Terms & Notice Ledger  │
│  simulate.html   → Theft Simulation Lab (9 sliders, Day/Night, Groq AI chat) │
│  evidence.html   → Evidence Ledger (SHA-256 chain, block verification)  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Component Breakdown

| Module | File | Responsibility |
|---|---|---|
| **API Server** | `app/main.py` | FastAPI app, 43 route handlers (41 documented OpenAPI paths, 42 ops), parallel `ThreadPoolExecutor` + 45s `_dir_cache`, CORS, `/ui` no-store static server |
| **Feature Engineering** | `app/features.py` | Builds 9-feature vector per consumer from raw meter readings |
| **ML Ensemble** | `app/ml_engine.py` | RF + GBM + Autoencoder training, inference, and scoring (0-100) |
| **Tract Engine** | `app/tract_engine.py` | Energy balance: supply - received - technical_loss = theft_kwh |
| **Satellite Engine** | `app/satellite.py` | NASA VIIRS radiance fetch / deterministic simulator, Earthdata Cloud JWT & VNP46A1 `.h5` verification, mismatch score, fusion |
| **Blockchain** | `app/blockchain.py` | SHA-256 hash-chain in Supabase — add/verify evidence blocks |
| **Database** | `app/database.py` | Supabase (PostgreSQL) ORM across 10 tables with thread-local client isolation |
| **IoT Simulator** | `app/iot_simulator.py` | Seeds Supabase with 1,000 synthetic consumers, tracts & satellite observations |
| **Day/Night Classifier** | `app/day_night_classifier.py` | Zero-schema-change Daytime vs. Nighttime vs. 24x7 Continuous Bypass classifier + Ohm's Law V/I mismatch helper |
| **Terms Rulebook** | `app/terms_doc.py` | Pure-Python A4 PDF & Word `.docx` legal/threshold document builder (`build_terms_pdf`, `build_terms_docx`) |
| **Groq AI Reporter** | `app/gemini_ai.py` | Async `httpx` Groq REST client (`DEFAULT_GROQ_MODEL="groq/compound"`) for FIR reports, statutory Notice Classifier & copilot chat with `429` Retry-After backoff + fallback |
| **Dashboard** | `dashboard/*.html` | 8-page vanilla HTML/CSS/JS frontend with Leaflet/Esri GIS maps, minimal `252px` 8-module sidebar, Usage Graphs, `⌘K` Quick Jump, 4 Color Plates & landing DOSS navbar |

---

## 3. Data Flow Diagrams

### 3.1 End-to-End Detection Flow

```
Smart Meter Data
      │
      ▼
┌─────────────────────────────────┐
│   meter_readings (Supabase)     │
│   voltage, current, PF, kWh,   │
│   temperature, timestamp        │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│       features.py               │
│  Compute 9 engineered features  │
│  anchored to latest reading     │
└────────────────┬────────────────┘
                 │
        ┌────────┴──────────┐
        │                   │
        ▼                   ▼
┌───────────────┐   ┌───────────────────┐
│  ML Ensemble  │   │  Satellite Engine │
│  (3 models)   │   │  VIIRS / Sim      │
│  Score: 0-100 │   │  Score: 0-100     │
└───────┬───────┘   └────────┬──────────┘
        │                    │
        └────────┬───────────┘
                 │  Fusion Formula:
                 │  fused = 0.60 x ensemble
                 │        + 0.40 x satellite
                 │          x (1 - cloud/100)
                 ▼
┌─────────────────────────────────┐
│        Final Risk Score         │
│  Band: Normal / Suspicious /    │
│        High Risk / Critical     │
└────────────────┬────────────────┘
                 │
      ┌──────────┴──────────┐
      │                     │
      ▼                     ▼
┌───────────┐        ┌─────────────────┐
│ risk_score│        │ If score >= 60  │
│ stored in │        │ → Seal Evidence │
│ Supabase  │        │   Blockchain    │
└───────────┘        └─────────────────┘
```

### 3.2 Request-Response Flow (Consumer Scoring)

```
Browser / API Client
        │
        │  GET /api/score/{consumer_code}
        ▼
  FastAPI main.py
        │
        ├─→ database.py  →  get_consumer()         [Supabase SELECT]
        ├─→ database.py  →  get_meter_readings()   [Supabase SELECT]
        ├─→ features.py  →  build_features()       [CPU computation]
        ├─→ ml_engine.py →  ensemble.score()       [scikit-learn inference]
        ├─→ database.py  →  add_risk_score()       [Supabase INSERT]
        │
        └─→ JSON Response
              {
                "consumer_code": "C0042",
                "ensemble_score": 78.4,
                "risk_band": "High Risk",
                "rf_score": 82.1,
                "xgb_score": 76.5,
                "autoencoder_score": 74.2,
                "explanation": ["47% sudden drop vs baseline", ...],
                "model_version": "smartgrid-sentinel-ensemble-v1.0"
              }
```

---

## 4. Detection Layer Workflows

### Layer 1 — Consumer AI Ensemble

```
9 Raw Features (per consumer)
  ┌───────────────────────────────────────┐
  │ avg_kwh_7d                            │  ← Recent consumption (7-day avg)
  │ avg_kwh_prior_30d                     │  ← Baseline (30-day avg)
  │ pct_drop_recent_vs_baseline           │  ← Sudden drop → meter bypass signal
  │ night_current_ratio                   │  ← High night current → line tapping
  │ voltage_current_mismatch              │  ← V x I ≠ kWh → tampered meter
  │ power_factor_avg                      │  ← Low PF → non-linear/illegal load
  │ power_factor_std                      │  ← Unstable PF → intermittent bypass
  │ load_vs_contracted_ratio              │  ← Consistently under capacity
  │ transformer_loss_share                │  ← Unmetered draw on transformer
  └───────────────────────────────────────┘
               │
       StandardScaler.transform()
               │
     ┌─────────┼──────────┐
     ▼         ▼          ▼
 Random     Gradient    MLP Auto-
 Forest     Boosting    encoder
 (RF)       (GBM)       (anomaly)
     │         │          │
  0-100     0-100       0-100
     │         │          │
     └─────────┼──────────┘
               │  Weighted Average:
               │  score = 0.35 x RF + 0.35 x GBM + 0.30 x AE
               ▼
       Ensemble Score (0-100)
               │
    ┌──────────┼──────────────┐
    ▼          ▼              ▼
  < 30      30-59          60-79     ≥ 80
 Normal   Suspicious    High Risk  Critical
```

#### Layer 1B — Transformer Theft-Ring Cluster Radar

```text
GET /api/transformers/clusters  (or /api/transformers/{transformer_id}/cluster)
      │
      ├──► Group all consumers by transformer_id (bulk meter_readings + transformer_loads + risk_scores)
      ├──► unaccounted_kwh = max(0, input_kwh - metered_sum - 0.05 * input_kwh)
      └──► Ring Band:
             RING DETECTED : flagged >= 2 AND (avg_risk_score >= 42.0 OR unaccounted_pct >= 12.0)
             ELEVATED      : flagged >= 1 OR avg_risk_score >= 28.0
             NORMAL        : otherwise
```

### Layer 2 — Transmission Tract Energy Balance

```
Supply Node
    │
    │  supply_kwh (metered input at feeder head)
    │
    ▼
Transmission Line ──── Technical Loss (expected %)
    │
    │  received_kwh (metered at consumer end)
    ▼
Consumer Meter

Calculation:
  theft_kwh = supply_kwh − received_kwh − technical_loss_kwh
  theft_pct = theft_kwh / supply_kwh × 100

Risk Bands:
  < 3%   →  Normal
  < 10%  →  Suspicious
  < 20%  →  High Risk
  ≥ 20%  →  Critical
```

### Layer 3 — Satellite Multimodal Detection

```
NASA VIIRS VNP46A1
(or Offline Simulator)
        │
        │  Nighttime Radiance (nW/cm²/sr)
        │  at consumer GPS coordinates
        ▼
  radiance_to_expected_kwh()
  expected_kwh = 0.45 × radiance + 1.20
        │
        ▼
  compute_mismatch()
  mismatch_pct = (expected_kwh − actual_kwh) / expected_kwh × 100
  (cloud-cover confidence adjusted)
        │
        ▼
  Satellite Score (0-100)
  + Mismatch Band (Normal / Suspicious / High Risk / Critical)
        │
        ▼
  fuse_scores()
  fused = 0.60 × ensemble_score
        + 0.40 × satellite_score × (1 − cloud_pct/100)

Data Sources:
  ┌──────────────────┬──────────────────────────────────────┐
  │ NASA_EARTHDATA   │ JWT & CMR VNP46A1 .h5 auth verified  │
  │ TOKEN present    │ via check_nasa.py / satellite.py     │
  ├──────────────────┼──────────────────────────────────────┤
  │ Runtime Fallback │ LAADS v2 returns 0 VNP46A1 granules  │
  │ (or absent token)│ → calibrated deterministic harmonic  │
  │                  │   simulator (labeled "SIMULATED")    │
  └──────────────────┴──────────────────────────────────────┘
```

#### Layer 1C — Day Thief vs. Night Thief Schedule Classifier (`app/day_night_classifier.py`)

```text
Feeder Weekday (Mon–Sat) vs. Sunday Deficit + NASA VIIRS Night Mismatch + Meter Signals
      │
      ├──► day_score   ← weekday deficit > Sunday, inductive PF < 0.84, feeder deficit while VIIRS Normal
      ├──► night_score ← VIIRS night mismatch != Normal, night_current_ratio > 0.34, nocturnal spike
      └──► Schedule Classification:
             24x7 Continuous Bypass : day_score >= 38 AND night_score >= 34 (or Critical ML + High/Crit loss)
             Daytime Thief          : day_score >= 34 AND day_score >= night_score + 6
             Nighttime Thief        : night_score >= 30 AND night_score > day_score
             Compliant              : alert_state == Normal
```

### Forensic Extensions — Tamper Simulation, Printable Reports & Terms Rulebooks

```text
1. Live Blockchain Tamper Attack Simulator (POST /api/evidence/tamper-test)
   evidence_records + chain_blocks
         │
         ├──► _reconstruct_case_payload() → SHA-256 hash matches sealed hash (original_verified: true)
         └──► Single-field memory mutation (risk_score for THEFT-* | theft_kwh/status for TRACT-*)
                   → recomputed SHA-256 diverges (tampered_verified: false, DB untouched)

2. Printable Legal FIR Dossiers & Theft Notices (shared.js -> openPrintableDossier / openPrintableNotice)
   consumer.html / consumers.html / simulate.html ──► Print-ready white court sheet with:
         ├──► /ui/brand-logo.png emblem + consumer/zone/transformer metadata + verification URL
         ├──► buildReportUsageGraphSvg() (Last 30 readings + 30d/7d dashed baselines, monthly bars, or 30d→7d sim profile)
         ├──► Deterministic 15x15 verification matrix SVG (_buildVerificationMatrixSvg) + Day/Night Schedule card
         └──► 5-model score grid + 9 engineered signals + Groq FIR / Legal Notice prose + SHA-256 block receipt

3. Pure-Python Official Terms & Parameters Documents (app/terms_doc.py)
   GET /api/detection-terms ──┬──► build_terms_pdf()  ──► GET /api/terms/pdf  (inline A4 PDF)
                              └──► build_terms_docx() ──► GET /api/terms/docx (Word .docx OOXML)
```

---

## 5. API Endpoint Map

### Core & AI Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Redirects to `/ui/landing.html` |
| `GET` | `/health` | DB + ML + blockchain liveness probe |
| `GET` | `/docs` | FastAPI auto-generated Swagger UI |
| `GET` | `/api/ai/status` | Groq AI configuration & active model status |
| `POST` | `/api/ai/report` | Generate FIR-ready theft investigation report via Groq LLM |
| `POST` | `/api/ai/chat` | Interactive multi-turn Groq AI investigation copilot |

### Consumer, Directory, Monthly Monitoring & Scoring

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/consumers` | List consumers (basic identity & GPS list) |
| `GET` | `/api/consumers/directory` | Parallel `ThreadPoolExecutor` + 45s `_dir_cache` directory with zone, status, `schedule` (`day`/`night`/`continuous`), search & reasons |
| `GET` | `/api/consumers/{code}/readings` | Raw meter history for one consumer |
| `GET` | `/api/consumers/{code}/monthly` | Per-consumer calendar-month supply, metered usage, voltage/PF & theft breakdown |
| `GET` | `/api/monitoring/monthly` | Grid-wide & per-substation monthly supply/consumption/theft rollup (`zone`, `node_code`) |
| `POST` | `/api/consumers/{code}/ai-notice-recommend` | ML telemetry + Groq AI statutory clause picker (Sec 135 / Sec 126 / Clearance) |
| `POST` | `/api/consumers/{code}/notice` | Dispatch & persist official electricity notice to `data/notices.json` (`201`, invalidates cache) |
| `GET` | `/api/notices` | List dispatched electricity theft & clearance notices |
| `GET` | `/api/score/{code}` | Run AI ensemble + Day/Night schedule classification → store + return score |
| `GET` | `/api/day-night/summary` | Grid-wide Daytime, Nighttime & 24x7 Continuous Bypass counts + top suspects |
| `GET` | `/api/detection-terms` | Authoritative thresholds, 7 anomaly parameters, Day/Night rules & legal notice clauses |
| `GET` | `/api/terms/pdf` | Stream official Terms & Parameters A4 PDF rulebook (`terms_doc.py`) |
| `GET` | `/api/terms/docx` | Download official Terms & Parameters Word `.docx` rulebook (`terms_doc.py`) |
| `GET` | `/api/risk/heatmap` | Consumer GPS coordinates + latest risk scores (Leaflet overlay) |
| `GET` | `/api/priority-queue` | Inspection queue ranked by risk score (desc) |
| `POST` | `/api/simulate` | Stateless score + Day/Night schedule classification from raw 9-feature dict |
| `GET` | `/api/transformers/clusters` | Transformer-grouped peer clusters, deficit kWh & theft-ring status |
| `GET` | `/api/transformers/{transformer_id}/cluster` | Detailed peer accomplice cluster for one distribution transformer |
| `GET` | `/api/dashboard/summary` | Command-center & sidebar KPI summary |

### Tract (Energy Balance)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/supply-nodes` | List substation supply nodes |
| `GET` | `/api/tracts` | All tracts with latest energy-balance readings |
| `POST` | `/api/tracts` | Create a new transmission tract (`201`) |
| `GET` | `/api/tracts/alerts` | Tracts flagged above Suspicious loss threshold |
| `GET` | `/api/tracts/{tract_code}` | Single tract details + anchored 30-day reading history |
| `GET` | `/api/tracts/{tract_code}/balance` | Latest tract energy-balance calculation |
| `POST` | `/api/tracts/{tract_code}/reading` | Ingest a live supply/received reading (`201`) |
| `POST` | `/api/tracts/{tract_code}/evidence` | Seal tract loss evidence to blockchain (`201`) |

### Satellite

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/satellite/scan` | Bulk satellite scan (all consumers, no N+1) |
| `GET` | `/api/satellite/heatmap` | Consumer GPS coordinates + latest satellite mismatch |
| `GET` | `/api/satellite/{code}` | Single-consumer satellite analysis |
| `POST` | `/api/satellite/scan/{code}` | On-demand fresh VIIRS scan & fused score computation |
| `GET` | `/api/satellite/{code}/history` | Anchored historical radiance vs meter telemetry chart |

### Blockchain Evidence

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/evidence/{code}` | Seal consumer risk score as blockchain block |
| `GET` | `/api/evidence/verify/{case_id}` | Re-hash + verify tamper status (`VERIFIED` / `TAMPERED`) |
| `POST` | `/api/evidence/tamper-test` | Non-destructive SHA-256 tamper simulation against sealed block |
| `GET` | `/api/evidence` | Full list of sealed evidence records |
| `GET` | `/api/blockchain/chain` | Full SHA-256 hash chain + integrity verification |
| `GET` | `/api/blockchain/blocks` | Latest N blocks in `chain_blocks` |

---

## 6. Database Schema & Relationships

```
supply_nodes (node_code PK)
      │
      │ 1 : N
      ▼
transmission_tracts (tract_code PK)
  ├── supply_node_code FK → supply_nodes
  └── consumer_code FK ──────────┐
                                 │
consumers (consumer_code PK) ◄──┘
  ├── zone, latitude, longitude
  ├── contracted_load_kw
  └── transformer_id
       │
       │ 1 : N                          1 : N
       ├──────────────────────────────────────────────┐
       ▼                                              ▼
meter_readings                           satellite_observations
  ├── consumer_code FK                     ├── consumer_code FK
  ├── timestamp                            ├── timestamp
  ├── voltage, current, power_factor       ├── radiance
  ├── kwh, temperature                     ├── cloud_cover_pct
  └── [used by features.py]               ├── expected_kwh, actual_kwh
                                           └── mismatch_pct

transformer_loads                        tract_readings
  ├── transformer_id                        ├── tract_code FK
  ├── timestamp                             ├── timestamp
  └── input_kwh                            ├── supply_kwh, received_kwh
                                           ├── theft_kwh, theft_pct
                                           └── status

risk_scores                              evidence_records
  ├── consumer_code FK                     ├── case_id (PK)
  ├── timestamp                            ├── consumer_code FK
  ├── rf_score, xgb_score                  ├── risk_score
  ├── autoencoder_score                    ├── evidence_hash
  ├── ensemble_score                       ├── block_index FK → chain_blocks
  └── risk_band                            └── status

chain_blocks
  ├── index (PK)
  ├── timestamp
  ├── data (JSON: evidence_hash + metadata)
  ├── previous_hash
  └── hash (SHA-256)
```

---

## 7. ML Ensemble Pipeline

### Training Workflow

```
generate_synthetic_dataset()          OR      Real smart-meter CSV
  4,000 rows × 9 features                     import_csv_data.py
  Balanced: ~50% theft, ~50% normal
         │
         ▼
  StandardScaler.fit_transform(X)
         │
         ├──────────────────────────────────────────┐
         │                                          │
         ▼                                          ▼
  RandomForestClassifier              GradientBoostingClassifier
  n_estimators=200, max_depth=8       n_estimators=200, depth=3
  class_weight="balanced"             learning_rate=0.1
  .fit(X_scaled, y)                   .fit(X_scaled, y)
         │                                          │
         └──────────────────────┐                   │
                                │                   │
                                ▼                   │
                    MLPRegressor (Autoencoder)       │
                    hidden=(6, 3, 6), relu           │
                    Trained ONLY on normal rows      │
                    (y == 0) to learn "normal"       │
                    .fit(X_normal, X_normal)         │
                                │                   │
                                └─────────┬─────────┘
                                          │
                                          ▼
                                  joblib.dump() → data/models/ensemble.joblib
```

### Inference Workflow

```
Consumer Feature Dict (9 values)
         │
         ▼
  StandardScaler.transform(x)
         │
         ├──────────────────────────────────────────┐
         │                                          │
         ▼                                          ▼
  RF.predict_proba(x)[1] × 100     GBM.predict_proba(x)[1] × 100
  rf_score (0-100)                  xgb_score (0-100)
         │                                          │
         │    Autoencoder:                          │
         │    recon = AE.predict(x_scaled)          │
         │    err   = MSE(x_scaled, recon)          │
         │    pct_rank = percentile(err, baseline)  │
         │    ae_score = min(100, pct_rank × 100)   │
         │                 │                        │
         └────────┬────────┘                        │
                  │ ←───────────────────────────────┘
                  ▼
         Ensemble Score =
           0.35 × rf_score
         + 0.35 × xgb_score
         + 0.30 × ae_score
                  │
                  ▼
         Risk Band Assignment
         + Rule-based Explanation
         (future upgrade: SHAP TreeExplainer)
```

---

## 8. Blockchain Evidence Ledger Workflow

### Evidence Sealing (POST /api/evidence/{code})

```
Client Request: POST /api/evidence/C0042
         │
         ▼
  1. Fetch latest risk_score for C0042
     (must be ≥ 60 — High Risk or Critical)
         │
         ▼
  2. Build evidence dict:
     {
       consumer_code, timestamp, risk_score,
       features, model_version, risk_band
     }
         │
         ▼
  3. hash_evidence(evidence)
     SHA-256( JSON.dumps(evidence, sort_keys=True) )
     → evidence_hash (64-char hex string)
         │
         ▼
  4. add_block(evidence_hash, metadata)
     ┌─────────────────────────────────┐
     │  block = {                      │
     │    index:         prev.index+1  │
     │    timestamp:     UTC now       │
     │    data:          {             │
     │      evidence_hash: <hash>      │
     │      metadata: {...}            │
     │    }                            │
     │    previous_hash: prev.hash     │
     │    hash: SHA-256(block)         │  ← seals the block itself
     │  }                              │
     └─────────────────────────────────┘
         │
         ▼
  5. Store block → chain_blocks (Supabase)
  6. Store evidence_record → evidence_records (Supabase)
         │
         ▼
  Response: { case_id, block_index, evidence_hash, status: "SEALED" }
```

### Evidence Verification (GET /api/evidence/verify/{case_id})

```
Client: GET /api/evidence/verify/EVD-20260921-C0042
         │
         ▼
  1. Fetch evidence_record from Supabase
         │
         ▼
  2. Re-fetch current data for same consumer + timestamp
         │
         ▼
  3. Recompute SHA-256 hash of current evidence
         │
         ▼
  4. Compare: recomputed_hash == sealed_hash?
         │
    ┌────┴────┐
    YES       NO
    │         │
    ▼         ▼
VERIFIED  TAMPERED
(200 OK)  (+ diff hashes shown)
```

### Hash Chain Integrity

```
Block 0 (Genesis)
  previous_hash: "0000...0000"
  hash: SHA-256(block_0_content)
         │
         ▼
Block 1
  previous_hash: hash(Block 0)
  hash: SHA-256(block_1_content)
         │
         ▼
Block 2
  previous_hash: hash(Block 1)
  hash: SHA-256(block_2_content)
         │
         ▼
      ...
         │
         ▼
Block N
  previous_hash: hash(Block N-1)
  hash: SHA-256(block_N_content)

Tamper Detection:
  Any modification to Block K changes hash(K)
  → hash(K) ≠ Block(K+1).previous_hash
  → Chain broken at index K+1
  → verify_chain() returns { valid: false, broken_at_index: K+1 }
```

---

## 9. Dashboard Page Workflows (8 Pages at `/ui/`)

### Shared Architecture (`shared.css` + `shared.js` + `brand-logo.png`)

```text
All 8 HTML pages load shared.css + shared.js (+ <link rel="icon" type="image/png" href="brand-logo.png">; favicon.svg retained for compat):
  1. Upper-Right Appearance & Navigation Controls:
     - Color Plate Switcher (`Plates` -> Aurora Emerald [default], Obsidian Cyber,
       Evening Sunset, Abyssal Copper) + Dark / Light mode toggle -> persisted in localStorage
     - Compact `⌘K` Quick Jump command palette (`Ctrl+K`), live `API` status pill & refresh countdown
  2. Minimal Header + Landing-Only DOSS Mega-Menu:
     - `landing.html` renders brand-logo.png + interactive `Modules`, `Detection`, `Forensics` DOSS dropdowns (Terms PDF/Word in footer)
     - Inner operational pages keep an uncluttered `62px` header with single-line truncated titles (no redundant navbar Terms link)
  3. Full-Height Proportional `252px` 8-Module Left Sidebar (across 7 inner workspace pages):
     - Top sidebar brand emblem (`brand-logo.png`), 8 evenly distributed feature rows (`FEATURE_LOGOS` emblems,
       title + 1-line desc, `3px` `var(--accent)` active bar), compact lower `#sidebarTelemetryCard`
       (`Nodes`, `Critical`, `Cases`, `⌘K Jump`, `↻ Sync`), bottom `BLOCKCHAIN OK · N blocks` pill & `Ctrl+B` collapse toggle
  4. Shared Visual Components (`shared.js`):
     - `buildReportUsageGraphSvg()`: embeds consumer daily trends, monthly bars, or simulated 30d→7d usage charts into AI FIR reports, Dossiers & Notices
     - `buildDayNightScheduleCard()` + `dayNightBadgeHtml()`: consistent Daytime / Nighttime / 24x7 schedule UI
```

### Page 1 — Platform Showcase / Landing (`landing.html` — default `/`)

```text
On Load:
  GET /api/dashboard/summary → Live KPI summary band & threat counters
  GET /api/risk/heatmap + GET /api/supply-nodes → Interactive Live Zone Radar (`#miniRadar`)

Interactive & Motion Features:
  - Live Zone Radar (`#miniRadar`) with `All | Threats | Substations` filter pills & subtle conic sweep
  - Subtle cursor-driven 3D tilt on radar & module cards (honoring `prefers-reduced-motion`)
  - Interactive Multi-Signal Fusion Showcase (`#fusionShowcase`) with animated SVG flow & live `/api/simulate` scoring
  - Staggered entrance reveals (`data-reveal`), 6-module operational showcase grid, 4-stage pipeline explorer & minimal footer (with Terms PDF/Word links)
  - Inline live `POST /api/simulate` risk quick-tester & live priority alert ticker
```

### Page 2 — Command Center (`index.html`)

```text
On Load:
  GET /api/dashboard/summary → Compact summary hero (`API` / `ML` / `BLOCKCHAIN` pills) & KPI breakdown
  GET /api/day-night/summary → Live Day Thief vs. Night Thief vs. 24x7 strip (links to consumers.html?schedule=...)
  GET /api/priority-queue?limit=8 → Top high-risk inspection table

Displays & Actions:
  → Quick-launch module cards across all detection layers
  → Architecture layer cards (Consumer Ensemble, Tract Balance, Satellite Multimodal)
  → Click consumer row → navigate to consumer.html?code=...
```

### Page 3 — Consumer Monitor (`consumer.html`)

```text
On Load (from URL ?code=):
  GET /api/consumers → populate consumer directory
  GET /api/risk/heatmap + /api/supply-nodes + /api/satellite/heatmap + /api/transformers/clusters
    → Leaflet + leaflet.heat map + Transformer Theft-Ring radial polylines (`🔗 Rings`)
  GET /api/score/{code} → score selected consumer + peer accomplice cluster + Day/Night classification

Displays & Actions:
  → Risk score gauge (0-100), risk band badge, Day/Night Schedule card, Peer Cluster card, 9-feature breakdown
  → "AI Report" → POST /api/ai/report + buildReportUsageGraphSvg() (30-reading trend & monthly usage graph)
  → "Print Dossier" → openPrintableDossier() → white court/inspection FIR print sheet + usage graph + QR matrix
  → "Seal Evidence" → POST /api/evidence/{code} (with `try/catch/finally` async recovery)
```

### Page 4 — Consumers & Notices (`consumers.html`)

```text
On Load:
  GET /api/consumers/directory → 1,000-consumer profiles (parallel bulk + 45s _dir_cache), Zone & Schedule counters
  GET /api/notices → dispatched notice ledger history (persisted in data/notices.json)

Displays & Actions:
  → `#1 Highest Theft` priority spotlight + instant Quick Notice action
  → Filter tabs (`All | Normal | Alert | Monthly | Notices`), Zone select & Schedule filter (`Day | Night | 24x7 | Compliant`)
  → Inspector tabs: Overview (w/ Day/Night card) | Monthly (`GET /api/consumers/{code}/monthly`) | Notice dispatch
  → Global Monthly Monitoring view (`GET /api/monitoring/monthly` with Zone & Substation rollups)
  → Collapsible Notice Terms card ("Why Thief or Not" matrix + 📄 PDF `/api/terms/pdf` + 📝 Word `/api/terms/docx` links)
  → `🤖 AI Auto-Select` → POST /api/consumers/{code}/ai-notice-recommend → Sec 135 / Sec 126 / Clearance + tailored reason
  → `Send Notice` → POST /api/consumers/{code}/notice (`201`) → `openPrintableNotice()` w/ embedded `buildReportUsageGraphSvg()` chart
```

### Page 5 — Tract Tracker (`tract.html`)

```text
On Load:
  GET /api/tracts → all tracts with latest readings (anchored energy balance)

Displays & Actions:
  → Animated electricity flow diagram (supply → delivered / tech loss / theft)
  → Click tract → GET /api/tracts/{tract_code} → anchored 30-day sparkline & detail panel
  → Submit live reading → POST /api/tracts/{tract_code}/reading
  → Seal tract evidence → POST /api/tracts/{tract_code}/evidence (`try/catch/finally` async recovery)
```

### Page 6 — Satellite Analysis (`satellite.html`)

```text
On Load:
  GET /api/satellite/scan → bulk consumer satellite diagnostics (no N+1)

Displays & Actions:
  → Interactive Leaflet + leaflet.heat Night VIIRS map (Esri tiles + theme-aware `var(--surface-2)` canvas)
  → Radiance vs. meter kWh scatter chart, mismatch ranking table, fused score breakdown
  → Empty-observation (`!dRes.ok`) fallback panel offering one-click "Run Live Satellite Scan" button
  → Click "Rescan" → POST /api/satellite/scan/{code} → on-demand orbital analysis (with error toast recovery)
  → Click consumer → GET /api/satellite/{code}/history → anchored radiance timeline chart
```

### Page 7 — Theft Simulation Lab (`simulate.html`)

```text
Static base — preset buttons + 9 interactive sliders:
  avg_kwh_7d, avg_kwh_prior_30d, pct_drop_recent_vs_baseline
  night_current_ratio, voltage_current_mismatch
  power_factor_avg, power_factor_std
  load_vs_contracted_ratio, transformer_loss_share

User Actions:
  → Slider / preset update → POST /api/simulate { features: {...} }
    → Live RF / GBM / AE / Ensemble score + risk band + Day/Night Schedule Classifier card (`buildDayNightScheduleCard()`)
  → On load → checkGroqStatus() -> GET /api/ai/status
  → Generate Report → generateGroqReport() -> POST /api/ai/report + simulated 30d→7d `buildReportUsageGraphSvg()` chart
  → Export Printable FIR Dossier → printSimulatedDossier() -> openPrintableDossier() w/ embedded usage graph
  → AI Copilot Chat Drawer → sendAiChat() -> POST /api/ai/chat (multi-turn context-aware chat)
```

### Page 8 — Evidence Ledger (`evidence.html`)

```text
On Load:
  GET /api/dashboard/summary → chain integrity & block totals (KPI header cards)
  GET /api/evidence?limit=25 → sealed case records
  GET /api/blockchain/blocks?limit=8 → latest 8 hash-chain blocks rendered in horizontal chain strip

User Actions:
  → "Seal" (Consumer) → POST /api/evidence/{code}
  → "Seal Tract Evidence" (`#sealTractBtn`) → POST /api/tracts/{tract_code}/evidence
  → "Verify" per case / manual / `?verify=` URL param → GET /api/evidence/verify/{case_id}
  → "Test Tamper" → POST /api/evidence/tamper-test → live intact vs forged SHA-256 hash avalanche
  → Full chain inspection available via GET /api/blockchain/chain (all blocks in `chain_blocks`)
```

---

## 10. Startup & Initialization Flow

```text
uvicorn app.main:app --host 127.0.0.1 --port 8000
         │
         ▼
  lifespan() coroutine begins
         │
         ├──→ [SYNC, Main Thread]
         │    load_or_train_ensemble()
         │    ├── If data/models/ensemble.joblib exists → joblib.load()   (fast)
         │    └── Else → generate_synthetic_dataset() + train()           (~30s)
         │    _ensemble = <TheftDetectionEnsemble>
         │
         ├──→ [ASYNC, Background Thread]
         │    _background_startup()
         │    │
         │    ├── init_db()            ← Supabase schema check (thread-local client)
         │    ├── run_seed()           ← Seed 1,000 consumers if empty
         │    │   (iot_simulator.py — generates synthetic meter readings)
         │    └── Auto-score()         ← Score consumers missing risk scores
         │
         ▼
  FastAPI mounts /ui -> dashboard/ (with no-store cache middleware)
  Begins accepting HTTP requests (< 2s after uvicorn start; background seed continues)
         │
         ▼
  Visit http://127.0.0.1:8000
  GET / → redirects to /ui/landing.html (and all 8 dashboard pages under /ui/*.html)
```

---

## 11. Technology Stack Summary

| Layer | Technology | Version | Role |
|---|---|---|---|
| **API Framework** | FastAPI + Uvicorn | 0.111.0 / 0.29.0 | Async REST API, Swagger `/docs`, `/ui/` static server |
| **Database** | Supabase (PostgreSQL) | Cloud | Managed 10-table DB with thread-local client pooling |
| **ORM/Client** | supabase-py | >= 2.0.0 | Python PostgREST SDK for Supabase |
| **ML — Supervised** | scikit-learn RF + GBM | >= 1.3.0 | Labeled theft classification |
| **ML — Unsupervised** | scikit-learn MLP | >= 1.3.0 | Autoencoder anomaly detection |
| **ML — Optional** | XGBoost | 2.x | Drop-in for GBM (if installed) |
| **Model Persistence** | joblib | >= 1.3.0 | Serialize/deserialize ensemble |
| **Satellite Data** | NASA VIIRS VNP46A1 | — | Nighttime radiance API (`requests`) |
| **Satellite Fallback** | Built-in simulator | — | Offline/demo radiance generator |
| **Geospatial UI** | Leaflet + `leaflet.heat` + Esri ArcGIS | 1.9.4 / 0.2.0 | Interactive Canvas Dark/Light & Night VIIRS heatmaps |
| **Blockchain** | Python `hashlib` SHA-256 | stdlib | Tamper-evident hash chain (`chain_blocks`) |
| **AI Reports & Chat** | Groq REST API (`httpx`) | >= 0.27.0 | `GROQ_MODEL` narratives & copilot (`429` retry + fallback) |
| **Frontend** | Vanilla HTML/CSS/JS + Chart.js | — | Zero build-step 8-page minimal dashboard, `252px` 8-module sidebar, SVG Usage Graphs & 4 Color Plates |
| **Document Export** | Pure Python (`terms_doc.py`) | stdlib | Zero-dependency A4 PDF & Word `.docx` OOXML generator (`zlib` + `zipfile`) |
| **Environment** | python-dotenv | >= 1.0.0 | `.env` configuration |
| **Data Science** | pandas + numpy | >= 2.0.0 / >= 1.26.0 | Feature engineering |

---

## 12. Security Boundaries

```text
CURRENT STATE (v1.3.1):
  [WARNING]  CORS: open (*) — any origin accepted
  [WARNING]  No authentication on /api/ routes
  [WARNING]  Supabase RLS not enforced on chain_blocks
  [OK]       Evidence records: append-only by design
  [OK]       SHA-256 hash chain detects any DB-level tampering
  [OK]       GROQ_API_KEY & SUPABASE_SERVICE_ROLE_KEY kept server-side in .env
  [OK]       /ui/* middleware sends Cache-Control: no-store & strips ETag/Last-Modified

PLANNED FOR v1.4 (Security Hardening):
  → OAuth2 / JWT on all /api/ routes
  → Supabase RLS: DENY UPDATE/DELETE on chain_blocks
  → CORS restricted to known dashboard origins
  → MQTT endpoint replacing iot_simulator.py
```

### Environment Variables Required

| Variable | Purpose |
|---|---|
| `SUPABASE_URL` | Supabase project URL (required) |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase admin key (required) |
| `NASA_EARTHDATA_TOKEN` | (Optional) Real VIIRS data fetch |
| `GROQ_API_KEY` | (Optional) AI FIR reports & interactive copilot chat |
| `GROQ_MODEL` | (Optional) Override LLM model (`.env.example` & `DEFAULT_GROQ_MODEL`: `groq/compound`; fallback `openai/gpt-oss-20b` / `openai/gpt-oss-120b`) |

---

## Quick Reference: Key Formulas

| Formula | Expression |
|---|---|
| **Ensemble Score** | `0.35 x RF + 0.35 x GBM + 0.30 x Autoencoder` |
| **Theft kWh** | `supply_kwh - received_kwh - technical_loss_kwh` |
| **Theft %** | `theft_kwh / supply_kwh x 100` |
| **Expected kWh from Radiance** | `0.45 x radiance + 1.20` |
| **Satellite Mismatch %** | `(expected_kwh - actual_kwh) / expected_kwh x 100` |
| **Fused Score** | `0.60 x ensemble + 0.40 x satellite x (1 - cloud_pct/100)` |
| **Block Hash** | `SHA-256( JSON.dumps(block_excluding_hash, sort_keys=True) )` |
| **Evidence Hash** | `SHA-256( JSON.dumps(evidence, sort_keys=True, default=str) )` |

---

*Generated from codebase analysis of SmartGrid Sentinel v1.3.1 — December 2026.*
