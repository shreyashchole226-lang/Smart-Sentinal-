"""
SmartGrid Sentinel — Groq AI Integration
=========================================
Provides two features powered by Groq LLM:

1. generate_case_report(context)
   Writes a formal, FIR-ready investigation report given consumer data,
   risk scores, and allegation charges as context.

2. chat_with_assistant(messages, context)
   Answers investigator questions about consumers, patterns, or
   next steps. Maintains session context.

Configuration:
    Set GROQ_API_KEY and GROQ_MODEL in .env (or as environment variables).
    Get a FREE key at: https://console.groq.com/keys
    Default model: groq/compound.

Design:
    - All calls go through the FastAPI backend so the key never reaches
      the browser.
    - Falls back to a graceful "API key not configured" message if the
      key is missing, so the rest of the app keeps working.
    - Uses Groq's OpenAI-compatible REST endpoint via httpx (async).
"""

import os
import json
import asyncio
import logging
from typing import List, Dict, Any, Optional

import httpx

logger = logging.getLogger(__name__)

GROQ_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "groq/compound"
# Keys are read inside _call_groq() so runtime env-var changes are always picked up.

# ─── System prompt for investigation assistant ────────────────────────────────

SYSTEM_PROMPT = """You are SmartGrid Sentinel AI — an expert electricity theft investigation assistant
embedded inside an AI-powered smart grid monitoring platform.

Your knowledge covers:
- Electricity theft patterns: meter bypass, shunt resistor insertion, CT clamp tampering,
  direct transformer tapping, remote reverse meter manipulation, and illegal hook-ups.
- Technical interpretation: power factor anomalies, voltage-current mismatches,
  night-time consumption spikes, transformer energy balance discrepancies.
- Legal/procedural context: field inspection planning, FIR filing, evidence chain of custody,
  consumer hearing procedures under the Electricity Act 2003 (India).
- Data from the SmartGrid Sentinel system: ML ensemble scores (Random Forest 35%,
  Gradient Boosting 35%, Autoencoder 30%), satellite VIIRS radiance, tract energy balance.

When answering:
- Be precise and professional. Use technical terms correctly.
- Cite the actual numbers from the context provided.
- Give actionable, step-by-step guidance when asked for next steps.
- If a consumer's score is below 40, reassure that no action is needed yet.
- If Critical (score ≥ 75), recommend immediate field inspection + evidence sealing.
- Keep responses concise but thorough — bullet points for lists, paragraphs for explanations.
- Never fabricate data not given in the context.
"""

# ─── Report prompt template ──────────────────────────────────────────────────

REPORT_PROMPT_TEMPLATE = """You are writing a formal electricity theft investigation report for SmartGrid Sentinel.

Given the following data, produce a complete, professional investigation report in Markdown format.
The report must be suitable for submission to an electricity distribution company (DISCOM) or for
initiating a First Information Report (FIR) under the Electricity Act 2003.

---
CONSUMER / SIMULATION DATA:
{context_json}
---

The report must contain these sections:
1. **Report Header** — Case reference, date, generated-by (SmartGrid Sentinel AI v1.0)
2. **Subject Consumer Summary** — Consumer code/zone, contract details, period under review
3. **Executive Summary** — 2–3 sentence verdict with risk score and risk band
4. **Detailed Findings** — For each suspicious parameter, explain: observed value, normal range,
   deviation magnitude, and why this constitutes a theft indicator. Use sub-headings per parameter.
5. **Technical Analysis** — Explain the AI ensemble methodology and what the score means.
   Note which models flagged it and their individual scores.
6. **Allegation Grounds** — A numbered list of formal allegations/charges, each with supporting
   meter evidence values. Frame in legal language suitable for a regulatory proceeding.
7. **Recommended Action** — Specific next steps: field inspection plan, evidence sealing,
   consumer notice, estimated revenue loss per month based on the consumption drop.
8. **Disclaimer** — Standard note that AI-generated findings require field verification.

Format rules:
- Use Markdown with clear headings (## for sections, ### for sub-sections)
- Use **bold** for key values and findings
- Use tables where data comparisons are shown
- Be formal and precise. No conversational language.
- Total length: 600–900 words.
"""

