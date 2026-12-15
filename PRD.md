# 📋 Product Requirements Document (PRD)
## SmartGrid Sentinel — AI-Powered Electricity Theft Detection Platform

| Field | Detail |
|---|---|
| **Product Name** | SmartGrid Sentinel |
| **Version** | 1.3.0 |
| **Status** | Production-Ready |
| **Last Updated** | December 2026 (v1.3.1) |
| **Owner** | Engineering Team |

---

## 1. Executive Summary

SmartGrid Sentinel is an AI-powered electricity theft detection platform designed to help utilities identify, investigate, and legally prosecute electricity theft at scale. The system combines a **3-layer detection architecture** — consumer-level ML scoring, transmission tract energy balance analysis, and NASA satellite nighttime light cross-referencing — with a **blockchain-style tamper-evident evidence ledger** for legally defensible case files.

> **The Problem:** Electricity theft costs the global utility industry an estimated **$96 billion per year**. In developing markets like India, South Asia, and sub-Saharan Africa, system losses from theft alone can represent **15–40% of total distributed power**. Most utilities lack tools to detect it systematically; field inspections are reactive, manual, and expensive.

---

## 2. Problem Statement

### Current Pain Points
- **Reactive detection:** Most theft is only discovered after neighbors complain or field crews notice physical tampering during routine maintenance.
- **Limited scope:** Meter-only systems miss theft that occurs between the substation and the consumer meter (direct tapping on distribution lines).
- **No forensic integrity:** Paper-based evidence is easily disputed in court or regulatory proceedings.
- **High inspection cost:** Without risk prioritization, utilities waste field-crew time on low-risk consumers.
- **Siloed data:** Meter readings, transformer telemetry, and field reports exist in disconnected systems.

### Scale of the Problem (India Reference Market)
| Metric | Value |
|---|---|
| Annual electricity theft loss | ~$16B (India alone) |
| Estimated theft rate in high-loss zones | 25–40% of distributed power |
| Average detection lag (reactive model) | 6–18 months |
| Inspector efficiency without AI triage | <5% hit rate on inspections |

---

## 3. Goals and Non-Goals

### Goals
1. **Detect** electricity theft across three independent detection layers (AI ensemble, tract balance, satellite).
2. **Prioritize** consumers for field inspection by risk score to maximize inspector hit-rate.
3. **Generate** legally defensible, tamper-evident evidence records sealed on a hash chain.
4. **Scale** to 1,000+ consumers per deployment with sub-second API responses.
5. **Demo** end-to-end in under 2 minutes without any external accounts or credentials.
6. **Operate** correctly with historical datasets (2014–2016) and modern deployment environments (2026+).

### Non-Goals
- **Not a billing system.** SmartGrid Sentinel detects theft; it does not manage invoices, customer accounts, or payments.
- **Not a distributed ledger.** The blockchain component demonstrates integrity guarantees; it is not a consensus-based system like Ethereum or Hyperledger Fabric.
- **Not a meter firmware platform.** The system ingests smart-meter data; it does not provision, configure, or update physical meters.
- **Not a customer-facing app.** The dashboard is an internal utility operations tool; end consumers are not users.

---

## 4. Target Users and Personas

### Persona 1 — Revenue Protection Officer (Primary)
- **Role:** Heads the anti-theft / loss-reduction division.
- **Goals:** Maximize theft recovery per spend on field inspections; report monthly recovery metrics to management.
- **Key Features:** Dashboard summary, priority queue, evidence sealing.

### Persona 2 — Field Inspector
- **Role:** Physically visits consumer premises based on dispatch orders.
- **Goals:** Visit consumers most likely to be stealing; collect evidence for legal action.
- **Key Features:** Inspection priority queue (ranked by risk score), consumer detail panel.

### Persona 3 — Data / Analytics Engineer
- **Role:** Maintains the ML models, monitors data quality, tunes thresholds.
- **Goals:** Keep model accuracy high; catch concept drift; investigate false positives.
- **Key Features:** API docs, /api/score, feature vectors, /api/simulate, batch scoring scripts.

