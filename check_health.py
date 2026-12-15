"""
check_health.py — SmartGrid Sentinel full health check
Run: python check_health.py
"""
import os, sys, time
from dotenv import load_dotenv
load_dotenv()

PASS = "[OK]  "
FAIL = "[FAIL]"
WARN = "[WARN]"
sep  = "=" * 55

results = []

def ok(msg):
    print(f"  {PASS} {msg}")
    results.append(("OK", msg))

def fail(msg):
    print(f"  {FAIL} {msg}")
    results.append(("FAIL", msg))

def warn(msg):
    print(f"  {WARN} {msg}")
    results.append(("WARN", msg))

# ─── 1. Dependencies ─────────────────────────────────────────────────────────
print(f"\n{sep}")
print("  1. PYTHON DEPENDENCIES")
print(sep)
deps = {
    "numpy": "numpy", "pandas": "pandas", "sklearn": "sklearn",
    "joblib": "joblib", "supabase": "supabase", "dotenv": "dotenv",
    "httpx": "httpx", "fastapi": "fastapi", "uvicorn": "uvicorn",
}
for name, imp in deps.items():
    try:
        __import__(imp)
        ok(name)
    except ImportError as e:
        fail(f"{name} — {e}")

# ─── 2. Environment variables ────────────────────────────────────────────────
print(f"\n{sep}")
print("  2. ENVIRONMENT VARIABLES (.env)")
print(sep)
env_checks = {
    "SUPABASE_URL":              "Supabase URL",
    "SUPABASE_SERVICE_ROLE_KEY": "Supabase key",
    "GROQ_API_KEY":              "Groq AI key",
}
for var, label in env_checks.items():
    val = os.getenv(var, "")
    if val and len(val) > 5:
        ok(f"{label} ({var[:20]}…)")
    else:
        fail(f"{label} missing ({var})")

# ─── 3. Data files ───────────────────────────────────────────────────────────
print(f"\n{sep}")
print("  3. DATA FILES")
print(sep)
csv_path = os.path.join("data", "data.csv")
if os.path.exists(csv_path):
    size_mb = os.path.getsize(csv_path) / (1024 * 1024)
    ok(f"data.csv found ({size_mb:.0f} MB)")
else:
    fail("data.csv not found")

model_path = os.path.join("data", "models", "ensemble.joblib")
if os.path.exists(model_path):
    size_mb = os.path.getsize(model_path) / (1024 * 1024)
    mtime = os.path.getmtime(model_path)
    from datetime import datetime
    mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
    ok(f"ensemble.joblib found ({size_mb:.1f} MB, saved {mtime_str})")
else:
    fail("ensemble.joblib not found — run: python import_csv_data.py --skip-db")

# ─── 4. ML model load + inference ────────────────────────────────────────────
print(f"\n{sep}")
print("  4. ML MODEL — LOAD & INFERENCE TEST")
print(sep)
if os.path.exists(model_path):
    try:
        import joblib as jl
        ens = jl.load(model_path)
        ok("Model loaded")
        test_feat = {
            "avg_kwh_7d": 5.0, "avg_kwh_prior_30d": 18.0,
            "pct_drop_recent_vs_baseline": 0.72, "night_current_ratio": 0.60,
            "voltage_current_mismatch": 0.40, "power_factor_avg": 0.70,
            "power_factor_std": 0.14, "load_vs_contracted_ratio": 0.30,
            "transformer_loss_share": 0.20,
        }
        res = ens.score(test_feat)
        if res["risk_band"] in ("High Risk", "Critical"):
            ok("Theft test  -> score=%s  band=%s" % (res["ensemble_score"], res["risk_band"]))
        else:
            fail("Theft test expected High Risk/Critical, got %s (%s)" % (res["risk_band"], res["ensemble_score"]))

        normal_feat = {
            "avg_kwh_7d": 18.5, "avg_kwh_prior_30d": 19.0,
            "pct_drop_recent_vs_baseline": 0.03, "night_current_ratio": 0.18,
            "voltage_current_mismatch": 0.04, "power_factor_avg": 0.94,
            "power_factor_std": 0.02, "load_vs_contracted_ratio": 0.14,
            "transformer_loss_share": 0.04,
        }
        res2 = ens.score(normal_feat)
        if res2["risk_band"] == "Normal":
            ok("Normal test -> score=%s  band=%s" % (res2["ensemble_score"], res2["risk_band"]))
        else:
            fail("Normal test expected Normal, got %s (%s)" % (res2["risk_band"], res2["ensemble_score"]))
    except Exception as e:
        fail("Model error — %s" % e)