# ─── Core Groq API caller ────────────────────────────────────────────────────

async def _call_groq(
    messages: List[Dict],
    temperature: float = 0.3,
    max_tokens: int = 2048,
) -> str:
    """
    Low-level Groq API call via httpx (async).
    Uses Groq's OpenAI-compatible /chat/completions endpoint.
    Returns the model's text response.
    Raises ValueError if the API key is not set.
    Raises httpx.HTTPStatusError on API errors.
    """
    groq_api_key = os.getenv("GROQ_API_KEY", "")
    groq_model   = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)

    if not groq_api_key:
        raise ValueError(
            "GROQ_API_KEY is not set. Add it to your .env file:\n"
            "  GROQ_API_KEY=your-key-here\n"
            "Get a free key at: https://console.groq.com/keys"
        )

    headers = {
        "Authorization": f"Bearer {groq_api_key}",
        "Content-Type": "application/json",
    }

    candidate_models = [groq_model]
    for fallback in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    resp = None
    async with httpx.AsyncClient(timeout=60.0) as client:
        for model_name in candidate_models:
            body: Dict[str, Any] = {
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "top_p": 0.9,
            }
            for attempt in range(2):
                resp = await client.post(GROQ_BASE_URL, headers=headers, json=body)
                if resp.status_code != 429:
                    break
                wait_s = min(float(resp.headers.get("retry-after", "2") or 2), 5.0)
                logger.warning("Groq 429 rate-limit on %s (attempt %d), retrying in %.1fs", model_name, attempt + 1, wait_s)
                await asyncio.sleep(wait_s)
            if resp.status_code not in (404, 429) and resp.status_code < 500:
                break
        assert resp is not None
        resp.raise_for_status()

    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        logger.error("Unexpected Groq response structure: %s", data)
        raise ValueError(f"Could not parse Groq response: {exc}") from exc


# ─── Feature 1: Case Report Generator ───────────────────────────────────────

async def generate_case_report(context: Dict[str, Any]) -> str:
    """
    Generate a formal investigation report from consumer/simulation context.
    context can contain: consumer_code, zone, risk_score, risk_band,
    features, explanation, rf_score, xgb_score, autoencoder_score, charges, etc.
    """
    context_json = json.dumps(context, indent=2, default=str)
    prompt = REPORT_PROMPT_TEMPLATE.format(context_json=context_json)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": prompt},
    ]
    return await _call_groq(messages, temperature=0.25, max_tokens=2048)


# ─── ai_status helper (for /api/ai/status endpoint) ─────────────────────────
# (No module-level key; status is always read live from env)

# ─── Feature 2: Investigation Chat Assistant ─────────────────────────────────

