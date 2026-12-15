# -*- coding: utf-8 -*-
"""
check_nasa.py — NASA EarthData API diagnostic for SmartGrid Sentinel
Run: python check_nasa.py
"""
import os, sys, time, requests, io
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

# Force UTF-8 output on Windows to avoid charmap encoding errors
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

load_dotenv()

SEP  = "=" * 60
PASS = "[OK]  "
FAIL = "[FAIL]"
WARN = "[WARN]"

print(f"\n{SEP}")
print("  NASA EARTHDATA API DIAGNOSTIC")
print(SEP)

# ── 1. Token inventory ────────────────────────────────────────────────────────
tokens = {}
primary = os.environ.get("NASA_EARTHDATA_TOKEN", "").strip()
if primary:
    tokens["PRIMARY (NASA_EARTHDATA_TOKEN)"] = primary
for i in range(1, 10):
    t = os.environ.get(f"NASA_EARTHDATA_TOKEN_{i}", "").strip()
    if t:
        tokens[f"BACKUP_{i} (NASA_EARTHDATA_TOKEN_{i})"] = t
    else:
        break

print(f"\n  Tokens configured: {len(tokens)}")
if not tokens:
    print(f"  {FAIL} No NASA tokens found in .env")
else:
    for label, tok in tokens.items():
        has_spaces   = " " in tok
        has_newline  = "\n" in tok or "\r" in tok
        starts_jwt   = tok.startswith("eyJ")
        issues = []
        if has_spaces:  issues.append("HAS SPACES")
        if has_newline: issues.append("HAS NEWLINES")
        if not starts_jwt: issues.append("DOES NOT START WITH eyJ (not a JWT?)")
        status = "CLEAN" if not issues else ("ISSUES: " + ", ".join(issues))
        print(f"  {PASS} {label}")
        print(f"         len={len(tok)} | starts={tok[:20]}... | format={status}")

# ── 2. Validate each token against NASA Earthdata Cloud (protected .h5 asset) ─
print(f"\n{SEP}")
print("  TOKEN VALIDATION (Earthdata Cloud VNP46A1 asset check)")
print(SEP)
print("  Verifying JWT expiry and Bearer auth on a CMR VNP46A1 .h5 resource.")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.satellite import discover_vnp46a1_asset_url, validate_nasa_token

working_tokens = []
try:
    test_asset = discover_vnp46a1_asset_url(timeout=12)
except Exception as e:
    test_asset = None
    print(f"  {WARN} CMR lookup error: {e}")

for label, tok in tokens.items():
    try:
        t0  = time.time()
        res = validate_nasa_token(tok, asset_url=test_asset, timeout=15)
        ela = round(time.time() - t0, 2)

        if res["valid"]:
            print(f"  {PASS} {label}: ACCEPTED by Earthdata Cloud (HTTP {res['status']}, {ela}s, uid={res.get('uid')}, exp={str(res.get('exp_iso'))[:10]})")
            working_tokens.append((label, tok))
        elif res["status"] in (401, 403):
            print(f"  {WARN} {label}: REJECTED ({res['reason']}, {ela}s)")
        else:
            print(f"  {WARN} {label}: Unexpected status ({res['reason']}, {ela}s)")
    except Exception as e:
        print(f"  {FAIL} {label}: Network error - {e}")

# ── 3. LAADS DAAC granule search ──────────────────────────────────────────────
print(f"\n{SEP}")
print("  VIIRS VNP46A1 DATA SEARCH (LAADS DAAC)")
print(SEP)

test_lat  = 18.52
test_lon  = 73.85
test_date = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")

SEARCH_URL = (
    "https://ladsweb.modaps.eosdis.nasa.gov/api/v2/content/details"
    f"?products=VNP46A1&temporalRange={test_date},{test_date}"
    f"&areaOfInterest=x{test_lon-0.1}y{test_lat-0.1},x{test_lon+0.1}y{test_lat+0.1}"
)
print(f"  Query date : {test_date}")
print(f"  Location   : lat={test_lat}, lon={test_lon} (Pune, India)")

