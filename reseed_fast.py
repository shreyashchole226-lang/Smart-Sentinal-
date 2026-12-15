"""
reseed_fast.py -- Fast targeted reseed for SmartGrid Sentinel.

Strategy:
  1. Find consumers with zero kwh in their meter_readings
     -> Add fresh readings for them (without deleting old ones -- just insert new)
  2. Seed empty tables: transformer_loads, transmission_tracts, tract_readings,
     satellite_observations

Run: .\.venv\Scripts\python.exe reseed_fast.py
"""
import sys, random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, ".")

from app.database import (
    _get_supabase, Consumer, TransmissionTract, SupplyNode,
    _ts_str, _table_has_rows,
)
from app.tract_engine import analyze_reading
from app.satellite import analyse_consumer_satellite
from app.iot_simulator import ZONES, TRANSFORMERS, _BULK_LIMIT, _bulk_insert, seed_supply_nodes

DAYS = 35
SUSPICIOUS_FRACTION = 0.15
THEFT_FRACTION = 0.15


def get_consumers_needing_readings(db):
    """Return consumers whose most-recent kwh readings are all zero."""
    print("Finding consumers with zero kwh data...")
    res = db.table("consumers").select("*").execute()
    all_consumers = [Consumer.from_dict(r) for r in res.data]
    
    # Sample: get distinct consumer_codes that have non-zero kwh
    # We do it in batches to avoid huge queries
    good_codes = set()
    batch_size = 100
    offset = 0
    while True:
        batch = db.table("meter_readings").select("consumer_code").neq("kwh", 0).range(offset, offset + batch_size - 1).execute()
        for r in batch.data:
            good_codes.add(r["consumer_code"])
        if len(batch.data) < batch_size:
            break
        offset += batch_size
    
    needs_readings = [c for c in all_consumers if c.consumer_code not in good_codes]
    print(f"  {len(good_codes)} consumers have valid readings, {len(needs_readings)} need new readings.")
    return all_consumers, needs_readings


def add_meter_readings(db, consumers):
    """Insert fresh meter readings for consumers that need them."""
    if not consumers:
        print("No consumers need new meter readings.")
        return

    print(f"\n[1] Adding meter readings for {len(consumers)} consumers...")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    suspicious_codes = set(
        random.sample(
            [c.consumer_code for c in consumers],
            k=max(1, int(len(consumers) * SUSPICIOUS_FRACTION)),
        )
    )

    transformer_daily_totals = {}
    for c in consumers:
        if c.transformer_id not in transformer_daily_totals:
            transformer_daily_totals[c.transformer_id] = [0.0] * DAYS

    reading_rows = []
    for c in consumers:
        baseline = random.uniform(50, 110)
        is_susp  = c.consumer_code in suspicious_codes
        for day in range(DAYS):
            ts   = now - timedelta(days=(DAYS - day))
            drop = 0.0
            if is_susp and day >= DAYS - 5:
                drop = random.uniform(0.35, 0.6)

            kwh         = max(1.0, baseline * (1 - drop) + random.uniform(-4, 4))
            pf          = (
                random.uniform(0.65, 0.8) if is_susp and day >= DAYS - 5
                else random.uniform(0.88, 0.98)
            )
            voltage     = random.uniform(215, 235)
            current     = (kwh * 1000 / 24) / (voltage * pf) if pf > 0 else 0
            temperature = random.uniform(28, 42)

            reading_rows.append({
                "consumer_code": c.consumer_code,
                "timestamp":     _ts_str(ts),
                "voltage":       round(voltage, 1),
                "current":       round(current, 2),
                "power_factor":  round(pf, 2),
                "kwh":           round(kwh, 2),
                "temperature":   round(temperature, 1),
            })
            transformer_daily_totals[c.transformer_id][day] += kwh

    print(f"  Inserting {len(reading_rows)} meter readings (in chunks)...")
    _bulk_insert(db, "meter_readings", reading_rows)

    # Transformer loads
    tf_rows = []
    for t, totals in transformer_daily_totals.items():
        for day in range(DAYS):
            ts          = now - timedelta(days=(DAYS - day))
            tech_loss   = totals[day] * random.uniform(0.05, 0.08)
            unexplained = totals[day] * random.uniform(0.0, 0.05)
            tf_rows.append({
                "transformer_id": t,
                "timestamp":      _ts_str(ts),
                "input_kwh":      round(totals[day] + tech_loss + unexplained, 2),
            })

    print(f"  Inserting {len(tf_rows)} transformer loads...")
    _bulk_insert(db, "transformer_loads", tf_rows)
    print(f"  Done. {len(suspicious_codes)} suspicious consumers flagged.")
    return suspicious_codes


