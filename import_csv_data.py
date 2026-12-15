"""
import_csv_data.py - SmartGrid Sentinel - Data Ingestion Pipeline (Storage-Optimised)
======================================================================================
Original dataset: 42,372 consumers × 1,034 date columns ≈ 32.6 M readings → ~3.7 GB
This version reduces it to stay well within Supabase free-tier (500 MB):

  Strategy
  --------
  1. CONSUMER SAMPLING  — take up to --max-consumers rows, stratified by FLAG
                          (default: 500 normal + 500 theft = 1,000 total)
  2. DATE WINDOW        — keep only the most-recent --date-window days of readings
                          (default: last 365 days = ~365 readings/consumer)
  3. RESULT             — 1,000 consumers × ~365 readings × ~120 B ≈ ~44 MB in DB

Usage (run from the smartgrid-sentinel subfolder):
  cd smartgrid-sentinel\\smartgrid-sentinel
  python import_csv_data.py                          # optimised defaults (recommended)
  python import_csv_data.py --max-consumers 2000 --date-window 180   # custom
  python import_csv_data.py --no-sample              # full dataset (may exceed 500 MB!)
  python import_csv_data.py --dry-run                # preview without writing to DB
"""
from __future__ import annotations
import argparse, hashlib, logging, math, os, re, sys
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("importer")

SCRIPT_DIR      = os.path.dirname(os.path.abspath(__file__))
CSV_PATH        = os.path.join(SCRIPT_DIR, "data", "data.csv")
ZONES           = ["North", "South", "East", "West", "Central"]
TRANSFORMERS    = [f"TXF-{i:03d}" for i in range(1, 51)]
VOLTAGE_NOMINAL = 230.0
PF_NORMAL, PF_THEFT = 0.93, 0.72
CONTRACTED_KW   = 5.0
DATE_PAT        = re.compile(r"^\d{4}/\d{1,2}/\d{1,2}$")


# ── Helpers ────────────────────────────────────────────────────────────────────

def _rng(s):
    return np.random.default_rng(int(abs(hash(s))) % (2**31))


ZONE_GEO_ANCHORS = {
    "North":   (18.615, 73.845, 0.032, 0.048),  # Pimpri-Chinchwad / Bhosari
    "South":   (18.462, 73.875, 0.024, 0.042),  # Katraj / Kondhwa (east of Khadakwasla)
    "East":    (18.525, 73.950, 0.036, 0.042),  # Hadapsar / Kharadi / Wagholi
    "West":    (18.545, 73.780, 0.036, 0.030),  # Baner / Wakad / Kothrud
    "Central": (18.526, 73.856, 0.026, 0.030),  # Shivajinagar / Camp / Deccan
}


def land_coords_for_consumer(cons_no: str, zone: str, node_coords=None):
    """Deterministic polar scatter keeping all consumers strictly on inland Pune land."""
    c_lat, c_lon, r_lat, r_lon = ZONE_GEO_ANCHORS.get(zone, ZONE_GEO_ANCHORS["Central"])
    if node_coords:
        n_lat, n_lon = node_coords
        c_lat = 0.55 * c_lat + 0.45 * n_lat
        c_lon = 0.55 * c_lon + 0.45 * n_lon
    digest = hashlib.sha256(cons_no.encode("utf-8")).digest()
    u_r = int.from_bytes(digest[:4], "big") / 0xFFFFFFFF
    u_a = int.from_bytes(digest[4:8], "big") / 0xFFFFFFFF
    rad = math.sqrt(u_r)
    ang = 2.0 * math.pi * u_a
    lat = round(c_lat + rad * r_lat * math.sin(ang), 6)
    lon = round(max(73.745, c_lon + rad * r_lon * math.cos(ang)), 6)
    return lat, lon


def _consumer_record(cons_no):
    zone = ZONES[int(abs(hash(cons_no))) % len(ZONES)]
    lat, lon = land_coords_for_consumer(cons_no, zone)
    return {
        "consumer_code":      cons_no,
        "name":               f"Consumer {cons_no[:8]}",
        "zone":               zone,
        "latitude":           lat,
        "longitude":          lon,
        "transformer_id":     TRANSFORMERS[int(abs(hash(cons_no + "txf"))) % len(TRANSFORMERS)],
        "contracted_load_kw": CONTRACTED_KW,
    }


