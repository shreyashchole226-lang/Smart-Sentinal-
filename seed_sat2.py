"""Seed satellite_observations in consumer-by-consumer batches."""
import sys, random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, ".")

from app.database import _get_supabase, Consumer, _ts_str
from app.satellite import analyse_consumer_satellite

DAYS = 35
THEFT_FRACTION = 0.15
CHUNK = 40   # consumers per batch insert

db = _get_supabase()
res = db.table("consumers").select("*").execute()
all_consumers = [Consumer.from_dict(r) for r in res.data]
print(f"Total consumers: {len(all_consumers)}")

all_codes = [c.consumer_code for c in all_consumers]
random.seed(42)
theft_codes = set(random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION))))
now = datetime.now(timezone.utc).replace(tzinfo=None)

total_inserted = 0
for batch_start in range(0, len(all_consumers), CHUNK):
    batch = all_consumers[batch_start:batch_start + CHUNK]
    sat_rows = []
    for c in batch:
        is_theft = c.consumer_code in theft_codes
        baseline_kwh = c.contracted_load_kw * 4.8
        for day_idx in range(DAYS):
            obs_date = now - timedelta(days=(DAYS - day_idx))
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
    db.table("satellite_observations").insert(sat_rows).execute()
    total_inserted += len(sat_rows)
    pct = (batch_start + CHUNK) / len(all_consumers) * 100
    print(f"  {min(batch_start+CHUNK, len(all_consumers))}/{len(all_consumers)} consumers done ({pct:.0f}%) - {total_inserted} rows")

print(f"Done! Total: {total_inserted} satellite observations inserted.")
