# -*- coding: utf-8 -*-
"""
check_pipeline.py — SmartGrid Sentinel full API pipeline test
Tests every major endpoint end-to-end against the running server.
Run AFTER starting: uvicorn app.main:app --reload
"""
import io, sys, time, requests, json

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE    = "http://127.0.0.1:8000"
SEP     = "=" * 62
PASS    = "[OK]   "
FAIL    = "[FAIL] "
WARN    = "[WARN] "
results = []

def ok(msg):
    print(f"  {PASS}{msg}"); results.append(("OK", msg))

def fail(msg):
    print(f"  {FAIL}{msg}"); results.append(("FAIL", msg))

def warn(msg):
    print(f"  {WARN}{msg}"); results.append(("WARN", msg))

def get(path, timeout=20):
    return requests.get(BASE + path, timeout=timeout)

def post(path, body=None, timeout=20):
    return requests.post(BASE + path, json=body or {}, timeout=timeout)

# ── 0. Wait for server ────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  0. SERVER LIVENESS")
print(SEP)
for attempt in range(15):
    try:
        r = get("/health", timeout=4)
        if r.status_code == 200:
            ok(f"/health -> {r.json()}")
            break
    except Exception:
        pass
    time.sleep(1)
    print(f"     waiting... ({attempt+1}/15)")
else:
    fail("Server not responding at http://127.0.0.1:8000 — is it running?")
    print("\nStart with:  uvicorn app.main:app --reload")
    sys.exit(1)

# ── 1. Consumers pipeline ─────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  1. CONSUMERS PIPELINE")
print(SEP)

r = get("/api/consumers")
if r.status_code == 200:
    consumers = r.json()
    ok(f"GET /api/consumers -> {len(consumers)} consumers")
    if consumers:
        sample_code = consumers[0]["consumer_code"]
        ok(f"  Sample consumer: {sample_code} | zone={consumers[0].get('zone','?')}")
    else:
        warn("No consumers in DB — run import_csv_data.py first")
        sample_code = None
else:
    fail(f"GET /api/consumers -> HTTP {r.status_code}: {r.text[:100]}")
    sample_code = None

# ── 2. Meter readings ─────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  2. METER READINGS PIPELINE")
print(SEP)

if sample_code:
    r = get(f"/api/consumers/{sample_code}/readings")
    if r.status_code == 200:
        readings = r.json()
        ok(f"GET /api/consumers/{{code}}/readings -> {len(readings)} readings")
        if readings:
            ok(f"  Latest: ts={readings[-1].get('timestamp','?')[:10]}  kwh={readings[-1].get('kwh','?')}")
    else:
        fail(f"GET /api/.../readings -> HTTP {r.status_code}: {r.text[:100]}")
else:
    warn("Skipping readings test — no consumers available")

# ── 3. ML Scoring pipeline ────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  3. ML RISK SCORING PIPELINE")
print(SEP)

if sample_code:
    r = get(f"/api/score/{sample_code}", timeout=30)
    if r.status_code == 200:
        score = r.json()
        ok(f"GET /api/score/{{code}} -> ensemble={score.get('ensemble_score','?')} band={score.get('risk_band','?')}")
        ok(f"  rf={score.get('rf_score','?')} xgb={score.get('xgb_score','?')} ae={score.get('autoencoder_score','?')}")
        if score.get("explanation"):
            ok(f"  Explanation: {str(score['explanation'])[:80]}")
    else:
        fail(f"GET /api/score/{{code}} -> HTTP {r.status_code}: {r.text[:150]}")
else:
    warn("Skipping ML scoring test — no consumers available")

# ── 4. Risk heatmap ───────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  4. RISK HEATMAP PIPELINE")
print(SEP)

r = get("/api/risk/heatmap")
if r.status_code == 200:
    heatmap = r.json()
    ok(f"GET /api/risk/heatmap -> {len(heatmap)} entries")
    if heatmap:
        h = heatmap[0]
        ok(f"  Sample: code={str(h.get('consumer_code','?'))[:12]} score={h.get('risk_score', h.get('ensemble_score','?'))} band={h.get('risk_band','?')}")
