"""
Lightweight hash-chain "blockchain" for tamper-evident forensic evidence.

Storage: Supabase `chain_blocks` table.
  - Primary key = index (INTEGER)  e.g. 0, 1, 2 ...
  - Each row stores index, timestamp, data (JSON), previous_hash, hash

Public API:
    hash_evidence(evidence) -> str
    add_block(evidence_hash, metadata) -> dict
    get_block(index) -> dict | None
    verify_chain() -> dict
    verify_evidence(block_index, current_evidence) -> dict
    get_full_chain() -> list
    get_recent_blocks(limit) -> list
"""
import hashlib, json, logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger("smartgrid.blockchain")


def _get_db():
    """Get the Supabase client (lazy import to avoid circular deps)."""
    from .database import _get_supabase
    return _get_supabase()


def _hash_block(block: dict) -> str:
    block_copy = {k: v for k, v in block.items() if k != "hash"}
    return hashlib.sha256(json.dumps(block_copy, sort_keys=True).encode()).hexdigest()


def _row_to_block(row: dict) -> dict:
    raw_data = row["data"]
    parsed_data = raw_data if isinstance(raw_data, dict) else json.loads(raw_data)
    return {
        "index":         int(row["index"]),
        "timestamp":     row["timestamp"],
        "data":          parsed_data,
        "previous_hash": row["previous_hash"],
        "hash":          row["hash"],
    }


def _ensure_genesis(db) -> dict:
    """Insert the genesis block if it doesn't exist, then return it."""
    res = db.table("chain_blocks").select("*").eq("index", 0).limit(1).execute()
    if res.data:
        return _row_to_block(res.data[0])
    genesis = {
        "index":         0,
        "timestamp":     datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        "data":          json.dumps({"type": "GENESIS"}),
        "previous_hash": "0" * 64,
    }
    genesis["hash"] = _hash_block({**genesis, "data": {"type": "GENESIS"}})
    db.table("chain_blocks").upsert(genesis, on_conflict="index").execute()
    return _row_to_block(genesis)


def hash_evidence(evidence: dict) -> str:
    """Return a SHA-256 hex digest of the evidence dict."""
    return hashlib.sha256(
        json.dumps(evidence, sort_keys=True, default=str).encode()
    ).hexdigest()


def add_block(evidence_hash: str, metadata: Optional[dict] = None) -> dict:
    """Append a new block to the chain and return it."""
    db = _get_db()
    _ensure_genesis(db)

    # Get the last block
    last_res = db.table("chain_blocks").select("*").order("index", desc=True).limit(1).execute()
    prev     = _row_to_block(last_res.data[0])

    block = {
        "index":         prev["index"] + 1,
        "timestamp":     datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        "data":          {"evidence_hash": evidence_hash, "metadata": metadata or {}},
        "previous_hash": prev["hash"],
    }
    block["hash"] = _hash_block(block)

    # Serialise data to JSON string for storage
    row = {**block, "data": json.dumps(block["data"])}
    db.table("chain_blocks").upsert(row, on_conflict="index").execute()
    logger.info("Block #%d added to chain (hash=%s…)", block["index"], block["hash"][:12])
    return block


def get_block(index: int) -> Optional[dict]:
    """Fetch a single block by index."""
    db  = _get_db()
    res = db.table("chain_blocks").select("*").eq("index", index).limit(1).execute()
    return _row_to_block(res.data[0]) if res.data else None


def verify_chain() -> dict:
    """Walk the entire chain and verify every hash link."""
    db = _get_db()
    _ensure_genesis(db)
    res   = db.table("chain_blocks").select("*").order("index", desc=False).execute()
    chain = [_row_to_block(r) for r in res.data]

    if not chain:
        return {"valid": True, "length": 0}

    for i, block in enumerate(chain):
        if _hash_block(block) != block["hash"]:
            return {"valid": False, "broken_at_index": block["index"], "reason": "hash mismatch"}
        if i > 0 and block["previous_hash"] != chain[i - 1]["hash"]:
            return {"valid": False, "broken_at_index": block["index"], "reason": "broken link"}

    return {"valid": True, "length": len(chain)}


def verify_evidence(block_index: int, current_evidence: dict) -> dict:
    """Re-hash current evidence and compare against the sealed chain block."""
    block = get_block(block_index)
    if block is None:
        return {"verified": False, "reason": "block not found"}

    recomputed = hash_evidence(current_evidence)
    block_data = block["data"]
    if not isinstance(block_data, dict) or "evidence_hash" not in block_data:
        return {"verified": False, "reason": "block data is malformed"}

    sealed = block_data["evidence_hash"]
    if recomputed == sealed:
        return {"verified": True, "block_hash": block["hash"]}
    return {
        "verified":        False,
        "reason":          "HASH MISMATCH - evidence may have been modified",
        "sealed_hash":     sealed,
        "recomputed_hash": recomputed,
    }


def get_full_chain() -> list:
    """Return all blocks ordered by index ascending."""
    db  = _get_db()
    res = db.table("chain_blocks").select("*").order("index", desc=False).execute()
    return [_row_to_block(r) for r in res.data]


def get_recent_blocks(limit: int = 20) -> list:
    """Return the most recent `limit` blocks ordered newest-first."""
    db  = _get_db()
    res = db.table("chain_blocks").select("*").order("index", desc=True).limit(limit).execute()
    return [_row_to_block(r) for r in res.data]
