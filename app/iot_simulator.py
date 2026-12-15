"""
IoT simulator / database seeder for SmartGrid Sentinel — Supabase backend.

Generates realistic smart-meter telemetry, supply nodes, transmission tracts,
and satellite observations, then bulk-inserts them into Supabase tables.

In a real deployment this file is replaced by an MQTT/HTTP gateway that
receives live data from physical ESP32 + PZEM-004T meters.

Tables written:
    consumers, meter_readings, transformer_loads,
    supply_nodes, transmission_tracts, tract_readings,
    satellite_observations
"""
import random
from datetime import datetime, timedelta, timezone
from typing import List

from .database import (
    Consumer, MeterReading, TransformerLoad,
    SupplyNode, TransmissionTract, TractReading,
    SatelliteObservation,
    _get_supabase, init_db, _table_has_rows,
    _ts_str,
)
from .tract_engine import analyze_reading
from .satellite import analyse_consumer_satellite

ZONES        = ["Zone 1", "Zone 2", "Zone 3", "Zone 4", "Zone 5"]
TRANSFORMERS = ["TXF-01", "TXF-02", "TXF-03"]

SUPPLY_NODE_DEFS = [
    {"node_code": "SN-01", "name": "Shivajinagar Substation",  "zone": "Zone 1", "lat": 18.5308, "lon": 73.8475, "capacity_kw": 600},
    {"node_code": "SN-02", "name": "Kothrud Feeder Station",    "zone": "Zone 2", "lat": 18.5074, "lon": 73.8077, "capacity_kw": 450},
    {"node_code": "SN-03", "name": "Hadapsar Grid Point",       "zone": "Zone 3", "lat": 18.5018, "lon": 73.9260, "capacity_kw": 500},
    {"node_code": "SN-04", "name": "Aundh Distribution Node",   "zone": "Zone 4", "lat": 18.5589, "lon": 73.8078, "capacity_kw": 400},
    {"node_code": "SN-05", "name": "Baner Industrial Feeder",   "zone": "Zone 5", "lat": 18.5590, "lon": 73.7868, "capacity_kw": 550},
]

_BULK_LIMIT = 400   # chunk size for Supabase bulk inserts


def _bulk_insert(db, table: str, rows: list):
    """Insert a list of row dicts into a Supabase table in chunks."""
    for start in range(0, len(rows), _BULK_LIMIT):
        chunk = rows[start:start + _BULK_LIMIT]
        db.table(table).insert(chunk).execute()


# ─── Consumer seeding ─────────────────────────────────────────────────────────

def seed_consumers(db, n: int = 40) -> List[Consumer]:
    if _table_has_rows(db, "consumers"):
        res = db.table("consumers").select("*").execute()
        return [Consumer.from_dict(r) for r in res.data]

    consumers = []
    base_lat, base_lon = 18.5204, 73.8567  # Pune demo region
    rows = []
    for i in range(1, n + 1):
        code = f"C{1000 + i}"
        c = Consumer(
            consumer_code=code,
            name=f"Consumer {1000 + i}",
            zone=random.choice(ZONES),
            latitude=base_lat + random.uniform(-0.05, 0.05),
            longitude=base_lon + random.uniform(-0.05, 0.05),
            transformer_id=random.choice(TRANSFORMERS),
            contracted_load_kw=random.choice([3.0, 5.0, 7.5, 10.0]),
        )
        rows.append(c.to_dict())
        consumers.append(c)

    _bulk_insert(db, "consumers", rows)
    print(f"  Seeded {len(consumers)} consumers.")
    return consumers


# ─── Meter readings seeding ───────────────────────────────────────────────────