### Persona 4 — Legal / Compliance Officer
- **Role:** Prepares regulatory filings and court-admissible evidence packages.
- **Goals:** Unimpeachable chain-of-custody; mathematical proof evidence has not been altered.
- **Key Features:** Evidence Ledger, /api/evidence/verify, blockchain hash chain.

---

## 5. Feature Requirements

### 5.1 Detection Layer 1 — Consumer AI Ensemble

| ID | Requirement | Priority |
|---|---|---|
| F1.1 | System must compute a 0–100 risk score per consumer from 9 engineered features | P0 |
| F1.2 | Ensemble must use 3 models: Random Forest, Gradient Boosting, MLP Autoencoder | P0 |
| F1.3 | Risk band must be one of: Normal, Suspicious, High Risk, Critical | P0 |
| F1.4 | Score must be accompanied by at least 1 plain-English explanation bullet | P0 |
| F1.5 | Feature building must anchor to consumer's most recent reading timestamp, not wall-clock | P0 |
| F1.6 | Score must be returned within 5 seconds for any single consumer | P1 |
| F1.7 | Ensemble must be retrain-able on new labeled data without code changes | P1 |
| F1.8 | Transformer Theft-Ring Radar (`GET /api/transformers/clusters`, `GET /api/transformers/{transformer_id}/cluster`): group consumers by `transformer_id`, compute transformer deficit, and classify `RING DETECTED` / `ELEVATED` / `NORMAL` | P1 |
| F1.9 | Zero-schema-change Day Thief vs. Night Thief Classifier (`app/day_night_classifier.py`, `GET /api/day-night/summary`): classify anomalies as `Daytime Thief`, `Nighttime Thief`, `24x7 Continuous Bypass`, or `Compliant` from weekday vs. Sunday feeder deficits, VIIRS night radiance, `night_current_ratio`, Ohm's Law V/I mismatch, and power factor, returning recommended patrol/raid windows | P1 |

**The 9 Features:**

| Feature | Theft Signal |
|---|---|
| avg_kwh_7d | Recent absolute consumption |
| avg_kwh_prior_30d | 30-day baseline for comparison |
| pct_drop_recent_vs_baseline | Sudden drop indicates possible meter bypass |
| night_current_ratio | High current relative to billed kWh indicates tapping |
| voltage_current_mismatch | V x I inconsistent with kWh reading indicates tampered meter |
| power_factor_avg | Low PF indicates non-linear or illegal load |
| power_factor_std | Unstable PF indicates intermittent bypass |
| load_vs_contracted_ratio | Consistently under-contracted capacity |
| transformer_loss_share | Transformer input vs sum of household billing — unmetered draw |

---

### 5.2 Detection Layer 2 — Transmission Tract Energy Balance

| ID | Requirement | Priority |
|---|---|---|
| F2.1 | System must model the electricity path from each supply node to each consumer as a tract | P0 |
| F2.2 | Each tract reading must compute: theft_kwh = supply_kwh - received_kwh - technical_loss_kwh | P0 |
| F2.3 | Classification thresholds: Normal (<3%), Suspicious (<10%), High Risk (<20%), Critical (>=20%) | P0 |
| F2.4 | 30-day theft trend must be available per tract | P1 |
| F2.5 | /api/tracts must respond within 3 seconds for 1,000+ tracts using bulk query (no N+1) | P0 |
| F2.6 | Tract evidence must be sealable to the blockchain ledger | P1 |

---

### 5.3 Detection Layer 3 — Satellite Multimodal Detection

| ID | Requirement | Priority |
|---|---|---|
| F3.1 | System must cross-reference NASA VIIRS VNP46A1 nighttime radiance at consumer GPS coordinates | P1 |
| F3.2 | System must fall back to a built-in calibrated simulator when no NASA token is configured | P0 |
| F3.3 | Fused score formula: fused = 0.60 x ensemble + 0.40 x satellite x (1 - cloud_pct/100) | P1 |
| F3.4 | Satellite data source must be labeled: NASA VIIRS or SIMULATED | P0 |
| F3.5 | /api/satellite/scan must respond within 5 seconds for 1,000 consumers (bulk query, no N+1) | P0 |
| F3.6 | Satellite history lookback must anchor to consumer's latest satellite observation timestamp and support on-demand rescan (`POST /api/satellite/scan/{code}`) | P1 |