else:
    warn("Skipping ML test (model not found)")

# ─── 5. Supabase connection ───────────────────────────────────────────────────
print(f"\n{sep}")
print("  5. SUPABASE DATABASE CONNECTION")
print(sep)
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from app.database import _get_supabase
    t0 = time.time()
    db = _get_supabase()
    ok("Client initialised")

    # consumers table
    r = db.table("consumers").select("consumer_code,zone,transformer_id").limit(3).execute()
    ok("consumers table — %d rows returned (sample)" % len(r.data))
    for row in r.data:
        ok("  > %s | zone=%s | txf=%s" % (row["consumer_code"][:12], row["zone"], row["transformer_id"]))

    # meter_readings table
    r2 = db.table("meter_readings").select("consumer_code,kwh,timestamp").limit(3).execute()
    ok("meter_readings table — %d rows returned (sample)" % len(r2.data))
    for row in r2.data:
        ok("  > %s | %s | kwh=%s" % (row["consumer_code"][:12], row["timestamp"][:10], row["kwh"]))

    elapsed = time.time() - t0
    ok("DB round-trip: %.2fs" % elapsed)
except RuntimeError as e:
    fail("Supabase config error — %s" % str(e)[:80])
except Exception as e:
    fail("Supabase error — %s" % str(e)[:80])

# ─── 6. App module imports ────────────────────────────────────────────────────
print(f"\n{sep}")
print("  6. APP MODULE IMPORTS")
print(sep)
modules = [
    ("app.database",   "Database layer"),
    ("app.ml_engine",  "ML engine"),
    ("app.features",   "Feature engineering"),
    ("app.blockchain", "Blockchain evidence"),
    ("app.main",       "FastAPI main app"),
]
for mod, label in modules:
    try:
        __import__(mod)
        ok(label + " (%s)" % mod)
    except Exception as e:
        fail("%s — %s" % (label, str(e)[:60]))

# ─── 7. Dashboard files ───────────────────────────────────────────────────────
print(f"\n{sep}")
print("  7. DASHBOARD HTML FILES")
print(sep)
dash_files = ["landing.html", "index.html", "consumer.html", "consumers.html", "evidence.html",
              "satellite.html", "simulate.html", "tract.html",
              "shared.css", "shared.js", "brand-logo.png", "favicon.svg"]
for f in dash_files:
    path = os.path.join("dashboard", f)
    if os.path.exists(path):
        size_kb = os.path.getsize(path) / 1024
        ok("%s (%.1f KB)" % (f, size_kb))
    else:
        fail("%s missing" % f)

# ─── 8. Summary ───────────────────────────────────────────────────────────────
print(f"\n{sep}")
print("  HEALTH CHECK SUMMARY")
print(sep)
total = len(results)
ok_count   = sum(1 for r in results if r[0] == "OK")
fail_count = sum(1 for r in results if r[0] == "FAIL")
warn_count = sum(1 for r in results if r[0] == "WARN")

print(f"  Total checks : {total}")
print(f"  Passed       : {ok_count}")
print(f"  Warnings     : {warn_count}")
print(f"  Failed       : {fail_count}")
print()
if fail_count == 0:
    print("  ALL SYSTEMS GO — Project is healthy!")
else:
    print("  ISSUES FOUND:")
    for status, msg in results:
        if status == "FAIL":
            print(f"    {FAIL} {msg}")
print(sep)
