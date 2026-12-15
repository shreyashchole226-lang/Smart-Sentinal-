"""
reseed.py -- Fixes the SmartGrid Sentinel database.

What it does:
  1. Clears and re-generates meter_readings + transformer_loads for all
     1000 existing consumers using the IoT simulator (realistic data with
     correct kwh values, anchored to today so features.py works).
  2. Seeds transmission_tracts + tract_readings (empty table).
  3. Seeds satellite_observations (empty table).

Run once from the project root:
    .\.venv\Scripts\python.exe reseed.py
"""
import sys, random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, ".")

from app.database import (
    _get_supabase, Consumer, TransmissionTract,
    SupplyNode, _ts_str, _table_has_rows,
)
from app.tract_engine import analyze_reading
from app.satellite import analyse_consumer_satellite
from app.iot_simulator import (
    ZONES, TRANSFORMERS, SUPPLY_NODE_DEFS,
    _BULK_LIMIT, _bulk_insert,
    seed_supply_nodes,
)

DAYS = 35  # 35 days of history so the 30-day window always has data
SUSPICIOUS_FRACTION = 0.15
THEFT_FRACTION = 0.15


def clear_table(db, table: str):
    """Delete all rows from a Supabase table using a filter that matches everything."""
    try:
        # Supabase requires at least one filter to delete -- use gte on id or timestamp
        # For tables with id column
        db.table(table).delete().neq("id", -999999).execute()
        print(f"  Cleared {table}")
    except Exception:
        # For tables without an 'id' column, try a different approach
        try:
            db.rpc("truncate_table", {"tbl": table}).execute()
        except Exception:
            pass


def clear_table_by_code(db, table: str, code_col: str):
    """Clear by matching code column != impossible value."""
    db.table(table).delete().neq(code_col, "___NEVER_MATCHES___").execute()
    print(f"  Cleared {table}")


def reseed_meter_readings(db, consumers):
    """Clear and re-generate meter_readings + transformer_loads."""
    print("\n[1] Reseeding meter_readings and transformer_loads...")
    
    # Clear existing data
    try:
        db.table("meter_readings").delete().neq("consumer_code", "___NEVER___").execute()
        print("  Cleared meter_readings")
    except Exception as e:
        print(f"  Warning clearing meter_readings: {e}")
    
    try:
        db.table("transformer_loads").delete().neq("transformer_id", "___NEVER___").execute()
        print("  Cleared transformer_loads")
    except Exception as e:
        print(f"  Warning clearing transformer_loads: {e}")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    suspicious_codes = set(
        random.sample(
            [c.consumer_code for c in consumers],
            k=max(1, int(len(consumers) * SUSPICIOUS_FRACTION)),
        )
    )

    transformer_daily_totals = {t: [0.0] * DAYS for t in set(c.transformer_id for c in consumers)}
    reading_rows = []
    transformer_rows = []

    for c in consumers:
        baseline = random.uniform(50, 110)
        is_susp  = c.consumer_code in suspicious_codes
        for day in range(DAYS):
            ts   = now - timedelta(days=(DAYS - day))
            drop = 0.0
            if is_susp and day >= DAYS - 5:
                drop = random.uniform(0.35, 0.6)

            kwh         = max(1.0, baseline * (1 - drop) + random.uniform(-4, 4))
            night_ratio = (
                random.uniform(0.4, 0.6) if is_susp and day >= DAYS - 5
                else random.uniform(0.15, 0.28)
            )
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

    for t, totals in transformer_daily_totals.items():
        for day in range(DAYS):
            ts          = now - timedelta(days=(DAYS - day))
            tech_loss   = totals[day] * random.uniform(0.05, 0.08)
            unexplained = totals[day] * random.uniform(0.0, 0.05)
            transformer_rows.append({
                "transformer_id": t,
                "timestamp":      _ts_str(ts),
                "input_kwh":      round(totals[day] + tech_loss + unexplained, 2),
            })

    print(f"  Inserting {len(reading_rows)} meter readings...")
    _bulk_insert(db, "meter_readings", reading_rows)
    print(f"  Inserting {len(transformer_rows)} transformer loads...")
    _bulk_insert(db, "transformer_loads", transformer_rows)
    print(f"  Done. {len(suspicious_codes)} suspicious consumers flagged.")
    return suspicious_codes


def reseed_tracts(db, consumers, supply_nodes):
    """Clear and re-generate transmission_tracts + tract_readings."""
    print("\n[2] Seeding transmission_tracts and tract_readings...")

    try:
        db.table("tract_readings").delete().neq("tract_code", "___NEVER___").execute()
        print("  Cleared tract_readings")
    except Exception as e:
        print(f"  Warning clearing tract_readings: {e}")
    
    try:
        db.table("transmission_tracts").delete().neq("tract_code", "___NEVER___").execute()
        print("  Cleared transmission_tracts")
    except Exception as e:
        print(f"  Warning clearing transmission_tracts: {e}")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    theft_codes = set(
        random.sample(
            [c.consumer_code for c in consumers],
            k=max(1, int(len(consumers) * THEFT_FRACTION)),
        )
    )

    tract_rows   = []
    reading_rows = []

    for c in consumers:
        node_idx = hash(c.consumer_code) % len(supply_nodes)
        node     = supply_nodes[node_idx]

        tract_code        = f"TRACT-{node.node_code}-{c.consumer_code[:8]}"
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
    print(f"  Inserting {len(reading_rows)} tract readings...")
    _bulk_insert(db, "tract_readings", reading_rows)
    print("  Done.")


def reseed_satellite(db, consumers):
    """Seed satellite_observations for all consumers."""
    print("\n[3] Seeding satellite_observations...")

    try:
        db.table("satellite_observations").delete().neq("consumer_code", "___NEVER___").execute()
        print("  Cleared satellite_observations")
    except Exception as e:
        print(f"  Warning clearing satellite_observations: {e}")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    all_codes = [c.consumer_code for c in consumers]
    theft_codes = set(
        random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION)))
    )

    baseline_by_code = {c.consumer_code: c.contracted_load_kw * 4.8 for c in consumers}
    sat_rows = []

    for c in consumers:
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

    print(f"  Inserting {len(sat_rows)} satellite observations...")
    _bulk_insert(db, "satellite_observations", sat_rows)
    print("  Done.")


def main():
    print("=" * 60)
    print("SmartGrid Sentinel -- Database Reseed")
    print("=" * 60)
    db = _get_supabase()

    # Load existing consumers (don't reseed them -- 1000 already exist)
    res = db.table("consumers").select("*").execute()
    consumers = [Consumer.from_dict(r) for r in res.data]
    print(f"\nFound {len(consumers)} existing consumers.")

    # Get/create supply nodes
    supply_nodes = seed_supply_nodes(db)
    print(f"Supply nodes: {len(supply_nodes)}")

    # Reseed all the broken/empty tables
    reseed_meter_readings(db, consumers)
    reseed_tracts(db, consumers, supply_nodes)
    reseed_satellite(db, consumers)

    print("\n" + "=" * 60)
    print("Reseed complete!")
    print("Now test: .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload")
    print("=" * 60)


if __name__ == "__main__":
    main()