def simulate_readings(db, consumers: List[Consumer], days: int = 30,
                      suspicious_fraction: float = 0.15):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    suspicious_codes = set(
        random.sample(
            [c.consumer_code for c in consumers],
            k=max(1, int(len(consumers) * suspicious_fraction)),
        )
    )

    transformer_daily_totals = {t: [0.0] * days for t in TRANSFORMERS}
    reading_rows   = []
    transformer_rows = []

    for c in consumers:
        baseline = random.uniform(50, 110)
        is_susp  = c.consumer_code in suspicious_codes
        for day in range(days):
            ts   = now - timedelta(days=(days - day))
            drop = 0.0
            if is_susp and day >= days - 5:
                drop = random.uniform(0.35, 0.6)

            kwh         = max(1.0, baseline * (1 - drop) + random.uniform(-4, 4))
            night_ratio = (
                random.uniform(0.4, 0.6) if is_susp and day >= days - 5
                else random.uniform(0.15, 0.28)
            )
            pf          = (
                random.uniform(0.65, 0.8) if is_susp and day >= days - 5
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

    # Transformer loads
    for t, totals in transformer_daily_totals.items():
        for day in range(days):
            ts          = now - timedelta(days=(days - day))
            tech_loss   = totals[day] * random.uniform(0.05, 0.08)
            unexplained = totals[day] * random.uniform(0.0, 0.05)
            transformer_rows.append({
                "transformer_id": t,
                "timestamp":      _ts_str(ts),
                "input_kwh":      round(totals[day] + tech_loss + unexplained, 2),
            })

    _bulk_insert(db, "meter_readings", reading_rows)
    _bulk_insert(db, "transformer_loads", transformer_rows)
    print(f"  Seeded {len(reading_rows)} meter readings + {len(transformer_rows)} transformer loads.")
    return suspicious_codes


# ─── Supply node seeding ──────────────────────────────────────────────────────

def seed_supply_nodes(db) -> List[SupplyNode]:
    if _table_has_rows(db, "supply_nodes"):
        res = db.table("supply_nodes").select("*").execute()
        return [SupplyNode.from_dict(r) for r in res.data]

    nodes = []
    rows  = []
    for defn in SUPPLY_NODE_DEFS:
        node = SupplyNode(
            node_code=defn["node_code"],
            name=defn["name"],
            zone=defn["zone"],
            latitude=defn["lat"],
            longitude=defn["lon"],
            capacity_kw=defn["capacity_kw"],
        )
        rows.append(node.to_dict())
        nodes.append(node)

    _bulk_insert(db, "supply_nodes", rows)
    print(f"  Seeded {len(nodes)} supply nodes.")
    return nodes


# ─── Transmission tract seeding ───────────────────────────────────────────────

def seed_tracts(db, consumers: List[Consumer], supply_nodes: List[SupplyNode],
                days: int = 30, theft_fraction: float = 0.15):
    if _table_has_rows(db, "transmission_tracts"):
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    theft_codes = set(
        random.sample(
            [c.consumer_code for c in consumers],
            k=max(1, int(len(consumers) * theft_fraction)),
        )
    )

    tract_rows   = []
    reading_rows = []

    for c in consumers:
        node_idx = (int(c.consumer_code[1:]) - 1001) % len(supply_nodes)
        node     = supply_nodes[node_idx]

        tract_code        = f"TRACT-{node.node_code}-{c.consumer_code}"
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

        for day in range(days):
            ts         = now - timedelta(days=(days - day))
            supply_kwh = round(baseline_supply + random.uniform(-10, 10), 2)

            if is_theft:
                theft_frac = random.uniform(0.15, 0.40)
                if day >= days - 10:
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

    _bulk_insert(db, "transmission_tracts", tract_rows)
    _bulk_insert(db, "tract_readings", reading_rows)
    print(f"  Seeded {len(tract_rows)} tracts + {len(reading_rows)} tract readings.")


# ─── Satellite observation seeding ───────────────────────────────────────────

def seed_satellite_observations(db, consumers: List[Consumer],
                                days: int = 30, theft_fraction: float = 0.15):
    if _table_has_rows(db, "satellite_observations"):
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    all_codes = [c.consumer_code for c in consumers]
    theft_codes = set(
        random.sample(all_codes, k=max(1, int(len(all_codes) * theft_fraction)))
    )

    # Use contracted load as baseline — avoids 40 sequential DB round trips.
    # (contracted_load_kw * 4.8 ≈ daily kWh at 20% utilisation, fine for seeding)
    baseline_by_code: dict = {
        c.consumer_code: c.contracted_load_kw * 4.8 for c in consumers
    }

    sat_rows = []
    for c in consumers:
        is_theft     = c.consumer_code in theft_codes
        baseline_kwh = baseline_by_code[c.consumer_code]

        for day_idx in range(days):
            obs_date   = now - timedelta(days=(days - day_idx))
            actual_kwh = baseline_kwh  # use baseline; day-specific lookup too expensive here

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

    _bulk_insert(db, "satellite_observations", sat_rows)
    print(f"  Seeded {len(sat_rows)} satellite observations.")


# ─── Entry point ──────────────────────────────────────────────────────────────

def run_seed():
    """Called once at server startup. Idempotent — skips if already seeded."""
    init_db()
    db = _get_supabase()

    print("Checking Supabase seed status…")
    consumers = seed_consumers(db)

    if not _table_has_rows(db, "meter_readings"):
        simulate_readings(db, consumers)

    supply_nodes = seed_supply_nodes(db)

    if not _table_has_rows(db, "transmission_tracts"):
        seed_tracts(db, consumers, supply_nodes)

    if not _table_has_rows(db, "satellite_observations"):
        seed_satellite_observations(db, consumers)

    print(f"Seed complete. {len(consumers)} consumers ready in Supabase.")


if __name__ == "__main__":
    run_seed()