else:
    fail(f"GET /api/risk/heatmap -> HTTP {r.status_code}: {r.text[:100]}")

# ── 5. Priority queue ─────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  5. PRIORITY QUEUE PIPELINE")
print(SEP)

r = get("/api/priority-queue")
if r.status_code == 200:
    pq = r.json()
    ok(f"GET /api/priority-queue -> {len(pq)} entries")
    if pq:
        top = pq[0]
        ok(f"  Top priority: {str(top.get('consumer_code','?'))[:12]} score={top.get('risk_score', top.get('ensemble_score','?'))} band={top.get('risk_band','?')}")
else:
    fail(f"GET /api/priority-queue -> HTTP {r.status_code}: {r.text[:100]}")

# ── 6. Evidence / Blockchain pipeline ─────────────────────────────────────────
print(f"\n{SEP}")
print("  6. BLOCKCHAIN EVIDENCE PIPELINE")
print(SEP)

# Use the top Critical consumer from the priority queue (score >= 60 required)
evidence_code = None
try:
    pq_r = get("/api/priority-queue")
    if pq_r.status_code == 200:
        pq_items = pq_r.json()
        # Find first Critical or High Risk consumer
        for item in pq_items:
            if item.get("risk_band") in ("Critical", "High Risk"):
                evidence_code = item.get("consumer_code")
                break
except Exception:
    pass

if not evidence_code:
    evidence_code = sample_code  # fallback

if evidence_code:
    r = post(f"/api/evidence/{evidence_code}")
    if r.status_code == 200:
        ev = r.json()
        case_id   = ev.get("case_id", "")
        block_idx = ev.get("block_index", -1)
        ok(f"POST /api/evidence/{{code}} -> case_id={case_id[:20]}... block={block_idx}")

        # Verify the sealed evidence
        if case_id:
            r2 = get(f"/api/evidence/verify/{case_id}", timeout=15)
            if r2.status_code == 200:
                vr = r2.json()
                ok(f"GET /api/evidence/verify/{{id}} -> verified={vr.get('verified','?')} hash={str(vr.get('block_hash','?'))[:16]}...")
            else:
                fail(f"GET /api/evidence/verify -> HTTP {r2.status_code}: {r2.text[:100]}")
    elif r.status_code == 400 and "score" in r.text.lower():
        warn(f"POST /api/evidence/{{code}} -> score below threshold for selected consumer (need Critical/High Risk)")
    else:
        fail(f"POST /api/evidence/{{code}} -> HTTP {r.status_code}: {r.text[:150]}")
else:
    warn("Skipping blockchain test — no consumers available")

# ── 7. Dashboard summary ──────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  7. DASHBOARD SUMMARY PIPELINE")
print(SEP)

r = get("/api/dashboard/summary")
if r.status_code == 200:
    ds = r.json()
    ok(f"GET /api/dashboard/summary -> {list(ds.keys())}")
    ok(f"  total_consumers={ds.get('total_consumers','?')}")
    ok(f"  critical={ds.get('critical', ds.get('critical_count','?'))} high_risk={ds.get('high_risk', ds.get('high_risk_count','?'))}")
    ok(f"  open_cases={ds.get('open_cases', ds.get('total_cases','?'))}")
else:
    fail(f"GET /api/dashboard/summary -> HTTP {r.status_code}: {r.text[:100]}")

# ── 8. Satellite pipeline ─────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  8. SATELLITE ANALYSIS PIPELINE")
print(SEP)

if sample_code:
    r = get(f"/api/satellite/{sample_code}", timeout=30)
    if r.status_code == 200:
        sat = r.json()
        ok(f"GET /api/satellite/{{code}} -> source={sat.get('data_source','?')} score={sat.get('satellite_score','?')}")
        ok(f"  radiance={sat.get('radiance','?')} mismatch={sat.get('mismatch_pct','?')}% status={sat.get('mismatch_status','?')}")
    elif r.status_code == 404:
        warn(f"GET /api/satellite/{{code}} -> 404 (endpoint may not exist yet)")
    else:
        fail(f"GET /api/satellite/{{code}} -> HTTP {r.status_code}: {r.text[:150]}")