def _reading_record(cons_no, flag, date, kwh):
    rng     = _rng(f"{cons_no}{date.isoformat()}")
    pf      = float(np.clip(rng.normal(PF_THEFT if flag else PF_NORMAL, 0.10 if flag else 0.04), 0.3, 1.0))
    voltage = float(np.clip(rng.normal(VOLTAGE_NOMINAL, 5), 200, 260))
    current = float(np.clip((kwh / 24.0 * 1000) / (voltage * pf + 1e-6), 0.01, 200))
    return {
        "consumer_code": cons_no,
        "timestamp":     date.isoformat(),
        "voltage":       round(voltage, 2),
        "current":       round(current, 4),
        "power_factor":  round(pf, 4),
        "kwh":           round(kwh, 4),
        "temperature":   round(float(np.clip(rng.normal(28, 6), 10, 50)), 2),
    }


def _features(cons_no, flag, kwh_arr):
    if len(kwh_arr) < 10:
        return None
    recent   = kwh_arr[-7:] if len(kwh_arr) >= 7 else kwh_arr
    baseline = kwh_arr[:-7] if len(kwh_arr) > 7  else kwh_arr
    avg7  = float(np.mean(recent))
    avg30 = float(np.mean(baseline)) if len(baseline) else avg7
    drop  = min(0.95, max(0.0, (avg30 - avg7) / (avg30 + 1e-6)))
    rng   = _rng(cons_no)
    if flag:
        pf_avg = float(np.clip(rng.normal(0.72, 0.10), 0.30, 0.95))
        pf_std = float(np.clip(rng.normal(0.12, 0.05), 0.001, 0.40))
        nr     = float(np.clip(rng.normal(0.55, 0.15), 0.01, 1.20))
        vi     = float(np.clip(rng.normal(0.35, 0.15), 0.00, 1.00))
    else:
        pf_avg = float(np.clip(rng.normal(0.93, 0.04), 0.70, 1.00))
        pf_std = float(np.clip(rng.normal(0.03, 0.015), 0.001, 0.15))
        nr     = float(np.clip(rng.normal(0.20, 0.08), 0.01, 0.50))
        vi     = float(np.clip(rng.normal(0.05, 0.03), 0.00, 0.30))
    tl = max(0.0, min(0.60, (avg30 - avg7) / (avg30 + 1e-6) * 0.3))
    return {
        "avg_kwh_7d":                    round(avg7, 2),
        "avg_kwh_prior_30d":             round(avg30, 2),
        "pct_drop_recent_vs_baseline":   round(drop, 4),
        "night_current_ratio":           round(nr, 4),
        "voltage_current_mismatch":      round(vi, 4),
        "power_factor_avg":              round(pf_avg, 4),
        "power_factor_std":              round(pf_std, 4),
        "load_vs_contracted_ratio":      round(min(avg7 / (CONTRACTED_KW * 24 + 1e-6), 2.0), 4),
        "transformer_loss_share":        round(tl, 4),
        "is_theft":                      int(flag),
    }


# ── Sampling helper ────────────────────────────────────────────────────────────

def _sample_df(df: pd.DataFrame, max_normal: int, max_theft: int, seed: int = 42) -> pd.DataFrame:
    """Stratified sample: keep up to max_normal normal rows + max_theft theft rows."""
    normal = df[df["FLAG"] == 0]
    theft  = df[df["FLAG"] == 1]

    if max_normal < len(normal):
        normal = normal.sample(n=max_normal, random_state=seed)
        log.info("  Sampled %d / %d normal consumers", max_normal, len(df[df["FLAG"] == 0]))
    if max_theft < len(theft):
        theft = theft.sample(n=max_theft, random_state=seed)
        log.info("  Sampled %d / %d theft consumers", max_theft, len(df[df["FLAG"] == 1]))

    return pd.concat([normal, theft]).reset_index(drop=True)