def seed_tracts(db, all_consumers, supply_nodes):
    """Seed transmission_tracts + tract_readings."""
    if _table_has_rows(db, "transmission_tracts"):
        print("\n[2] transmission_tracts already seeded. Skipping.")
        return
    
    print(f"\n[2] Seeding transmission_tracts + tract_readings for {len(all_consumers)} consumers...")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    theft_codes = set(
        random.sample(
            [c.consumer_code for c in all_consumers],
            k=max(1, int(len(all_consumers) * THEFT_FRACTION)),
        )
    )

    tract_rows   = []
    reading_rows = []
    seen_tracts  = set()

    for c in all_consumers:
        node_idx = hash(c.consumer_code) % len(supply_nodes)
        node     = supply_nodes[node_idx]
        tract_code = f"TRACT-{node.node_code}-{c.consumer_code[:8]}"
        
        if tract_code in seen_tracts:
            # Collision on 8-char prefix -- use full code truncated to 12
            tract_code = f"TRACT-{node.node_code}-{c.consumer_code[:12]}"
        seen_tracts.add(tract_code)

        length_km         = round(random.uniform(0.5, 8.0), 2)
        expected_loss_pct = round(min(0.10, 0.03 + length_km * 0.005), 4)

        tract = TransmissionTract(
            tract_code=tract_code,
            supply_node_code=node.node_code,
            consumer_code=c.consumer_code,
            length_km=length_km,
            expected_loss_pct=expected_loss_pct,
            active=1,
        )
        tract_rows.append(tract.to_dict())

        is_theft        = c.consumer_code in theft_codes
        baseline_supply = c.contracted_load_kw * 24 * random.uniform(0.8, 1.1)

        for day in range(DAYS):
            ts         = now - timedelta(days=(DAYS - day))
            supply_kwh = round(baseline_supply + random.uniform(-10, 10), 2)

            if is_theft:
                theft_frac = random.uniform(0.15, 0.40)
                if day >= DAYS - 10:
                    theft_frac = min(0.55, theft_frac * 1.4)
                received_kwh = round(supply_kwh * (1 - theft_frac), 2)
            else:
                normal_loss  = expected_loss_pct + random.uniform(-0.01, 0.02)
                received_kwh = round(supply_kwh * (1 - max(0, normal_loss)), 2)

            result = analyze_reading(supply_kwh, received_kwh, expected_loss_pct)
            reading_rows.append({
                "tract_code":         tract_code,
                "timestamp":          _ts_str(ts),
                "supply_kwh":         result["supply_kwh"],
                "received_kwh":       result["received_kwh"],
                "technical_loss_kwh": result["technical_loss_kwh"],
                "theft_kwh":          result["theft_kwh"],
                "theft_pct":          result["theft_pct"],
                "status":             result["status"],
            })

    print(f"  Inserting {len(tract_rows)} tracts...")
    _bulk_insert(db, "transmission_tracts", tract_rows)
    print(f"  Inserting {len(reading_rows)} tract readings (this may take a few minutes)...")
    _bulk_insert(db, "tract_readings", reading_rows)
    print("  Done.")


def seed_satellite(db, all_consumers):
    """Seed satellite_observations."""
    if _table_has_rows(db, "satellite_observations"):
        print("\n[3] satellite_observations already seeded. Skipping.")
        return

    print(f"\n[3] Seeding satellite_observations for {len(all_consumers)} consumers...")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    all_codes = [c.consumer_code for c in all_consumers]
    theft_codes = set(
        random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION)))
    )

    baseline_by_code = {c.consumer_code: c.contracted_load_kw * 4.8 for c in all_consumers}
    sat_rows = []

    for c in all_consumers:
        is_theft     = c.consumer_code in theft_codes
        baseline_kwh = baseline_by_code[c.consumer_code]

        for day_idx in range(DAYS):
            obs_date   = now - timedelta(days=(DAYS - day_idx))
            actual_kwh = baseline_kwh

            obs = analyse_consumer_satellite(
                lat=c.latitude,
                lon=c.longitude,
                date=obs_date,
                actual_kwh=actual_kwh,
                contracted_load_kw=c.contracted_load_kw,
                is_theft_sim=is_theft,
                day_index=day_idx,
            )
            sat_rows.append({
                "consumer_code":   c.consumer_code,
                "timestamp":       _ts_str(obs_date),
                "satellite_date":  obs["satellite_date"],
                "radiance":        obs["radiance"],
                "cloud_cover_pct": obs["cloud_cover_pct"],
                "expected_kwh":    obs["expected_kwh"],
                "actual_kwh":      obs["actual_kwh"],
                "mismatch_pct":    obs["mismatch_pct"],
                "satellite_score": obs["satellite_score"],
                "mismatch_status": obs["mismatch_status"],
                "data_source":     obs["data_source"],
                "fused_score":     None,
            })

    print(f"  Inserting {len(sat_rows)} satellite observations (this may take a few minutes)...")
    _bulk_insert(db, "satellite_observations", sat_rows)
    print("  Done.")


def main():
    print("=" * 60)
    print("SmartGrid Sentinel -- Fast Targeted Reseed")
    print("=" * 60)
    db = _get_supabase()

    all_consumers, needs_readings = get_consumers_needing_readings(db)

    if needs_readings:
        add_meter_readings(db, needs_readings)
    else:
        print("All consumers have valid meter readings. Skipping meter reseed.")

    supply_nodes = seed_supply_nodes(db)
    print(f"Supply nodes available: {len(supply_nodes)}")

    seed_tracts(db, all_consumers, supply_nodes)
    seed_satellite(db, all_consumers)

    print("\n" + "=" * 60)
    print("Reseed complete!")
    print("Verify: .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload")
    print("=" * 60)


if __name__ == "__main__":
    main()
