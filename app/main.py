"""
SmartGrid Sentinel - FastAPI backend (Supabase edition)

Run:
    uvicorn app.main:app --reload

Database:
    Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env.
    Run supabase_migration.sql in the Supabase SQL Editor first.

Core endpoints:
    GET  /api/consumers                       list all consumers
    GET  /api/consumers/{code}/readings        raw meter history
    GET  /api/score/{code}                     run AI ensemble, store + return risk score
    GET  /api/risk/heatmap                     zone-level risk aggregation for the map
    GET  /api/priority-queue                   inspection priority list (highest risk first)
    POST /api/evidence/{code}                  freeze current risk score as blockchain evidence
    GET  /api/evidence/verify/{case_id}        recompute + compare hash against the chain
    GET  /api/dashboard/summary                command-center style summary stats
    GET  /health                               liveness probe
"""
from contextlib import asynccontextmanager
from dotenv import load_dotenv
load_dotenv()

import json
import hashlib
import webbrowser
import threading
import os as _os_startup
from pathlib import Path as _Path
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, Response
from datetime import datetime, timezone, timedelta

from . import blockchain
from . import tract_engine as _tract_mod
from . import satellite as _sat_mod
from .terms_doc import build_terms_pdf, build_terms_docx
from .database import (
    Consumer, MeterReading, RiskScore, EvidenceRecord,
    SupplyNode, TransmissionTract, TractReading,
    SatelliteObservation,
    _ResilientClient, _get_supabase, _parse_ts,
    get_db, init_db,
    # Supabase query helpers
    get_all_consumers, get_consumer,
    get_meter_readings,
    get_latest_risk_score, add_risk_score, get_all_latest_risk_scores,
    get_evidence_record, count_evidence_by_status, add_evidence_record,
    get_latest_satellite_obs, get_all_latest_satellite_obs, get_satellite_history,
    get_all_supply_nodes, get_supply_node,
    get_all_tracts, get_tract, get_tract_by_consumer,
    get_latest_tract_reading, get_all_latest_tract_readings, get_tract_readings_since,
    get_all_tract_readings_paginated,
    get_latest_transformer_loads_bulk, get_latest_meter_kwh_bulk,
    get_latest_meter_telemetry_bulk,
)
from .day_night_classifier import (
    classify_theft_schedule,
    get_tract_weekday_sunday_stats,
    invalidate_tract_schedule_cache,
    compute_vi_mismatch,
)
from .ml_engine import EnsembleWeights, load_or_train_ensemble
from .features import build_features
from .iot_simulator import run_seed
from .tract_engine import analyze_reading, aggregate_tract_history
from .satellite import (
    analyse_consumer_satellite, fuse_scores, explain_mismatch,
    classify_mismatch,
)

_ensemble = None
_NOTICES_FILE = _Path(__file__).resolve().parent.parent / "data" / "notices.json"
_notice_lock = threading.Lock()
_monthly_cache: dict = {"ts": 0.0, "rows": None}
_monthly_cache_lock = threading.Lock()
_dir_cache: dict = {"ts": 0.0, "profiles": None, "meta": None}
_dir_cache_lock = threading.Lock()


def _invalidate_dir_cache() -> None:
    with _dir_cache_lock:
        _dir_cache["profiles"] = None
        _dir_cache["meta"] = None
        _dir_cache["ts"] = 0.0


