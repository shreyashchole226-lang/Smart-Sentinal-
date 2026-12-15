from dotenv import load_dotenv
load_dotenv()
from app.database import _get_supabase, get_all_consumers, get_all_latest_risk_scores, RiskScore, add_risk_score
from app.features import build_features
from app.ml_engine import load_or_train_ensemble
from datetime import datetime, timezone

db = _get_supabase()
consumers = get_all_consumers(db)
existing = get_all_latest_risk_scores(db)
ensemble = load_or_train_ensemble()
print(f'Found {len(consumers)} consumers, {len(existing)} already scored.')

scored, skipped = 0, 0
for c in consumers:
    if c.consumer_code in existing:
        skipped += 1
        continue
    features = build_features(db, c)
    if not features:
        skipped += 1
        continue
    result = ensemble.score(features)
    add_risk_score(db, RiskScore(
        consumer_code=c.consumer_code,
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        rf_score=result['rf_score'], xgb_score=result['xgb_score'],
        autoencoder_score=result['autoencoder_score'],
        ensemble_score=result['ensemble_score'],
        risk_band=result['risk_band'],
        explanation='; '.join(result['explanation']),
    ))
    scored += 1
    print(f"  {c.consumer_code}: {result['risk_band']} score={result['ensemble_score']:.1f}")
print(f'Done: scored={scored}, skipped={skipped}')
