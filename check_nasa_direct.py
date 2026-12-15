"""Test NASA tokens directly against LAADS DAAC (the actual data endpoint)."""
import os, requests
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
load_dotenv()

tok1 = os.environ.get("NASA_EARTHDATA_TOKEN_1", "").strip()
tok2 = os.environ.get("NASA_EARTHDATA_TOKEN_2", "").strip()

test_date = (datetime.now(timezone.utc) - timedelta(days=10)).strftime("%Y-%m-%d")
lat, lon  = 18.52, 73.85

LAADS_URL = (
    "https://ladsweb.modaps.eosdis.nasa.gov/api/v2/content/details"
    f"?products=VNP46A1&temporalRange={test_date},{test_date}"
    f"&areaOfInterest=x{lon-0.5}y{lat-0.5},x{lon+0.5}y{lat+0.5}"
)

URS_URL = "https://urs.earthdata.nasa.gov/api/users/tokens"

print(f"Test date  : {test_date}")
print(f"LAADS URL  : {LAADS_URL[:90]}...")
print()

for idx, tok in enumerate([tok1, tok2], 1):
    if not tok:
        continue
    print(f"--- TOKEN {idx} ---")
    # Test 1: URS /tokens endpoint
    r1 = requests.get(URS_URL, headers={"Authorization": f"Bearer {tok}"}, timeout=10)
    print(f"  URS /tokens          : HTTP {r1.status_code}")

    # Test 2: URS profile endpoint
    r2 = requests.get(
        "https://urs.earthdata.nasa.gov/api/users/shreyashchole26",
        headers={"Authorization": f"Bearer {tok}"}, timeout=10
    )
    print(f"  URS /users/profile   : HTTP {r2.status_code}")
    if r2.status_code == 200:
        d = r2.json()
        print(f"    -> uid={d.get('uid')} email={d.get('email_address')}")

    # Test 3: LAADS data endpoint (what actually matters)
    r3 = requests.get(LAADS_URL, headers={"Authorization": f"Bearer {tok}"}, timeout=15)
    print(f"  LAADS VNP46A1 search : HTTP {r3.status_code}")
    if r3.status_code == 200:
        items = r3.json().get("content", [])
        if items:
            print(f"    -> {len(items)} granule(s) found! First: {items[0].get('name','?')}")
            print("    *** NASA API IS WORKING for data retrieval! ***")
        else:
            print(f"    -> 200 OK but 0 granules (data lag normal — try older date)")
    elif r3.status_code == 401:
        print(f"    -> 401 on LAADS too — token may need EarthData app approval")
    else:
        print(f"    -> Response: {r3.text[:150]}")
    print()

# Test 4: Try with no auth (some LAADS endpoints are public)
print("--- NO AUTH (public access test) ---")
r4 = requests.get(LAADS_URL, timeout=15)
print(f"  LAADS no-auth : HTTP {r4.status_code}")
if r4.status_code == 200:
    items = r4.json().get("content", [])
    print(f"  -> {len(items)} granule(s) (public access works!)")