def _load_notices() -> list[dict]:
    with _notice_lock:
        if not _NOTICES_FILE.exists():
            return []
        try:
            data = json.loads(_NOTICES_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []


def _save_notices(notices: list[dict]) -> None:
    with _notice_lock:
        _NOTICES_FILE.parent.mkdir(parents=True, exist_ok=True)
        _NOTICES_FILE.write_text(json.dumps(notices, indent=2), encoding="utf-8")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: seed Supabase, load the ML ensemble, and score all consumers."""
    global _ensemble

    # Load the ML ensemble synchronously (fast — local file).
    _ensemble = load_or_train_ensemble()

    # Run DB init, seeding, and auto-scoring in background threads so the
    # server accepts requests immediately without blocking on Supabase I/O.
    def _background_startup():
        import logging as _log
        logger = _log.getLogger("smartgrid")

        try:
            init_db()
        except Exception as e:
            logger.warning("init_db() failed (Supabase may be paused): %s", str(e)[:120])

        try:
            run_seed()
        except Exception as e:
            logger.warning(
                "run_seed() failed (Supabase may be paused — go to supabase.com and restore your project): %s",
                str(e)[:120],
            )

        # Score any consumers that don't yet have a risk score.
        try:
            from .database import (
                _get_supabase, get_all_consumers, get_all_latest_risk_scores,
                RiskScore, add_risk_score,
            )
            from .features import build_features
            from datetime import datetime, timezone
            db = _get_supabase()
            consumers = get_all_consumers(db)
            existing  = get_all_latest_risk_scores(db)
            scored = 0
            for c in consumers:
                if c.consumer_code in existing:
                    continue
                features = build_features(db, c)
                if not features:
                    continue
                result = _ensemble.score(features)
                add_risk_score(db, RiskScore(
                    consumer_code     = c.consumer_code,
                    timestamp         = datetime.now(timezone.utc).replace(tzinfo=None),
                    rf_score          = result["rf_score"],
                    xgb_score         = result["xgb_score"],
                    autoencoder_score = result["autoencoder_score"],
                    ensemble_score    = result["ensemble_score"],
                    risk_band         = result["risk_band"],
                    explanation       = "; ".join(result["explanation"]),
                ))
                scored += 1
            if scored:
                print(f"Auto-scored {scored} new consumers.")
        except Exception as exc:
            print(f"[auto-score] warning: {exc}")

    threading.Thread(target=_background_startup, daemon=True).start()

    # Auto-open the dashboard in the default browser after startup
    def _open_browser():
        webbrowser.open("http://127.0.0.1:8000")
    threading.Timer(1.0, _open_browser).start()
    yield


app = FastAPI(
    title="SmartGrid Sentinel API",
    version="1.0",
    description=(
        "AI-powered electricity theft detection — multi-model ensemble, "
        "transformer-level loss analysis, explainable risk scores, and a "
        "blockchain-style tamper-evident evidence ledger."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _no_cache_ui(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/ui/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        if "etag" in response.headers:
            del response.headers["etag"]
        if "last-modified" in response.headers:
            del response.headers["last-modified"]
    return response

# ── Dashboard static files served at /ui  ─────────────────────────────────
# Mounted at /ui (NOT /) so that /api/* routes are never shadowed.
_dashboard_dir = _os_startup.path.join(_os_startup.path.dirname(__file__), "..", "dashboard")
app.mount("/ui", StaticFiles(directory=_dashboard_dir, html=True), name="dashboard")


@app.get("/", include_in_schema=False)
def root_redirect():
    """Redirect bare / to the interactive landing homepage."""
    return RedirectResponse(url="/ui/landing.html")


def _get_ensemble():
    if _ensemble is None:
        raise HTTPException(503, "ML ensemble is not loaded yet; server is still starting up")
    return _ensemble


def _get_consumer_or_404(db, code: str) -> Consumer:
    c = get_consumer(db, code)
    if not c:
        raise HTTPException(404, f"Consumer {code} not found")
    return c


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Meta"])
def health():
    """Liveness probe — returns 200 when the server is up and the ensemble loaded."""
    chain = blockchain.verify_chain()
    return {
        "status": "ok",
        "ensemble_loaded": _ensemble is not None,
        "blockchain_valid": chain.get("valid"),
        "blockchain_length": chain.get("length"),
        "database": "Supabase",
    }


# ---------------------------------------------------------------------------
# Simulation endpoint  (no DB — works entirely in-memory for the demo)
# ---------------------------------------------------------------------------
from pydantic import BaseModel as _BaseModel, Field as _Field

class SimulateRequest(_BaseModel):
    avg_kwh_7d:                  float = _Field(..., ge=0, le=300)
    avg_kwh_prior_30d:           float = _Field(..., ge=0, le=300)
    pct_drop_recent_vs_baseline: float = _Field(..., ge=-0.5, le=1)
    night_current_ratio:         float = _Field(..., ge=0, le=1.5)
    voltage_current_mismatch:    float = _Field(..., ge=0, le=1)
    power_factor_avg:            float = _Field(..., ge=0.3, le=1)
    power_factor_std:            float = _Field(..., ge=0, le=0.5)
    load_vs_contracted_ratio:    float = _Field(..., ge=0, le=2)
    transformer_loss_share:      float = _Field(..., ge=0, le=0.8)

@app.post("/api/simulate", tags=["Simulation"])
def simulate_theft(req: SimulateRequest, ensemble=Depends(_get_ensemble)):
    """
    Run the AI ensemble directly on raw feature values — no consumer record needed.
    Used by the interactive theft simulation page.
    """
    features = req.model_dump()
    result   = ensemble.score(features)
    tx_loss = float(features.get("transformer_loss_share", 0.0))
    sim_tract_status = (
        "Critical" if tx_loss >= 0.20 else
        "High Risk" if tx_loss >= 0.12 else
        "Suspicious" if tx_loss >= 0.06 else
        "Normal"
    )
    sched = classify_theft_schedule(
        is_alert=(result["risk_band"] != "Normal") or (sim_tract_status != "Normal"),
        ml_score=float(result["ensemble_score"]),
        ae_score=float(result["autoencoder_score"]),
        explanation_text="; ".join(result.get("explanation") or []),
        tract_status=sim_tract_status,
        theft_pct=round(tx_loss * 100.0, 1),
        sat_status="Unknown",
        pf_avg=float(features.get("power_factor_avg", 0.92)),
        vi_mismatch=float(features.get("voltage_current_mismatch", 0.0)),
        night_current_ratio=float(features.get("night_current_ratio", 0.0)),
    )
    return {
        **result,
        **sched,
        "features": features,
        "consumer_code": "SIM-CONSUMER",
        "zone": "SIMULATION",
    }


# ---------------------------------------------------------------------------
# Groq AI — Case Report Generator & Investigation Chat Assistant
# ---------------------------------------------------------------------------
from .gemini_ai import (
    DEFAULT_GROQ_MODEL,
    generate_case_report,
    chat_with_assistant,
    recommend_notice_classification,
)
import os as _os

class _ReportRequest(_BaseModel):
    context: dict

class _ChatMessage(_BaseModel):
    role: str
    text: str

class _ChatRequest(_BaseModel):
    messages: list[_ChatMessage]
    context: dict | None = None

@app.get("/api/ai/status", tags=["AI Assistant"])
def ai_status():
    """Check whether the Groq API key is configured."""
    key   = _os.getenv("GROQ_API_KEY", "")
    model = _os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    return {
        "configured":  bool(key),
        "model":       model,
        "provider":    "Groq",
        "key_preview": (key[:8] + "…" + key[-4:]) if len(key) > 12 else ("SET" if key else "NOT SET"),
    }

@app.post("/api/ai/report", tags=["AI Assistant"])
async def ai_case_report(req: _ReportRequest):
    """Generate a formal, FIR-ready investigation report using Groq."""
    try:
        report_md = await generate_case_report(req.context)
        return {"report": report_md, "model": _os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Groq API error: {e}")

@app.post("/api/ai/chat", tags=["AI Assistant"])
async def ai_chat(req: _ChatRequest):
    """Multi-turn investigation assistant chat powered by Groq."""
    try:
        messages = [m.model_dump() for m in req.messages]
        reply    = await chat_with_assistant(messages, req.context)
        return {"reply": reply, "model": _os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Groq API error: {e}")


# ---------------------------------------------------------------------------
# Consumer endpoints
# ---------------------------------------------------------------------------

class _TheftNoticeRequest(_BaseModel):
    reason:            Optional[str] = None
    clause:            Optional[str] = None
    recipient_contact: Optional[str] = None
    inspector_name:    str = "Revenue Protection Officer"
    custom_note:       Optional[str] = None


NOTICE_CLAUSE_MAP = {
    "sec135": "Section 135 — Theft of Electricity (Electricity Act 2003)",
    "sec126": "Section 126 — Unauthorized Use / Excess Load Assessment",
    "audit":  "Compliance & Meter Verification Notice (Non-Theft / Audit)",
}


def _recommend_notice_classification(
    is_alert: bool,
    supplied_kwh: float,
    consumed_kwh: float,
    theft_kwh: float,
    theft_pct: float,
    tract_status: str,
    ml_score: float,
    ml_band: str,
    sat_status: str,
    sat_mismatch_pct: float,
    reasons: list[str],
) -> dict:
    """Deterministic ML + grid-telemetry classifier picking the best statutory clause and reason."""
    reason_blob = " ".join(reasons).lower()
    tamper_keywords = any(k in reason_blob for k in ("bypass", "tap", "power factor", "mismatch", "drop", "autoencoder"))
    if not is_alert:
        ckey = "audit"
        conf = 96
        note = "No enforcement action required; archive meter calibration check during next routine cycle."
        rationale = (
            f"AI selected Clearance / Audit ({conf}% conf): Metered {consumed_kwh:.1f} kWh matches supplied "
            f"{supplied_kwh:.1f} kWh with Normal ML score ({ml_score:.1f}%)."
        )
    elif (
        ml_band in ("Critical", "High Risk")
        or tract_status in ("Critical", "High Risk")
        or theft_pct >= 12.0
        or sat_status in ("Critical", "High Risk")
        or (tamper_keywords and (ml_score >= 45.0 or theft_pct >= 8.0))
    ):
        ckey = "sec135"
        conf = int(min(99, round(70 + ml_score * 0.22 + min(14, theft_pct * 0.3))))
        note = "Inspect CT/meter seals, verify service-drop tap points, and log tamper evidence photos."
        rationale = (
            f"AI selected Sec 135 Theft ({conf}% conf): Unaccounted loss {theft_kwh:.1f} kWh ({theft_pct:.1f}%) "
            f"and {ml_band} ML risk ({ml_score:.1f}%) match unauthorized abstraction indicators."
        )
    else:
        ckey = "sec126"
        conf = int(min(95, round(66 + ml_score * 0.35 + min(12, theft_pct * 0.4))))
        note = "Verify connected appliance load against sanctioned kW and inspect tariff category."
        rationale = (
            f"AI selected Sec 126 Excess ({conf}% conf): {ml_band} anomaly ({ml_score:.1f}%) with moderate "
            f"variance ({theft_pct:.1f}%) points to excess load or tariff assessment over physical bypass."
        )

    rec_reason = "\n".join(f"• {r}" for r in reasons[:4])
    return {
        "clause_key":         ckey,
        "clause_full":        NOTICE_CLAUSE_MAP[ckey],
        "confidence_pct":     conf,
        "recommended_reason": rec_reason,
        "recommended_note":   note,
        "rationale":          rationale,
        "source":             "ML Auto-Classifier",
    }


def _build_verdict_and_terms(
    is_alert: bool,
    supplied_kwh: float,
    consumed_kwh: float,
    tech_loss_kwh: float,
    theft_kwh: float,
    theft_pct: float,
    tract_status: str,
    ml_score: float,
    ml_band: str,
    sat_status: str,
    sat_mismatch_pct: float,
    clause: str = "Section 135 — Theft of Electricity (Electricity Act 2003)",
) -> dict:
    """Explain clearly why a consumer is or is not classified as an electricity thief, plus legal/clearance terms."""
    feeder_passed = tract_status == "Normal"
    ai_passed = ml_band == "Normal"
    sat_flagged = sat_status not in ("Normal", "Unknown")

    why_thief_or_not = [
        {
            "criterion": "Feeder Balance",
            "status": "WITHIN LIMIT" if feeder_passed else "DEFICIT",
            "passed": feeder_passed,
            "explanation": (
                (
                    f"Supplied {supplied_kwh:.1f} kWh aligns with Consumed {consumed_kwh:.1f} kWh + {tech_loss_kwh:.1f} kWh loss"
                    + (f" ({theft_kwh:.1f} kWh minor variance within tolerance)." if theft_kwh > 0 else ".")
                )
                if feeder_passed
                else f"{theft_kwh:.1f} kWh ({theft_pct:.1f}%) unaccounted gap between Supplied {supplied_kwh:.1f} kWh and Billed {consumed_kwh:.1f} kWh."
            ),
        },
        {
            "criterion": "AI Ensemble",
            "status": "NORMAL" if ai_passed else ml_band.upper(),
            "passed": ai_passed,
            "explanation": (
                f"ML Risk {ml_score:.1f}% is below the theft threshold — normal meter signature."
                if ai_passed
                else f"ML Risk {ml_score:.1f}% ({ml_band}) flags anomalous load drop, night tap, or power-factor deviation."
            ),
        },
        {
            "criterion": "Satellite VIIRS",
            "status": sat_status.upper() if sat_status != "Unknown" else "PENDING",
            "passed": not sat_flagged,
            "explanation": (
                f"Nightlight mismatch {sat_mismatch_pct:.1f}% indicates unbilled nighttime consumption."
                if sat_flagged
                else ("Orbital nightlight radiance aligns with billed consumption." if sat_status == "Normal" else "No orbital mismatch flagged.")
            ),
        },
    ]

    if is_alert:
        verdict = "THIEF_DETECTED"
        verdict_title = f"Classified: Electricity Theft Risk ({ml_band if ml_band != 'Normal' else tract_status})"
        triggers = [item["criterion"] for item in why_thief_or_not if not item["passed"]]
        verdict_summary = (
            f"Consumer IS flagged for electricity theft / unauthorized use due to {', '.join(triggers) or 'multi-signal anomaly'}."
        )
        clause_label = clause.split("—")[0].strip()
        if clause_label.startswith("Section 126"):
            stat_term = "Statutory Provision (Section 126): Unauthorized excess load or tariff category misuse attracts civil provisional assessment without tampering prosecution."
        elif clause_label.startswith("Compliance"):
            stat_term = "Compliance Verification Notice: Account reviewed under routine audit protocol; preserve meter access for scheduled verification."
        else:
            stat_term = f"Statutory Provision ({clause_label}): Unauthorized abstraction or meter bypass attracts provisional energy recovery assessment."
        legal_terms = [
            f"Why Classified as Thief: Unaccounted energy loss of {theft_kwh:.1f} kWh ({theft_pct:.1f}%) and/or AI risk {ml_score:.1f}% breaches normal feeder tolerance.",
            stat_term,
            "7-Day Inspection & Seal Integrity Term: Meter seals, CT wiring, and service drop must remain intact for physical inspection.",
            "Right to Dispute: Consumer may submit connected-load records or request NABL meter calibration testing within 7 calendar days.",
        ]
    else:
        verdict = "NOT_A_THIEF"
        verdict_title = "Not a Thief — Compliant Supply Verified"
        verdict_summary = (
            "Consumer is NOT classified as an electricity thief: metered usage matches substation supply and ML patterns are normal."
        )
        legal_terms = [
            f"Why Not Classified as Thief: Billed {consumed_kwh:.1f} kWh reconciles with Supplied {supplied_kwh:.1f} kWh within technical loss tolerance, with normal ML score ({ml_score:.1f}%).",
            "Clearance Term: No Section 135 theft allegation, tampering penalty, or disconnection order applies to this account.",
            "Verification Record: Notice serves strictly as routine feeder reconciliation or pre-scheduled meter health confirmation.",
        ]

    return {
        "is_thief":         is_alert,
        "verdict":          verdict,
        "verdict_title":    verdict_title,
        "verdict_summary":  verdict_summary,
        "why_thief_or_not": why_thief_or_not,
        "legal_terms":      legal_terms,
    }


def _get_tract_schedule_stats_safe(db) -> dict[str, dict]:
    """Load cached weekday/Sunday tract theft averages only when backed by real DB rows."""
    if not isinstance(db, _ResilientClient):
        return {}
    try:
        return get_tract_weekday_sunday_stats(db=db, preloaded_rows=_get_cached_tract_reading_rows())
    except Exception:
        return {}


def _resolve_tract_for_consumer(db, code: str) -> Optional[TransmissionTract]:
    if isinstance(db, _ResilientClient):
        return get_tract_by_consumer(db, code)
    return next((t for t in get_all_tracts(db) if t.consumer_code == code), None)


def _compose_consumer_profile(
    c: Consumer,
    score_rec: Optional[RiskScore],
    tract: Optional[TransmissionTract],
    node: Optional[SupplyNode],
    t_reading: Optional[TractReading],
    meter_kwh_val: Optional[float],
    sat_obs: Optional[SatelliteObservation],
    notices_count: int = 0,
    meter_telemetry: Optional[dict] = None,
    tract_sched_stats: Optional[dict] = None,
) -> dict:
    """Build a unified consumer profile combining identity, address, supply/consume telemetry, and alert reasons."""
    consumed_kwh = round(float(t_reading.received_kwh), 2) if t_reading else round(float(meter_kwh_val or 0.0), 2)
    if t_reading:
        supplied_kwh = round(float(t_reading.supply_kwh), 2)
        tech_loss_kwh = round(float(t_reading.technical_loss_kwh), 2)
        theft_kwh = round(float(t_reading.theft_kwh), 2)
        theft_pct = round(float(t_reading.theft_pct), 2)
        tract_status = t_reading.status
        reading_ts = t_reading.timestamp.isoformat()
    else:
        exp_loss = float(tract.expected_loss_pct) if tract else 0.05
        tech_loss_kwh = round(consumed_kwh * exp_loss, 2)
        supplied_kwh = round(consumed_kwh + tech_loss_kwh, 2)
        theft_kwh = 0.0
        theft_pct = 0.0
        tract_status = "Normal"
        reading_ts = None

    ml_score = round(float(score_rec.ensemble_score), 1) if score_rec else 0.0
    ml_band = score_rec.risk_band if score_rec else "Normal"
    is_alert = (ml_band != "Normal") or (tract_status != "Normal")
    alert_state = "Alert" if is_alert else "Normal"

    node_code = node.node_code if node else (tract.supply_node_code if tract else "UNASSIGNED")
    node_name = node.name if node else (f"Feeder {node_code}" if node_code != "UNASSIGNED" else "Local Distribution Feeder")
    address = (
        f"{c.zone} Zone · {node_name} Corridor ({c.transformer_id}), "
        f"Maharashtra Grid ({c.latitude:.4f}°N, {c.longitude:.4f}°E)"
    )

    reasons: list[str] = []
    if ml_band != "Normal":
        reasons.append(f"AI Ensemble flagged {ml_band} ({ml_score:.1f}% risk score)")
    if score_rec and score_rec.explanation:
        for bullet in score_rec.explanation.split("; "):
            txt = bullet.strip()
            if txt and "within normal" not in txt.lower():
                reasons.append(txt)
    if theft_kwh > 0 and tract_status != "Normal":
        reasons.append(
            f"Feeder energy deficit on {tract.tract_code if tract else node_code}: "
            f"{theft_kwh:.1f} kWh ({theft_pct:.1f}%) unaccounted "
            f"(Supplied {supplied_kwh:.1f} kWh vs Consumed {consumed_kwh:.1f} kWh)"
        )
    sat_status = (
        sat_obs.mismatch_status
        if sat_obs and isinstance(getattr(sat_obs, "mismatch_status", None), str)
        else "Unknown"
    )
    raw_sat_pct = getattr(sat_obs, "mismatch_pct", None) if sat_obs else None
    sat_mismatch_pct = round(float(raw_sat_pct), 1) if isinstance(raw_sat_pct, (int, float)) else 0.0
    if sat_status not in ("Normal", "Unknown") and isinstance(getattr(sat_obs, "expected_kwh", None), (int, float)):
        reasons.append(
            f"Satellite VIIRS radiance mismatch ({sat_status}): "
            f"expected {sat_obs.expected_kwh:.1f} kWh vs {sat_obs.actual_kwh:.1f} kWh billed ({sat_mismatch_pct:.1f}%)"
        )
    if not reasons:
        reasons.append("Metered consumption matches feeder supply within normal technical tolerance.")
    ai_rec = _recommend_notice_classification(
        is_alert=is_alert,
        supplied_kwh=supplied_kwh,
        consumed_kwh=consumed_kwh,
        theft_kwh=theft_kwh,
        theft_pct=theft_pct,
        tract_status=tract_status,
        ml_score=ml_score,
        ml_band=ml_band,
        sat_status=sat_status,
        sat_mismatch_pct=sat_mismatch_pct,
        reasons=reasons,
    )
    verdict_info = _build_verdict_and_terms(
        is_alert=is_alert,
        supplied_kwh=supplied_kwh,
        consumed_kwh=consumed_kwh,
        tech_loss_kwh=tech_loss_kwh,
        theft_kwh=theft_kwh,
        theft_pct=theft_pct,
        tract_status=tract_status,
        ml_score=ml_score,
        ml_band=ml_band,
        sat_status=sat_status,
        sat_mismatch_pct=sat_mismatch_pct,
        clause=ai_rec["clause_full"],
    )

    expl_raw = (score_rec.explanation or "") if score_rec else ""
    pf_avg = float(meter_telemetry.get("power_factor", 0.92)) if meter_telemetry else 0.92
    vi_gap = (
        compute_vi_mismatch(
            float(meter_telemetry.get("kwh") or consumed_kwh),
            float(meter_telemetry.get("voltage") or 230.0),
            float(meter_telemetry.get("current") or 0.0),
            pf_avg,
        )
        if meter_telemetry else 0.0
    )
    sched = classify_theft_schedule(
        is_alert=is_alert,
        ml_score=ml_score,
        ae_score=float(score_rec.autoencoder_score) if score_rec else 0.0,
        explanation_text=expl_raw,
        tract_status=tract_status,
        theft_pct=theft_pct,
        weekday_theft_pct=tract_sched_stats.get("weekday_theft_pct") if tract_sched_stats else None,
        sunday_theft_pct=tract_sched_stats.get("sunday_theft_pct") if tract_sched_stats else None,
        sat_status=sat_status,
        sat_mismatch_pct=sat_mismatch_pct,
        pf_avg=pf_avg,
        vi_mismatch=vi_gap,
    )

    severity_score = round(theft_kwh * 1.4 + theft_pct * 0.9 + ml_score, 2)
    return {
        "consumer_code":      c.consumer_code,
        "name":               c.name or f"Consumer {c.consumer_code[:8]}",
        "zone":               c.zone,
        "address":            address,
        "latitude":           c.latitude,
        "longitude":          c.longitude,
        "location_coords":    f"{c.latitude:.5f}, {c.longitude:.5f}",
        "transformer_id":     c.transformer_id,
        "contracted_load_kw": c.contracted_load_kw,
        "supply_node_code":   node_code,
        "supply_node_name":   node_name,
        "tract_code":         tract.tract_code if tract else None,
        "supplied_kwh":       supplied_kwh,
        "consumed_kwh":       consumed_kwh,
        "technical_loss_kwh": tech_loss_kwh,
        "theft_kwh":          theft_kwh,
        "theft_pct":          theft_pct,
        "tract_status":       tract_status,
        "risk_score":         ml_score,
        "risk_band":          ml_band,
        "alert_state":        alert_state,
        "satellite_status":   sat_status,
        "satellite_mismatch_pct": sat_mismatch_pct,
        **sched,
        "reasons":            reasons,
        "primary_reason":     reasons[0],
        "is_thief":           verdict_info["is_thief"],
        "verdict":            verdict_info["verdict"],
        "verdict_title":      verdict_info["verdict_title"],
        "verdict_summary":    verdict_info["verdict_summary"],
        "why_thief_or_not":   verdict_info["why_thief_or_not"],
        "legal_terms":        verdict_info["legal_terms"],
        "ai_recommendation":  ai_rec,
        "severity_score":     severity_score,
        "last_reading_at":    reading_ts,
        "notices_sent":       notices_count,
    }


@app.get("/api/detection-terms", tags=["Risk"])
def get_detection_terms():
    """Return authoritative machine-verified thresholds, anomaly signals, and legal notice terms."""
    w = EnsembleWeights()
    return {
        "verdict_rule": {
            "thief_alert_condition": "AI Ensemble Risk Band != Normal (Score >= 30) OR Transmission Tract Status != Normal (Deficit >= 3.0%)",
            "not_thief_condition": "AI Ensemble Score < 30 (Normal) AND Transmission Tract Deficit < 3.0% (Normal)",
        },
        "ml_ensemble": {
            "weights": {
                "random_forest_pct": int(w.rf * 100),
                "gradient_boosting_pct": int(w.xgb * 100),
                "autoencoder_pct": int(w.autoencoder * 100),
            },
            "bands": [
                {"band": "Normal",     "range": "< 30.0",     "meaning": "Meter usage & electrical profile within baseline"},
                {"band": "Suspicious", "range": "30.0 – 59.9", "meaning": "Moderate anomaly detected — schedule meter inspection"},
                {"band": "High Risk",  "range": "60.0 – 79.9", "meaning": "Strong multi-signal theft indicators — field audit required"},
                {"band": "Critical",   "range": ">= 80.0",    "meaning": "Active bypass / illegal tap signature — urgent notice"},
            ],
            "anomaly_signals": [
                {"signal": "Consumption Drop",      "metric": "pct_drop_recent_vs_baseline", "condition": "> 30% drop",      "meaning": "7-day avg collapsed sharply vs 30-day baseline"},
                {"signal": "Night-time Load",       "metric": "night_current_ratio",         "condition": "> 40% share",     "meaning": "High 10 PM – 6 AM current indicating unmetered tap"},
                {"signal": "V/I Mismatch",          "metric": "voltage_current_mismatch",    "condition": "> 0.20 index",    "meaning": "Voltage/current violate Ohm's Law (CT shunt/bypass)"},
                {"signal": "Low Power Factor",      "metric": "power_factor_avg",            "condition": "< 0.80 PF",       "meaning": "Inductive bypass or measurement circuit tampering"},
                {"signal": "PF Fluctuation",        "metric": "power_factor_std",            "condition": "> 0.08 std dev",  "meaning": "Erratic PF values suggesting spoofed meter readings"},
                {"signal": "Transformer Loss",      "metric": "transformer_loss_share",      "condition": "> 12% of feeder", "meaning": "Consumer feeder contributes large unexplained loss"},
                {"signal": "Novel History Anomaly", "metric": "autoencoder_score",           "condition": "> 70th pct error","meaning": "Unsupervised Autoencoder flags unseen abnormal profile"},
            ],
        },
        "tract_balance": {
            "formula": "theft_kwh = max(0, supply_kwh - received_kwh - (supply_kwh × expected_loss_pct)); theft_pct = (theft_kwh / supply_kwh) × 100",
            "default_expected_loss_pct": 5.0,
            "bands": [
                {"band": "Normal",     "range": f"< {_tract_mod.NORMAL_THRESHOLD:.0f}%",                                                     "meaning": "Within standard technical line-loss tolerance"},
                {"band": "Suspicious", "range": f"{_tract_mod.NORMAL_THRESHOLD:.0f}% – {_tract_mod.SUSPICIOUS_THRESHOLD - 0.1:.1f}%",         "meaning": "Minor excess loss — monitor or check loose joints"},
                {"band": "High Risk",  "range": f"{_tract_mod.SUSPICIOUS_THRESHOLD:.0f}% – {_tract_mod.HIGH_RISK_THRESHOLD - 0.1:.1f}%",     "meaning": "Probable partial bypass or meter calibration fault"},
                {"band": "Critical",   "range": f">= {_tract_mod.HIGH_RISK_THRESHOLD:.0f}%",                                                 "meaning": "Direct bypass tap or severe energy leakage"},
            ],
        },
        "satellite_viirs": {
            "formula": f"expected_kwh = max(0.5, {_sat_mod.RADIANCE_TO_KWH_SLOPE} × radiance + {_sat_mod.RADIANCE_TO_KWH_INTERCEPT}); confidence = max(0, 1 - cloud_cover_pct / 100); adjusted_mismatch = mismatch_pct × confidence",
            "fusion": f"Fused Score = {int(_sat_mod.ENSEMBLE_WEIGHT * 100)}% AI Ensemble + {int(_sat_mod.SATELLITE_WEIGHT * 100)}% Satellite Score (scaled by clear-sky confidence)",
            "bands": [
                {"band": "Normal",     "range": f"< {_sat_mod.NORMAL_THRESHOLD:.0f}%",                                                 "meaning": "Billed kWh agrees with orbital nighttime radiance"},
                {"band": "Suspicious", "range": f"{_sat_mod.NORMAL_THRESHOLD:.0f}% – {_sat_mod.SUSPICIOUS_THRESHOLD - 0.1:.1f}%",     "meaning": "Moderate unbilled activity gap — continue monitoring"},
                {"band": "High Risk",  "range": f"{_sat_mod.SUSPICIOUS_THRESHOLD:.0f}% – {_sat_mod.HIGH_RISK_THRESHOLD - 0.1:.1f}%", "meaning": "High nightlight activity despite low billed meter kWh"},
                {"band": "Critical",   "range": f">= {_sat_mod.HIGH_RISK_THRESHOLD:.0f}%",                                             "meaning": "Bright nighttime premises vs minimal metered load"},
            ],
        },
        "transformer_rings": {
            "rules": [
                {"status": "RING DETECTED", "condition": ">= 2 High/Critical consumers on same TXF AND (avg risk >= 42.0 OR unexplained TXF loss >= 12.0%)", "meaning": "Coordinated neighborhood/feeder collusion"},
                {"status": "ELEVATED",      "condition": ">= 1 High/Critical consumer OR avg transformer risk >= 28.0",                                         "meaning": "Developing cluster risk on shared transformer"},
                {"status": "NORMAL",        "condition": "All members Normal and avg risk < 28.0",                                                            "meaning": "Shared transformer cluster healthy"},
            ],
        },
        "day_night_schedule": {
            "rules": [
                {"class": "Daytime Thief",          "condition": "Mon–Sat weekday feeder deficit > Sunday OR feeder deficit while NASA VIIRS night is Normal OR inductive PF < 0.84", "meaning": "Workshop, motor, AC or daylight bypass active during business hours (Raid 10:30 AM – 4:30 PM)"},
                {"class": "Nighttime Thief",        "condition": "NASA VIIRS night radiance mismatch != Normal OR night_current_ratio > 0.34 OR off-workday anomaly",               "meaning": "After-hours nocturnal hook/tap active overnight (Patrol 9:30 PM – 2:30 AM)"},
                {"class": "24x7 Continuous Bypass", "condition": "Both Day score >= 38 AND Night score >= 34 (or Critical ML + High/Critical feeder loss)",                         "meaning": "Permanent round-the-clock meter bypass requiring immediate disconnection"},
            ],
        },
        "notice_legal_terms": [
            {"clause": "Sec 135 — Theft of Electricity", "applies_when": "Alert / Thief Verdict (deficit >= 3% or AI risk >= 30%)", "terms": "Direct bypass, meter tampering, or unauthorized abstraction; triggers provisional energy recovery + 7-day physical inspection notice."},
            {"clause": "Sec 126 — Unauthorized / Excess Load", "applies_when": "Contracted load exceeded or unapproved category use", "terms": "Provisional civil assessment at applicable tariff multiplier without criminal tampering allegation."},
            {"clause": "Compliance Clearance (Not a Thief)", "applies_when": "AI Score < 30 AND Tract Deficit < 3%", "terms": "Explicit non-thief clearance confirming normal feeder reconciliation and zero theft penalty or disconnection."},
            {"clause": "Preservation & Contest Rights", "applies_when": "All issued field & vigilance notices", "terms": "Consumer must keep meter seals intact for 7 days and holds the right to submit connected-load logs or demand NABL calibration testing."},
        ],
    }


@app.get("/api/terms/pdf", tags=["Risk"])
def download_terms_pdf():
    """Serve official Electricity Parameters & Legal Notice Terms as an inline PDF document."""
    pdf_bytes = build_terms_pdf(get_detection_terms())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="SmartGrid_Sentinel_Terms_Parameters.pdf"'},
    )


@app.get("/api/terms/docx", tags=["Risk"])
def download_terms_docx():
    """Serve official Electricity Parameters & Legal Notice Terms as a Microsoft Word (.docx) document."""
    docx_bytes = build_terms_docx(get_detection_terms())
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="SmartGrid_Sentinel_Terms_Parameters.docx"'},
    )


def _collect_directory_profiles(db) -> tuple[list[dict], dict]:
    """Assemble full enriched consumer profiles and schedule summary counters via parallel bulk queries."""
    import time as _time
    from concurrent.futures import ThreadPoolExecutor

    real_db = isinstance(db, _ResilientClient)
    if real_db:
        now_ts = _time.monotonic()
        with _dir_cache_lock:
            if _dir_cache["profiles"] is not None and (now_ts - _dir_cache["ts"]) < 45.0:
                return _dir_cache["profiles"], _dir_cache["meta"]

    if real_db:
        with ThreadPoolExecutor(max_workers=6) as pool:
            f_cons = pool.submit(lambda: get_all_consumers(_get_supabase()))
            f_scores = pool.submit(lambda: get_all_latest_risk_scores(_get_supabase()))
            f_tracts = pool.submit(lambda: get_all_tracts(_get_supabase()))
            f_nodes = pool.submit(lambda: get_all_supply_nodes(_get_supabase()))
            f_tread = pool.submit(lambda: get_all_latest_tract_readings(_get_supabase()))
            f_mtel = pool.submit(lambda: get_latest_meter_telemetry_bulk(_get_supabase()))
            f_sat = pool.submit(lambda: get_all_latest_satellite_obs(_get_supabase()))
            f_sched = pool.submit(lambda: _get_tract_schedule_stats_safe(_get_supabase()))
            consumers = f_cons.result()
            scores_by_code = f_scores.result()
            tracts = f_tracts.result()
            nodes = {n.node_code: n for n in f_nodes.result()}
            t_readings = f_tread.result()
            meter_tel_map = f_mtel.result()
            sat_by_code = f_sat.result()
            tract_sched_map = f_sched.result()
        meter_kwh_map = {k: v["kwh"] for k, v in meter_tel_map.items()}
    else:
        consumers = get_all_consumers(db)
        scores_by_code = get_all_latest_risk_scores(db)
        tracts = get_all_tracts(db)
        nodes = {n.node_code: n for n in get_all_supply_nodes(db)}
        t_readings = get_all_latest_tract_readings(db)
        meter_tel_map = get_latest_meter_telemetry_bulk(db)
        meter_kwh_map = {k: v["kwh"] for k, v in meter_tel_map.items()} if meter_tel_map else get_latest_meter_kwh_bulk(db)
        sat_by_code = get_all_latest_satellite_obs(db)
        tract_sched_map = _get_tract_schedule_stats_safe(db)

    all_notices = _load_notices()

    tract_by_consumer = {t.consumer_code: t for t in tracts}
    notice_counts: dict[str, int] = {}
    for n in all_notices:
        cc = n.get("consumer_code", "")
        if cc:
            notice_counts[cc] = notice_counts.get(cc, 0) + 1

    profiles = []
    normal_count = alert_count = critical_count = high_risk_count = suspicious_count = 0
    day_thief_count = night_thief_count = continuous_thief_count = 0
    total_supplied = total_consumed = total_theft = 0.0
    zones_set = set()

    for c in consumers:
        tract = tract_by_consumer.get(c.consumer_code)
        node = nodes.get(tract.supply_node_code) if tract else None
        t_rec = t_readings.get(tract.tract_code) if tract else None
        t_sched = tract_sched_map.get(tract.tract_code) if tract else None
        prof = _compose_consumer_profile(
            c=c,
            score_rec=scores_by_code.get(c.consumer_code),
            tract=tract,
            node=node,
            t_reading=t_rec,
            meter_kwh_val=meter_kwh_map.get(c.consumer_code),
            sat_obs=sat_by_code.get(c.consumer_code),
            notices_count=notice_counts.get(c.consumer_code, 0),
            meter_telemetry=meter_tel_map.get(c.consumer_code),
            tract_sched_stats=t_sched,
        )
        profiles.append(prof)
        zones_set.add(c.zone)
        total_supplied += prof["supplied_kwh"]
        total_consumed += prof["consumed_kwh"]
        total_theft += prof["theft_kwh"]
        if prof["alert_state"] == "Normal":
            normal_count += 1
        else:
            alert_count += 1
        if prof["schedule_key"] == "day":
            day_thief_count += 1
        elif prof["schedule_key"] == "night":
            night_thief_count += 1
        elif prof["schedule_key"] == "continuous":
            continuous_thief_count += 1
        if prof["risk_band"] == "Critical" or prof["tract_status"] == "Critical":
            critical_count += 1
        elif prof["risk_band"] == "High Risk" or prof["tract_status"] == "High Risk":
            high_risk_count += 1
        elif prof["risk_band"] == "Suspicious" or prof["tract_status"] == "Suspicious":
            suspicious_count += 1

    profiles.sort(key=lambda p: (p["severity_score"], p["theft_kwh"], p["risk_score"]), reverse=True)
    meta = {
        "total_consumers":         len(profiles),
        "normal_count":            normal_count,
        "alert_count":             alert_count,
        "critical_count":          critical_count,
        "high_risk_count":         high_risk_count,
        "suspicious_count":        suspicious_count,
        "day_thief_count":         day_thief_count,
        "night_thief_count":       night_thief_count,
        "continuous_thief_count":  continuous_thief_count,
        "total_supplied_kwh":      round(total_supplied, 1),
        "total_consumed_kwh":      round(total_consumed, 1),
        "total_theft_kwh":         round(total_theft, 1),
        "notices_sent_count":      len(all_notices),
        "zones":                   sorted(z for z in zones_set if z),
        "highest_theft_consumer":  profiles[0] if profiles else None,
    }
    if real_db:
        with _dir_cache_lock:
            _dir_cache["profiles"] = profiles
            _dir_cache["meta"] = meta
            _dir_cache["ts"] = _time.monotonic()
    return profiles, meta


@app.get("/api/consumers/directory", tags=["Consumers"])
def consumers_directory(
    status_filter: str = "all",
    zone: str = "ALL",
    schedule: str = "ALL",
    search: str = "",
    limit: int = 1000,
    db=Depends(get_db),
):
    """Full consumer directory with address, GPS, supplied/consumed kWh, Day/Night schedule & theft reasons."""
    profiles, meta = _collect_directory_profiles(db)

    sf = status_filter.strip().lower()
    sc_f = schedule.strip().lower()
    z_clean = zone.strip()
    q_clean = search.strip().lower()

    filtered = profiles
    if sf == "normal":
        filtered = [p for p in filtered if p["alert_state"] == "Normal"]
    elif sf in ("alert", "alerts"):
        filtered = [p for p in filtered if p["alert_state"] == "Alert"]
    elif sf == "critical":
        filtered = [p for p in filtered if p["risk_band"] == "Critical" or p["tract_status"] == "Critical"]
    elif sf in ("high_risk", "high-risk"):
        filtered = [p for p in filtered if p["risk_band"] == "High Risk" or p["tract_status"] == "High Risk"]
    elif sf == "suspicious":
        filtered = [p for p in filtered if p["risk_band"] == "Suspicious" or p["tract_status"] == "Suspicious"]
    elif sf in ("day", "night", "continuous"):
        filtered = [p for p in filtered if p["schedule_key"] == sf]

    if sc_f and sc_f != "all":
        filtered = [p for p in filtered if p["schedule_key"] == sc_f]

    if z_clean and z_clean.upper() != "ALL":
        filtered = [p for p in filtered if p["zone"].lower() == z_clean.lower()]

    if q_clean:
        filtered = [
            p for p in filtered
            if q_clean in (
                f"{p['name']} {p['consumer_code']} {p['address']} "
                f"{p['transformer_id']} {p['supply_node_code']} {p['theft_schedule']} {p['primary_reason']}"
            ).lower()
        ]

    return {
        "summary": meta,
        "consumers": filtered[:max(1, min(limit, 2000))],
    }


@app.get("/api/day-night/summary", tags=["Risk"])
def day_night_summary(limit: int = 10, db=Depends(get_db)):
    """Grid-wide Day Thief vs. Night Thief vs. 24x7 Continuous Bypass breakdown & top suspects."""
    profiles, meta = _collect_directory_profiles(db)
    cap = max(1, min(limit, 50))
    zone_map: dict[str, dict] = {}
    for p in profiles:
        z = zone_map.setdefault(p["zone"] or "Unknown", {"zone": p["zone"] or "Unknown", "day": 0, "night": 0, "continuous": 0, "compliant": 0})
        k = p["schedule_key"]
        if k in z:
            z[k] += 1

    day_top = [p for p in profiles if p["schedule_key"] == "day"][:cap]
    night_top = [p for p in profiles if p["schedule_key"] == "night"][:cap]
    cont_top = [p for p in profiles if p["schedule_key"] == "continuous"][:cap]
    return {
        "total_consumers":        meta["total_consumers"],
        "day_thief_count":        meta["day_thief_count"],
        "night_thief_count":      meta["night_thief_count"],
        "continuous_thief_count": meta["continuous_thief_count"],
        "compliant_count":        meta["normal_count"],
        "zones":                  list(zone_map.values()),
        "top_day_thieves":        day_top,
        "top_night_thieves":      night_top,
        "top_continuous":         cont_top,
    }


@app.post("/api/consumers/{code}/ai-notice-recommend", tags=["Consumers"])
async def ai_recommend_notice(code: str, db=Depends(get_db)):
    """Use ML ensemble telemetry + Groq AI to automatically choose statutory section and notice reason."""
    c = _get_consumer_or_404(db, code)
    score_rec = get_latest_risk_score(db, code)
    tract = _resolve_tract_for_consumer(db, code)
    node = get_supply_node(db, tract.supply_node_code) if tract and tract.supply_node_code else None
    t_reading = get_latest_tract_reading(db, tract.tract_code) if tract else None
    readings = get_meter_readings(db, code)
    meter_val = readings[-1].kwh if readings else 0.0
    sat_obs = get_latest_satellite_obs(db, code)

    profile = _compose_consumer_profile(c, score_rec, tract, node, t_reading, meter_val, sat_obs, 0)
    rec = await recommend_notice_classification(profile, profile["ai_recommendation"])
    verdict_info = _build_verdict_and_terms(
        is_alert=profile["is_thief"],
        supplied_kwh=profile["supplied_kwh"],
        consumed_kwh=profile["consumed_kwh"],
        tech_loss_kwh=profile["technical_loss_kwh"],
        theft_kwh=profile["theft_kwh"],
        theft_pct=profile["theft_pct"],
        tract_status=profile["tract_status"],
        ml_score=profile["risk_score"],
        ml_band=profile["risk_band"],
        sat_status=profile["satellite_status"],
        sat_mismatch_pct=profile["satellite_mismatch_pct"],
        clause=rec["clause_full"],
    )
    return {
        "consumer_code":      profile["consumer_code"],
        "name":               profile["name"],
        **rec,
        "legal_terms":        verdict_info["legal_terms"],
    }


@app.post("/api/consumers/{code}/notice", tags=["Consumers"], status_code=201)
def send_theft_notice(code: str, req: _TheftNoticeRequest, db=Depends(get_db)):
    """Generate and record an official electricity theft notice with reasons & telemetry proof."""
    c = _get_consumer_or_404(db, code)
    score_rec = get_latest_risk_score(db, code)
    tract = _resolve_tract_for_consumer(db, code)
    node = get_supply_node(db, tract.supply_node_code) if tract and tract.supply_node_code else None
    t_reading = get_latest_tract_reading(db, tract.tract_code) if tract else None
    readings = get_meter_readings(db, code)
    meter_val = readings[-1].kwh if readings else 0.0
    sat_obs = get_latest_satellite_obs(db, code)

    all_notices = _load_notices()
    prev_cnt = sum(1 for n in all_notices if n.get("consumer_code") == code)
    profile = _compose_consumer_profile(c, score_rec, tract, node, t_reading, meter_val, sat_obs, prev_cnt + 1)

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    digest = hashlib.sha256(
        f"{code}|{now.isoformat()}|{profile['theft_kwh']}|{profile['risk_score']}|{prev_cnt}".encode()
    ).hexdigest()[:6].upper()
    notice_id = f"NTC-{now.year}-{digest}"

    ai_rec = profile["ai_recommendation"]
    raw_clause = (req.clause or "").strip()
    resolved_clause = ai_rec["clause_full"] if (not raw_clause or raw_clause.upper() == "AUTO") else raw_clause
    selected_reason = (req.reason or "").strip() or ai_rec["recommended_reason"]
    reason_list = list(profile["reasons"])
    if req.reason and req.reason.strip() and req.reason.strip() not in reason_list:
        reason_list.insert(0, req.reason.strip())

    verdict_info = _build_verdict_and_terms(
        is_alert=profile["is_thief"],
        supplied_kwh=profile["supplied_kwh"],
        consumed_kwh=profile["consumed_kwh"],
        tech_loss_kwh=profile["technical_loss_kwh"],
        theft_kwh=profile["theft_kwh"],
        theft_pct=profile["theft_pct"],
        tract_status=profile["tract_status"],
        ml_score=profile["risk_score"],
        ml_band=profile["risk_band"],
        sat_status=profile["satellite_status"],
        sat_mismatch_pct=profile["satellite_mismatch_pct"],
        clause=resolved_clause,
    )
    why_lines = [f"  - [{w['criterion']}: {w['status']}] {w['explanation']}" for w in verdict_info["why_thief_or_not"]]
    terms_lines = [f"  {i + 1}. {term}" for i, term in enumerate(verdict_info["legal_terms"])]
    header_title = (
        f"OFFICIAL ELECTRICITY THEFT DETECTION NOTICE — {notice_id}"
        if profile["is_thief"]
        else f"ELECTRICITY COMPLIANCE & CLEARANCE NOTICE (NOT A THIEF) — {notice_id}"
    )

    notice_text = (
        f"{header_title}\n"
        f"Verdict: {verdict_info['verdict_title']}\n"
        f"{verdict_info['verdict_summary']}\n"
        f"Issued By: {req.inspector_name} | Authority: SmartGrid Sentinel Revenue Protection\n"
        f"Statutory Clause: {resolved_clause}\n"
        f"Consumer Name: {profile['name']} (Meter Code: {profile['consumer_code']})\n"
        f"Service Address: {profile['address']}\n"
        f"GPS Coordinates: {profile['location_coords']} | Feeder: {profile['supply_node_name']} ({profile['supply_node_code']})\n"
        f"Telemetry Snapshot: Supplied {profile['supplied_kwh']:.2f} kWh | Consumed {profile['consumed_kwh']:.2f} kWh | "
        f"Unaccounted Theft {profile['theft_kwh']:.2f} kWh ({profile['theft_pct']:.1f}%) | AI Risk Score {profile['risk_score']:.1f}% ({profile['risk_band']})\n"
        f"Theft Schedule Profile: {profile['theft_schedule']} (Day Signal {profile['day_score']:.0f}% / Night Signal {profile['night_score']:.0f}%) | "
        f"Recommended Raid Window: {profile['recommended_raid_window']}\n"
        f"Classification Verification (Why Thief or Not):\n"
        + "\n".join(why_lines)
        + "\nNotice Evidence & Reasons:\n"
        + "\n".join(f"  - {r}" for r in reason_list)
        + "\nTerms & Conditions:\n"
        + "\n".join(terms_lines)
        + (f"\nAdditional Officer Remarks: {req.custom_note.strip()}" if req.custom_note and req.custom_note.strip() else "")
    )

    notice_record = {
        "notice_id":         notice_id,
        "sent_at":           now.isoformat(),
        "status":            "SENT",
        "dispatch_channel":  "Sentinel Notice Ledger (Portal / Print / Email-Ready)",
        "consumer_code":     profile["consumer_code"],
        "consumer_name":     profile["name"],
        "zone":              profile["zone"],
        "address":           profile["address"],
        "location_coords":   profile["location_coords"],
        "supply_node_code":  profile["supply_node_code"],
        "supply_node_name":  profile["supply_node_name"],
        "transformer_id":    profile["transformer_id"],
        "tract_code":        profile["tract_code"],
        "supplied_kwh":      profile["supplied_kwh"],
        "consumed_kwh":      profile["consumed_kwh"],
        "theft_kwh":         profile["theft_kwh"],
        "theft_pct":         profile["theft_pct"],
        "risk_score":        profile["risk_score"],
        "risk_band":         profile["risk_band"],
        "theft_schedule":    profile["theft_schedule"],
        "schedule_key":      profile["schedule_key"],
        "day_score":         profile["day_score"],
        "night_score":       profile["night_score"],
        "recommended_raid_window": profile["recommended_raid_window"],
        "schedule_reasons":  profile["schedule_reasons"],
        "is_thief":          profile["is_thief"],
        "verdict":           verdict_info["verdict"],
        "verdict_title":     verdict_info["verdict_title"],
        "verdict_summary":   verdict_info["verdict_summary"],
        "why_thief_or_not":  verdict_info["why_thief_or_not"],
        "legal_terms":       verdict_info["legal_terms"],
        "clause":            resolved_clause,
        "recipient_contact": (req.recipient_contact or "").strip() or f"{profile['consumer_code'][:8].lower()}@consumer-grid.local",
        "inspector_name":    req.inspector_name,
        "primary_reason":    selected_reason,
        "reasons":           reason_list,
        "custom_note":       (req.custom_note or "").strip(),
        "notice_text":       notice_text,
    }
    all_notices.append(notice_record)
    _save_notices(all_notices)
    _invalidate_dir_cache()

    return {
        "status":           "SENT",
        "dispatch_channel": notice_record["dispatch_channel"],
        "notice":           notice_record,
    }


@app.get("/api/notices", tags=["Consumers"])
def list_notices(limit: int = 100):
    """List dispatched electricity theft notices (newest first)."""
    all_notices = _load_notices()
    ordered = list(reversed(all_notices))[:max(1, min(limit, 500))]
    return {
        "total":   len(all_notices),
        "notices": ordered,
    }


def _month_label(ym: str) -> str:
    try:
        return datetime.strptime(ym + "-01", "%Y-%m-%d").strftime("%b %Y")
    except Exception:
        return ym


def _aggregate_rows_by_month(rows: list[dict]) -> list[dict]:
    """Group tract-reading dicts into chronologically sorted monthly monitoring buckets."""
    buckets: dict[str, dict] = {}
    for r in rows:
        ts = str(r.get("timestamp", ""))
        ym = ts[:7] if len(ts) >= 7 else "Unknown"
        b = buckets.setdefault(ym, {
            "month": ym,
            "month_label": _month_label(ym),
            "reading_count": 0,
            "tracts": set(),
            "supplied_kwh": 0.0,
            "consumed_kwh": 0.0,
            "technical_loss_kwh": 0.0,
            "theft_kwh": 0.0,
            "normal_readings": 0,
            "alert_readings": 0,
        })
        b["reading_count"] += 1
        if r.get("tract_code"):
            b["tracts"].add(r["tract_code"])
        b["supplied_kwh"] += float(r.get("supply_kwh") or 0.0)
        b["consumed_kwh"] += float(r.get("received_kwh") or 0.0)
        b["technical_loss_kwh"] += float(r.get("technical_loss_kwh") or 0.0)
        b["theft_kwh"] += float(r.get("theft_kwh") or 0.0)
        if str(r.get("status", "Normal")) == "Normal":
            b["normal_readings"] += 1
        else:
            b["alert_readings"] += 1

    out = []
    for ym in sorted(buckets):
        b = buckets[ym]
        sup = round(b["supplied_kwh"], 2)
        thf = round(b["theft_kwh"], 2)
        tpct = round((thf / sup * 100.0), 2) if sup > 0 else 0.0
        status = "Normal" if tpct < 3.0 else "Suspicious" if tpct < 10.0 else "High Risk" if tpct < 20.0 else "Critical"
        out.append({
            "month":              ym,
            "month_label":        b["month_label"],
            "reading_count":      b["reading_count"],
            "tract_count":        len(b["tracts"]),
            "supplied_kwh":       sup,
            "consumed_kwh":       round(b["consumed_kwh"], 2),
            "technical_loss_kwh": round(b["technical_loss_kwh"], 2),
            "theft_kwh":          thf,
            "theft_pct":          tpct,
            "normal_readings":    b["normal_readings"],
            "alert_readings":     b["alert_readings"],
            "status":             status,
        })
    return out


def _get_cached_tract_reading_rows() -> list[dict]:
    import time as _time
    now_ts = _time.monotonic()
    with _monthly_cache_lock:
        if _monthly_cache["rows"] is not None and (now_ts - _monthly_cache["ts"]) < 180.0:
            return _monthly_cache["rows"]
    rows = get_all_tract_readings_paginated()
    with _monthly_cache_lock:
        _monthly_cache["rows"] = rows
        _monthly_cache["ts"] = _time.monotonic()
    return rows


@app.get("/api/monitoring/monthly", tags=["Consumers"])
def grid_monthly_monitoring(zone: str = "ALL", node_code: str = "ALL", db=Depends(get_db)):
    """Grid-wide monthly electricity supply, consumption, technical loss, and theft monitoring."""
    rows = _get_cached_tract_reading_rows()
    tracts = get_all_tracts(db)
    nodes = get_all_supply_nodes(db)
    node_map = {n.node_code: n for n in nodes}
    tract_meta = {t.tract_code: t for t in tracts}

    z_clean = zone.strip()
    n_clean = node_code.strip()
    filtered_rows = []
    substation_buckets: dict[str, list[dict]] = {}

    for r in rows:
        tc = r.get("tract_code", "")
        tr = tract_meta.get(tc)
        sn = tr.supply_node_code if tr else "UNKNOWN"
        nd = node_map.get(sn)
        nd_zone = nd.zone if nd else ""

        if z_clean and z_clean.upper() != "ALL" and nd_zone.lower() != z_clean.lower():
            continue
        if n_clean and n_clean.upper() != "ALL" and sn.upper() != n_clean.upper():
            continue
        filtered_rows.append(r)
        substation_buckets.setdefault(sn, []).append(r)

    months = _aggregate_rows_by_month(filtered_rows)
    total_sup = round(sum(m["supplied_kwh"] for m in months), 2)
    total_con = round(sum(m["consumed_kwh"] for m in months), 2)
    total_thf = round(sum(m["theft_kwh"] for m in months), 2)
    overall_pct = round((total_thf / total_sup * 100.0), 2) if total_sup > 0 else 0.0
    peak_month = max(months, key=lambda m: m["theft_kwh"]) if months else None

    substations = []
    for sn_code in sorted(substation_buckets):
        nd = node_map.get(sn_code)
        sn_months = _aggregate_rows_by_month(substation_buckets[sn_code])
        sn_sup = round(sum(m["supplied_kwh"] for m in sn_months), 2)
        sn_con = round(sum(m["consumed_kwh"] for m in sn_months), 2)
        sn_thf = round(sum(m["theft_kwh"] for m in sn_months), 2)
        substations.append({
            "node_code":    sn_code,
            "name":         nd.name if nd else sn_code,
            "zone":         nd.zone if nd else "",
            "supplied_kwh": sn_sup,
            "consumed_kwh": sn_con,
            "theft_kwh":    sn_thf,
            "theft_pct":    round((sn_thf / sn_sup * 100.0), 2) if sn_sup > 0 else 0.0,
            "months":       sn_months,
        })

    return {
        "summary": {
            "total_months":      len(months),
            "total_readings":    sum(m["reading_count"] for m in months),
            "total_supplied_kwh": total_sup,
            "total_consumed_kwh": total_con,
            "total_theft_kwh":   total_thf,
            "overall_theft_pct": overall_pct,
            "peak_theft_month":  peak_month["month_label"] if peak_month else None,
            "zones":             sorted({n.zone for n in nodes if n.zone}),
            "nodes":             [{"node_code": n.node_code, "name": n.name, "zone": n.zone} for n in nodes],
        },
        "months":      months,
        "substations": substations,
    }


@app.get("/api/consumers/{code}/monthly", tags=["Consumers"])
def consumer_monthly_monitoring(code: str, db=Depends(get_db)):
    """Per-consumer calendar-month electricity consumption, supply, voltage/PF & theft breakdown."""
    c = _get_consumer_or_404(db, code)
    m_readings = get_meter_readings(db, code)
    all_tracts = get_all_tracts(db)
    tract = next((t for t in all_tracts if t.consumer_code == code), None)
    t_readings = get_tract_readings_since(db, tract.tract_code, datetime(2000, 1, 1)) if tract else []
    exp_loss = float(tract.expected_loss_pct) if tract else 0.05

    meter_by_month: dict[str, dict] = {}
    for mr in m_readings:
        ym = mr.timestamp.strftime("%Y-%m")
        b = meter_by_month.setdefault(ym, {"days": 0, "kwh": 0.0, "v": 0.0, "i": 0.0, "pf": 0.0})
        b["days"] += 1
        b["kwh"] += float(mr.kwh)
        b["v"] += float(mr.voltage)
        b["i"] += float(mr.current)
        b["pf"] += float(mr.power_factor)

    tract_by_month: dict[str, dict] = {}
    for tr in t_readings:
        ym = tr.timestamp.strftime("%Y-%m")
        b = tract_by_month.setdefault(ym, {"days": 0, "sup": 0.0, "rec": 0.0, "loss": 0.0, "theft": 0.0, "alerts": 0})
        b["days"] += 1
        b["sup"] += float(tr.supply_kwh)
        b["rec"] += float(tr.received_kwh)
        b["loss"] += float(tr.technical_loss_kwh)
        b["theft"] += float(tr.theft_kwh)
        if tr.status != "Normal":
            b["alerts"] += 1

    all_yms = sorted(set(meter_by_month) | set(tract_by_month))
    months = []
    for ym in all_yms:
        mm = meter_by_month.get(ym)
        tm = tract_by_month.get(ym)
        days = tm["days"] if tm else (mm["days"] if mm else 0)
        consumed = round(tm["rec"], 2) if tm else round(mm["kwh"], 2)
        if tm:
            supplied = round(tm["sup"], 2)
            loss = round(tm["loss"], 2)
            theft = round(tm["theft"], 2)
            alert_days = tm["alerts"]
            source = "Feeder+Meter"
        else:
            supplied = round(consumed / max(0.05, 1.0 - exp_loss), 2)
            loss = round(max(0.0, supplied - consumed), 2)
            theft = 0.0
            alert_days = 0
            source = "Meter History"

        theft_pct = round((theft / supplied * 100.0), 2) if supplied > 0 else 0.0
        avg_daily = round((mm["kwh"] / mm["days"]), 2) if mm else round(consumed / max(days, 1), 2)
        avg_pf = round((mm["pf"] / mm["days"]), 3) if mm else None
        avg_v = round((mm["v"] / mm["days"]), 1) if mm else None
        status = "Normal" if theft_pct < 3.0 else "Suspicious" if theft_pct < 10.0 else "High Risk" if theft_pct < 20.0 else "Critical"

        months.append({
            "month":              ym,
            "month_label":        _month_label(ym),
            "days":               days,
            "supplied_kwh":       supplied,
            "consumed_kwh":       consumed,
            "technical_loss_kwh": loss,
            "theft_kwh":          theft,
            "theft_pct":          theft_pct,
            "avg_daily_kwh":      avg_daily,
            "avg_voltage":        avg_v,
            "avg_power_factor":   avg_pf,
            "alert_days":         alert_days,
            "status":             status,
            "source":             source,
        })

    return {
        "consumer_code":      c.consumer_code,
        "consumer_name":      c.name,
        "tract_code":         tract.tract_code if tract else None,
        "total_months":       len(months),
        "total_supplied_kwh": round(sum(m["supplied_kwh"] for m in months), 2),
        "total_consumed_kwh": round(sum(m["consumed_kwh"] for m in months), 2),
        "total_theft_kwh":    round(sum(m["theft_kwh"] for m in months), 2),
        "months":             months,
    }


@app.get("/api/consumers", tags=["Consumers"])
def list_consumers(db=Depends(get_db)):
    consumers = get_all_consumers(db)
    return [
        {
            "consumer_code":  c.consumer_code,
            "name":           c.name,
            "zone":           c.zone,
            "transformer_id": c.transformer_id,
            "latitude":       c.latitude,
            "longitude":      c.longitude,
        }
        for c in consumers
    ]


@app.get("/api/consumers/{code}/readings", tags=["Consumers"])
def get_readings(code: str, db=Depends(get_db)):
    _get_consumer_or_404(db, code)
    readings = get_meter_readings(db, code)
    return [
        {
            "timestamp":    r.timestamp.isoformat(),
            "voltage":      r.voltage,
            "current":      r.current,
            "power_factor": r.power_factor,
            "kwh":          r.kwh,
            "temperature":  r.temperature,
        }
        for r in readings
    ]


# ---------------------------------------------------------------------------
# Risk scoring
# ---------------------------------------------------------------------------

@app.get("/api/score/{code}", tags=["Risk"])
def score_consumer(code: str, db=Depends(get_db)):
    c = _get_consumer_or_404(db, code)
    features = build_features(db, c)
    if features is None:
        raise HTTPException(400, "Not enough meter history to score this consumer yet")

    ensemble = _get_ensemble()
    result   = ensemble.score(features)

    score_rec = RiskScore(
        consumer_code=c.consumer_code,
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        rf_score=result["rf_score"],
        xgb_score=result["xgb_score"],
        autoencoder_score=result["autoencoder_score"],
        ensemble_score=result["ensemble_score"],
        risk_band=result["risk_band"],
        explanation="; ".join(result["explanation"]),
    )
    add_risk_score(db, score_rec)
    _invalidate_dir_cache()

    sched: dict = {}
    try:
        tract = _resolve_tract_for_consumer(db, c.consumer_code)
        t_rec = get_latest_tract_reading(db, tract.tract_code) if tract else None
        sat_obs = get_latest_satellite_obs(db, c.consumer_code)
        wk_pct_val = None
        su_pct_val = None
        if tract and isinstance(db, _ResilientClient):
            t_hist = get_tract_readings_since(db, tract.tract_code, datetime(2000, 1, 1))
            wk_vals = [float(x.theft_pct) for x in t_hist if x.timestamp.weekday() < 6]
            su_vals = [float(x.theft_pct) for x in t_hist if x.timestamp.weekday() == 6]
            if wk_vals:
                wk_pct_val = round(sum(wk_vals) / len(wk_vals), 2)
            if su_vals:
                su_pct_val = round(sum(su_vals) / len(su_vals), 2) or wk_pct_val
        tr_status = t_rec.status if t_rec else "Normal"
        tr_pct = float(t_rec.theft_pct) if t_rec else 0.0
        sat_st = sat_obs.mismatch_status if sat_obs and isinstance(getattr(sat_obs, "mismatch_status", None), str) else "Unknown"
        sat_pct = float(getattr(sat_obs, "mismatch_pct", 0.0) or 0.0) if sat_obs else 0.0
        sched = classify_theft_schedule(
            is_alert=(result["risk_band"] != "Normal") or (tr_status != "Normal"),
            ml_score=float(result["ensemble_score"]),
            ae_score=float(result["autoencoder_score"]),
            explanation_text="; ".join(result.get("explanation") or []),
            tract_status=tr_status,
            theft_pct=tr_pct,
            weekday_theft_pct=wk_pct_val,
            sunday_theft_pct=su_pct_val,
            sat_status=sat_st,
            sat_mismatch_pct=sat_pct,
            pf_avg=float(features.get("power_factor_avg", 0.92)),
            vi_mismatch=float(features.get("voltage_current_mismatch", 0.0)),
            night_current_ratio=float(features.get("night_current_ratio", 0.0)),
        )
    except Exception:
        sched = {}

    return {
        "consumer_code": c.consumer_code,
        "zone":          c.zone,
        "features":      features,
        **result,
        **sched,
    }


@app.get("/api/risk/heatmap", tags=["Risk"])
def risk_heatmap(db=Depends(get_db)):
    """Latest risk score per consumer, grouped for map/zone visualization.

    Uses a single bulk query for risk scores (O(1) DB round-trips) instead of
    one query per consumer, which previously caused this endpoint to hang.
    Consumers that have never been scored are included with score=0/Normal.
    """
    consumers    = get_all_consumers(db)
    score_by_code = get_all_latest_risk_scores(db)  # single bulk query
    points       = []

    for c in consumers:
        latest = score_by_code.get(c.consumer_code)
        if latest is None:
            score, band = 0.0, "Normal"
        else:
            score, band = latest.ensemble_score, latest.risk_band

        points.append({
            "consumer_code":      c.consumer_code,
            "name":               c.name,
            "zone":               c.zone,
            "transformer_id":     c.transformer_id,
            "contracted_load_kw": c.contracted_load_kw,
            "latitude":           c.latitude,
            "longitude":          c.longitude,
            "risk_score":         score,
            "risk_band":          band,
            "rf_score":           latest.rf_score if latest else None,
            "xgb_score":          latest.xgb_score if latest else None,
            "autoencoder_score":  latest.autoencoder_score if latest else None,
        })

    return points


@app.get("/api/priority-queue", tags=["Risk"])
def priority_queue(limit: int = 20, db=Depends(get_db)):
    """Consumers ranked by descending risk score — used to dispatch field inspectors."""
    heatmap = risk_heatmap(db)
    ranked  = sorted(heatmap, key=lambda p: p["risk_score"], reverse=True)
    return ranked[:limit]


def _build_transformer_clusters(db, target_tid: Optional[str] = None) -> list[dict]:
    """Group consumers by transformer_id and compute spatial theft-ring cluster stats."""
    consumers = get_all_consumers(db)
    scores_by_code = get_all_latest_risk_scores(db)
    t_loads = get_latest_transformer_loads_bulk(db)
    kwh_by_code = get_latest_meter_kwh_bulk(db)

    grouped: dict[str, list] = {}
    for c in consumers:
        tid = c.transformer_id or "UNASSIGNED"
        if target_tid and tid != target_tid:
            continue
        grouped.setdefault(tid, []).append(c)

    clusters = []
    for tid, members in grouped.items():
        member_rows = []
        flagged = 0
        critical = 0
        score_sum = 0.0
        max_score = 0.0
        metered_sum = 0.0
        lat_sum = 0.0
        lon_sum = 0.0
        zone_counts: dict[str, int] = {}

        for c in members:
            sc = scores_by_code.get(c.consumer_code)
            r_score = float(sc.ensemble_score) if sc else 0.0
            r_band = sc.risk_band if sc else "Normal"
            m_kwh = kwh_by_code.get(c.consumer_code)

            if r_band in ("High Risk", "Critical"):
                flagged += 1
            if r_band == "Critical":
                critical += 1
            score_sum += r_score
            if r_score > max_score:
                max_score = r_score
            if m_kwh is not None:
                metered_sum += m_kwh
            lat_sum += c.latitude
            lon_sum += c.longitude
            zone_counts[c.zone] = zone_counts.get(c.zone, 0) + 1

            member_rows.append({
                "consumer_code":      c.consumer_code,
                "zone":               c.zone,
                "latitude":           c.latitude,
                "longitude":          c.longitude,
                "risk_score":         round(r_score, 1),
                "risk_band":          r_band,
                "latest_kwh":         round(m_kwh, 2) if m_kwh is not None else None,
                "contracted_load_kw": c.contracted_load_kw,
            })

        member_rows.sort(key=lambda m: m["risk_score"], reverse=True)
        n = len(members)
        avg_score = round(score_sum / n, 1) if n else 0.0
        primary_zone = max(zone_counts.items(), key=lambda kv: kv[1])[0] if zone_counts else "Unknown"

        t_load = t_loads.get(tid)
        input_kwh = round(float(t_load.input_kwh), 2) if t_load else None
        tech_loss = round(input_kwh * 0.05, 2) if input_kwh is not None else None
        unaccounted_kwh = None
        unaccounted_pct = None
        if input_kwh is not None and input_kwh > 0:
            unaccounted_kwh = round(max(0.0, input_kwh - metered_sum - (tech_loss or 0.0)), 2)
            unaccounted_pct = round((unaccounted_kwh / input_kwh) * 100.0, 1)

        if flagged >= 2 and (avg_score >= 42.0 or (unaccounted_pct is not None and unaccounted_pct >= 12.0)):
            ring_status = "RING DETECTED"
        elif flagged >= 1 or avg_score >= 28.0:
            ring_status = "ELEVATED"
        else:
            ring_status = "NORMAL"

        clusters.append({
            "transformer_id":        tid,
            "zone":                  primary_zone,
            "member_count":          n,
            "flagged_count":         flagged,
            "critical_count":        critical,
            "avg_risk_score":        avg_score,
            "max_risk_score":        round(max_score, 1),
            "center_lat":            round(lat_sum / n, 6) if n else 18.5204,
            "center_lon":            round(lon_sum / n, 6) if n else 73.8567,
            "total_metered_kwh":     round(metered_sum, 2),
            "transformer_input_kwh": input_kwh,
            "unaccounted_kwh":       unaccounted_kwh,
            "unaccounted_pct":       unaccounted_pct,
            "ring_status":           ring_status,
            "members":               member_rows,
        })

    clusters.sort(key=lambda cl: (cl["flagged_count"], cl["avg_risk_score"]), reverse=True)
    return clusters


@app.get("/api/transformers/clusters", tags=["Risk"])
def list_transformer_clusters(db=Depends(get_db)):
    """Identify peer theft rings grouped by distribution transformer_id."""
    return _build_transformer_clusters(db)


@app.get("/api/transformers/{transformer_id}/cluster", tags=["Risk"])
def get_transformer_cluster(transformer_id: str, db=Depends(get_db)):
    """Detailed peer cluster & spatial ring members for a single transformer."""
    clusters = _build_transformer_clusters(db, target_tid=transformer_id)
    if not clusters:
        raise HTTPException(404, f"Transformer {transformer_id} not found")
    return clusters[0]


# ---------------------------------------------------------------------------
# Blockchain evidence
# ---------------------------------------------------------------------------

class _TamperTestRequest(_BaseModel):
    case_id:             str
    tampered_risk_score: Optional[float] = _Field(default=None, ge=0, le=100)
    tampered_theft_kwh:  Optional[float] = _Field(default=None, ge=0, le=100000)
    tampered_status:     Optional[str]   = None


def _reconstruct_case_payload(db, record: EvidenceRecord) -> tuple[dict, Optional[str]]:
    """Rebuild the canonical payload hashed at sealing time for verification or tamper testing."""
    if record.detection_type.startswith("TRACT_THEFT:"):
        block = blockchain.get_block(record.block_index) or {}
        meta = block.get("data", {}).get("metadata", {}) if isinstance(block.get("data"), dict) else {}
        tract_code = meta.get("tract_code")
        tract = get_tract(db, tract_code) if tract_code else None
        latest = get_latest_tract_reading(db, tract_code) if tract_code else None
        if not tract or not latest:
            return {}, "Associated tract reading not found"
        return {
            "type":          "TRACT_THEFT",
            "tract_code":    tract_code,
            "supply_node":   tract.supply_node_code,
            "consumer_code": tract.consumer_code,
            "timestamp":     latest.timestamp.isoformat(),
            "supply_kwh":    latest.supply_kwh,
            "received_kwh":  latest.received_kwh,
            "theft_kwh":     latest.theft_kwh,
            "theft_pct":     latest.theft_pct,
            "status":        latest.status,
        }, None

    c = get_consumer(db, record.consumer_code)
    features = build_features(db, c) if c else {}
    return {
        "consumer_code":    record.consumer_code,
        "timestamp":        record.timestamp.isoformat(),
        "risk_score":       record.risk_score,
        "features":         features,
        "detection_type":   record.detection_type,
        "ai_model_version": record.ai_model_version,
    }, None


@app.post("/api/evidence/tamper-test", tags=["Evidence"])
def tamper_test_evidence(req: _TamperTestRequest, db=Depends(get_db)):
    """Non-destructive SHA-256 tamper simulation showing hash avalanche detection."""
    record = get_evidence_record(db, req.case_id)
    if not record:
        raise HTTPException(404, "Case not found")

    orig_payload, err = _reconstruct_case_payload(db, record)
    if err:
        raise HTTPException(400, err)

    block = blockchain.get_block(record.block_index) or {}
    sealed_hash = ""
    if isinstance(block.get("data"), dict):
        sealed_hash = block["data"].get("evidence_hash", "")
    original_hash = blockchain.hash_evidence(orig_payload)

    tampered = dict(orig_payload)
    mutated = {}
    if record.detection_type.startswith("TRACT_THEFT:"):
        orig_kwh = float(tampered.get("theft_kwh", 0.0))
        new_kwh = req.tampered_theft_kwh if req.tampered_theft_kwh is not None else (1.2 if orig_kwh > 5 else 48.0)
        new_status = req.tampered_status or ("Normal" if new_kwh < 5 else "Critical")
        tampered["theft_kwh"] = round(new_kwh, 3)
        tampered["status"] = new_status
        mutated["theft_kwh"] = {"from": orig_kwh, "to": tampered["theft_kwh"]}
        mutated["status"] = {"from": orig_payload.get("status"), "to": new_status}
    else:
        orig_score = float(tampered.get("risk_score", 0.0))
        new_score = req.tampered_risk_score if req.tampered_risk_score is not None else (12.0 if orig_score >= 50 else 92.0)
        new_type = req.tampered_status or ("Normal" if new_score < 25 else "Suspicious" if new_score < 50 else "High Risk" if new_score < 75 else "Critical")
        tampered["risk_score"] = round(new_score, 2)
        tampered["detection_type"] = new_type
        mutated["risk_score"] = {"from": orig_score, "to": tampered["risk_score"]}
        mutated["detection_type"] = {"from": orig_payload.get("detection_type"), "to": new_type}

    tampered_hash = blockchain.hash_evidence(tampered)
    return {
        "case_id":           req.case_id,
        "block_index":       record.block_index,
        "block_hash":        block.get("hash", ""),
        "sealed_hash":       sealed_hash,
        "original_hash":     original_hash,
        "original_verified": bool(sealed_hash and original_hash == sealed_hash),
        "tampered_hash":     tampered_hash,
        "tampered_verified": bool(sealed_hash and tampered_hash == sealed_hash),
        "mutated_fields":    mutated,
        "detection_type":    record.detection_type,
    }


@app.post("/api/evidence/{code}", tags=["Evidence"])
def create_evidence(code: str, db=Depends(get_db)):
    c        = _get_consumer_or_404(db, code)
    features = build_features(db, c)
    if features is None:
        raise HTTPException(400, "Not enough data to build evidence")

    ensemble = _get_ensemble()
    result   = ensemble.score(features)
    if result["ensemble_score"] < 60:
        raise HTTPException(400, "Evidence is only generated for High Risk / Critical cases (score >= 60)")

    now_ts = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    evidence_payload = {
        "consumer_code":    c.consumer_code,
        "timestamp":        now_ts.isoformat(),
        "risk_score":       result["ensemble_score"],
        "features":         features,
        "detection_type":   result["risk_band"],
        "ai_model_version": result["model_version"],
    }
    evidence_hash = blockchain.hash_evidence(evidence_payload)
    block         = blockchain.add_block(evidence_hash, metadata={"consumer_code": c.consumer_code})

    suffix  = 10000 + (int(block["hash"][:8], 16) % 90000)
    case_id = f"THEFT-{now_ts.year}-{suffix}"
    record  = EvidenceRecord(
        case_id=case_id,
        consumer_code=c.consumer_code,
        timestamp=now_ts,
        risk_score=result["ensemble_score"],
        detection_type=result["risk_band"],
        ai_model_version=result["model_version"],
        evidence_hash=evidence_hash,
        block_index=block["index"],
        status="OPEN",
    )
    add_evidence_record(db, record)
    _invalidate_dir_cache()

    return {
        "case_id":       case_id,
        "block_index":   block["index"],
        "block_hash":    block["hash"],
        "evidence_hash": evidence_hash,
        "risk_score":    result["ensemble_score"],
        "explanation":   result["explanation"],
    }


@app.get("/api/evidence/verify/{case_id}", tags=["Evidence"])
def verify_evidence(case_id: str, db=Depends(get_db)):
    record = get_evidence_record(db, case_id)
    if not record:
        raise HTTPException(404, "Case not found")

    payload, err = _reconstruct_case_payload(db, record)
    if err:
        return {"case_id": case_id, "verified": False, "reason": err}

    result = blockchain.verify_evidence(record.block_index, payload)
    return {"case_id": case_id, **result}


@app.get("/api/evidence", tags=["Evidence"])
def list_evidence(limit: int = 50, db=Depends(get_db)):
    """List all evidence records, newest first."""
    res = (
        db.table("evidence_records")
        .select("*")
        .order("timestamp", desc=True)
        .limit(limit)
        .execute()
    )
    return [
        {
            "case_id":          r.get("case_id"),
            "consumer_code":    r.get("consumer_code"),
            "timestamp":        r.get("timestamp"),
            "risk_score":       r.get("risk_score"),
            "detection_type":   r.get("detection_type"),
            "ai_model_version": r.get("ai_model_version"),
            "evidence_hash":    r.get("evidence_hash"),
            "block_index":      r.get("block_index"),
            "status":           r.get("status"),
        }
        for r in (res.data or [])
    ]


@app.get("/api/blockchain/chain", tags=["Evidence"])
def blockchain_chain():
    """Return all blocks in the blockchain, oldest first."""
    return blockchain.get_full_chain()


@app.get("/api/blockchain/blocks", tags=["Evidence"])
def blockchain_blocks(limit: int = 20):
    """Return the most recent N blocks in the blockchain."""
    return blockchain.get_recent_blocks(limit)


# ---------------------------------------------------------------------------
# Dashboard summary
# ---------------------------------------------------------------------------

@app.get("/api/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(db=Depends(get_db)):
    """Fast summary using a single bulk risk-score query instead of N per-consumer queries."""
    consumers     = get_all_consumers(db)
    total         = len(consumers)
    score_by_code = get_all_latest_risk_scores(db)  # single bulk query

    normal     = 0
    suspicious = 0
    high_risk  = 0
    critical   = 0
    for c in consumers:
        latest = score_by_code.get(c.consumer_code)
        band   = latest.risk_band if latest else "Normal"
        if band == "Normal":        normal     += 1
        elif band == "Suspicious":  suspicious += 1
        elif band == "High Risk":   high_risk  += 1
        elif band == "Critical":    critical   += 1
        else:                       normal     += 1   # unrecognised → treat as Normal

    cases_open = count_evidence_by_status(db, "OPEN")

    last_block_hash = None
    try:
        chain_status     = blockchain.verify_chain()
        blockchain_ok    = "VERIFIED" if chain_status.get("valid") else "TAMPERED"
        blockchain_len   = chain_status.get("length", 0)
        # Fetch last block hash for the Evidence Ledger display
        if blockchain_len > 0:
            last_block = blockchain.get_block(blockchain_len - 1)
            if last_block:
                last_block_hash = last_block.get("hash")
    except Exception:
        # Supabase schema-cache may not be ready (PGRST002) on first boot;
        # return a safe fallback rather than crashing the entire dashboard.
        blockchain_ok  = "UNAVAILABLE"
        blockchain_len = 0

    return {
        "total_consumers":   total,
        "normal":            normal,
        "suspicious":        suspicious,
        "high_risk":         high_risk,
        "critical":          critical,
        "open_cases":        cases_open,
        "blockchain_status": blockchain_ok,
        "blockchain_length": blockchain_len,
        "last_block_hash":   last_block_hash,
        "ml_trained":        _ensemble is not None,
    }


# ---------------------------------------------------------------------------
# Supply Nodes
# ---------------------------------------------------------------------------

@app.get("/api/supply-nodes", tags=["Tracts"])
def list_supply_nodes(db=Depends(get_db)):
    """List all electricity supply nodes (substations / feeder heads)."""
    nodes = get_all_supply_nodes(db)
    return [
        {
            "node_code":   n.node_code,
            "name":        n.name,
            "zone":        n.zone,
            "latitude":    n.latitude,
            "longitude":   n.longitude,
            "capacity_kw": n.capacity_kw,
            "tract_count": len(n.tracts),
        }
        for n in nodes
    ]


# ---------------------------------------------------------------------------
# Transmission Tracts
# ---------------------------------------------------------------------------

def _tract_summary(tract: TransmissionTract, latest: TractReading | None) -> dict:
    """Shared serialisation helper for a tract + its latest reading."""
    return {
        "tract_code":        tract.tract_code,
        "supply_node_code":  tract.supply_node.node_code if tract.supply_node else tract.supply_node_code,
        "supply_node_name":  tract.supply_node.name      if tract.supply_node else None,
        "consumer_code":     tract.consumer.consumer_code if tract.consumer   else tract.consumer_code,
        "length_km":         tract.length_km,
        "expected_loss_pct": tract.expected_loss_pct,
        "active":            bool(tract.active),
        "latest_status":     latest.status      if latest else "No data",
        "latest_theft_pct":  latest.theft_pct   if latest else None,
        "latest_theft_kwh":  latest.theft_kwh   if latest else None,
        "latest_supply_kwh": latest.supply_kwh  if latest else None,
        "latest_received_kwh": latest.received_kwh if latest else None,
        "latest_timestamp":  latest.timestamp.isoformat() if latest else None,
    }


def _load_tract_relations(db, tract: TransmissionTract) -> TransmissionTract:
    """Populate tract.supply_node and tract.consumer from Supabase."""
    if tract.supply_node_code:
        tract.supply_node = get_supply_node(db, tract.supply_node_code)
    if tract.consumer_code:
        tract.consumer = get_consumer(db, tract.consumer_code)
    return tract


@app.get("/api/tracts", tags=["Tracts"])
def list_tracts(db=Depends(get_db)):
    """List all transmission tracts with their latest energy-balance status."""
    tracts = get_all_tracts(db)
    # Bulk-fetch all latest readings in a single query to avoid N+1 slowness.
    latest_by_code = get_all_latest_tract_readings(db)
    result = []
    for t in tracts:
        latest = latest_by_code.get(t.tract_code)
        result.append(_tract_summary(t, latest))
    return result


@app.post("/api/tracts", tags=["Tracts"], status_code=201)
def create_tract(
    supply_node_code: str,
    consumer_code: str,
    length_km: float = 1.0,
    expected_loss_pct: float = 0.05,
    db=Depends(get_db),
):
    """Create a new transmission tract linking a supply node to a consumer."""
    node     = get_supply_node(db, supply_node_code)
    if not node:
        raise HTTPException(404, f"Supply node {supply_node_code} not found")
    consumer = get_consumer(db, consumer_code)
    if not consumer:
        raise HTTPException(404, f"Consumer {consumer_code} not found")

    tract_code = f"TRACT-{supply_node_code}-{consumer_code}"
    existing   = db.table("transmission_tracts").select("tract_code").eq("tract_code", tract_code).maybe_single().execute()
    if existing.data:
        raise HTTPException(409, f"Tract {tract_code} already exists")

    tract = TransmissionTract(
        tract_code=tract_code,
        supply_node_code=supply_node_code,
        consumer_code=consumer_code,
        length_km=length_km,
        expected_loss_pct=expected_loss_pct,
        active=1,
    )
    db.table("transmission_tracts").insert(tract.to_dict()).execute()
    return {"tract_code": tract_code, "message": "Tract created successfully"}


@app.get("/api/tracts/alerts", tags=["Tracts"])
def tract_alerts(db=Depends(get_db)):
    """All tracts whose latest reading is Suspicious, High Risk, or Critical."""
    tracts          = get_all_tracts(db)
    latest_by_code  = get_all_latest_tract_readings(db)   # single bulk query — avoids N+1
    alerts = []
    for t in tracts:
        latest = latest_by_code.get(t.tract_code)
        if latest and latest.status != "Normal":
            alerts.append(_tract_summary(t, latest))
    alerts.sort(key=lambda x: x["latest_theft_pct"] or 0, reverse=True)
    return alerts


@app.get("/api/tracts/{tract_code}", tags=["Tracts"])
def get_tract_detail(tract_code: str, days: int = 30, db=Depends(get_db)):
    """Full tract detail — metadata, 30-day reading history, and aggregate stats."""
    tract = get_tract(db, tract_code)
    if not tract:
        raise HTTPException(404, f"Tract {tract_code} not found")

    latest_rec = get_latest_tract_reading(db, tract_code)
    anchor     = latest_rec.timestamp if latest_rec else datetime.now(timezone.utc).replace(tzinfo=None)
    cutoff     = anchor - timedelta(days=days)
    readings   = get_tract_readings_since(db, tract_code, since=cutoff)
    readings_dicts = [
        {
            "timestamp":           r.timestamp.isoformat(),
            "supply_kwh":          r.supply_kwh,
            "received_kwh":        r.received_kwh,
            "technical_loss_kwh":  r.technical_loss_kwh,
            "theft_kwh":           r.theft_kwh,
            "theft_pct":           r.theft_pct,
            "status":              r.status,
        }
        for r in readings
    ]
    aggregate = aggregate_tract_history(readings_dicts)
    latest    = readings[-1] if readings else None

    return {
        **_tract_summary(tract, latest),
        "history":   readings_dicts,
        "aggregate": aggregate,
    }


@app.get("/api/tracts/{tract_code}/balance", tags=["Tracts"])
def tract_balance(tract_code: str, db=Depends(get_db)):
    """Live energy balance for a tract: supply sent vs received, theft kWh/%, status."""
    tract = get_tract(db, tract_code)
    if not tract:
        raise HTTPException(404, f"Tract {tract_code} not found")

    latest = get_latest_tract_reading(db, tract_code)
    if not latest:
        raise HTTPException(400, "No readings available for this tract yet")

    from .tract_engine import explain_tract_reading
    explanation = explain_tract_reading(
        latest.supply_kwh, latest.received_kwh,
        latest.theft_kwh, latest.theft_pct, latest.status,
    )
    return {
        "tract_code":    tract_code,
        "supply_node":   tract.supply_node_code,
        "consumer":      tract.consumer_code,
        "timestamp":     latest.timestamp.isoformat(),
        "supply_kwh":    latest.supply_kwh,
        "received_kwh":  latest.received_kwh,
        "technical_loss_kwh": latest.technical_loss_kwh,
        "theft_kwh":     latest.theft_kwh,
        "theft_pct":     latest.theft_pct,
        "status":        latest.status,
        "explanation":   explanation,
    }


@app.post("/api/tracts/{tract_code}/reading", tags=["Tracts"], status_code=201)
def push_tract_reading(
    tract_code: str,
    supply_kwh: float,
    received_kwh: float,
    db=Depends(get_db),
):
    """Push a new supply/received kWh reading pair for a tract."""
    tract = get_tract(db, tract_code)
    if not tract:
        raise HTTPException(404, f"Tract {tract_code} not found")

    result = analyze_reading(supply_kwh, received_kwh, tract.expected_loss_pct)
    now    = datetime.now(timezone.utc).replace(tzinfo=None)
    from .database import _ts_str
    db.table("tract_readings").insert({
        "tract_code":         tract_code,
        "timestamp":          _ts_str(now),
        "supply_kwh":         result["supply_kwh"],
        "received_kwh":       result["received_kwh"],
        "technical_loss_kwh": result["technical_loss_kwh"],
        "theft_kwh":          result["theft_kwh"],
        "theft_pct":          result["theft_pct"],
        "status":             result["status"],
    }).execute()
    with _monthly_cache_lock:
        _monthly_cache["rows"] = None
    invalidate_tract_schedule_cache()
    _invalidate_dir_cache()
    return {
        "tract_code": tract_code,
        "status":     result["status"],
        "theft_kwh":  result["theft_kwh"],
        "theft_pct":  result["theft_pct"],
        "explanation": result["explanation"],
    }


@app.post("/api/tracts/{tract_code}/evidence", tags=["Tracts"], status_code=201)
def seal_tract_evidence(tract_code: str, db=Depends(get_db)):
    """Seal the latest tract theft event as a blockchain evidence block."""
    tract = get_tract(db, tract_code)
    if not tract:
        raise HTTPException(404, f"Tract {tract_code} not found")

    latest = get_latest_tract_reading(db, tract_code)
    if not latest:
        raise HTTPException(400, "No readings available for this tract")
    if latest.status == "Normal":
        raise HTTPException(400, "Evidence is only generated for Suspicious / High Risk / Critical tracts")

    evidence_payload = {
        "type":          "TRACT_THEFT",
        "tract_code":    tract_code,
        "supply_node":   tract.supply_node_code,
        "consumer_code": tract.consumer_code,
        "timestamp":     latest.timestamp.isoformat(),
        "supply_kwh":    latest.supply_kwh,
        "received_kwh":  latest.received_kwh,
        "theft_kwh":     latest.theft_kwh,
        "theft_pct":     latest.theft_pct,
        "status":        latest.status,
    }
    evidence_hash = blockchain.hash_evidence(evidence_payload)
    block         = blockchain.add_block(evidence_hash, metadata={"tract_code": tract_code})

    suffix  = 10000 + (int(block["hash"][:8], 16) % 90000)
    case_id = f"TRACT-{datetime.now(timezone.utc).year}-{suffix}"
    record  = EvidenceRecord(
        case_id=case_id,
        consumer_code=tract.consumer_code or "",
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        risk_score=min(100.0, latest.theft_pct * 3),
        detection_type=f"TRACT_THEFT:{latest.status}",
        ai_model_version="tract-engine-v1.0",
        evidence_hash=evidence_hash,
        block_index=block["index"],
        status="OPEN",
    )
    add_evidence_record(db, record)
    _invalidate_dir_cache()

    return {
        "case_id":       case_id,
        "tract_code":    tract_code,
        "block_index":   block["index"],
        "block_hash":    block["hash"],
        "evidence_hash": evidence_hash,
        "theft_kwh":     latest.theft_kwh,
        "theft_pct":     latest.theft_pct,
        "status":        latest.status,
    }


# ---------------------------------------------------------------------------
# Satellite Multimodal Theft Detection
# NOTE: /scan and /heatmap are registered BEFORE /{code} to prevent FastAPI
# from matching 'scan'/'heatmap' as a consumer_code path parameter.
# ---------------------------------------------------------------------------

def _sat_obs_to_dict(obs: SatelliteObservation, consumer_code: str = "") -> dict:
    """Serialise a SatelliteObservation to a JSON-safe dict."""
    return {
        "consumer_code":   consumer_code or obs.consumer_code,
        "satellite_date":  obs.satellite_date,
        "radiance":        obs.radiance,
        "cloud_cover_pct": obs.cloud_cover_pct,
        "expected_kwh":    obs.expected_kwh,
        "actual_kwh":      obs.actual_kwh,
        "mismatch_pct":    obs.mismatch_pct,
        "satellite_score": obs.satellite_score,
        "fused_score":     obs.fused_score,
        "mismatch_status": obs.mismatch_status,
        "data_source":     obs.data_source,
        "timestamp":       obs.timestamp.isoformat() if obs.timestamp else None,
    }


@app.get("/api/satellite/scan", tags=["Satellite"])
def satellite_scan(db=Depends(get_db)):
    """
    Re-run satellite mismatch check for ALL consumers using their latest
    stored observation. Returns results sorted by mismatch_pct descending.
    """
    consumers        = get_all_consumers(db)
    # Bulk-fetch all latest satellite obs + risk scores (avoids N+1 queries).
    sat_by_code      = get_all_latest_satellite_obs(db)
    score_by_code    = get_all_latest_risk_scores(db)
    results          = []

    for c in consumers:
        latest_obs = sat_by_code.get(c.consumer_code)
        if not latest_obs:
            continue

        latest_score = score_by_code.get(c.consumer_code)
        confidence   = max(0.0, 1.0 - latest_obs.cloud_cover_pct / 100.0)
        fusion       = None
        if latest_score:
            fusion = fuse_scores(
                ensemble_score=latest_score.ensemble_score,
                satellite_score=latest_obs.satellite_score,
                satellite_confidence=confidence,
            )

        results.append({
            "consumer_code":   c.consumer_code,
            "zone":            c.zone,
            "latitude":        c.latitude,
            "longitude":       c.longitude,
            "radiance":        latest_obs.radiance,
            "expected_kwh":    latest_obs.expected_kwh,
            "actual_kwh":      latest_obs.actual_kwh,
            "mismatch_pct":    latest_obs.mismatch_pct,
            "satellite_score": latest_obs.satellite_score,
            "mismatch_status": latest_obs.mismatch_status,
            "cloud_cover_pct": latest_obs.cloud_cover_pct,
            "data_source":     latest_obs.data_source,
            "satellite_date":  latest_obs.satellite_date,
            "ensemble_score":  latest_score.ensemble_score if latest_score else None,
            "fused_score":     fusion["fused_score"] if fusion else None,
            "fused_risk_band": fusion["fused_risk_band"] if fusion else latest_obs.mismatch_status,
        })

    results.sort(key=lambda x: x["mismatch_pct"], reverse=True)
    return {
        "total_consumers": len(results),
        "flagged":         sum(1 for r in results if r["mismatch_status"] != "Normal"),
        "results":         results,
    }


@app.get("/api/satellite/heatmap", tags=["Satellite"])
def satellite_heatmap(db=Depends(get_db)):
    """Satellite mismatch overlay for the dashboard map."""
    consumers  = get_all_consumers(db)
    sat_by_code = get_all_latest_satellite_obs(db)
    points     = []

    for c in consumers:
        obs = sat_by_code.get(c.consumer_code)
        if not obs:
            continue
        points.append({
            "consumer_code":   c.consumer_code,
            "zone":            c.zone,
            "latitude":        c.latitude,
            "longitude":       c.longitude,
            "mismatch_status": obs.mismatch_status,
            "mismatch_pct":    obs.mismatch_pct,
            "radiance":        obs.radiance,
            "expected_kwh":    obs.expected_kwh,
            "actual_kwh":      obs.actual_kwh,
            "data_source":     obs.data_source,
        })

    return points


@app.get("/api/satellite/{code}", tags=["Satellite"])
def satellite_consumer(code: str, db=Depends(get_db)):
    """
    Latest satellite nighttime radiance observation for a consumer.
    Includes mismatch analysis and, if the consumer has a recent ML score,
    a satellite-fused risk score.
    """
    consumer = _get_consumer_or_404(db, code)
    latest_obs = get_latest_satellite_obs(db, code)

    if not latest_obs:
        # No seeded data — run a live satellite analysis for today
        today = datetime.now(timezone.utc).replace(tzinfo=None)
        readings = get_meter_readings(db, code, order="desc")
        actual_kwh = readings[0].kwh if readings else consumer.contracted_load_kw * 4.8
        obs_data    = analyse_consumer_satellite(
            lat=consumer.latitude,
            lon=consumer.longitude,
            date=today,
            actual_kwh=actual_kwh,
            contracted_load_kw=consumer.contracted_load_kw,
        )
        explanation = obs_data.pop("explanation", [])
        return {"consumer_code": code, **obs_data, "explanation": explanation, "fused_score": None}

    explanation = explain_mismatch(
        latest_obs.radiance,
        latest_obs.expected_kwh,
        latest_obs.actual_kwh,
        latest_obs.mismatch_pct,
        latest_obs.mismatch_status,
        latest_obs.cloud_cover_pct,
        latest_obs.data_source,
    )

    latest_score = get_latest_risk_score(db, code)
    fusion = None
    if latest_score:
        confidence = max(0.0, 1.0 - latest_obs.cloud_cover_pct / 100.0)
        fusion = fuse_scores(
            ensemble_score=latest_score.ensemble_score,
            satellite_score=latest_obs.satellite_score,
            satellite_confidence=confidence,
        )

    result = _sat_obs_to_dict(latest_obs, code)
    result["explanation"]    = explanation
    result["fusion"]         = fusion
    result["ensemble_score"] = latest_score.ensemble_score if latest_score else None
    return result


@app.post("/api/satellite/scan/{code}", tags=["Satellite"])
def satellite_scan_consumer(code: str, db=Depends(get_db)):
    """Run and persist a fresh satellite radiance vs meter kWh check for one consumer."""
    consumer = _get_consumer_or_404(db, code)
    now_dt = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    readings = get_meter_readings(db, code, order="desc")
    actual_kwh = readings[0].kwh if readings else consumer.contracted_load_kw * 4.8

    latest_score = get_latest_risk_score(db, code)
    is_theft_sim = bool(latest_score and latest_score.ensemble_score >= 60)

    obs_data = analyse_consumer_satellite(
        lat=consumer.latitude,
        lon=consumer.longitude,
        date=now_dt,
        actual_kwh=actual_kwh,
        contracted_load_kw=consumer.contracted_load_kw,
        is_theft_sim=is_theft_sim,
    )
    explanation = obs_data.pop("explanation", [])

    fusion = None
    fused_val = None
    if latest_score:
        fusion = fuse_scores(
            ensemble_score=latest_score.ensemble_score,
            satellite_score=obs_data["satellite_score"],
            satellite_confidence=obs_data["confidence"],
        )
        fused_val = fusion["fused_score"]

    from .database import _ts_str
    db.table("satellite_observations").insert({
        "consumer_code":   code,
        "timestamp":       _ts_str(now_dt),
        "satellite_date":  obs_data["satellite_date"],
        "radiance":        obs_data["radiance"],
        "cloud_cover_pct": obs_data["cloud_cover_pct"],
        "expected_kwh":    obs_data["expected_kwh"],
        "actual_kwh":      obs_data["actual_kwh"],
        "mismatch_pct":    obs_data["mismatch_pct"],
        "satellite_score": obs_data["satellite_score"],
        "mismatch_status": obs_data["mismatch_status"],
        "data_source":     obs_data["data_source"],
        "fused_score":     fused_val,
    }).execute()
    _invalidate_dir_cache()

    return {
        "consumer_code":  code,
        **obs_data,
        "fused_score":    fused_val,
        "fusion":         fusion,
        "ensemble_score": latest_score.ensemble_score if latest_score else None,
        "explanation":    explanation,
    }


@app.get("/api/satellite/{code}/history", tags=["Satellite"])
def satellite_history(code: str, days: int = 30, db=Depends(get_db)):
    """30-day satellite vs meter comparison timeline for one consumer."""
    _get_consumer_or_404(db, code)
    latest_obs = get_latest_satellite_obs(db, code)
    anchor     = latest_obs.timestamp if latest_obs else datetime.now(timezone.utc).replace(tzinfo=None)
    cutoff     = anchor - timedelta(days=days)
    obs_list   = get_satellite_history(db, code, since=cutoff)
    history  = [_sat_obs_to_dict(o, code) for o in obs_list]

    if history:
        avg_mismatch = sum(r["mismatch_pct"] for r in history) / len(history)
        peak         = max(history, key=lambda r: r["mismatch_pct"])
        days_flagged = sum(1 for r in history if r["mismatch_status"] != "Normal")
    else:
        avg_mismatch = peak = days_flagged = None

    return {
        "consumer_code":    code,
        "days_requested":   days,
        "days_with_data":   len(history),
        "avg_mismatch_pct": round(avg_mismatch, 2) if avg_mismatch is not None else None,
        "peak_mismatch":    peak,
        "days_flagged":     days_flagged,
        "overall_status":   classify_mismatch(avg_mismatch) if avg_mismatch is not None else "Normal",
        "history":          history,
    }
