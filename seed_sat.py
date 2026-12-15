"""Seed satellite_observations only."""
import sys, random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, ".")

from app.database import _get_supabase, Consumer, _ts_str
from app.satellite import analyse_consumer_satellite
from app.iot_simulator import _bulk_insert

DAYS = 35
THEFT_FRACTION = 0.15

db = _get_supabase()
res = db.table("consumers").select("*").execute()
all_consumers = [Consumer.from_dict(r) for r in res.data]
print(f"Seeding satellite for {len(all_consumers)} consumers x {DAYS} days...")

now = datetime.now(timezone.utc).replace(tzinfo=None)
all_codes = [c.consumer_code for c in all_consumers]
theft_codes = set(random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION))))
baseline_by_code = {c.consumer_code: c.contracted_load_kw * 4.8 for c in all_consumers}

sat_rows = []
for c in all_consumers:
    is_theft     = c.consumer_code in theft_codes
    baseline_kwh = baseline_by_code[c.consumer_code]
    for day_idx in range(DAYS):
        obs_date   = now - timedelta(days=(DAYS - day_idx))
        obs = analyse_consumer_satellite(
            lat=c.latitude, lon=c.longitude, date=obs_date,
            actual_kwh=baseline_kwh, contracted_load_kw=c.contracted_load_kw,
            is_theft_sim=is_theft, day_index=day_idx,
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

print(f"Inserting {len(sat_rows)} satellite observations in chunks...")
_bulk_insert(db, "satellite_observations", sat_rows)
print("Done!")