else:
    warn("Skipping satellite test — no consumers available")

# ── 9. Theft Simulation pipeline ─────────────────────────────────────────────
print(f"\n{SEP}")
print("  9. THEFT SIMULATION PIPELINE (POST /api/simulate)")
print(SEP)

# POST /api/simulate accepts a raw 9-feature dict — stateless, no DB
sim_payload = {
    "avg_kwh_7d": 12.5,
    "avg_kwh_prior_30d": 80.0,
    "pct_drop_recent_vs_baseline": 0.78,
    "night_current_ratio": 0.62,
    "voltage_current_mismatch": 0.45,
    "power_factor_avg": 0.68,
    "power_factor_std": 0.14,
    "load_vs_contracted_ratio": 0.18,
    "transformer_loss_share": 0.22
}
r = post("/api/simulate", body=sim_payload, timeout=15)
if r.status_code == 200:
    sim = r.json()
    ok(f"POST /api/simulate -> ensemble={sim.get('ensemble_score','?')} band={sim.get('risk_band','?')}")
    ok(f"  rf={sim.get('rf_score','?')} xgb={sim.get('xgb_score','?')} ae={sim.get('autoencoder_score','?')}")
    if sim.get('explanation'):
        ok(f"  Explanation count: {len(sim['explanation'])} bullet(s)")
elif r.status_code == 404:
    fail("POST /api/simulate -> 404 — endpoint missing")
else:
    fail(f"POST /api/simulate -> HTTP {r.status_code}: {r.text[:150]}")

# ── 10. Blockchain chain integrity ────────────────────────────────────────────
print(f"\n{SEP}")
print("  10. BLOCKCHAIN CHAIN INTEGRITY")
print(SEP)

# /health already returns blockchain_valid; also check full chain via /api/blockchain/chain
h = get("/health", timeout=10)
if h.status_code == 200:
    hd = h.json()
    bc_valid  = hd.get("blockchain_valid", False)
    bc_length = hd.get("blockchain_length", 0)
    if bc_valid:
        ok(f"/health blockchain_valid=True  blockchain_length={bc_length}")
    else:
        fail(f"/health reports blockchain_valid=False — chain may be broken")
else:
    fail(f"/health -> HTTP {h.status_code}")

# Also verify chain blocks exist via /api/blockchain/blocks
r = get("/api/blockchain/blocks", timeout=15)
if r.status_code == 200:
    blocks = r.json()
    ok(f"GET /api/blockchain/blocks -> {len(blocks)} block(s) returned")
    if blocks:
        b = blocks[0]
        ok(f"  Latest block #{b.get('index','?')}  hash={str(b.get('hash','?'))[:20]}...")
elif r.status_code == 404:
    warn("GET /api/blockchain/blocks -> 404")
else:
    fail(f"GET /api/blockchain/blocks -> HTTP {r.status_code}: {r.text[:100]}")

# ── 11. Tracts & Supply Nodes pipeline ────────────────────────────────────────
print(f"\n{SEP}")
print("  11. TRACT BALANCE & SUPPLY NODES PIPELINE")
print(SEP)

r = get("/api/supply-nodes")
if r.status_code == 200:
    ok(f"GET /api/supply-nodes -> {len(r.json())} substation(s)")
else:
    fail(f"GET /api/supply-nodes -> HTTP {r.status_code}")

r = get("/api/tracts/alerts")
if r.status_code == 200:
    ok(f"GET /api/tracts/alerts -> {len(r.json())} flagged tract(s)")
else:
    fail(f"GET /api/tracts/alerts -> HTTP {r.status_code}")

# ── 12. Transformer Cluster Rings pipeline ────────────────────────────────────
print(f"\n{SEP}")
print("  12. TRANSFORMER RING DETECTION PIPELINE")
print(SEP)

