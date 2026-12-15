# -*- coding: utf-8 -*-
"""
SmartGrid Sentinel - API Connectivity Checker
Run: .venv\Scripts\python check_connections.py
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from dotenv import load_dotenv
load_dotenv()

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

PASS = "[PASS]"
FAIL = "[FAIL]"
WARN = "[WARN]"

print("")
print("=" * 52)
print("  SmartGrid Sentinel -- API Connectivity Check")
print("=" * 52)

all_ok = True

# ─── 1. Supabase ─────────────────────────────────────────
print("\n[1/3] Supabase (PostgreSQL database)")
supabase_url = os.getenv("SUPABASE_URL", "")
supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

if not supabase_url or "your-project-ref" in supabase_url:
    print(f"      {FAIL} SUPABASE_URL not set or still placeholder")
    all_ok = False
elif not supabase_key or "your-service-role" in supabase_key:
    print(f"      {FAIL} SUPABASE_SERVICE_ROLE_KEY not set or still placeholder")
    all_ok = False
else:
    try:
        from supabase import create_client
        sb = create_client(supabase_url, supabase_key)

        # Check tables exist
        tables = [
            "consumers", "meter_readings", "transformer_loads", "risk_scores",
            "evidence_records", "satellite_observations", "supply_nodes",
            "transmission_tracts", "tract_readings", "chain_blocks"
        ]
        missing = []
        for tbl in tables:
            try:
                sb.table(tbl).select("*").limit(0).execute()
            except Exception:
                missing.append(tbl)

        # Count consumers
        res = sb.table("consumers").select("consumer_code").execute()
        count = len(res.data)

        print(f"      {PASS} Connected -> {supabase_url}")
        print(f"             consumers rows : {count}")

        # Check publishable/anon key if configured in .env
        pub_key = os.getenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", "").strip()
        if pub_key:
            import httpx as _httpx_sb
            pr = _httpx_sb.get(
                f"{supabase_url}/rest/v1/consumers?select=consumer_code&limit=1",
                headers={"apikey": pub_key, "Authorization": f"Bearer {pub_key}"},
                timeout=10,
            )
            if pr.status_code == 200:
                print(f"             publishable key: OK (HTTP 200)")
            else:
                print(f"      {WARN} publishable key: HTTP {pr.status_code}")

        if missing:
            print(f"      {WARN} Missing tables  : {', '.join(missing)}")
            print(f"             -> Run supabase_migration.sql in Supabase SQL Editor")
            all_ok = False
        else:
            print(f"             all 10 tables  : OK")

    except Exception as e:
        print(f"      {FAIL} {e}")
        all_ok = False

# ─── 2. Groq AI ──────────────────────────────────────────
print("\n[2/3] Groq AI (Case Report + Chat Assistant)")
groq_key   = os.getenv("GROQ_API_KEY", "")
groq_model = os.getenv("GROQ_MODEL", "groq/compound")

if not groq_key:
    print(f"      {WARN} GROQ_API_KEY not set")
    print(f"             AI reports disabled. Get free key: https://console.groq.com/keys")
else:
    try:
        import httpx
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {groq_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": groq_model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 5
            },
            timeout=15,
        )
        if resp.status_code == 200:
            print(f"      {PASS} Connected -> model: {groq_model}")
        elif resp.status_code == 401:
            print(f"      {FAIL} Invalid API key (401 Unauthorized)")
            print(f"             Get new key: https://console.groq.com/keys")
            all_ok = False
        elif resp.status_code == 404:
            print(f"      {FAIL} Model not found: {groq_model}")
            print(f"             Update GROQ_MODEL in .env to a live model (e.g. qwen/qwen3.8-27b or openai/gpt-oss-20b)")
            all_ok = False
        else:
            print(f"      {WARN} Status {resp.status_code}: {resp.text[:100]}")
    except Exception as e:
        print(f"      {FAIL} {e}")
        all_ok = False

# ─── 3. NASA EarthData ───────────────────────────────────
print("\n[3/3] NASA EarthData (Satellite imagery -- optional)")

# Collect all configured tokens
nasa_tokens = {}
primary = os.getenv("NASA_EARTHDATA_TOKEN", "").strip()
if primary:
    nasa_tokens["NASA_EARTHDATA_TOKEN"] = primary
for i in range(1, 10):
    t = os.getenv(f"NASA_EARTHDATA_TOKEN_{i}", "").strip()
    if t:
        nasa_tokens[f"NASA_EARTHDATA_TOKEN_{i}"] = t
    else:
        break

if not nasa_tokens:
    print(f"      {WARN} No tokens configured -- using built-in simulator (fine for demo)")
else:
    from app.satellite import discover_vnp46a1_asset_url, validate_nasa_token
    any_valid = False
    try:
        asset_url = discover_vnp46a1_asset_url(timeout=12)
    except Exception as e:
        asset_url = None
        print(f"      {WARN} Could not query NASA CMR for test granule: {e}")

    for name, tok in nasa_tokens.items():
        try:
            res = validate_nasa_token(tok, asset_url=asset_url, timeout=15)
            uid_info = f"user: {res['uid']}" if res.get("uid") else "valid JWT"
            exp_info = f", exp: {str(res['exp_iso'])[:10]}" if res.get("exp_iso") else ""
            if res["valid"]:
                print(f"      {PASS} {name} -> valid ({uid_info}{exp_info})")
                any_valid = True
            elif res["status"] in (401, 403):
                print(f"      {FAIL} {name} -> {res['reason']}")
                all_ok = False
            else:
                print(f"      {WARN} {name} -> {res['reason']}")
        except Exception as e:
            print(f"      {WARN} {name} -> could not reach NASA: {e}")

    if not any_valid:
        print(f"             App still works using built-in satellite simulator")

# ─── Summary ─────────────────────────────────────────────
print("")
print("=" * 52)
if all_ok:
    print("  ALL SERVICES OK -- ready to run!")
    print("  Start server: uvicorn app.main:app --reload")
else:
    print("  Some services need attention (see above).")
print("=" * 52)
print("")