---

### 5.4 Blockchain Evidence Ledger

| ID | Requirement | Priority |
|---|---|---|
| F4.1 | Every evidence record must be sealed as a SHA-256 hash in a hash-chain stored in Supabase | P0 |
| F4.2 | Hash chain must survive server restarts (stored in cloud DB, not a local file) | P0 |
| F4.3 | GET /api/evidence/verify/{case_id} must recompute the hash and confirm tamper-free status | P0 |
| F4.4 | Evidence generation requires ensemble score >= 60 (High Risk or Critical band) | P1 |
| F4.5 | Each record must capture: consumer code, timestamp, risk score, features, model version | P0 |
| F4.6 | Dashboard must display blockchain status: VERIFIED or TAMPERED | P1 |
| F4.7 | Non-destructive Blockchain Tamper Attack Simulator (`POST /api/evidence/tamper-test`) must reconstruct canonical payload hash (`original_verified: true`) and demonstrate live SHA-256 avalanche mismatch (`tampered_verified: false`) on simulated field edits | P1 |
| F4.8 | One-click Printable Legal FIR Forensic Dossier (`openPrintableDossier()`) must export a print-ready white court inspection sheet containing brand header emblem, deterministic `15x15` verification matrix SVG, embedded consumer electricity usage graph SVG (`buildReportUsageGraphSvg()`), 5-model scores, 9 signals, Day/Night schedule card, AI FIR prose, and sealed block receipt | P1 |

---

### 5.5 API

| ID | Requirement | Priority |
|---|---|---|
| F5.1 | REST API built with FastAPI — auto-documented at /docs | P0 |
| F5.2 | Server must start within 10 seconds (non-blocking lifespan — seed in background thread) | P0 |
| F5.3 | /health must return database, ML, and blockchain status | P0 |
| F5.4 | /api/simulate accepts raw feature values and returns a score + explanation (stateless, no DB) | P1 |
| F5.5 | CORS must be open (*) for dashboard compatibility | P1 |
| F5.6 | Expose all 43 FastAPI route handlers (41 documented OpenAPI paths) and accelerate directory & Day/Night endpoints via parallel `ThreadPoolExecutor` queries and a 45-second `_dir_cache` invalidated on notice/score/tract writes | P1 |

---

### 5.6 Dashboard

