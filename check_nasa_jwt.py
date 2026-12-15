import base64, json, os
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime, timezone

for i in range(1, 3):
    tok = os.environ.get(f'NASA_EARTHDATA_TOKEN_{i}', '').strip()
    if not tok:
        continue
    try:
        parts = tok.split('.')
        payload = parts[1]
        payload += '=' * (4 - len(payload) % 4)
        data = json.loads(base64.b64decode(payload))
        exp    = data.get('exp', 0)
        iat    = data.get('iat', 0)
        uid    = data.get('uid', '?')
        exp_dt = datetime.fromtimestamp(exp, tz=timezone.utc)
        iat_dt = datetime.fromtimestamp(iat, tz=timezone.utc)
        now    = datetime.now(timezone.utc)
        status = "EXPIRED" if now > exp_dt else "VALID"
        print(f"TOKEN_{i}:")
        print(f"  uid     : {uid}")
        print(f"  issued  : {iat_dt.strftime('%Y-%m-%d %H:%M UTC')}")
        print(f"  expires : {exp_dt.strftime('%Y-%m-%d %H:%M UTC')}")
        print(f"  now     : {now.strftime('%Y-%m-%d %H:%M UTC')}")
        print(f"  status  : {status}")
        print()
    except Exception as e:
        print(f"TOKEN_{i}: decode error - {e}")
