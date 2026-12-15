import urllib.request, json, sys

BASE = "http://127.0.0.1:8000"

def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=15) as r:
            return json.loads(r.read()), r.status
    except Exception as e:
        return None, str(e)

def post(path):
    try:
        req = urllib.request.Request(BASE + path, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read()), r.status
    except Exception as e:
        return None, str(e)

print("=== API ENDPOINT TESTS ===")
errors = []

# 1. Health
d, s = get("/health")
print(f"[1] GET /health: {s} -> {d}")
if not d: errors.append("/health")

# 2. Dashboard summary
d, s = get("/api/dashboard/summary")
print(f"[2] GET /api/dashboard/summary: {s}")
if d: print(f"    total={d.get('total_consumers')} critical={d.get('critical')} blockchain={d.get('blockchain_status')}")
else: errors.append("/api/dashboard/summary")

# 3. Consumers list
d, s = get("/api/consumers?limit=3")
print(f"[3] GET /api/consumers: {s} -> {len(d) if d else 'ERR'} consumers")
if not d: errors.append("/api/consumers")

first_code = d[0]["consumer_code"] if d else None

# 4. Score a consumer
if first_code:
    d2, s2 = get(f"/api/score/{first_code}")
    print(f"[4] GET /api/score/{first_code[:12]}: {s2}")
    if d2: print(f"    band={d2.get('risk_band')} ensemble={d2.get('ensemble_score')}")
    else: errors.append("/api/score/{code}")

# 5. Priority queue
d, s = get("/api/priority-queue?limit=5")
print(f"[5] GET /api/priority-queue: {s} -> {len(d) if d else 'ERR'} entries")
if not d: errors.append("/api/priority-queue")

# 6. Risk heatmap
d, s = get("/api/risk/heatmap")
print(f"[6] GET /api/risk/heatmap: {s} -> {len(d) if d else 'ERR'} points")
if not d: errors.append("/api/risk/heatmap")

# 7. Tracts list
d, s = get("/api/tracts?limit=3")
print(f"[7] GET /api/tracts: {s} -> {len(d) if isinstance(d, list) else d}")
if not d: errors.append("/api/tracts")

# 8. Satellite scan
d, s = get("/api/satellite/scan")
print(f"[8] GET /api/satellite/scan: {s}")
if d: print(f"    total={d.get('total_consumers')} flagged={d.get('flagged')}")
else: errors.append("/api/satellite/scan")

# 9. Simulate
sim_body = {
    "avg_kwh_7d": 18.5, "avg_kwh_prior_30d": 19.0,
    "pct_drop_recent_vs_baseline": 0.03, "night_current_ratio": 0.18,
    "voltage_current_mismatch": 0.04, "power_factor_avg": 0.94,
    "power_factor_std": 0.02, "load_vs_contracted_ratio": 0.14,
    "transformer_loss_share": 0.04,
}
body = json.dumps(sim_body).encode()
try:
    req = urllib.request.Request(BASE+"/api/simulate", data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.loads(r.read())
        print(f"[9] POST /api/simulate: 200 -> band={d.get('risk_band')} score={d.get('ensemble_score')} sched={d.get('schedule_key')}")
except Exception as e:
    print(f"[9] POST /api/simulate: ERROR {e}")
    errors.append("/api/simulate")

print()
if errors:
    print(f"FAILED endpoints: {errors}")
    sys.exit(1)
else:
    print("All endpoints passed!")