async def chat_with_assistant(
    messages: List[Dict[str, str]],
    context: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Multi-turn chat with the investigation assistant.
    messages: list of {"role": "user"|"assistant", "text": "..."}
    context: optional dict of current page data (consumer score, features, etc.)
    """
    # Build Groq messages list (OpenAI format)
    groq_messages: List[Dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    # Inject context as a system-level note if provided
    if context:
        context_str = json.dumps(context, indent=2, default=str)
        context_msg = (
            f"[CURRENT PAGE DATA — use this when answering questions]\n"
            f"```json\n{context_str}\n```\n"
            "Use this data when answering questions about this consumer or simulation."
        )
        groq_messages.append({"role": "user",      "content": context_msg})
        groq_messages.append({"role": "assistant",  "content": "Context received. I'm ready to help you investigate this case."})

    # Add the actual conversation messages
    for msg in messages:
        role = "assistant" if msg["role"] == "assistant" else "user"
        groq_messages.append({"role": role, "content": msg["text"]})

    return await _call_groq(groq_messages, temperature=0.4, max_tokens=1024)


# ─── Feature 3: AI Notice Section & Reason Classifier ────────────────────────

async def recommend_notice_classification(
    profile: Dict[str, Any],
    fallback: Dict[str, Any],
) -> Dict[str, Any]:
    """Use Groq AI + ML telemetry to recommend the legal section, notice reason, and field note."""
    import re as _re

    model_used = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    clause_catalog = {
        "sec135": "Section 135 — Theft of Electricity (Electricity Act 2003)",
        "sec126": "Section 126 — Unauthorized Use / Excess Load Assessment",
        "audit":  "Compliance & Meter Verification Notice (Non-Theft / Audit)",
    }

    snapshot = {
        "consumer_code": profile.get("consumer_code"),
        "name": profile.get("name"),
        "zone": profile.get("zone"),
        "supplied_kwh": profile.get("supplied_kwh"),
        "consumed_kwh": profile.get("consumed_kwh"),
        "theft_kwh": profile.get("theft_kwh"),
        "theft_pct": profile.get("theft_pct"),
        "tract_status": profile.get("tract_status"),
        "risk_score": profile.get("risk_score"),
        "risk_band": profile.get("risk_band"),
        "satellite_status": profile.get("satellite_status"),
        "satellite_mismatch_pct": profile.get("satellite_mismatch_pct"),
        "contracted_load_kw": profile.get("contracted_load_kw"),
        "reasons": profile.get("reasons", []),
        "ml_baseline_recommendation": fallback.get("clause_key"),
    }

    prompt = (
        "You are an electricity utility vigilance legal classifier.\n"
        "Analyze this consumer telemetry JSON and return ONLY a single valid JSON object (no markdown outside JSON) choosing:\n"
        '1. "clause_key": one of "sec135" (meter tampering, bypass tap, critical/high risk, or heavy feeder theft), '
        '"sec126" (moderate/suspicious excess load or billing irregularity without severe tampering), '
        'or "audit" (normal/compliant consumer).\n'
        '2. "reason": 2 to 3 crisp bullet lines starting with "• " citing the exact kWh, %, or ML figures.\n'
        '3. "officer_note": 1 concise actionable field inspection instruction.\n'
        '4. "rationale": 1 concise sentence explaining why you selected that statutory section & reason.\n\n'
        f"TELEMETRY:\n{json.dumps(snapshot, indent=2)}"
    )

    try:
        raw = await _call_groq(
            [
                {"role": "system", "content": "Return strict valid JSON with keys: clause_key, reason, officer_note, rationale."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.15,
            max_tokens=450,
        )
        cleaned = _re.sub(r"```(?:json)?|```", "", raw).strip()
        m = _re.search(r"\{.*\}", cleaned, flags=_re.S)
        parsed = json.loads(m.group(0) if m else cleaned)
        def _to_clean_str(val: Any) -> str:
            if isinstance(val, list):
                return "\n".join(str(x).strip() for x in val if str(x).strip())
            if isinstance(val, dict):
                return "; ".join(f"{k}: {v}" for k, v in val.items())
            return str(val or "").strip()

        ckey = _to_clean_str(parsed.get("clause_key")).lower()
        if ckey not in clause_catalog:
            ckey = fallback["clause_key"]
        reason_txt = _to_clean_str(parsed.get("reason")) or fallback["recommended_reason"]
        note_txt = _to_clean_str(parsed.get("officer_note")) or fallback["recommended_note"]
        rationale_txt = _to_clean_str(parsed.get("rationale")) or fallback["rationale"]
        return {
            **fallback,
            "clause_key": ckey,
            "clause_full": clause_catalog[ckey],
            "recommended_reason": reason_txt,
            "recommended_note": note_txt,
            "rationale": rationale_txt,
            "source": f"Groq AI ({model_used})",
        }
    except Exception as exc:
        logger.warning("Groq notice recommendation fell back to ML classifier: %s", exc)
        return {**fallback, "source": "ML Auto-Classifier"}