if working_tokens:
    label, tok = working_tokens[0]
    try:
        t0  = time.time()
        r   = requests.get(SEARCH_URL,
                           headers={"Authorization": f"Bearer {tok}"},
                           timeout=15)
        ela = round(time.time() - t0, 2)
        print(f"  HTTP status: {r.status_code} ({ela}s)")
        if r.status_code == 200:
            items = r.json().get("content", [])
            if items:
                name = items[0].get("name", "?")
                print(f"  {PASS} Found {len(items)} granule(s) — First: {name}")
            else:
                print(f"  {WARN} 200 OK but 0 granules for this date/area")
                print(f"       (VNP46A1 has ~2-week data lag — this is normal)")
        else:
            print(f"  {WARN} Non-200 response: {r.text[:200]}")
    except Exception as e:
        print(f"  {FAIL} LAADS request failed: {e}")
else:
    print(f"  {WARN} No valid tokens — checking LAADS server reachability...")
    try:
        r = requests.get("https://ladsweb.modaps.eosdis.nasa.gov/", timeout=8)
        print(f"  {PASS} LAADS DAAC server is reachable (HTTP {r.status_code})")
    except Exception as e:
        print(f"  {FAIL} LAADS DAAC unreachable: {e}")

# ── 4. Simulator fallback test ────────────────────────────────────────────────
print(f"\n{SEP}")
print("  BUILT-IN SIMULATOR (automatic fallback)")
print(SEP)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from app.satellite import simulate_radiance, compute_mismatch, analyse_consumer_satellite
    now = datetime.now(timezone.utc)

    sim = simulate_radiance(18.52, 73.85, now, contracted_load_kw=5.0, is_theft=True)
    print(f"  {PASS} simulate_radiance  -> radiance={sim['radiance']} | "
          f"cloud={sim['cloud_cover_pct']}% | source={sim['data_source']}")

    mm = compute_mismatch(sim["radiance"], actual_kwh=5.0)
    print(f"  {PASS} compute_mismatch   -> mismatch={mm['mismatch_pct']}% | "
          f"status={mm['mismatch_status']} | sat_score={mm['satellite_score']}")

    full = analyse_consumer_satellite(
        18.52, 73.85, now,
        actual_kwh=5.0, contracted_load_kw=5.0, is_theft_sim=True
    )
    print(f"  {PASS} Full pipeline      -> source={full['data_source']} | "
          f"score={full['satellite_score']} | status={full['mismatch_status']}")
    print(f"       Explanation: {full['explanation'][0]}")

except Exception as e:
    print(f"  {FAIL} Simulator error: {e}")

# ── 5. Summary ────────────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  SUMMARY")
print(SEP)
total   = len(tokens)
valid   = len(working_tokens)
expired = total - valid

print(f"  Tokens configured : {total}")
print(f"  Tokens VALID      : {valid}")
print(f"  Tokens EXPIRED    : {expired}")

if total == 0:
    print(f"\n  {WARN} No NASA tokens configured.")
    print(f"       App uses SIMULATOR automatically.")
    print(f"       Get a FREE token: https://urs.earthdata.nasa.gov/")
elif valid == 0:
    print(f"\n  {WARN} All {total} token(s) EXPIRED / INVALID.")
    print(f"       App falls back to SIMULATOR (fully functional for demo).")
    print(f"       To fix: go to https://urs.earthdata.nasa.gov/ and generate a new token.")
    print(f"       Then update NASA_EARTHDATA_TOKEN_1 in your .env file.")
else:
    print(f"\n  {PASS} NASA LIVE DATA is ACTIVE via: {working_tokens[0][0]}")
    print(f"       Real VIIRS nighttime radiance data will be used.")

print(SEP)