| ID | Requirement | Priority |
|---|---|---|
| F6.1 | 8-page vanilla HTML/CSS/JS workspace served at `/ui/` (`/` -> `/ui/landing.html`) with HTTP `no-store` caching and zero build step | P0 |
| F6.2 | Platform Showcase (`landing.html`): Live Zone Radar (`#miniRadar` with `All | Threats | Substations` filters & sweep), subtle 3D tilt cards, staggered card reveals, **Multi-Signal Fusion Showcase (`#fusionShowcase`)** wired to `POST /api/simulate`, 4-stage pipeline explorer, 6-module deck, inline quick-tester, DOSS mega-menu, and minimal footer (with Terms PDF/Word links) | P1 |
| F6.3 | Command Center (`index.html`): compact summary hero with live `API` / `ML` / `BLOCKCHAIN` pills, KPI distribution (`/api/dashboard/summary`), live **Day Thief vs. Night Thief** strip (`/api/day-night/summary`), inspection priority queue, and module launcher | P0 |
| F6.4 | Consumer Monitor (`consumer.html`): Leaflet + `leaflet.heat` Esri ArcGIS risk heatmap, **Transformer Theft-Ring Cluster Radar** (`🔗 Rings` polyline clusters & sibling meters), **Day vs. Night Classifier** card, click-to-score AI ensemble, Groq AI report modal & **Printable FIR Dossier** export (both embedding `buildReportUsageGraphSvg()`), and async-safe sealing | P0 |
| F6.5 | Tract Tracker (`tract.html`): energy-balance visualization, animated flow diagram, live reading submission, async-safe tract evidence sealing, and feeder alerts | P1 |
| F6.6 | Satellite Analysis (`satellite.html`): NASA VIIRS radiance vs meter charts, theme-aware Leaflet Night VIIRS heatmap (`var(--surface-2)`), anchored history, async-safe single/bulk orbital scans, and graceful `!res.ok` empty-observation fallback with one-click live scan | P1 |
| F6.7 | Theft Simulation Lab (`simulate.html`): 9-feature sliders, theft presets, live `POST /api/simulate` scoring + **Day vs. Night Classifier** card, Groq AI status badge, FIR report modal & **Printable FIR Dossier** export (with simulated 30d→7d usage graph SVG), and wired multi-turn chat copilot | P1 |
| F6.8 | Evidence Ledger (`evidence.html`): clean KPI strip, SHA-256 hash tamper verification (`?verify=` auto-lookup), non-destructive **Tamper Attack Simulator** (`POST /api/evidence/tamper-test`), consumer/tract evidence sealing (`#sealTractBtn`), latest 8-block chain preview (`limit=8`), and sealed cases list | P1 |
| F6.9 | Upper-right Appearance switcher: Dark (default) / Light mode + 4 live Color Combination Plates (`Aurora Emerald` default, `Obsidian Cyber`, `Evening Sunset`, `Abyssal Copper`) persisted in `localStorage` | P1 |
| F6.10 | Full-height proportional `252px` 8-module left sidebar (`FEATURE_LOGOS` SVGs, title + 1-line subtitle, `#sidebarTelemetryCard` grid counters + `⌘K` / `Sync`, `Ctrl+B` collapse) across all 7 inner pages + clean inner-page header (`⌘K` Quick Jump, API status, `Plates`, Dark/Light, refresh timer); DOSS mega-menu on `landing.html` (no redundant `Terms & Parameters` nav link) | P2 |
| F6.11 | Custom `512x512` PNG brand logo & favicon (`brand-logo.png`, with `favicon.svg` retained for compatibility) rendered via `FEATURE_LOGOS.brand` across `landing.html`, all 7 inner sidebars, DOSS `HOMEPAGE` card, printable FIR dossiers & notice PDFs, and `<link rel="icon">` across all 8 HTML pages alongside inline `FEATURE_LOGOS` SVGs | P2 |
| F6.12 | Consumers & Notices Workspace (`consumers.html`): 1,000-consumer directory (`GET /api/consumers/directory`), `#1 Highest Theft` priority spotlight, `All | Normal | Alert | Monthly | Notices` tabs, `Day / Night / 24x7 / Compliant` schedule filter, per-consumer & global Monthly Electricity Monitoring (`/api/consumers/{code}/monthly`, `/api/monitoring/monthly`), transparent Why Thief or Not matrix, Notice Terms card with PDF/Word links, **🤖 AI Auto-Select** statutory clause picker (`/api/consumers/{code}/ai-notice-recommend`), persistent JSON notice ledger (`data/notices.json`), and Printable Notice PDF (`openPrintableNotice()`) with embedded usage graphs | P1 |
| F6.13 | Pure-Python Terms & Parameters Rulebook Exports (`app/terms_doc.py`): `GET /api/detection-terms` JSON specification plus inline A4 PDF (`GET /api/terms/pdf`) and downloadable Word `.docx` (`GET /api/terms/docx`) legal/threshold handbooks with zero external Office dependencies | P1 |

---

## 6. Technical Architecture