r = get("/api/transformers/clusters")
if r.status_code == 200:
    cls_data = r.json()
    cls_list = cls_data.get("clusters", cls_data) if isinstance(cls_data, dict) else cls_data
    rings = sum(1 for x in cls_list if x.get("ring_status") == "RING DETECTED")
    ok(f"GET /api/transformers/clusters -> {len(cls_list)} transformer(s), RING_DETECTED={rings}")
else:
    fail(f"GET /api/transformers/clusters -> HTTP {r.status_code}")

# ── 13. Directory, Monthly Monitoring & Terms pipeline ────────────────────────
print(f"\n{SEP}")
print("  13. DIRECTORY, MONTHLY & DETECTION TERMS PIPELINE")
print(SEP)

r = get("/api/consumers/directory?limit=25", timeout=30)
if r.status_code == 200:
    d_dir = r.json()
    top_thief = d_dir.get("summary", {}).get("highest_theft_consumer") or {}
    ok(f"GET /api/consumers/directory -> total={d_dir.get('summary',{}).get('total_consumers','?')} top={top_thief.get('name','?')}")
else:
    fail(f"GET /api/consumers/directory -> HTTP {r.status_code}")

r = get("/api/day-night/summary?limit=5", timeout=30)
if r.status_code == 200:
    dn = r.json()
    ok(f"GET /api/day-night/summary -> day={dn.get('day_thief_count','?')} night={dn.get('night_thief_count','?')} 24x7={dn.get('continuous_thief_count','?')}")
else:
    fail(f"GET /api/day-night/summary -> HTTP {r.status_code}")

r = get("/api/monitoring/monthly", timeout=30)
if r.status_code == 200:
    m_sum = r.json().get("summary", {})
    ok(f"GET /api/monitoring/monthly -> {m_sum.get('total_months','?')} months, {m_sum.get('total_readings','?')} readings")
else:
    fail(f"GET /api/monitoring/monthly -> HTTP {r.status_code}")

r = get("/api/detection-terms")
if r.status_code == 200:
    ok(f"GET /api/detection-terms -> {len(r.json().get('notice_legal_terms', []))} notice clauses")
else:
    fail(f"GET /api/detection-terms -> HTTP {r.status_code}")

r_pdf = get("/api/terms/pdf")
if r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF-1.4"):
    ok(f"GET /api/terms/pdf -> {len(r_pdf.content)} bytes")
else:
    fail(f"GET /api/terms/pdf -> HTTP {r_pdf.status_code}")

r_doc = get("/api/terms/docx")
if r_doc.status_code == 200 and r_doc.content.startswith(b"PK"):
    ok(f"GET /api/terms/docx -> {len(r_doc.content)} bytes")
else:
    fail(f"GET /api/terms/docx -> HTTP {r_doc.status_code}")

# ── 14. Groq AI Copilot Status ────────────────────────────────────────────────
print(f"\n{SEP}")
print("  14. GROQ AI INVESTIGATOR PIPELINE")
print(SEP)

r = get("/api/ai/status")
if r.status_code == 200 and r.json().get("configured"):
    ok(f"GET /api/ai/status -> model={r.json().get('model')} configured=True")
else:
    fail(f"GET /api/ai/status -> HTTP {r.status_code}: {r.text[:100]}")

# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  PIPELINE TEST SUMMARY")
print(SEP)
total    = len(results)
ok_count = sum(1 for s, _ in results if s == "OK")
wn_count = sum(1 for s, _ in results if s == "WARN")
fl_count = sum(1 for s, _ in results if s == "FAIL")
print(f"  Total checks : {total}")
print(f"  Passed       : {ok_count}")
print(f"  Warnings     : {wn_count}")
print(f"  Failed       : {fl_count}")
print()
if fl_count == 0:
    print("  ALL PIPELINES WORKING CORRECTLY!")
else:
    print("  FAILURES:")
    for s, m in results:
        if s == "FAIL":
            print(f"    {FAIL}{m}")
print(SEP)
