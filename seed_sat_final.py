"""
Resilient satellite_observations seeder.
- Skips consumers already seeded (uses row-count offset, no full fetch).
- Retries every INSERT up to 8 times with exponential backoff on any
  ConnectError / network failure.
- Progress is printed after every batch so you can re-run safely at any time.
"""
import sys, random, time, traceback
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, ".")
from app.database import _get_supabase, Consumer, _ts_str
from app.satellite import analyse_consumer_satellite

DAYS           = 35
CHUNK          = 30          # consumers per batch (smaller = safer on flaky nets)
THEFT_FRACTION = 0.15
MAX_RETRIES    = 8
BASE_WAIT      = 3           # seconds before first retry

# ── helpers ──────────────────────────────────────────────────────────────────

def insert_with_retry(db, table: str, rows: list):
    """Insert rows, retrying on network errors with exponential backoff."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            db.table(table).insert(rows).execute()
            return  # success
        except Exception as exc:
            err = str(exc)
            if "getaddrinfo" in err or "ConnectError" in err or "RemoteProtocol" in err or "timeout" in err.lower():
                wait = BASE_WAIT * (2 ** (attempt - 1))
                print(f"    [net error] attempt {attempt}/{MAX_RETRIES}, retrying in {wait}s… ({err[:60]})")
                time.sleep(wait)
            else:
                raise  # non-network error → propagate immediately
    raise RuntimeError(f"Insert failed after {MAX_RETRIES} retries")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    db = _get_supabase()

    # Find how many consumers are already fully seeded
    cnt = db.table("satellite_observations").select("*", count="exact").limit(1).execute()
    total_existing = cnt.count or 0
    already_done_count = total_existing // DAYS
    print(f"Already seeded : {already_done_count} consumers ({total_existing} rows)")

    # Fetch all consumers ordered consistently; skip the ones already done
    res = db.table("consumers").select("*").order("consumer_code").execute()
    all_consumers = [Consumer.from_dict(r) for r in (res.data or [])]
    to_seed = all_consumers[already_done_count:]
    print(f"Remaining      : {len(to_seed)} consumers")

    if not to_seed:
        print("All consumers already seeded — nothing to do.")
        return

    # Determine which consumers simulate theft
    random.seed(42)
    all_codes  = [c.consumer_code for c in all_consumers]
    theft_codes = set(random.sample(all_codes, k=max(1, int(len(all_codes) * THEFT_FRACTION))))
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    print(f"Seeding {len(to_seed)} consumers × {DAYS} days = {len(to_seed) * DAYS} rows …\n")
    total_new = 0

    for batch_start in range(0, len(to_seed), CHUNK):
        batch = to_seed[batch_start : batch_start + CHUNK]
        sat_rows = []

        for c in batch:
            is_theft    = c.consumer_code in theft_codes
            baseline_kwh = c.contracted_load_kw * 4.8
            for day_idx in range(DAYS):
                obs_date = now - timedelta(days=(DAYS - day_idx))
                obs = analyse_consumer_satellite(
                    lat=c.latitude,
                    lon=c.longitude,
                    date=obs_date,
                    actual_kwh=baseline_kwh,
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

        insert_with_retry(db, "satellite_observations", sat_rows)
        total_new += len(sat_rows)

        done_consumers = already_done_count + batch_start + len(batch)
        pct = done_consumers / len(all_consumers) * 100
        print(f"  {done_consumers:>4}/{len(all_consumers)} consumers  ({pct:5.1f}%)  "
              f"  {total_new:>6} new rows inserted")
        time.sleep(0.2)  # small pause between batches

    print(f"\n✅ Done! {total_new} satellite rows inserted.")
    total_all = total_existing + total_new
    print(f"   Total in DB: ~{total_all:,} rows "
          f"({already_done_count + len(to_seed)} consumers × {DAYS} days)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user. Re-run to resume from last checkpoint.")
    except Exception:
        traceback.print_exc()
        print("\nRe-run this script to resume from last checkpoint.")
        sys.exit(1)