```text
DATA SOURCES
  Smart Meters (IoT)  |  CSV Import (Historical)  |  NASA VIIRS API
          |                       |                       |
          v                       v                       v
    SUPABASE (PostgreSQL — thread-local client pool)
    consumers, meter_readings, transformer_loads, supply_nodes
    transmission_tracts, tract_readings, satellite_observations
    risk_scores, evidence_records, chain_blocks
          |
          v
    FASTAPI BACKEND (app/)
    features.py            --> ml_engine.py          --> Risk Score 0-100
    day_night_classifier.py                        --> Daytime / Nighttime / 24x7 Schedule
    tract_engine.py                                --> Theft kWh / % & Monthly Grid
    satellite.py                                   --> Fused Risk Score
    blockchain.py                                  --> Evidence Record
    terms_doc.py                                   --> Official Terms PDF & DOCX
    gemini_ai.py           --> Groq REST API       --> FIR Reports, Notice Classifier & Chat
          |
          v
    DASHBOARD (/ui/ — dashboard/, Cache-Control: no-store)
    landing.html (root / redirect), index.html, consumer.html, consumers.html
    tract.html, satellite.html, simulate.html, evidence.html
    shared.css + shared.js (Clean 252px 8-Module Sidebar, Usage Graphs, ⌘K Palette, Plates)
```

### Technology Stack

| Layer | Technology | Reason |
|---|---|---|
| Backend | Python 3.10+ · FastAPI · Uvicorn | Async API, auto-docs, `/ui` no-store static mount |
| Database | Supabase (PostgreSQL) | Managed cloud DB with thread-local client isolation per request |
| ML | scikit-learn (RF, GBM, MLP) | Fast CPU training and sub-second ensemble scoring |
| Satellite | NASA VIIRS VNP46A1 | Free global nighttime orbital radiance dataset |
| Blockchain | SHA-256 (`hashlib`) | Zero gas fees; immutable local & Supabase block chaining |
| Geospatial | Leaflet + `leaflet.heat` + Esri ArcGIS | Interactive risk & satellite heatmaps with theme-aware CSS filters |
| Frontend | Vanilla HTML/CSS/JS + Chart.js | Zero build step; 8-page workspace, minimal elevated cards, `252px` 8-module sidebar, `⌘K` Quick Jump, 4 live Color Plates & landing DOSS mega-menu |
| Document Export | Pure Python (`app/terms_doc.py`) | Zero-dependency A4 PDF & OOXML Word `.docx` rulebook generation |
| AI Copilot | Groq REST API (`DEFAULT_GROQ_MODEL="groq/compound"`) | Fast diagnostic briefs, Notice Clause Classifier (w/ list normalization) & chat with `429` Retry-After backoff and `openai/gpt-oss-20b`/`120b` fallback |

---

## 7. Data Model Summary

| Table | Key Columns |
|---|---|
| consumers | consumer_code (PK), zone, latitude, longitude, contracted_load_kw, transformer_id |
| meter_readings | consumer_code (FK), timestamp, voltage, current, power_factor, kwh, temperature |
| transformer_loads | transformer_id, timestamp, input_kwh |
| supply_nodes | node_code (PK), name, latitude, longitude, capacity_kw |
| transmission_tracts | tract_code (PK), supply_node_code (FK), consumer_code (FK), length_km, expected_loss_pct |
| tract_readings | tract_code (FK), timestamp, supply_kwh, received_kwh, theft_kwh, theft_pct, status |
| satellite_observations | consumer_code (FK), timestamp, radiance, cloud_cover_pct, expected_kwh, actual_kwh, mismatch_pct |
| risk_scores | consumer_code (FK), timestamp, rf_score, xgb_score, autoencoder_score, ensemble_score, risk_band |
| evidence_records | case_id (PK), consumer_code (FK), risk_score, evidence_hash, block_index, status |
| chain_blocks | index, hash, previous_hash, evidence_hash, metadata |

---

## 8. Success Metrics (KPIs)

### Technical
| Metric | Target |
|---|---|
| API response time (/api/score) | < 3 seconds |
| API response time (/api/tracts) | < 3 seconds |
| Server startup time | < 10 seconds |
| ML ensemble F1 score (test set) | > 85% |
| False Positive Rate (High Risk band) | < 15% |

