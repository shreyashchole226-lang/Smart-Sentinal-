"""
Feature engineering for the ML ensemble.

Builds the 9-feature vector from a consumer's Supabase meter reading history
and transformer load data.

Features:
    avg_kwh_7d                   -- mean daily kWh last 7 days
    avg_kwh_prior_30d            -- mean daily kWh last 30 days (baseline)
    pct_drop_recent_vs_baseline  -- fractional drop vs baseline
    night_current_ratio          -- current proxy for off-meter usage
    voltage_current_mismatch     -- V/I relationship anomaly index
    power_factor_avg             -- mean PF (theft -> lower PF)
    power_factor_std             -- PF volatility
    load_vs_contracted_ratio     -- actual vs contracted load
    transformer_loss_share       -- consumer share of unexplained loss

NOTE: All date windows are anchored to the consumer's MOST RECENT reading
timestamp, not the current wall-clock time. This ensures the pipeline works
correctly with historical datasets loaded into the database.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from .database import (
    Consumer,
    get_meter_readings,
    get_transformer_loads,
    get_avg_kwh_for_transformer,
    MeterReading,
)


def build_features(db, consumer: Consumer) -> Optional[dict]:
    # Fetch up to 400 most-recent readings for this consumer (newest first).
    # We anchor the time window to the consumer's most recent reading, not
    # wall-clock now -- so historical datasets always score correctly.
    newest_batch = (
        db.table("meter_readings")
        .select("*")
        .eq("consumer_code", consumer.consumer_code)
        .order("timestamp", desc=True)
        .limit(400)
        .execute()
    )
    if not newest_batch.data or len(newest_batch.data) < 5:
        return None

    # Sort ascending so windows work naturally
    all_readings_raw = sorted(newest_batch.data, key=lambda r: r["timestamp"])
    all_readings = [MeterReading.from_dict(r) for r in all_readings_raw]

    # Anchor: timestamp of the consumer's most recent reading
    anchor = all_readings[-1].timestamp

    cutoff_30d = anchor - timedelta(days=30)
    cutoff_7d  = anchor - timedelta(days=7)

    recent = [r for r in all_readings if r.timestamp >= cutoff_7d]
    prior  = [r for r in all_readings if r.timestamp >= cutoff_30d]

    # Fallback: if the anchor-relative windows are too narrow (e.g. weekly
    # data with few readings per 30-day slice) use proportional splits.
    if len(prior) < 5:
        prior  = all_readings
        split  = max(5, len(all_readings) // 5)
        recent = all_readings[-split:]

    # -- kWh aggregates -------------------------------------------------------
    avg_kwh_7d  = sum(r.kwh for r in recent) / len(recent) if recent else 0.0
    avg_kwh_30d = sum(r.kwh for r in prior) / len(prior)

    pct_drop = 0.0
    if avg_kwh_30d > 0:
        pct_drop = max(0.0, (avg_kwh_30d - avg_kwh_7d) / avg_kwh_30d)

    # -- Current / night-ratio proxy ------------------------------------------
    recent_currents   = [r.current for r in recent] or [r.current for r in prior[-5:]]
    baseline_currents = [r.current for r in prior]
    avg_recent_current   = sum(recent_currents) / len(recent_currents) if recent_currents else 0.0
    avg_baseline_current = sum(baseline_currents) / len(baseline_currents) if baseline_currents else 1e-6
    night_current_ratio  = min(1.2, (avg_recent_current / (avg_baseline_current + 1e-6)) * 0.25)

    # -- Voltage / current mismatch index -------------------------------------
    voltage_mismatch = 0.0
    if recent:
        expected_current = [
            (r.kwh * 1000 / 24) / (r.voltage * max(r.power_factor, 0.1))
            for r in recent
        ]
        actual_current = [r.current for r in recent]
        if expected_current and actual_current:
            diffs = [
                abs(e - a) / (e + 1e-6)
                for e, a in zip(expected_current, actual_current)
            ]
            voltage_mismatch = min(1.0, sum(diffs) / len(diffs))

    # -- Power factor stats ---------------------------------------------------
    pfs_recent = [r.power_factor for r in recent] or [r.power_factor for r in prior[-5:]]
    pf_avg = sum(pfs_recent) / len(pfs_recent) if pfs_recent else 0.9
    pf_std = (
        (sum((p - pf_avg) ** 2 for p in pfs_recent) / len(pfs_recent)) ** 0.5
        if len(pfs_recent) > 1 else 0.02
    )

    # -- Load vs contracted ---------------------------------------------------
    load_ratio = avg_kwh_7d / (consumer.contracted_load_kw * 24 + 1e-6)

    # -- Transformer loss share -----------------------------------------------
    # Anchor transformer queries to the same relative cutoff.
    anchor_naive = anchor.replace(tzinfo=None) if hasattr(anchor, "tzinfo") else anchor
    t_cutoff_7d  = anchor_naive - timedelta(days=7)
    transformer_readings = get_transformer_loads(db, consumer.transformer_id, since=t_cutoff_7d)
    peer_avg_kwh = get_avg_kwh_for_transformer(db, consumer.transformer_id, since=t_cutoff_7d)
    peer_consumption = peer_avg_kwh if peer_avg_kwh is not None else avg_kwh_7d

    transformer_input_avg = (
        sum(t.input_kwh for t in transformer_readings) / len(transformer_readings)
        if transformer_readings else peer_consumption * 20
    )
    n_peers_est   = 20  # demo constant
    expected_share = transformer_input_avg / n_peers_est
    transformer_loss_share = max(
        0.0,
        min(0.6, (expected_share - avg_kwh_7d) / (expected_share + 1e-6) * 0.3),
    )

    return {
        "avg_kwh_7d":                  round(avg_kwh_7d, 2),
        "avg_kwh_prior_30d":           round(avg_kwh_30d, 2),
        "pct_drop_recent_vs_baseline": round(pct_drop, 3),
        "night_current_ratio":         round(min(night_current_ratio, 1.2), 3),
        "voltage_current_mismatch":    round(voltage_mismatch, 3),
        "power_factor_avg":            round(pf_avg, 3),
        "power_factor_std":            round(pf_std, 3),
        "load_vs_contracted_ratio":    round(load_ratio, 3),
        "transformer_loss_share":      round(transformer_loss_share, 3),
    }
