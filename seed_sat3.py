"""Resume satellite_observations seeding - skips consumers that already have data."""
import sys, random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, ".")
from app.database import _get_supabase, Consumer, _ts_str
from app.satellite import analyse_consumer_satellite

DAYS = 35
THEFT_FRACTION = 0.15
CHUNK = 40

db = _get_supabase()

# Find which consumers already have satellite data
print("Finding consumers already seeded...")
already_res = db.table("satellite_observations").select("consumer_code").execute()
already_done = set(r["consumer_code"] for r in already_res.data)
print(f"  {len(already_done)} consumers already have satellite data")

# Get all consumers
res = db.table("consumers").select("*").execute()
all_consumers = [Consumer.from_dict(r) for r in res.data]
to_seed = [c for c in all_consumers if c.consumer_code not in already_done]
print(f"  {len(to_seed)} consumers remaining to seed")

if not to_seed:
    print("All done!")
    sys.exit(0)

random.seed(42)
all_codes = [c.consumer_code for c in all_consumers]
theft_codes = set(random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION))))
now = datetime.now(timezone.utc).replace(tzinfo=None)

total_inserted = 0
for batch_start in range(0, len(to_seed), CHUNK):
    batch = to_seed[batch_start:batch_start + CHUNK]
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
    done = batch_start + len(batch)
    pct = done / len(to_seed) * 100
    print(f"  {done}/{len(to_seed)} done ({pct:.0f}%) - {total_inserted} new rows inserted")

print(f"\nDone! {total_inserted} satellite observations inserted.")