### Business (Post-Deployment)
| Metric | Target |
|---|---|
| Inspector Hit Rate | > 60% (vs <5% baseline) |
| Revenue Recovery per Inspection | 3-10x cost of inspection |
| Time to First Blockchain Evidence | < 30 seconds from alert |
| Reduction in false positives vs manual | > 80% |

---

## 9. Constraints and Assumptions

### Constraints
- Supabase Free Tier: 500 MB storage limit
- Single-server deployment (no horizontal scaling in v1)
- Python 3.10+ required
- No GPU required — CPU inference is sub-second

### Assumptions
- Smart meters report at minimum daily aggregates (V, I, PF, kWh, temperature)
- Each consumer has a fixed GPS coordinate
- Each consumer is served by exactly one supply node via one transmission tract
- Historical dataset (2014-2016) is representative of current detection patterns

### Security (Not yet implemented — required before production)
- Add OAuth2 / JWT authentication to all /api/ routes
- Set Supabase RLS on chain_blocks to deny UPDATE/DELETE
- Restrict CORS to known dashboard origins only

---

## 10. Acceptance Criteria

The system is considered production-ready when all of the following pass:

| # | Criterion | Status |
|---|---|---|
| AC-1 | `GET /health` returns 200 with `ensemble_loaded: true` and `blockchain_valid: true` | ✅ Verified |
| AC-2 | `GET /api/score/{code}` returns a valid score for any of the 1,000 seeded consumers | ✅ Verified |
| AC-3 | `GET /api/tracts` returns all 1,000 tracts within 3 seconds | ✅ Verified |
| AC-4 | `GET /api/satellite/scan` returns within 5 seconds | ✅ Verified |
| AC-5 | `POST /api/simulate` returns score + explanation for valid 9-feature input | ✅ Verified |
| AC-6 | `POST /api/evidence/{code}` seals a blockchain block for a Critical consumer | ✅ Verified (mocked DB contract & live ledger) |
| AC-7 | `GET /api/evidence/verify/{case_id}` returns `verified: true` / `VERIFIED` for unmodified record | ✅ Verified |
| AC-8 | All 8 dashboard pages load cleanly without broken static assets, handlers, or API contracts (HTTP `200`, valid JS/DOM/CSS) | ✅ Verified |
| AC-9 | Server reaches "Application startup complete" within 10 seconds | ✅ Verified (<2s) |
| AC-10 | Groq AI (`POST /api/ai/report` + `POST /api/ai/chat`) handles `429`/`404` gracefully with retry & fallback | ✅ Verified |
| AC-11 | Transformer Theft-Ring Radar (`GET /api/transformers/clusters`, `/{id}/cluster`) detects `RING DETECTED` peer clusters & returns `404` on invalid IDs | ✅ Verified |
| AC-12 | Live Blockchain Tamper Attack Simulator (`POST /api/evidence/tamper-test`) detects field mutations on both Consumer (`THEFT-*`) and Tract (`TRACT-*`) cases | ✅ Verified |
| AC-13 | Printable Legal FIR Forensic Dossier (`openPrintableDossier()`) wires cleanly from `consumer.html` & `simulate.html` with `/ui/brand-logo.png` & embedded usage graphs | ✅ Verified |
| AC-14 | Day Thief vs. Night Thief Classifier (`app/day_night_classifier.py`) classifies all 1,000 consumers & `/api/simulate` scenarios cleanly (`GET /api/day-night/summary`) | ✅ Verified |
| AC-15 | Consumers & Notices (`consumers.html`), Monthly Monitoring (`/api/monitoring/monthly`, `/{code}/monthly`), 🤖 AI Notice Clause Picker & Printable Notice PDF w/ usage graph work end-to-end | ✅ Verified |
| AC-16 | Pure-Python Terms rulebook endpoints (`GET /api/detection-terms`, `/api/terms/pdf`, `/api/terms/docx`) render valid A4 PDF & Word `.docx` files | ✅ Verified |

---

## 11. Roadmap