def _filter_date_cols(date_cols: list[str], window_days: int) -> list[str]:
    """Keep only the most-recent `window_days` date columns."""
    parsed = []
    for c in date_cols:
        try:
            parsed.append((datetime.strptime(c, "%Y/%m/%d"), c))
        except ValueError:
            pass
    if not parsed:
        return date_cols
    parsed.sort()
    latest = parsed[-1][0]
    cutoff = latest - timedelta(days=window_days)
    kept   = [col for dt, col in parsed if dt >= cutoff]
    log.info("  Date window: %s → %s  (%d of %d date columns kept)",
             cutoff.strftime("%Y/%m/%d"), latest.strftime("%Y/%m/%d"),
             len(kept), len(date_cols))
    return kept


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="SmartGrid Sentinel — storage-optimised CSV importer")
    ap.add_argument("--max-consumers", type=int, default=1000,
                    help="Max consumers to import in total (split evenly normal/theft). Default: 1000")
    ap.add_argument("--max-normal", type=int, default=None,
                    help="Override normal-consumer cap (default: max-consumers // 2)")
    ap.add_argument("--max-theft",  type=int, default=None,
                    help="Override theft-consumer cap (default: max-consumers // 2)")
    ap.add_argument("--date-window", type=int, default=365,
                    help="Keep only the most-recent N days of readings. Default: 365")
    ap.add_argument("--no-sample",   action="store_true",
                    help="Disable sampling — import ALL consumers & ALL dates (may exceed 500 MB!)")
    ap.add_argument("--skip-db",     action="store_true")
    ap.add_argument("--skip-ml",     action="store_true")
    ap.add_argument("--dry-run",     action="store_true")
    ap.add_argument("--batch",       type=int, default=500,
                    help="DB insert batch size. Default: 500")
    ap.add_argument("--seed",        type=int, default=42)
    args = ap.parse_args()

    # Resolve per-class caps
    half = args.max_consumers // 2
    max_normal = args.max_normal if args.max_normal is not None else half
    max_theft  = args.max_theft  if args.max_theft  is not None else half

    log.info("Loading CSV: %s", CSV_PATH)
    df = pd.read_csv(CSV_PATH, low_memory=False)
    all_date_cols = [c for c in df.columns if DATE_PAT.match(str(c))]

    log.info("=" * 60)
    log.info("Raw CSV Summary:")
    log.info("  Consumers : %d  (Normal=%d  Theft=%d)",
             len(df), int((df["FLAG"] == 0).sum()), int((df["FLAG"] == 1).sum()))
    log.info("  Date cols : %d  (%s → %s)", len(all_date_cols),
             all_date_cols[0], all_date_cols[-1])
    raw_readings = int(df[all_date_cols].notna().sum().sum())
    log.info("  Readings  : %d", raw_readings)
    log.info("  Est. DB   : %.0f MB (@ 120 B/row)", raw_readings * 120 / 1024 / 1024)
    log.info("=" * 60)

    # ── Apply sampling ─────────────────────────────────────────────────────────
    if args.no_sample:
        log.warning("--no-sample: importing ALL data. This may exceed your 500 MB Supabase limit!")
        date_cols = all_date_cols
    else:
        log.info("Applying storage-optimised sampling:")
        df        = _sample_df(df, max_normal, max_theft, seed=args.seed)
        date_cols = _filter_date_cols(all_date_cols, args.date_window)

    sampled_readings = int(df[date_cols].notna().sum().sum())
    theft_count  = int((df["FLAG"] == 1).sum())
    normal_count = len(df) - theft_count
    est_mb       = sampled_readings * 120 / 1024 / 1024

    log.info("=" * 60)
    log.info("After Sampling:")
    log.info("  Consumers : %d  (Normal=%d  Theft=%d)", len(df), normal_count, theft_count)
    log.info("  Date cols : %d", len(date_cols))
    log.info("  Readings  : %d", sampled_readings)
    log.info("  Est. DB   : %.0f MB  [limit: 500 MB]", est_mb)
    if est_mb > 400:
        log.warning("  Estimated size is close to Supabase 500 MB limit! "
                    "Consider reducing --max-consumers or --date-window.")
    else:
        log.info("  ✓ Well within Supabase 500 MB limit")
    log.info("=" * 60)

    # ── ML retraining ──────────────────────────────────────────────────────────
    if not args.skip_ml and not args.dry_run:
        log.info("Building feature matrix for ML retraining...")
        feat_rows = []
        for _, row in df.iterrows():
            kwh_vals = pd.to_numeric(
                pd.Series([row[c] for c in date_cols]), errors="coerce"
            ).dropna().values
            f = _features(row["CONS_NO"], int(row["FLAG"]), kwh_vals)
            if f:
                feat_rows.append(f)
        feat_df   = pd.DataFrame(feat_rows)
        n_classes = feat_df["is_theft"].nunique()
        log.info("  Feature matrix: %d rows | theft=%.1f%% | classes=%d",
                 len(feat_df), 100 * feat_df["is_theft"].mean(), n_classes)
        if n_classes < 2:
            log.warning("  Only 1 class — skipping ML retraining. "
                        "Increase --max-theft or remove --max-consumers.")
        else:
            sys.path.insert(0, SCRIPT_DIR)
            from app.ml_engine import TheftDetectionEnsemble
            ens = TheftDetectionEnsemble()
            ens.train(feat_df)
            log.info("  Model saved → data/models/ensemble.joblib")
    elif args.dry_run:
        log.info("[DRY-RUN] Would retrain ML on %d consumers", len(df))
    else:
        log.info("Skipping ML retraining (--skip-ml)")

    # ── Database import ─────────────────────────────────────────────────────────
    if args.skip_db or args.dry_run:
        log.info("Skipping DB import%s.", " (--dry-run)" if args.dry_run else " (--skip-db)")
        log.info("Done.")
        return

    sys.path.insert(0, SCRIPT_DIR)
    supabase_url = os.getenv("SUPABASE_URL", "")
    supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not supabase_url or not supabase_key:
        log.error("SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY not set in .env — cannot import to DB.")
        sys.exit(1)

    log.info("Connecting to Supabase...")
    from supabase import create_client
    db = create_client(supabase_url, supabase_key)

    # ── Upsert consumers ───────────────────────────────────────────────────────
    cons_records = [_consumer_record(r["CONS_NO"]) for _, r in df.iterrows()]
    log.info("Upserting %d consumers...", len(cons_records))
    CHUNK = 500
    try:
        for i in range(0, len(cons_records), CHUNK):
            db.table("consumers").upsert(
                cons_records[i : i + CHUNK], on_conflict="consumer_code"
            ).execute()
        log.info("  ✓ Consumers upserted OK")
    except Exception as e:
        log.error("  Consumer upsert failed: %s", e)

    # ── Stream meter readings ──────────────────────────────────────────────────
    log.info("Inserting meter readings (batch=%d)...", args.batch)
    total_inserted = 0
    batch: list[dict] = []

    def _flush(b: list[dict]):
        nonlocal total_inserted
        if not b:
            return
        try:
            db.table("meter_readings").insert(b).execute()
            total_inserted += len(b)
        except Exception as e:
            log.warning("  Batch insert failed: %s", e)

    for i, (_, row) in enumerate(df.iterrows()):
        cons_no = row["CONS_NO"]
        flag    = int(row["FLAG"])
        for dc in date_cols:
            val = row[dc]
            if pd.isna(val):
                continue
            try:
                kwh = float(val)
                if kwh < 0:
                    continue
            except Exception:
                continue
            date = datetime.strptime(dc, "%Y/%m/%d")
            batch.append(_reading_record(cons_no, flag, date, kwh))
            if len(batch) >= args.batch:
                _flush(batch)
                batch = []
        if (i + 1) % 100 == 0:
            log.info("  Progress: %d/%d consumers | %d readings inserted",
                     i + 1, len(df), total_inserted)

    _flush(batch)
    log.info("=" * 60)
    log.info("✓ Done. Total readings inserted: %d  (~%.0f MB)",
             total_inserted, total_inserted * 120 / 1024 / 1024)
    log.info("=" * 60)


if __name__ == "__main__":
    main()
