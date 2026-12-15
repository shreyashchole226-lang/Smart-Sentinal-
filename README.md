# ⚡ SmartGrid Sentinel

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.3%2B-F7931E?logo=scikit-learn&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?logo=supabase&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-AI%20Copilot-orange?logo=groq&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Production--ready-brightgreen)
![Version](https://img.shields.io/badge/Version-1.3.0-blue)

**AI-powered electricity theft detection** combining a multi-model ML ensemble,
transmission tract energy-balance analysis, NASA VIIRS satellite nighttime
light cross-referencing, interactive Leaflet GIS maps (Esri Dark/Light & Satellite Imagery), a blockchain-style tamper-evident evidence ledger,
and Groq AI natural-language investigation reporting & chat — ready to demo in under two minutes.

> 🌍 Addresses **~$96 billion/year** in global electricity theft losses.
> Brings enterprise-grade detection to utilities that cannot afford commercial AMI systems.

---

## What's Inside

| Module | File | Purpose |
|---|---|---|
| IoT Simulator | `app/iot_simulator.py` | Generates synthetic smart-meter, tract, and satellite data |
| Database | `app/database.py` | All ORM models — 10 tables in Supabase (PostgreSQL) |
| Feature Engine | `app/features.py` | Builds a 9-feature ML vector per consumer from raw readings |
| ML Ensemble | `app/ml_engine.py` | Random Forest + Gradient Boosting + MLP Autoencoder |
| Tract Engine | `app/tract_engine.py` | Energy balance math for transmission tracts |
| Satellite Engine | `app/satellite.py` | NASA VIIRS radiance fetcher, Earthdata Cloud JWT/asset validation, mismatch scorer & fusion |
| Blockchain Ledger | `app/blockchain.py` | SHA-256 hash-chain for tamper-evident forensic evidence |
| AI Reporter & Notice Classifier | `app/gemini_ai.py` + Groq | Natural-language FIR reports, statutory Sec 135/126 Notice Classifier & multi-turn copilot chat via Groq API (with 429 retry + fallback) |
| Day / Night Thief Classifier | `app/day_night_classifier.py` | Zero-schema-change Daytime vs. Nighttime vs. 24x7 Continuous Bypass classifier with weekday/Sunday deficit & raid window recommendation |
| Terms & Rulebook Export | `app/terms_doc.py` | Dependency-free pure-Python A4 PDF & Word (`.docx`) generator publishing live detection thresholds & legal notice terms |
| API | `app/main.py` | FastAPI backend — 43 route handlers (41 documented OpenAPI paths, 42 OpenAPI operations incl. `/health`, Theft-Ring Radar, Consumers Directory, Monthly Grid, Day/Night & Terms) + parallel bulk cache + `/ui/` no-cache static server |
| Dashboard | `dashboard/` | 8-page workspace (vanilla JS, Leaflet/Esri maps, `252px` minimal sidebar, `⌘K` Quick Jump, 4 Color Plates, Dark/Light mode, landing DOSS menu) |

---

## Three Detection Layers

### Layer 1 — Consumer AI Ensemble
Scores each consumer's **meter reading patterns** (9 engineered features) using three
independent ML models. Flags anomalies at the consumer meter level.

```text
ensemble_score = 0.35 * RF_score + 0.35 * GBM_score + 0.30 * Autoencoder_score
```

#### Layer 1B — Transformer Theft-Ring Cluster Radar
Aggregates all consumers by shared distribution `transformer_id` (`GET /api/transformers/clusters`, `GET /api/transformers/{transformer_id}/cluster`) alongside transformer feeder input vs. total consumer billing (`unaccounted_kwh = input_kwh - metered_sum - 0.05 * input_kwh`) to surface organized multi-meter theft rings:
- **`RING DETECTED`** — `flagged >= 2` and (`avg_risk_score >= 42.0` or `unaccounted_pct >= 12.0%`)
- **`ELEVATED`** — `flagged >= 1` or `avg_risk_score >= 28.0`
- **`NORMAL`** — otherwise

### Layer 2 — Transmission Tract Energy Balance
Models the **electricity path** from a supply node to each consumer:

```text
[Supply Node] ---- X kWh sent ----> [Consumer] receives Y kWh

theft_kwh = X - Y - expected_technical_loss
theft_pct = theft_kwh / X * 100
```

Detects theft that happens **on the wire between the substation and the meter** —
invisible to meter-only systems.

### Layer 3 — Satellite Multimodal Detection
Cross-references **NASA VIIRS VNP46A1 nighttime radiance** at each consumer's GPS
location with their actual meter kWh. High brightness + low meter reading = bypass:

```text
Satellite radiance:  85 nW/cm2/sr  (bright neighbourhood)
Meter reported:       2.1 kWh last night
Expected consumption: 39.5 kWh for that brightness level
Mismatch score:       94.7%  ->  Critical

Fused score = 0.60 * ensemble_score + 0.40 * satellite_score * (1 - cloud_pct/100)
```

Falls back to a built-in calibrated simulator when no NASA token is configured —
fully demoable offline.

---

## Architecture

```text
ESP32 / Smart Meter  (physical -- or simulated below)
        |
        v
IoT Simulator           app/iot_simulator.py
 +- 1,000 seeded consumers (name, GPS, contracted load, transformer)
 +- 5 supply nodes + 1,000 transmission tracts x 35 day readings
 +- Satellite radiance observations per consumer x 35 nights
        |
        v
Real Dataset                data/data.csv
 +- 42,372 real consumers (2014-2016 daily kWh readings)
 +- 32,579,120 meter readings imported to Supabase
 +- ML ensemble retrained on real FLAG labels (8.5% theft rate)
        |
        v
Supabase (PostgreSQL)   app/database.py
 +- consumers              code, zone, GPS, contracted load
 +- meter_readings          V, I, PF, kWh, temperature, timestamp
 +- transformer_loads       daily input kWh per transformer
 +- risk_scores             per-consumer AI score history
 +- evidence_records        blockchain-sealed case files
 +- chain_blocks            blockchain hash-chain (durable, cloud-safe)
 +- supply_nodes            electricity source substations / feeder heads
 +- transmission_tracts     supply node to consumer paths with loss %
 +- tract_readings          daily energy balance per tract (theft_kwh, theft_pct)
 +- satellite_observations  VIIRS radiance vs meter kWh per consumer per night
        |
        +-------------------------------------------+
        v                                           v
Feature Engine  app/features.py          Tract Engine  app/tract_engine.py
 +- 9-feature vector                      +- analyze_reading()
 +- Anchored to consumer's latest          +- classify_theft()
    reading timestamp                      +- aggregate_tract_history()
        |                                           |
        v                                           |
AI Ensemble     app/ml_engine.py                    |
 +- Random Forest                                   |
 +- Gradient Boosting                               |
 +- MLP Autoencoder                                 |
        | weighted average (RF 35 / GBM 35 / AE 30) |
        v                                           v
Risk Score  0-100                           Tract Status
Normal / Suspicious / High Risk / Critical  Normal / Suspicious / High Risk / Critical
        |                                           |
        +-------------------+------------------------+
                            |
                            v
Satellite Engine        app/satellite.py
 +- NASA VIIRS API (with offline simulator fallback)
 +- compute_mismatch()  ->  satellite_score 0-100
 +- fuse_scores()       ->  fused = 0.60 x ensemble + 0.40 x satellite
                            weighted by cloud-cover confidence
                            |
                            v
Groq AI & Notice Picker app/gemini_ai.py -> /api/ai/report, /api/ai/chat & ai-notice-recommend
Day/Night Classifier   app/day_night_classifier.py -> /api/day-night/summary & /api/score
Terms PDF/DOCX Docs    app/terms_doc.py -> /api/detection-terms, /api/terms/pdf, /api/terms/docx
 +- DEFAULT_GROQ_MODEL ("groq/compound", fallback openai/gpt-oss-20b/120b)
 +- Generates formal FIR theft reports & powers multi-turn investigation chat
                            |
                            v
Blockchain Evidence     app/blockchain.py
 +- SHA-256 hash-chain in chain_blocks table (Supabase)
                            |
                            v
FastAPI Backend         app/main.py  -->  Dashboard  dashboard/
```

---

## Quick Start

```bash

# 1. Clone / download
git clone https://github.com/your-org/smartgrid-sentinel.git
cd smartgrid-sentinel

# 2. Create a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add credentials
cp .env.example .env
# Edit .env:
#   SUPABASE_URL=...                 (required)
#   SUPABASE_SERVICE_ROLE_KEY=...    (required)
#   GROQ_API_KEY=...                 (required for AI reports)
#   NASA_EARTHDATA_TOKEN=...         (optional, for live satellite data)

# 5. Run the database migration (one-time)
# Paste contents of supabase_migration.sql into Supabase SQL Editor

# 6. (Optional) Import real dataset + retrain ML  (~3 minutes)
python import_csv_data.py

# 7. Start the API server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The server auto-opens the dashboard at **http://127.0.0.1:8000** on startup.

- Interactive API docs -> **http://127.0.0.1:8000/docs**
- Liveness probe      -> **http://127.0.0.1:8000/health**

> **First run:** The server seeds 1,000 demo consumers and loads the pre-trained
> `ensemble.joblib` in a background thread — startup completes in under 10 seconds.
> If the model file is missing it retrains automatically on synthetic data (~10-30 s).

---

## Dashboard — 8 Pages

### Interactive Homepage / Landing (`landing.html` — default `/`)
- **Live Zone Radar (`#miniRadar`)** — Interactive Pune substation & consumer scatter preview with **`All | Threats | Substations`** filter pills, subtle rotating radar sweep, hover tooltips, and click-to-map navigation
- **Minimal Hero, Tilt Motion & Signal Fusion Showcase (`#fusionShowcase`)** — Clean `--hero-grad` ambient hero, cursor-driven subtle 3D perspective tilt on radar & module cards (honoring `prefers-reduced-motion`), staggered entrance reveals (`data-reveal`), interactive **Multi-Signal Fusion Showcase** (`Meter Tamper` / `Direct Line Hook` / `Night Tap` with animated SVG flow + live `POST /api/simulate` scoring), and minimal architectural footer (with direct `/api/terms/pdf` & `/api/terms/docx` rulebook downloads)
- **Interactive 4-Layer Pipeline Explorer & Quick Tester** — Inspect all 4 detection engines, jump across 6 module showcase cards, and run live `POST /api/simulate` risk tests directly from the homepage
- **Live Alert Ticker & Priority Threat Feed** — Real-time alert stream synced from backend telemetry

### Command Center (`index.html`)
- **Compact Hero & Summary KPIs** — Live `API`, `ML`, `BLOCKCHAIN` health indicators, total consumers, risk-band breakdown bar/cards, and blockchain chain status
- **Day Thief vs. Night Thief Strip** — Live summary strip powered by `GET /api/day-night/summary` with click-through filter links (`consumers.html?schedule=day|night|continuous`)
- **Module Console Cards & Architecture Overview** — Direct launcher grid to all operational pages and detection layers
- **Inspection Priority Queue** — Ranked highest-to-lowest risk table for field team dispatch

### Consumer Risk Monitor (`consumer.html`)
- **Interactive Leaflet GIS Map, Heatmap & Transformer Theft-Ring Radar** — Zero-API-key Esri Dark/Light Canvas, World Imagery Satellite view, Cyber Grid view, `leaflet.heat` thermal overlay, **`🔗 Rings`** spatial transformer cluster lines (`/api/transformers/clusters`), peer accomplice drilldown, and GPS auto-tour mode
- **Click-to-score, Day/Night Card & 9-feature breakdown** — Select any consumer to score RF / GBM / Autoencoder + ensemble, inspect Day vs. Night schedule signals (`buildDayNightScheduleCard()`), and review visual bars with plain-English explanations
- **Groq AI FIR Report, Embedded Usage Graphs, Printable Dossier & Blockchain Sealing** — Generate formal investigation reports, view & print inline **Consumer Electricity Usage Graphs** (`buildReportUsageGraphSvg()`: 30-reading daily trend, 7d vs 30d dashed baselines, monthly supply/consume/deficit chart), export court-ready **Printable FIR Forensic Dossiers**, or seal high-risk consumers to `chain_blocks` (with full async `try/catch/finally` error recovery)

### Consumers & Notices (`consumers.html`)
- **1,000-Consumer Directory & `#1 Highest Theft` Priority Spotlight** — Searchable consumer registry backed by parallel `ThreadPoolExecutor` bulk queries & 45s cache (`GET /api/consumers/directory`), highlighting the #1 top offender with instant dispatch action
- **Smart Filter Tabs & Day/Night Schedule Classifier** — Switch across **`All | Normal | Alert | Monthly | Notices`**, filter by Zone, sort, or isolate **`Daytime Thief` / `Nighttime Thief` / `24x7 Bypass` / `Compliant`** schedules
- **Per-Consumer & Global Monthly Electricity Monitoring** — Switch between per-consumer calendar months (`GET /api/consumers/{code}/monthly`) and grid-wide / substation monthly aggregation (`GET /api/monitoring/monthly`)
- **Why Thief or Not Matrix, Legal Notice Terms & AI Clause Auto-Picker** — Transparent audit rules, collapsible Notice Terms card with live **`📄 PDF`** (`/api/terms/pdf`) & **`📝 Word`** (`/api/terms/docx`) rulebook downloads, **🤖 AI Auto-Select** (`POST /api/consumers/{code}/ai-notice-recommend`) picking Section 135 / Section 126 / Clearance + tailored reason, persistent ledger (`data/notices.json`), and **Printable Notice PDF** (`openPrintableNotice()`) with embedded consumer usage trend & monthly graphs

### Tract Theft Tracker (`tract.html`)
- **Severity summary & Tract list** — All 1,000 tracts ranked by theft %, with node filter & Alerts-only view
- **Animated flow visualiser** — Color-coded pipe: delivered / technical loss / stolen kWh
- **30-day SVG sparkline & Push Reading Simulator** — Anchored 30-day trend + live supply/received energy balance testing + hardened **Seal Tract Evidence** action

### Satellite Analysis (`satellite.html`)
- **Interactive Leaflet Satellite Map** — Theme-aware map canvas (`var(--surface-2)`) with Satellite Imagery, Night VIIRS mode, Street View, and radiance heatmap overlay
- **Mismatch ranking & On-demand Rescan** — Consumers ranked by radiance-vs-meter divergence with `POST /api/satellite/scan/{code}` real-time re-analysis, plus graceful `!res.ok` empty-state fallback with one-click **Run Live Satellite Scan** trigger
- **30-day divergence chart & Fused risk score** — AI ensemble + satellite mismatch blended by cloud-cover confidence

### Theft Simulation Lab & AI Copilot (`simulate.html`)
- **9 interactive sliders, Theft presets & Live Day/Night Schedule Card** — Real-time ensemble scoring + live Day/Night classification (`buildDayNightScheduleCard()`) for Normal, Night Tap, Meter Bypass, and Illegal Hook scenarios
- **Wired Groq AI Investigation Chat, FIR Report & Printable Dossier with Usage Graphs** — Interactive multi-turn forensic assistant (`sendAiChat()` -> `POST /api/ai/chat`), live status badge (`checkGroqStatus()` -> `GET /api/ai/status`), formal Markdown report (`generateGroqReport()` -> `POST /api/ai/report`) with simulated 30d -> 7d consumption profile SVG, and one-click **Printable FIR Dossier** export

### Evidence Ledger (`evidence.html`)
- **Clean KPI Header & On-Demand Sealing** — Instant KPI strip, Generate Consumer Evidence (`POST /api/evidence/{code}`), Verify Case Integrity (`GET /api/evidence/verify/{case_id}` + `?verify=` auto-lookup), theme-matched Seal Tract Evidence (`#sealTractBtn`), and non-destructive **Live Tamper Attack Simulator** (`POST /api/evidence/tamper-test`) showing live SHA-256 hash avalanche detection
- **Chain Strip & Case Directory** — Horizontal SHA-256 visual block chain showing the latest **8** sealed blocks (`limit=8`, with full unlimited history persisted in `chain_blocks`) + latest 25 sealed case cards with `VERIFIED` / `TAMPERED` checking

### Shared UI & Navigation System (All 8 Pages)
- **Upper-Right Interactive Appearance Controls (`Plates` & Dark/Light `◐`)** — Switch live between **Aurora Emerald** (default), **Obsidian Cyber**, **Evening Sunset**, and **Abyssal Copper** palettes (plus Dark/Light modes), persisted via `localStorage` across every page
- **DOSS Mega-Menu on `landing.html` + Clean Minimal Dashboard Header** — `landing.html` surfaces the interactive `Modules`, `Detection`, and `Forensics` DOSS dropdowns (with Terms PDF/Word links placed cleanly in the footer and `consumers.html`, keeping top/side nav uncluttered); inner pages stay crisp with single-line truncated titles, compact `⌘K` Quick Jump palette (`Ctrl+K`), live `API` status pill, `Plates`, Dark/Light toggle, and refresh timer
- **Full-Height Minimal 8-Module Left Sidebar (`252px`)** — Proportional vertical flex rows across all 7 inner workspace pages (`FEATURE_LOGOS` SVGs, title, concise 1-line caption, crisp `3px` `var(--accent)` active bar), compact bottom **Grid Telemetry** summary card (`Nodes`, `Critical`, `Cases`, `⌘K Jump`, `↻ Sync`), bottom chain status pill, and smooth `Ctrl+B` / `«` / `◧` Collapse Toggle
- **Custom Brand Identity & Clean Widescreen Canvas** — High-resolution `512x512` PNG logo emblem and tab favicon ([brand-logo.png](dashboard/brand-logo.png)) across `landing.html`, all 7 inner sidebars, DOSS `HOMEPAGE` card, printable FIR dossiers, and notice PDFs (with [favicon.svg](dashboard/favicon.svg) kept for compatibility), paired with widescreen layouts (`.lp-container` `1760px`, `.page-wrap` `1880px`) and crisp cards without scanlines or clutter

---

## API Reference

### Core Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Redirects to `/ui/landing.html` |
| GET | `/health` | Liveness probe — API status, ensemble state, blockchain integrity (`Supabase`) |
| GET | `/api/consumers` | List all consumers |
| GET | `/api/consumers/{code}/readings` | Raw meter-reading history |
| GET | `/api/score/{code}` | Run AI ensemble, persist result, return score + explanation |
| GET | `/api/risk/heatmap` | Latest risk score + GPS coordinates per consumer (map overlay) |
| GET | `/api/priority-queue?limit=N` | Consumers ranked highest-to-lowest risk |
| POST | `/api/simulate` | Score a consumer from raw 9-feature dict (stateless, no DB required) |
| GET | `/api/transformers/clusters` | Peer transformer clusters, unaccounted loss & spatial theft rings |
| GET | `/api/transformers/{transformer_id}/cluster` | Detailed peer accomplice cluster for one transformer |
| GET | `/api/dashboard/summary` | Command-center stats (totals per band, open cases, chain status & hash) |

### Transmission Tracts

| Method | Path | Description |
|---|---|---|
| GET | `/api/supply-nodes` | List all supply substations / feeder heads |
| GET | `/api/tracts` | All tracts with latest energy-balance status (bulk query) |
| POST | `/api/tracts` | Create a new transmission tract |
| GET | `/api/tracts/alerts` | Only Suspicious / High Risk / Critical tracts |
| GET | `/api/tracts/{tract_code}` | Full tract detail + anchored 30-day history & aggregates |
| GET | `/api/tracts/{tract_code}/balance` | Live energy balance with explanation |
| POST | `/api/tracts/{tract_code}/reading` | Push new supply/received kWh pair |
| POST | `/api/tracts/{tract_code}/evidence` | Seal tract theft to blockchain |

### Satellite Detection

| Method | Path | Description |
|---|---|---|
| GET | `/api/satellite/scan` | All consumers ranked by satellite mismatch (bulk query) |
| GET | `/api/satellite/heatmap` | Satellite radiance & mismatch overlay points |
| GET | `/api/satellite/{code}` | Latest VIIRS observation + fused score |
| POST | `/api/satellite/scan/{code}` | Trigger on-demand satellite analysis/rescan for a consumer |
| GET | `/api/satellite/{code}/history` | Anchored 30-day radiance vs meter timeline |

### Evidence Ledger & Blockchain

| Method | Path | Description |
|---|---|---|
| POST | `/api/evidence/{code}` | Seal current consumer risk evidence as a blockchain block |
| GET | `/api/evidence/verify/{case_id}` | Re-hash + compare against sealed block (tamper check) |
| POST | `/api/evidence/tamper-test` | Non-destructive SHA-256 tamper simulation against sealed block |
| GET | `/api/evidence` | List all evidence records |
| GET | `/api/blockchain/chain` | Full hash-chain (all blocks, oldest first) |
| GET | `/api/blockchain/blocks` | Most recent N blocks in the blockchain |

### AI Reports & Investigation Chat

| Method | Path | Description |
|---|---|---|
| GET | `/api/ai/status` | Check live Groq API key & configured model availability |
| POST | `/api/ai/report` | Generate formal FIR-ready Markdown theft report from `context` |
| POST | `/api/ai/chat` | Multi-turn investigator chat assistant (`messages` + optional `context`) |

### Consumers Directory, Notices & Monthly Monitoring

| Method | Path | Description |
|---|---|---|
| GET | `/api/consumers/directory` | Parallel-cached consumer registry with zone, status (`normal`/`alert`/`critical`), `schedule` (`day`/`night`/`continuous`), search & theft reasons |
| GET | `/api/consumers/{code}/monthly` | Per-consumer calendar-month consumption, feeder supply, voltage/PF & theft breakdown |
| GET | `/api/monitoring/monthly` | Grid-wide & per-substation monthly supply/consumption/theft aggregation (`zone`, `node_code`) |
| POST | `/api/consumers/{code}/ai-notice-recommend` | ML telemetry + Groq AI statutory clause picker (Sec 135 / Sec 126 / Clearance) & notice reason |
| POST | `/api/consumers/{code}/notice` | Dispatch & persist an official electricity theft / compliance notice (`201`, invalidates directory cache) |
| GET | `/api/notices` | List dispatched notices from `data/notices.json` (newest first) |

### Day/Night Classifier & Official Terms

| Method | Path | Description |
|---|---|---|
| GET | `/api/day-night/summary` | Grid-wide Daytime Thief, Nighttime Thief, 24x7 Continuous Bypass & Compliant breakdown + top suspects |
| GET | `/api/detection-terms` | Authoritative ML, tract balance, VIIRS, transformer-ring, Day/Night & legal notice rules |
| GET | `/api/terms/pdf` | Stream official Electricity Parameters & Legal Terms rulebook as inline A4 PDF (`terms_doc.py`) |
| GET | `/api/terms/docx` | Download official Electricity Parameters & Legal Terms rulebook as Word `.docx` (`terms_doc.py`) |

---

## How the AI Works

### Multi-model Ensemble

Three models each produce a 0-100 risk score, then a weighted average:

```text
ensemble_score = 0.35 * RF_score + 0.35 * GBM_score + 0.30 * AE_score
```

| Model | Type | What it catches |
|---|---|---|
| Random Forest | Supervised | Theft patterns matching labeled training data |
| Gradient Boosting | Supervised | Same as RF but different inductive bias; reduces variance |
| MLP Autoencoder | Unsupervised | Novel theft patterns — anything reconstructed poorly by the normal-data model |

### Satellite Fusion Score

When a consumer has both an AI score and satellite data:

```text
confidence     = 1 - cloud_cover_pct / 100
eff_sat_weight = 0.40 * confidence
eff_ens_weight = 1 - eff_sat_weight
fused_score    = eff_ens_weight * ensemble_score + eff_sat_weight * satellite_score
```

On a clear night (0% cloud): satellite contributes 40% of the fused score.
On a heavily overcast night (80% cloud): satellite contributes only 8%.

---

## Supabase Setup

1. Go to **https://supabase.com** -> sign in -> **New Project**
2. Wait ~2 minutes for provisioning
3. Navigate to **Settings -> API**
4. Copy **Project URL** and **service_role key**
5. Copy `.env.example` -> `.env` and fill in:

```env
SUPABASE_URL=https://your-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
```

6. Paste the contents of `supabase_migration.sql` into the Supabase SQL Editor and run it.

---

## NASA EarthData Setup (Optional)

The satellite module works fully without a NASA token (uses built-in simulator).
To enable live VIIRS nighttime light data:

1. Register free at **https://urs.earthdata.nasa.gov/**
2. Go to your profile -> **Generate Token**
3. Add to `.env`:

```env
NASA_EARTHDATA_TOKEN=your_token_here
```

To verify your NASA EarthData token against JWT expiry and a protected Earthdata Cloud `VNP46A1` `.h5` asset (`Range: bytes=0-0`), run:

```bash
python check_nasa.py
python check_connections.py
```

> **Note:** Legacy LAADS v2 search returns `0` `VNP46A1` granules post-cloud migration, so runtime satellite scoring automatically falls back to the built-in calibrated harmonic simulator (`data_source="SIMULATED"`) while token authentication itself is verified cleanly against CMR + Earthdata Cloud.

---

## Blockchain Evidence Ledger

Only a **SHA-256 hash** of each evidence record is stored on-chain.
Raw case data stays in the SQL database. The hash-chain structure means:

- Every block links to the previous block's hash
- Any edit to a database record changes its hash
- `GET /api/evidence/verify/{case_id}` recomputes the hash and compares it against what was sealed — mismatch = tampered
- The `chain_blocks` table in Supabase provides **durability across restarts**

Both consumer-level evidence (`POST /api/evidence/{code}`) and tract-level
evidence (`POST /api/tracts/{code}/evidence`) write to the same chain —
all theft types share one immutable ledger.

### Non-Destructive Tamper Simulation & Printable FIR Dossiers
- **Live Tamper Attack Simulator (`POST /api/evidence/tamper-test`):** Reconstructs a sealed record's canonical payload via `_reconstruct_case_payload()`, proves the original sealed SHA-256 hash matches (`original_verified: true`), applies a reversible field mutation in memory (`tampered_risk_score` for consumer cases or `tampered_theft_kwh` / `tampered_status` for tract cases), and displays the resulting SHA-256 avalanche mismatch (`tampered_verified: false`) without modifying Supabase rows.
- **One-Click Printable FIR Forensic Dossier (`openPrintableDossier()` in `dashboard/shared.js`):** Exports a clean white court/field-inspection sheet containing the brand header emblem, consumer/simulation metadata, verification URL, deterministic `15x15` verification matrix SVG, 5-model score grid, all 9 engineered signals, formal Groq FIR narrative (when attached), satellite proof, and SHA-256 block receipt.

---

## Project Structure

```text
smartgrid-sentinel/
+-- app/
|   +-- __init__.py
|   +-- main.py            FastAPI app, lifespan hook, 43 route handlers (41 documented OpenAPI paths), parallel bulk dir cache + /ui/ no-cache middleware
|   +-- database.py        Supabase (PostgreSQL) ORM -- 10 tables + thread-local client pool + bulk telemetry helpers
|   +-- ml_engine.py       RF + GBM + Autoencoder ensemble, training, inference
|   +-- features.py        raw meter readings -> 9-feature ML vector (date-agnostic)
|   +-- tract_engine.py    energy balance math for transmission tracts
|   +-- satellite.py       NASA VIIRS fetcher + simulator + mismatch scorer + fusion
|   +-- blockchain.py      SHA-256 hash-chain (stored in chain_blocks table)
|   +-- iot_simulator.py   synthetic data seeder (meters + tracts + satellite)
|   +-- day_night_classifier.py  Zero-schema Daytime / Nighttime / 24x7 theft classifier + V/I mismatch helper
|   +-- terms_doc.py       Pure-Python A4 PDF & Word (.docx) generator for detection rules & notice terms
|   +-- gemini_ai.py       async Groq LLM reporter, notice classifier & chat copilot (DEFAULT_GROQ_MODEL="groq/compound", 429 backoff + fallback)
+-- dashboard/
|   +-- landing.html       Interactive homepage (Live Zone Radar, subtle 3D tilt, 4-layer explorer, DOSS nav, quick tester, footer PDF/DOCX terms)
|   +-- index.html         Command-center overview (compact summary hero, KPI cards, Day/Night strip, priority queue, module grid)
|   +-- consumer.html      Consumer risk monitor + Leaflet Esri heatmap + Day/Night card + Usage graphs + Groq AI report + async-safe sealing
|   +-- consumers.html     1,000-consumer directory, Monthly grid & per-meter charts, Why Thief matrix, Terms PDF/Word & AI notice ledger
|   +-- evidence.html      Blockchain evidence ledger + hash verification + 8-block chain preview
|   +-- satellite.html     Satellite analysis + theme-aware Leaflet Night VIIRS heatmap + on-demand scans + empty-state scan fallback
|   +-- simulate.html      Theft Simulation Lab + Day/Night card + Usage graphs + wired Groq AI status, report & chat copilot
|   +-- tract.html         Transmission tract tracker (energy balance flow diagram, 30-day history & async-safe seal)
|   +-- shared.css         Minimal elevated design system (Dark/Light + 4 Color Plates, DOSS landing nav, clean 252px sidebar)
|   +-- shared.js          Shared utilities (FEATURE_LOGOS, brand-logo.png, buildReportUsageGraphSvg, dayNightBadgeHtml, openPrintableDossier, openPrintableNotice, Plates, DOSS menu, Ctrl+K/B)
|   +-- brand-logo.png     Primary 512x512 PNG brand emblem & tab favicon across all 8 HTML pages + dossiers & notices
|   +-- favicon.svg        Compatibility architectural SVG icon kept on disk
+-- data/
|   +-- data.csv           Real dataset -- 42,372 consumers, 2014-2016 daily kWh
|   +-- notices.json       Persisted notice ledger (dispatched Sec 135 / Sec 126 / Compliance notices)
|   +-- models/
|       +-- ensemble.joblib  ML model trained on real data
+-- import_csv_data.py     One-shot CSV -> Supabase importer + ML retrainer
+-- check_connections.py   Verify Supabase (service + publishable), Groq AI & NASA Earthdata Cloud keys
+-- check_nasa.py          NASA EarthData token JWT/Earthdata Cloud asset + simulator diagnostic
+-- check_health.py        Full project health checker (44 checks across deps, DB, ML, modules & 12 dashboard assets)
+-- check_pipeline.py      End-to-end running API pipeline test suite
+-- batch_score.py         Batch-score all consumers via CLI
+-- dashboard_fix.py       UTF-8 / emoji symbol cleanup utility for simulate.html
+-- supabase_migration.sql Database schema (run once in Supabase SQL Editor)
+-- .env.example           Credentials template
+-- requirements.txt
+-- KNOWLEDGE.md           Complete internal knowledge base
+-- PRD.md                 Product Requirements Document
+-- SYSTEM_DESIGN.md       System architecture, workflows, API map & DB schema
+-- README.md
```

---

## Configuration

| Setting | Env var / File | Default |
|---|---|---|
| Supabase URL | `SUPABASE_URL` in `.env` | Required |
| Supabase Key | `SUPABASE_SERVICE_ROLE_KEY` in `.env` | Required |
| Groq API Key | `GROQ_API_KEY` in `.env` | Optional (required for AI reports & chat) |
| Groq Model | `GROQ_MODEL` in `.env` | `groq/compound` (`.env.example` & `DEFAULT_GROQ_MODEL`; fallbacks `openai/gpt-oss-20b`, `openai/gpt-oss-120b`) |
| NASA token | `NASA_EARTHDATA_TOKEN` in `.env` | Simulator fallback |
| Model cache dir | `MODEL_DIR` in `.env` | `./data/models` |
| Suspicious fraction | `iot_simulator.py -> suspicious_fraction` | `15%` |
| Ensemble weights | `ml_engine.py -> EnsembleWeights` | `RF 35 / GBM 35 / AE 30` |
| Tract loss thresholds | `tract_engine.py` | `Normal <3% / Suspicious <10% / High Risk <20%` |
| Satellite mismatch thresholds | `satellite.py` | `Normal <15% / Suspicious <35% / High Risk <60%` |
| Satellite fusion weights | `satellite.py` | `Ensemble 60% / Satellite 40%` |

---

## Utility Scripts

| Script | Purpose |
|---|---|
| `import_csv_data.py` | Import `data/data.csv` into Supabase + retrain ML model |
| `check_connections.py` | Verify Supabase (service + publishable keys, 10 tables), Groq AI, and NASA Earthdata Cloud keys |
| `check_nasa.py` | Validate NASA EarthData JWTs against Earthdata Cloud `.h5` assets + test simulator fallback |
| `check_health.py` | Run 44 project health checks (deps, DB, ML, API, all 12 dashboard assets) |
| `check_pipeline.py` | Run end-to-end REST & pipeline verification against running FastAPI server |
| `batch_score.py` | CLI batch-score all consumers and store results |

```bash
# Import real data + retrain ML (full pipeline)
python import_csv_data.py

# Only retrain ML from CSV (skip Supabase upload)
python import_csv_data.py --skip-db

# Only import to Supabase (ML already trained)
python import_csv_data.py --skip-ml

# Test with first 500 consumers
python import_csv_data.py --limit 500

# Dry-run (no writes)
python import_csv_data.py --dry-run

# Full health check (44 checks)
python check_health.py

# Verify all external API keys (Supabase, Groq AI, NASA Earthdata Cloud)
python check_connections.py

# Verify NASA EarthData tokens & simulator fallback
python check_nasa.py

# End-to-end API pipeline check (with server running)
python check_pipeline.py

# Batch score all consumers
python batch_score.py
```

---

## Known Simplifications

Call these out honestly if presenting this project:

- **Daily aggregates, not sub-hourly telemetry.** `night_current_ratio` and
  `voltage_current_mismatch` are proxy calculations. Real ESP32 + PZEM-004T meters
  reporting every few minutes would let you compute these from timestamped intraday data.

- **Single-node blockchain (in Supabase).** Demonstrates integrity guarantees; not a
  distributed consensus system. Configure Supabase RLS on `chain_blocks` (deny
  UPDATE/DELETE) for real deployments. Swap in Hyperledger Fabric for production.

- **Satellite radiance to kWh is a calibrated approximation.** The linear model
  (expected_kwh = 0.45 * radiance + 1.2) is fitted to typical Indian residential load
  curves. A real deployment would train this per-city using historical trusted data.

- **No authentication.** The API uses CORS (*). Add OAuth2/JWT before any real deployment.

---

## Roadmap — What to Add Next

### High Priority
- **Authentication** — OAuth2 with JWT tokens; protect all /api/ routes
- **Real meter data ingestion** — MQTT subscriber (paho-mqtt) or HTTP ingest from ESP32 meters
- **Full VIIRS HDF5 pixel extraction** — use rasterio + h5py to read actual VIIRS granule files
- **Supabase RLS on chain_blocks** — deny UPDATE/DELETE for tamper-proof ledger

### Medium Priority
- **SHAP explanations** — replace rule-based explain() with shap.TreeExplainer
- **7-day predictive trend** — Prophet / LSTM model on risk_scores history
- **Scheduled auto-scoring** — APScheduler nightly job to score all consumers

### Advanced / Research
- Graph Neural Network — model consumers + tracts as a graph for coordinated theft rings
- LSTM Transformer — 60-day rolling window model for slow-ramp theft detection
- Federated learning — privacy-preserving model updates across multiple utility operators
- Smart contract auto-penalty — Solidity contract on Polygon for auto-executed penalties
- Mobile field inspector app — QR scan -> AI score -> photo upload -> blockchain evidence

---

## Changelog

### v1.3.1 (December 2026 — Current)
- **Day Thief vs. Night Thief Classifier (`app/day_night_classifier.py`, `database.py`, `main.py`, `shared.js`):** Zero-schema-change temporal classifier categorizing active anomalies into **Daytime Thief** (weekday Mon–Sat deficit spike / inductive PF / feeder loss without VIIRS night anomaly), **Nighttime Thief** (NASA VIIRS mismatch / night current ratio), **24x7 Continuous Bypass**, or **Compliant**, complete with recommended field raid windows across `index.html`, `consumers.html`, `consumer.html`, and `simulate.html` (`GET /api/day-night/summary`).
- **Consumers Directory, Monthly Grid Monitoring & AI Notice Ledger (`consumers.html`, `main.py`, `gemini_ai.py`, `terms_doc.py`):** Added 8th HTML page (`consumers.html`) featuring the 1,000-consumer directory (`GET /api/consumers/directory`), `#1 Highest Theft` priority spotlight, per-consumer & global monthly electricity charts (`/api/consumers/{code}/monthly`, `/api/monitoring/monthly`), transparent **Why Thief or Not** verdict matrix, **🤖 AI Auto-Select** statutory Section 135 / Section 126 / Clearance recommender (`/api/consumers/{code}/ai-notice-recommend` with `_to_clean_str()` list normalization in `gemini_ai.py`), persisted notice ledger (`data/notices.json`, `GET /api/notices`), and pure-Python **PDF & Word (`.docx`) Rules Exports** (`/api/terms/pdf`, `/api/terms/docx`, `/api/detection-terms`).
- **Consumer Usage Graphs Inside Reports, FIR Dossiers & Notice PDFs (`dashboard/shared.js`, `consumer.html`, `simulate.html`, `consumers.html`):** Added `buildReportUsageGraphSvg()` to embed 30-reading daily consumption trends (with 30d baseline & 7d average dashed markers), monthly Supplied/Consumed/Deficit bar charts, and simulated 30d→7d step charts directly inside Groq AI FIR modals, Printable FIR Dossiers, and Printable Theft Notice PDFs.
- **Parallel Directory Cache, Satellite Resilience & Clean Navigation (`main.py`, `database.py`, `satellite.html`, `shared.js`):** Sped up bulk consumer directory and Day/Night aggregation using `ThreadPoolExecutor(max_workers=6)` over thread-local Supabase clients, batched `.in_()` transformer queries, `get_latest_meter_telemetry_bulk()`, and a 45-second `_dir_cache` (invalidated cleanly on notice/score/tract mutations); improved `satellite.html` with `!dRes.ok` **Run Live Satellite Scan** fallback; removed the redundant `Terms & Parameters` shortcut from navbars/sidebars (`data-doc="terms-pdf"`), retaining PDF/DOCX rulebook links cleanly in `consumers.html`'s Notice Terms card and `landing.html`'s footer; updated `check_health.py` to 44 checks.

### v1.3.0 (December 2026)
- **3 Forensic & Spatial Intelligence Features (`main.py`, `consumer.html`, `evidence.html`, `simulate.html`, `shared.js`):**
  1. **Transformer Theft-Ring Radar** — Peer cluster aggregation by `transformer_id` (`GET /api/transformers/clusters`, `/api/transformers/{transformer_id}/cluster`) with transformer deficit accounting, `RING DETECTED` / `ELEVATED` / `NORMAL` bands, and interactive `🔗 Rings` Leaflet polylines & sibling accomplice tables in `consumer.html`
  2. **Live Blockchain Tamper Attack Simulator** — Non-destructive `POST /api/evidence/tamper-test` endpoint and `#tamperTestBtn` UI in `evidence.html` comparing sealed SHA-256 hashes against simulated payload tampering
  3. **One-Click Printable Court FIR Forensic Dossier** — `openPrintableDossier()` in `shared.js` (wired in `consumer.html` & `simulate.html`) exporting a formatted print dossier with verification matrix SVG, 5-model risk grid, 9 signals, FIR Markdown prose, and sealed block receipt
- **Custom Brand Identity (`brand-logo.png`) & Tab Favicons** — Replaced the SVG brand monogram across `FEATURE_LOGOS.brand`, `landing.html` header/footer, all 6 inner sidebars, DOSS `HOMEPAGE` card, printable FIR dossiers, and `<link rel="icon">` tags across all 7 HTML pages with [brand-logo.png](dashboard/brand-logo.png) (`512x512` PNG, keeping [favicon.svg](dashboard/favicon.svg) on disk)
- **Interactive Home Landing Page (`landing.html`) & `/` Root Redirect** — Added showcase homepage featuring Live Zone Radar (`#miniRadar`) with **`All | Threats | Substations`** filter pills and conic sweep, `--hero-grad` ambient hero, subtle 3D card perspective tilt (respecting `prefers-reduced-motion`), staggered reveal animations (`data-reveal`), **Interactive Multi-Signal Fusion Showcase (`#fusionShowcase`)** wired to `POST /api/simulate`, interactive 4-layer pipeline explorer, 6-module showcase deck, inline `POST /api/simulate` quick-tester, live threat ticker, and minimal footer
- **Minimal Elevated UI, Full-Space Layout & Deterministic Backend (`shared.css` / `shared.js` / `app/`)** — Refined top bar (`62px`), upper-right **4 live Color Combination Plates**, Dark/Light toggle, landing-only **DOSS Mega-Menu**, widescreen `.lp-container` (`1760px`) & `.page-wrap` (`1880px`), full-height proportional `252px` 7-item left sidebar with bottom **Grid Telemetry** card (`#sidebarTelemetryCard`), and removed `import random` from `app/main.py` (deterministic SHA-256 Case IDs) and `app/satellite.py` (deterministic harmonic radiance fallback)
- **Leaflet + Esri GIS Maps (`consumer.html` & `satellite.html`)** — Upgraded from static dot scatter to interactive Leaflet maps with `leaflet.heat` thermal overlay, theme-aware `.leaflet-container` surface (`var(--surface-2)`), and watermark-free Esri basemap tiles (`Canvas Dark/Light Gray`, `World Imagery`, `Reference Boundaries`) replacing deprecated CARTO tiles
- **Wired Simulation Lab Groq Copilot (`simulate.html`) & Hardened Async Handlers (`consumer.html`, `tract.html`, `satellite.html`)** — Added complete `checkGroqStatus()`, `generateGroqReport()`, and multi-turn `sendAiChat()` handlers in `simulate.html`, and hardened consumer/tract evidence sealing and satellite rescan buttons with `try/catch/finally` + `res.ok` checks and theme-consistent styling (`#sealTractBtn`)
- **Backend, API Diagnostics & Maintenance Reliability** — Added `decode_nasa_jwt()`, `discover_vnp46a1_asset_url()`, and `validate_nasa_token()` in `app/satellite.py` and fixed `check_connections.py` / `check_nasa.py` to verify NASA Bearer tokens against protected CMR `VNP46A1` Earthdata Cloud `.h5` assets (`Range: bytes=0-0`) plus Supabase publishable & service keys; harmonized `DEFAULT_GROQ_MODEL = "groq/compound"` across `app/gemini_ai.py`, `app/main.py`, `.env.example`, and `check_connections.py`; switched `app/database.py` to thread-local Supabase clients; added `POST /api/satellite/scan/{code}`; anchored `/api/tracts/{tract_code}` and `/api/satellite/{code}/history`; added `/ui/*` `Cache-Control: no-store` middleware; fixed Python syntax in `batch_score.py` and `dashboard_fix.py`; updated `check_health.py` (42 checks) and `check_pipeline.py` (`/api/blockchain/blocks`)

### v1.2.1 (September 2026)
- **Dark / Light mode toggle** — full theme switch across the dashboard, persisted via `localStorage`
- **SVG outline nav icons** — replaced emoji icons with clean stroke SVGs in the sidebar
- **SENTINEL // APEX brand logo** — integrated in sidebar, hero banner, and browser favicon
- **Polished light mode** — complete `[data-theme="light"]` CSS with crisp backgrounds, shadows, and contrast for component classes
- **KNOWLEDGE.md & shared.css rebuild** — comprehensive internal documentation and initial `shared.css` design-system rewrite (originally rewritten in v1.2.1; expanded to `2,923` lines in v1.3.1)

### v1.2.0 (September 2026)
- Fixed critical date-anchor bug in features.py: build_features() now anchors 7/30-day windows to consumer's most recent reading timestamp (not wall-clock), fixing ML scoring for historical datasets
- Fixed blocking server startup: init_db() and run_seed() moved to background thread — server now starts in under 10 seconds
- Fixed N+1 query in /api/tracts: added get_all_latest_tract_readings() bulk query — endpoint now returns 1,000 tracts in <3 seconds
- Fixed N+1 query in /api/satellite/scan and /api/satellite/heatmap: added get_all_latest_satellite_obs() bulk query
- Fixed missing last_block_hash in /api/dashboard/summary response
- Reseeded database: transformer_loads, transmission_tracts, tract_readings populated (35,000 tract readings)
- Groq AI integration: natural-language theft reports via LLaMA 3

### v1.1.0 (September 2026)
- Real dataset loaded: data/data.csv with 42,372 consumers (2014-2016)
- ML model retrained on real data (42,364 samples, 8.5% theft rate)
- import_csv_data.py -- one-shot CSV import + ML retrain pipeline
- check_health.py -- 40-point project health checker
- Fixed /api/dashboard/summary 500 error on first boot (blockchain PGRST002)

### v1.0.0 (Initial)
- Multi-model AI ensemble (RF + GBM + Autoencoder)
- Transmission tract energy balance analysis
- NASA VIIRS satellite cross-referencing
- Blockchain tamper-evident evidence ledger
- FastAPI backend with 25+ REST endpoints
- 6-page command-center dashboard

---

## Requirements

```text
fastapi==0.111.0
uvicorn[standard]==0.29.0
aiofiles>=23.2.0
supabase>=2.0.0
python-dotenv>=1.0.0
pydantic==2.13.4
python-multipart==0.0.9
scikit-learn>=1.3.0
pandas>=2.0.0
numpy>=1.26.0
joblib>=1.3.0
httpx>=0.27.0
requests>=2.31.0
```

Optional upgrades:
```bash
pip install xgboost      # drop-in for GradientBoostingClassifier
pip install shap         # replace rule-based explain() with SHAP attribution
pip install paho-mqtt    # replace iot_simulator.py with real MQTT ingestion
pip install rasterio     # read VIIRS HDF5 granules at pixel level
pip install h5py         # parse raw VNP46A1 HDF5 files from NASA EarthData
```

---

## License

MIT License.

---

## Related Documents

- [PRD.md](PRD.md) — Full Product Requirements Document
- [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) — Detailed system design, workflows, API map, and frontend flows
- [KNOWLEDGE.md](KNOWLEDGE.md) — Complete internal knowledge base (architecture, API, ML, DB schema, data flow)