### v1.3.1 (Current — Shipped December 2026)
- **Day Thief vs. Night Thief Classifier (`app/day_night_classifier.py`, `database.py`, `main.py`, `shared.js`)** — Zero-schema-change temporal classifier sorting consumers into `Daytime Thief`, `Nighttime Thief`, `24x7 Continuous Bypass`, or `Compliant` across `index.html`, `consumers.html`, `consumer.html`, and `simulate.html`, backed by `GET /api/day-night/summary` and weekday/Sunday feeder stats.
- **Consumers & Notices Workspace + Monthly Monitoring (`consumers.html`, `main.py`, `gemini_ai.py`)** — Added 8th dashboard page with 1,000-consumer directory (`GET /api/consumers/directory`), `#1 Highest Theft` priority spotlight, per-consumer & grid-wide Monthly Monitoring (`/api/consumers/{code}/monthly`, `/api/monitoring/monthly`), transparent Why Thief or Not matrix, **🤖 AI Auto-Select** statutory Section 135 / Section 126 / Clearance recommender (`/api/consumers/{code}/ai-notice-recommend` with `_to_clean_str()` list handling), persisted ledger (`data/notices.json`, `GET /api/notices`), and **Printable Notice PDF** (`openPrintableNotice()`).
- **Consumer Usage Graphs in Reports & Pure-Python Terms Rulebooks (`shared.js`, `terms_doc.py`)** — Added `buildReportUsageGraphSvg()` inside `consumer.html`, `simulate.html`, and `consumers.html` AI reports/dossiers/notices, plus pure-Python A4 PDF & Word `.docx` legal rulebooks (`/api/detection-terms`, `/api/terms/pdf`, `/api/terms/docx`).
- **Parallel Directory Cache, Clean Navigation & Resilience (`main.py`, `database.py`, `satellite.html`, `shared.js`)** — Accelerated directory & Day/Night lookups via `ThreadPoolExecutor(max_workers=6)`, batched `.in_()` queries, and 45s `_dir_cache`; added `!dRes.ok` **Run Live Satellite Scan** fallback in `satellite.html`; removed redundant `Terms & Parameters` sidebar/top-nav links (`data-doc="terms-pdf"`) while keeping PDF/Word links in `consumers.html` and `landing.html` footer; updated `check_health.py` to 44 checks.

### v1.3.0 (Shipped December 2026)
- **Interactive Landing Page (`landing.html`)** — `/` redirects to `/ui/landing.html` with Live Zone Radar (`#miniRadar` filters + conic sweep), `--hero-grad` ambient hero, subtle 3D tilt cards (respecting `prefers-reduced-motion`), staggered reveals, **Interactive Multi-Signal Fusion Showcase (`#fusionShowcase`)**, 4-layer explorer, 6-module showcase, inline `POST /api/simulate` quick-tester, and minimal footer
- **Minimal Elevated Widescreen Polish, 3 Forensic Features & Custom Brand Identity (`shared.css` / `shared.js` / `app/`)** — Streamlined `62px` header, full-width responsive canvas (`1760px` landing / `1880px` workspace), full-height proportional `252px` 7-item sidebar + `#sidebarTelemetryCard`, deterministic SHA-256 Case IDs & physics harmonic satellite fallback (no `import random` in `app/main.py` or `app/satellite.py`), custom `512x512` PNG brand mark & favicon ([brand-logo.png](dashboard/brand-logo.png)), plus **Transformer Theft-Ring Radar** (`/api/transformers/clusters`), **Live Tamper Attack Simulator** (`/api/evidence/tamper-test`), and **Printable FIR Dossier** (`openPrintableDossier()`)
- **Leaflet GIS Maps + Zero-Key Esri Basemaps** — Upgraded `consumer.html` (`leaflet.heat` + Satellite toggle + full-bleed `#map`) and `satellite.html` (theme-aware `var(--surface-2)` background, Satellite / Night VIIRS / Street view) using Esri ArcGIS tiles
- **Wired Simulation Copilot & Async Error Safety** — Added `checkGroqStatus()`, `generateGroqReport()`, and `sendAiChat()` in `simulate.html`, plus `try/catch/finally` error handling on sealing/rescan actions (`consumer.html`, `tract.html`, `satellite.html`) and unified theme buttons (`#sealTractBtn`)
- **Backend, Key Verification & Script Reliability Upgrades** — Added `decode_nasa_jwt()`, `discover_vnp46a1_asset_url()`, and `validate_nasa_token()` in `app/satellite.py` and updated `check_connections.py` & `check_nasa.py` to verify Earthdata Cloud `.h5` auth (`Range: bytes=0-0`) cleanly; harmonized `DEFAULT_GROQ_MODEL = "groq/compound"` across `gemini_ai.py`, `main.py`, `.env.example`, and `check_connections.py` (with `429` retry + `openai/gpt-oss-20b`/`120b` fallback); thread-local Supabase clients (`app/database.py`); `POST /api/satellite/scan/{code}`; anchored tract/satellite history queries; `/ui/*` `no-store` middleware; syntax fixes (`batch_score.py`, `dashboard_fix.py`) and updated `check_health.py` (42 checks) & `check_pipeline.py` (`/api/blockchain/blocks`)

