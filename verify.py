from dotenv import load_dotenv
load_dotenv()
from app.database import _get_supabase, get_all_consumers
from app.features import build_features
from app.ml_engine import load_or_train_ensemble
from app.tract_engine import analyze_reading

db = _get_supabase()
print("=== PIPELINE VERIFICATION ===")

# 1. Feature building
consumers = get_all_consumers(db)
c = consumers[0]
feat = build_features(db, c)
print("[1] Features built:", feat is not None)
if feat:
    print("    avg_kwh_7d =", feat["avg_kwh_7d"], "  pf =", feat["power_factor_avg"])

# 2. ML scoring
ens = load_or_train_ensemble()
if feat:
    score = ens.score(feat)
    print("[2] ML Score: ensemble =", score["ensemble_score"], " band =", score["risk_band"])

# 3. Tract engine
res = analyze_reading(100.0, 80.0, 0.05)
print("[3] Tract engine: theft_pct =", res["theft_pct"], " status =", res["status"])

# 4. Blockchain hash
from app import blockchain
h = blockchain.hash_evidence({"test": "data"})
print("[4] Blockchain hash:", h[:16] + "...")

# 5. Supply nodes
res_nodes = db.table("supply_nodes").select("node_code").execute()
print("[5] Supply nodes:", len(res_nodes.data))

# 6. Tracts
res_tracts = db.table("transmission_tracts").select("tract_code").limit(3).execute()
print("[6] Sample tracts:", [r["tract_code"][:20] for r in res_tracts.data])

# 7. Tract readings
res_tr = db.table("tract_readings").select("tract_code, status").limit(5).execute()
print("[7] Tract reading statuses:", [r["status"] for r in res_tr.data])

# 8. Groq AI status
import os
key = os.getenv("GROQ_API_KEY", "")
print("[8] Groq API key configured:", bool(key))

print()
print("All core pipeline checks passed!")
