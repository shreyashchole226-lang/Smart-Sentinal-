"""
Transmission Tract Energy Balance Engine

Analyses the energy flow along a TransmissionTract:

  [Supply Node] ──── X kWh sent ────► [Consumer] receives Y kWh

  technical_loss = X × expected_loss_pct   (normal line resistance loss)
  theft_kwh      = X − Y − technical_loss  (unexplained missing energy)
  theft_pct      = theft_kwh / X × 100

Risk classification mirrors the consumer-level bands so both systems
share the same colour coding in the dashboard:

  theft_pct  < 3%   → Normal
  theft_pct  < 10%  → Suspicious
  theft_pct  < 20%  → High Risk
  theft_pct >= 20%  → Critical
"""
from __future__ import annotations
from datetime import datetime, timezone


# ─── Thresholds ───────────────────────────────────────────────────────────────
NORMAL_THRESHOLD     = 3.0   # %
SUSPICIOUS_THRESHOLD = 10.0  # %
HIGH_RISK_THRESHOLD  = 20.0  # %


def classify_theft(theft_pct: float) -> str:
    """Map theft percentage to a risk band label."""
    if theft_pct < NORMAL_THRESHOLD:
        return "Normal"
    if theft_pct < SUSPICIOUS_THRESHOLD:
        return "Suspicious"
    if theft_pct < HIGH_RISK_THRESHOLD:
        return "High Risk"
    return "Critical"


def explain_tract_reading(supply_kwh: float, received_kwh: float,
                           theft_kwh: float, theft_pct: float,
                           status: str) -> list[str]:
    """Generate human-readable explanation bullets for a TractReading."""
    reasons = []
    if status == "Normal":
        reasons.append(
            f"Energy balance healthy — only {theft_pct:.1f}% unaccounted "
            f"({theft_kwh:.1f} kWh), within normal line-loss tolerance."
        )
        return reasons

    reasons.append(
        f"{theft_pct:.1f}% of supplied energy ({theft_kwh:.1f} kWh) is "
        f"unaccounted for after subtracting expected line loss."
    )
    if theft_pct >= HIGH_RISK_THRESHOLD:
        reasons.append(
            "Deficit exceeds 20% — consistent with a direct bypass tap or "
            "meter tampering on this tract."
        )
    elif theft_pct >= SUSPICIOUS_THRESHOLD:
        reasons.append(
            "Deficit in the 10–20% range — possible partial bypass, loose "
            "connection, or metering fault."
        )
    else:
        reasons.append(
            "Deficit is slightly above normal line-loss tolerance — monitor "
            "for a developing trend."
        )

    efficiency = (received_kwh / supply_kwh * 100) if supply_kwh > 0 else 0
    reasons.append(
        f"Tract delivery efficiency: {efficiency:.1f}% "
        f"(supplied {supply_kwh:.1f} kWh, received {received_kwh:.1f} kWh)."
    )
    return reasons


def analyze_reading(supply_kwh: float, received_kwh: float,
                    expected_loss_pct: float = 0.05) -> dict:
    """
    Core energy balance computation for one tract / one time window.

    Args:
        supply_kwh:        kWh measured at the supply node (sent end)
        received_kwh:      kWh measured at the consumer meter (received end)
        expected_loss_pct: fraction of supply_kwh expected as technical loss

    Returns a dict with all computed fields ready to write into TractReading.
    """
    supply_kwh = max(0.0, supply_kwh)
    received_kwh = max(0.0, received_kwh)

    technical_loss_kwh = round(supply_kwh * expected_loss_pct, 3)
    theft_kwh = round(supply_kwh - received_kwh - technical_loss_kwh, 3)
    theft_kwh = max(0.0, theft_kwh)   # negative = over-delivery (meter error); treat as 0

    theft_pct = round((theft_kwh / supply_kwh * 100) if supply_kwh > 0 else 0.0, 2)
    status = classify_theft(theft_pct)
    explanation = explain_tract_reading(supply_kwh, received_kwh, theft_kwh, theft_pct, status)

    return {
        "supply_kwh":         round(supply_kwh, 2),
        "received_kwh":       round(received_kwh, 2),
        "technical_loss_kwh": technical_loss_kwh,
        "theft_kwh":          theft_kwh,
        "theft_pct":          theft_pct,
        "status":             status,
        "explanation":        explanation,
    }


def aggregate_tract_history(readings: list[dict]) -> dict:
    """
    Summarise a list of TractReading dicts (e.g. last 30 days)
    into a single aggregated view for the dashboard.
    """
    if not readings:
        return {
            "total_supply_kwh": 0,
            "total_received_kwh": 0,
            "total_theft_kwh": 0,
            "avg_theft_pct": 0,
            "peak_theft_pct": 0,
            "peak_theft_date": None,
            "days_above_normal": 0,
            "overall_status": "Normal",
        }

    total_supply   = sum(r["supply_kwh"]   for r in readings)
    total_received = sum(r["received_kwh"] for r in readings)
    total_theft    = sum(r["theft_kwh"]    for r in readings)
    avg_theft_pct  = (total_theft / total_supply * 100) if total_supply > 0 else 0

    peak = max(readings, key=lambda r: r["theft_pct"])
    days_above = sum(1 for r in readings if r["status"] != "Normal")

    return {
        "total_supply_kwh":  round(total_supply, 2),
        "total_received_kwh": round(total_received, 2),
        "total_theft_kwh":   round(total_theft, 2),
        "avg_theft_pct":     round(avg_theft_pct, 2),
        "peak_theft_pct":    peak["theft_pct"],
        "peak_theft_date":   peak.get("timestamp"),
        "days_above_normal": days_above,
        "overall_status":    classify_theft(avg_theft_pct),
    }