### v1.2.1 (Shipped September 2026)
- Multi-model AI ensemble (RF + GBM + Autoencoder), transmission tract energy-balance, NASA VIIRS satellite simulator, Supabase hash-chain ledger, initial 6-page dashboard & Dark/Light mode, `KNOWLEDGE.md`

### v1.4 (Next Quarter)
- OAuth2 / JWT authentication
- MQTT subscriber endpoint (replace `iot_simulator.py`)
- SHAP feature attribution (replace rule-based explanations)
- Scheduled nightly auto-scoring (APScheduler)
- Supabase RLS policies on `chain_blocks`

### v2.0 (6 Months)
- Graph Neural Network for coordinated theft ring detection
- LSTM 60-day rolling window model
- Mobile field inspector app (React Native)
- Full VIIRS HDF5 pixel extraction (rasterio + h5py)
- Multi-tenant support with utility-level data isolation

### v3.0 (Research)
- Federated learning across utility operators
- Smart contract auto-penalty (Polygon / Solidity)
- Federated SHAP with differential privacy

---

## 12. Glossary

| Term | Definition |
|---|---|
| Consumer | Electricity end-user identified by unique consumer_code |
| Meter Reading | Timestamped record of voltage, current, power factor, kWh, and temperature |
| Transmission Tract | The electricity path from a supply node to a consumer |
| Supply Node | A substation or feeder head that distributes power |
| Technical Loss | Expected resistive heat loss in lines (3-10% of supply) |
| Theft kWh | supply_kwh - received_kwh - technical_loss_kwh (unaccounted energy) |
| Ensemble Score | 0-100 risk score: 0.35 x RF + 0.35 x GBM + 0.30 x Autoencoder |
| Satellite Score | Radiance-vs-meter mismatch score (0-100) |
| Fused Score | Cloud-confidence-weighted blend of ensemble + satellite scores |
| VIIRS | Visible Infrared Imaging Radiometer Suite — NASA nighttime light sensor |
| Hash Chain | Linked list of SHA-256 hashes where each block includes the previous hash |
| Evidence Record | Court-ready case file sealed as a hash-chain block |
| Risk Band | Normal / Suspicious / High Risk / Critical |

---

## 13. Related Documents

| Document | Purpose |
|---|---|
| [README.md](README.md) | Quick-start guide, setup instructions, API reference |
| [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) | Detailed system design, workflows, API map, and frontend architecture |
| [KNOWLEDGE.md](KNOWLEDGE.md) | Full internal knowledge base — architecture, DB schema, module docs, data flow |
| [supabase_migration.sql](supabase_migration.sql) | Database schema — run once before first launch |
| [.env.example](.env.example) | Environment variable template |

---

*Document owner: Engineering Team. Update this PRD whenever a new feature is shipped or a requirement changes.*
