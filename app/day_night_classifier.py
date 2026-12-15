"""
Day Thief vs. Night Thief Classifier (Zero Schema Change)
========================================================

Differentiates active electricity theft patterns using existing daily telemetry:
  1. Daytime Thief          -- weekday (Mon-Sat) feeder deficits, dark/normal night VIIRS
                               despite unaccounted feeder loss, or daytime inductive PF/V-I distortion
  2. Nighttime Thief        -- NASA VIIRS nighttime radiance mismatch, high night-time current
                               ratio (>0.34), or weekend/after-hours feeder residual anomaly
  3. 24x7 Continuous Bypass -- simultaneous sustained daytime feeder deficit AND nighttime indicators
  4. Compliant              -- normal meter & feeder behavior
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from .database import _parse_ts, get_all_tract_readings_paginated

_CACHE_LOCK = threading.Lock()
_TRACT_STATS_CACHE: dict[str, dict] = {}
_TRACT_STATS_TS: float = 0.0
_CACHE_TTL_SECONDS = 120.0


def invalidate_tract_schedule_cache() -> None:
    """Clear cached Mon-Sat vs. Sunday tract statistics after a new reading write."""
    global _TRACT_STATS_TS
    with _CACHE_LOCK:
        _TRACT_STATS_CACHE.clear()
        _TRACT_STATS_TS = 0.0


def compute_vi_mismatch(kwh: float, voltage: float, current: float, power_factor: float) -> float:
    """Compute instantaneous |I_expected - I_actual| / I_expected anomaly index clamped to [0, 1]."""
    if kwh <= 0:
        return 0.0
    exp_i = (kwh * 1000.0 / 24.0) / (max(voltage, 100.0) * max(power_factor, 0.1))
    return round(min(1.0, abs(exp_i - current) / (exp_i + 1e-6)), 3) if exp_i > 0 else 0.0


def get_tract_weekday_sunday_stats(
    db=None, force_refresh: bool = False, preloaded_rows: Optional[list[dict]] = None
) -> dict[str, dict]:
    """
    Compute per-tract average theft percentage separately for Mon-Sat (business days)
    and Sunday across historical `tract_readings` with a 120s in-process cache.
    Safe against mocked/offline DB clients during unit testing.
    """
    global _TRACT_STATS_TS
    now = time.monotonic()
    with _CACHE_LOCK:
        if not force_refresh and _TRACT_STATS_CACHE and (now - _TRACT_STATS_TS) < _CACHE_TTL_SECONDS:
            return dict(_TRACT_STATS_CACHE)

    if preloaded_rows is not None:
        rows = preloaded_rows
    else:
        if db is not None:
            try:
                probe = db.table("tract_readings").select("id", count="exact").limit(0).execute()
                if not isinstance(getattr(probe, "count", None), int) or probe.count <= 0:
                    return {}
            except Exception:
                return {}
        try:
            rows = get_all_tract_readings_paginated()
        except Exception:
            return {}
    if not isinstance(rows, list) or not rows:
        return {}

    grouped: dict[str, dict[str, list[float]]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        tc = row.get("tract_code")
        if not tc:
            continue
        sup = float(row.get("supply_kwh") or 0.0)
        thf = float(row.get("theft_kwh") or 0.0)
        pct = (thf / sup * 100.0) if sup > 0 else 0.0
        wd = _parse_ts(row.get("timestamp")).weekday()
        bucket = grouped.setdefault(tc, {"wk": [], "su": []})
        (bucket["su"] if wd == 6 else bucket["wk"]).append(pct)

    computed: dict[str, dict] = {}
    for tc, b in grouped.items():
        wk_vals = b["wk"]
        su_vals = b["su"]
        wk_avg = round(sum(wk_vals) / len(wk_vals), 2) if wk_vals else 0.0
        su_avg = round(sum(su_vals) / len(su_vals), 2) if su_vals else wk_avg
        computed[tc] = {
            "weekday_theft_pct": wk_avg,
            "sunday_theft_pct":  su_avg,
            "weekday_days":      len(wk_vals),
            "sunday_days":       len(su_vals),
        }

    with _CACHE_LOCK:
        _TRACT_STATS_CACHE.clear()
        _TRACT_STATS_CACHE.update(computed)
        _TRACT_STATS_TS = time.monotonic()
    return computed


def classify_theft_schedule(
    *,
    is_alert: bool,
    ml_score: float = 0.0,
    ae_score: float = 0.0,
    explanation_text: str = "",
    tract_status: str = "Normal",
    theft_pct: float = 0.0,
    weekday_theft_pct: Optional[float] = None,
    sunday_theft_pct: Optional[float] = None,
    sat_status: str = "Unknown",
    sat_mismatch_pct: float = 0.0,
    pf_avg: float = 0.92,
    vi_mismatch: float = 0.0,
    night_current_ratio: Optional[float] = None,
) -> dict:
    """
    Deterministic classifier separating Daytime vs. Nighttime vs. 24x7 Continuous theft
    from existing meter telemetry, feeder weekday/Sunday energy balance, and VIIRS radiance.
    """
    wk_pct = float(weekday_theft_pct) if weekday_theft_pct is not None else float(theft_pct or 0.0)
    su_pct = float(sunday_theft_pct) if sunday_theft_pct is not None else float(theft_pct or 0.0)
    expl = (explanation_text or "").lower()

    if not is_alert:
        return {
            "theft_schedule":         "Compliant",
            "schedule_key":           "compliant",
            "day_score":              0.0,
            "night_score":            0.0,
            "weekday_theft_pct":      round(wk_pct, 2),
            "sunday_theft_pct":       round(su_pct, 2),
            "recommended_raid_window": "Routine Audit Only (No Theft Signal)",
            "schedule_reasons":       [
                "Meter consumption and feeder balance remain normal across both business weekdays and nighttime windows."
            ],
            "signals": {
                "viirs_night_status":      sat_status,
                "power_factor_avg":        round(float(pf_avg), 3),
                "night_current_ratio":     round(float(night_current_ratio), 3) if night_current_ratio is not None else None,
                "weekday_vs_sunday_delta": round(wk_pct - su_pct, 2),
            },
        }

    day_score = 0.0
    night_score = 0.0
    day_reasons: list[str] = []
    night_reasons: list[str] = []

    # ── Daytime signals ────────────────────────────────────────────────────────
    if tract_status != "Normal":
        if sat_status == "Normal":
            day_score += min(48.0, 22.0 + float(theft_pct) * 0.9)
            day_reasons.append(
                f"Feeder line deficit {theft_pct:.1f}% ({tract_status}) while NASA VIIRS night radiance is Normal — unbilled load operates during daytime hours."
            )
        elif sat_status == "Unknown":
            day_score += min(34.0, 14.0 + float(theft_pct) * 0.8)
            day_reasons.append(
                f"Tract deficit {theft_pct:.1f}% without nighttime VIIRS flag suggests daytime or continuous feeder tapping."
            )
        else:
            day_score += min(24.0, 8.0 + float(theft_pct) * 0.6)

    if wk_pct >= 2.0 and wk_pct > su_pct * 1.08:
        day_score += min(36.0, 18.0 + (wk_pct - su_pct) * 2.5)
        day_reasons.append(
            f"Weekday Mon–Sat deficit avg ({wk_pct:.1f}%) exceeds Sunday ({su_pct:.1f}%) — typical commercial/workshop daytime schedule."
        )
    elif wk_pct >= 0.5 and wk_pct > su_pct * 1.15:
        day_score += 14.0
        day_reasons.append(
            f"Mon–Sat feeder imbalance ({wk_pct:.2f}%) runs above Sunday baseline ({su_pct:.2f}%)."
        )

    if pf_avg < 0.84 or vi_mismatch > 0.18:
        day_score += 24.0 if pf_avg < 0.76 else 18.0
        day_reasons.append(
            f"Inductive/V-I distortion (PF {pf_avg:.2f}, V/I mismatch {vi_mismatch:.2f}) without high night current points to motor/shift load bypass."
        )

    # ── Nighttime signals ──────────────────────────────────────────────────────
    if sat_status not in ("Normal", "Unknown"):
        night_score += min(58.0, float(sat_mismatch_pct) * 0.75 + (16.0 if sat_status in ("High Risk", "Critical") else 8.0))
        night_reasons.append(
            f"NASA VIIRS nighttime radiance mismatch ({sat_mismatch_pct:.1f}% · {sat_status}) confirms bright nocturnal activity vs. low billed kWh."
        )

    if (night_current_ratio is not None and night_current_ratio > 0.34) or ("night" in expl):
        nr_boost = min(44.0, 26.0 + max(0.0, float(night_current_ratio or 0.42) - 0.34) * 55.0)
        night_score += nr_boost
        if night_current_ratio is not None:
            night_reasons.append(
                f"High night-time current ratio ({night_current_ratio:.2f}) signals off-peak 10 PM – 6 AM bypass draw."
            )
        else:
            night_reasons.append("ML telemetry flagged abnormally elevated late-night current draw.")

    if su_pct >= 2.0 and su_pct > wk_pct * 1.08:
        night_score += min(34.0, 16.0 + (su_pct - wk_pct) * 2.5)
        night_reasons.append(
            f"Off-workday / Sunday feeder deficit ({su_pct:.1f}%) exceeds Mon–Sat average ({wk_pct:.1f}%) — residential/after-hours pattern."
        )
    elif su_pct >= 0.45 and su_pct > wk_pct * 1.12:
        night_score += 18.0
        night_reasons.append(
            f"Sunday/off-peak loss ({su_pct:.2f}%) trends above Mon–Sat business days ({wk_pct:.2f}%)."
        )

    if ml_score >= 30.0 and pf_avg >= 0.85 and tract_status == "Normal":
        if sat_status not in ("Normal", "Unknown"):
            night_score += 18.0
        elif sat_status == "Unknown" and ae_score >= 85.0 and su_pct >= wk_pct * 0.95:
            night_score += 24.0
            night_reasons.append(
                "Clean daytime power factor (PF >= 0.85) with Autoencoder consumption anomaly fits off-peak evening domestic bypass."
            )
        elif sat_status == "Normal":
            day_score += 18.0
            day_reasons.append(
                "NASA VIIRS nighttime radiance verified Normal while ML history flagged consumption anomaly — points to daytime hours rather than nocturnal use."
            )

    # Sustained all-hour continuous tamper check (only when weekend/multi-day telemetry doesn't rule out night)
    has_weekend_persist = (sunday_theft_pct is not None) and (su_pct >= 8.0) and (su_pct >= wk_pct * 0.85)
    night_not_low = (night_current_ratio is None) or (night_current_ratio > 0.28)
    if ml_score >= 75.0 and tract_status in ("High Risk", "Critical") and has_weekend_persist and night_not_low and sat_status != "Normal":
        day_score = max(day_score, 45.0)
        night_score = max(night_score, 42.0)
        day_reasons.append("High Risk/Critical feeder loss persists across both weekdays and Sundays with Critical ML anomaly.")

    day_score = round(min(100.0, day_score), 1)
    night_score = round(min(100.0, night_score), 1)

    if day_score >= 38.0 and night_score >= 34.0:
        label = "24x7 Continuous Bypass"
        key = "continuous"
        raid = "Anytime — Immediate Meter Seal, Terminal & Feeder Disconnection Check"
        combined = (day_reasons + night_reasons)[:4]
    elif day_score >= night_score + 6.0:
        label = "Daytime Thief"
        key = "day"
        raid = "Mon–Sat · 10:30 AM – 04:30 PM (Peak Business/Daylight Raid)"
        combined = (day_reasons or ["Daytime feeder/load indicators exceed nighttime baseline."])[:3]
    elif night_score >= day_score + 6.0:
        label = "Nighttime Thief"
        key = "night"
        raid = "Daily · 09:30 PM – 02:30 AM (Night Vigilance / Thermal & Clamp Check)"
        combined = (night_reasons or ["Nighttime VIIRS/off-peak profile exceeds daytime indicators."])[:3]
    elif day_score >= 20.0 or tract_status != "Normal" or pf_avg < 0.84:
        label = "Daytime Thief"
        key = "day"
        raid = "Mon–Sat · 10:30 AM – 04:30 PM (Peak Business/Daylight Raid)"
        combined = (day_reasons or night_reasons or ["Daytime operational parameters flagged."])[:3]
    else:
        label = "Nighttime Thief"
        key = "night"
        raid = "Daily · 09:30 PM – 02:30 AM (Night Vigilance Patrol)"
        combined = (night_reasons or day_reasons or ["Off-peak / after-hours pattern flagged."])[:3]

    return {
        "theft_schedule":         label,
        "schedule_key":           key,
        "day_score":              day_score,
        "night_score":            night_score,
        "weekday_theft_pct":      round(wk_pct, 2),
        "sunday_theft_pct":       round(su_pct, 2),
        "recommended_raid_window": raid,
        "schedule_reasons":       combined,
        "signals": {
            "viirs_night_status":      sat_status,
            "power_factor_avg":        round(float(pf_avg), 3),
            "night_current_ratio":     round(float(night_current_ratio), 3) if night_current_ratio is not None else None,
            "weekday_vs_sunday_delta": round(wk_pct - su_pct, 2),
        },
    }
