"""
Database layer for SmartGrid Sentinel - Supabase backend.

Configuration:
    Set the following in .env:
        SUPABASE_URL              = https://<project-ref>.supabase.co
        SUPABASE_SERVICE_ROLE_KEY = <service-role-key>

Tables (must be created via supabase_migration.sql in the Supabase SQL Editor):
    consumers, meter_readings, transformer_loads, risk_scores,
    evidence_records, satellite_observations, supply_nodes,
    transmission_tracts, tract_readings, chain_blocks
"""
import os, re, time, logging, threading
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Any
from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger("smartgrid.db")
_thread_local = threading.local()


class _ResilientQuery:
    """Thin query proxy that retries transient Supabase PostgREST PGRST303 / HTTP/2 drops."""

    def __init__(self, table_name: str, builder, replay_factory, ops=None):
        self._table_name = table_name
        self._builder = builder
        self._replay_factory = replay_factory
        self._ops = list(ops) if ops else []

    def __getattr__(self, name: str):
        attr = getattr(self._builder, name)
        if not callable(attr):
            return attr

        def _chained(*args, **kwargs):
            next_builder = attr(*args, **kwargs)
            return _ResilientQuery(
                self._table_name,
                next_builder,
                self._replay_factory,
                [*self._ops, (name, args, kwargs)],
            )

        return _chained

    def execute(self):
        for attempt in range(3):
            try:
                return self._builder.execute()
            except Exception as exc:
                msg = str(exc)
                transient = (
                    "PGRST303" in msg
                    or "JWT issued at future" in msg
                    or type(exc).__name__ in ("RemoteProtocolError", "ReadError", "WriteError")
                    or "ConnectionTerminated" in msg
                )
                if not transient or attempt == 2:
                    raise
                logger.warning("Transient Supabase error on %s (%s); retrying (%d/2)...", self._table_name, msg[:80], attempt + 1)
                time.sleep(0.35 * (attempt + 1))
                fresh = self._replay_factory()
                rebuilt = fresh.table(self._table_name)
                for op_name, op_args, op_kwargs in self._ops:
                    rebuilt = getattr(rebuilt, op_name)(*op_args, **op_kwargs)
                self._builder = rebuilt


class _ResilientClient:
    """Delegates table operations to _ResilientQuery while forwarding client attributes."""

    def __init__(self, raw_client, factory):
        self._raw = raw_client
        self._factory = factory

    def table(self, name: str):
        return _ResilientQuery(name, self._raw.table(name), self._factory)

    def __getattr__(self, name: str):
        return getattr(self._raw, name)


def _create_raw_supabase():
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    if not url or not key:
        raise RuntimeError(
            "Supabase credentials not configured.\n"
            "Steps to fix:\n"
            "  1. Sign up free at https://supabase.com\n"
            "  2. Create a new project\n"
            "  3. Go to Project Settings → API\n"
            "  4. Add to .env:\n"
            "       SUPABASE_URL=https://<project-ref>.supabase.co\n"
            "       SUPABASE_SERVICE_ROLE_KEY=<your-service-role-key>\n"
            "  5. Run supabase_migration.sql in the Supabase SQL Editor\n"
            "  6. Restart the server."
        )

    from supabase import create_client
    return create_client(url, key)


def _reset_and_create_raw():
    _thread_local.client = None
    raw = _create_raw_supabase()
    _thread_local.client = _ResilientClient(raw, _reset_and_create_raw)
    return raw


def _get_supabase():
    """Thread-local Supabase client wrapped with retry resilience for transient gateway errors."""
    client = getattr(_thread_local, "client", None)
    if client is not None:
        return client

    raw = _create_raw_supabase()
    client = _ResilientClient(raw, _reset_and_create_raw)
    _thread_local.client = client
    logger.info("Supabase client created for thread %s: %s", threading.current_thread().name, os.getenv("SUPABASE_URL", ""))
    return client


def _parse_ts(value) -> datetime:
    if value is None:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if isinstance(value, str):
        value = value.replace("Z", "+00:00")
        def _fix_frac(m):
            frac = (m.group(1) + "000000")[:6]
            return f".{frac}"
        value = re.sub(r"\.(\d+)(?=[+\-Z]|$)", _fix_frac, value)
        return datetime.fromisoformat(value).replace(tzinfo=None)
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ts_str(dt: datetime) -> str:
    return dt.isoformat()


# ── Dataclasses (unchanged public API) ────────────────────────────────────────

@dataclass
class Consumer:
    consumer_code: str
    name: str
    zone: str
    latitude: float
    longitude: float
    transformer_id: str
    contracted_load_kw: float = 5.0

    @property
    def id(self) -> str: return self.consumer_code

    @classmethod
    def from_dict(cls, d: dict) -> "Consumer":
        return cls(
            consumer_code=d["consumer_code"], name=d.get("name", ""),
            zone=d.get("zone", ""), latitude=float(d.get("latitude", 0)),
            longitude=float(d.get("longitude", 0)),
            transformer_id=d.get("transformer_id", ""),
            contracted_load_kw=float(d.get("contracted_load_kw", 5.0)),
        )

    def to_dict(self) -> dict:
        return {
            "consumer_code": self.consumer_code, "name": self.name,
            "zone": self.zone, "latitude": self.latitude,
            "longitude": self.longitude, "transformer_id": self.transformer_id,
            "contracted_load_kw": self.contracted_load_kw,
        }


@dataclass
class MeterReading:
    consumer_code: str
    timestamp: datetime
    voltage: float
    current: float
    power_factor: float
    kwh: float
    temperature: float
    doc_id: str = ""

    @property
    def consumer_id(self) -> str: return self.consumer_code
    @property
    def id(self) -> str: return self.doc_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "MeterReading":
        return cls(
            consumer_code=d.get("consumer_code", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            voltage=float(d.get("voltage", 0)),
            current=float(d.get("current", 0)),
            power_factor=float(d.get("power_factor", 0)),
            kwh=float(d.get("kwh", 0)),
            temperature=float(d.get("temperature", 0)),
            doc_id=doc_id or str(d.get("id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "consumer_code": self.consumer_code,
            "timestamp": _ts_str(self.timestamp),
            "voltage": self.voltage, "current": self.current,
            "power_factor": self.power_factor, "kwh": self.kwh,
            "temperature": self.temperature,
        }


@dataclass
class TransformerLoad:
    transformer_id: str
    timestamp: datetime
    input_kwh: float
    doc_id: str = ""

    @property
    def id(self) -> str: return self.doc_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "TransformerLoad":
        return cls(
            transformer_id=d.get("transformer_id", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            input_kwh=float(d.get("input_kwh", 0)),
            doc_id=doc_id or str(d.get("id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "transformer_id": self.transformer_id,
            "timestamp": _ts_str(self.timestamp),
            "input_kwh": self.input_kwh,
        }


@dataclass
class RiskScore:
    consumer_code: str
    timestamp: datetime
    rf_score: float
    xgb_score: float
    autoencoder_score: float
    ensemble_score: float
    risk_band: str
    explanation: str
    doc_id: str = ""

    @property
    def consumer_id(self) -> str: return self.consumer_code
    @property
    def id(self) -> str: return self.doc_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "RiskScore":
        return cls(
            consumer_code=d.get("consumer_code", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            rf_score=float(d.get("rf_score", 0)),
            xgb_score=float(d.get("xgb_score", 0)),
            autoencoder_score=float(d.get("autoencoder_score", 0)),
            ensemble_score=float(d.get("ensemble_score", 0)),
            risk_band=d.get("risk_band", "Normal"),
            explanation=d.get("explanation", ""),
            doc_id=doc_id or str(d.get("id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "consumer_code": self.consumer_code,
            "timestamp": _ts_str(self.timestamp),
            "rf_score": self.rf_score, "xgb_score": self.xgb_score,
            "autoencoder_score": self.autoencoder_score,
            "ensemble_score": self.ensemble_score,
            "risk_band": self.risk_band, "explanation": self.explanation,
        }


@dataclass
class EvidenceRecord:
    case_id: str
    consumer_code: str
    timestamp: datetime
    risk_score: float
    detection_type: str
    ai_model_version: str
    evidence_hash: str
    block_index: int
    status: str = "OPEN"
    doc_id: str = ""

    @property
    def consumer_id(self) -> str: return self.consumer_code
    @property
    def id(self) -> str: return self.doc_id or self.case_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "EvidenceRecord":
        return cls(
            case_id=d.get("case_id", doc_id),
            consumer_code=d.get("consumer_code", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            risk_score=float(d.get("risk_score", 0)),
            detection_type=d.get("detection_type", ""),
            ai_model_version=d.get("ai_model_version", ""),
            evidence_hash=d.get("evidence_hash", ""),
            block_index=int(d.get("block_index", 0)),
            status=d.get("status", "OPEN"),
            doc_id=doc_id or d.get("case_id", ""),
        )

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "consumer_code": self.consumer_code,
            "timestamp": _ts_str(self.timestamp),
            "risk_score": self.risk_score,
            "detection_type": self.detection_type,
            "ai_model_version": self.ai_model_version,
            "evidence_hash": self.evidence_hash,
            "block_index": self.block_index,
            "status": self.status,
        }


@dataclass
class SatelliteObservation:
    consumer_code: str
    timestamp: datetime
    satellite_date: str
    radiance: float
    cloud_cover_pct: float
    expected_kwh: float
    actual_kwh: float
    mismatch_pct: float
    satellite_score: float
    mismatch_status: str
    data_source: str = "SIMULATED"
    fused_score: Optional[float] = None
    doc_id: str = ""

    @property
    def consumer_id(self) -> str: return self.consumer_code
    @property
    def id(self) -> str: return self.doc_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "SatelliteObservation":
        return cls(
            consumer_code=d.get("consumer_code", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            satellite_date=d.get("satellite_date", ""),
            radiance=float(d.get("radiance", 0)),
            cloud_cover_pct=float(d.get("cloud_cover_pct", 0)),
            expected_kwh=float(d.get("expected_kwh", 0)),
            actual_kwh=float(d.get("actual_kwh", 0)),
            mismatch_pct=float(d.get("mismatch_pct", 0)),
            satellite_score=float(d.get("satellite_score", 0)),
            mismatch_status=d.get("mismatch_status", "Normal"),
            data_source=d.get("data_source", "SIMULATED"),
            fused_score=d.get("fused_score"),
            doc_id=doc_id or str(d.get("id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "consumer_code": self.consumer_code,
            "timestamp": _ts_str(self.timestamp),
            "satellite_date": self.satellite_date,
            "radiance": self.radiance,
            "cloud_cover_pct": self.cloud_cover_pct,
            "expected_kwh": self.expected_kwh,
            "actual_kwh": self.actual_kwh,
            "mismatch_pct": self.mismatch_pct,
            "satellite_score": self.satellite_score,
            "mismatch_status": self.mismatch_status,
            "data_source": self.data_source,
            "fused_score": self.fused_score,
        }


@dataclass
class SupplyNode:
    node_code: str
    name: str
    zone: str
    latitude: float
    longitude: float
    capacity_kw: float = 500.0
    tracts: list = field(default_factory=list)

    @property
    def id(self) -> str: return self.node_code

    @classmethod
    def from_dict(cls, d: dict) -> "SupplyNode":
        return cls(
            node_code=d.get("node_code", ""), name=d.get("name", ""),
            zone=d.get("zone", ""), latitude=float(d.get("latitude", 0)),
            longitude=float(d.get("longitude", 0)),
            capacity_kw=float(d.get("capacity_kw", 500.0)),
        )

    def to_dict(self) -> dict:
        return {
            "node_code": self.node_code, "name": self.name,
            "zone": self.zone, "latitude": self.latitude,
            "longitude": self.longitude, "capacity_kw": self.capacity_kw,
        }


@dataclass
class TransmissionTract:
    tract_code: str
    supply_node_code: str
    consumer_code: str
    length_km: float
    expected_loss_pct: float
    active: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    supply_node: Optional[SupplyNode] = field(default=None, repr=False)
    consumer: Optional[Consumer] = field(default=None, repr=False)
    readings: list = field(default_factory=list)

    @property
    def id(self) -> str: return self.tract_code
    @property
    def supply_node_id(self) -> str: return self.supply_node_code
    @property
    def consumer_id(self) -> str: return self.consumer_code

    @classmethod
    def from_dict(cls, d: dict) -> "TransmissionTract":
        return cls(
            tract_code=d.get("tract_code", ""),
            supply_node_code=d.get("supply_node_code", ""),
            consumer_code=d.get("consumer_code", ""),
            length_km=float(d.get("length_km", 1.0)),
            expected_loss_pct=float(d.get("expected_loss_pct", 0.05)),
            active=int(d.get("active", 1)),
            created_at=_parse_ts(d.get("created_at")),
        )

    def to_dict(self) -> dict:
        return {
            "tract_code": self.tract_code,
            "supply_node_code": self.supply_node_code,
            "consumer_code": self.consumer_code,
            "length_km": self.length_km,
            "expected_loss_pct": self.expected_loss_pct,
            "active": self.active,
            "created_at": _ts_str(self.created_at),
        }


@dataclass
class TractReading:
    tract_code: str
    timestamp: datetime
    supply_kwh: float
    received_kwh: float
    technical_loss_kwh: float
    theft_kwh: float
    theft_pct: float
    status: str
    doc_id: str = ""

    @property
    def tract_id(self) -> str: return self.tract_code
    @property
    def id(self) -> str: return self.doc_id

    @classmethod
    def from_dict(cls, d: dict, doc_id: str = "") -> "TractReading":
        return cls(
            tract_code=d.get("tract_code", ""),
            timestamp=_parse_ts(d.get("timestamp")),
            supply_kwh=float(d.get("supply_kwh", 0)),
            received_kwh=float(d.get("received_kwh", 0)),
            technical_loss_kwh=float(d.get("technical_loss_kwh", 0)),
            theft_kwh=float(d.get("theft_kwh", 0)),
            theft_pct=float(d.get("theft_pct", 0)),
            status=d.get("status", "Normal"),
            doc_id=doc_id or str(d.get("id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "tract_code": self.tract_code,
            "timestamp": _ts_str(self.timestamp),
            "supply_kwh": self.supply_kwh,
            "received_kwh": self.received_kwh,
            "technical_loss_kwh": self.technical_loss_kwh,
            "theft_kwh": self.theft_kwh,
            "theft_pct": self.theft_pct,
            "status": self.status,
        }


@dataclass
class ChainBlock:
    index: int
    timestamp: str
    data: str
    previous_hash: str
    hash: str
    doc_id: str = ""


# ── Helper ─────────────────────────────────────────────────────────────────────

def _table_has_rows(db, table: str) -> bool:
    """Return True if the Supabase table has at least one row."""
    try:
        res = db.table(table).select("*", count="exact").limit(1).execute()
        return (res.count or 0) > 0 or len(res.data) > 0
    except Exception:
        return False


# ── Query functions ────────────────────────────────────────────────────────────

def _fetch_all_paginated(
    db, table: str, factory, order_col: str, select_cols: str = "*", page_size: int = 1000, max_pages: int = 20
) -> list:
    """Fetch all rows from a Supabase table beyond PostgREST's 1,000-row single-response cap."""
    out = []
    for page in range(max_pages):
        start = page * page_size
        end = start + page_size - 1
        q = db.table(table).select(select_cols, count="exact") if page == 0 else db.table(table).select(select_cols)
        res = q.order(order_col, desc=False).range(start, end).execute()
        rows = res.data or []
        out.extend(factory(r) for r in rows)
        if not rows or len(rows) < page_size:
            break
        if res.count is not None and (start + len(rows)) >= res.count:
            break
    return out


def _collect_latest_by_key(
    db,
    table: str,
    key_field: str,
    factory,
    select_cols: str = "*",
    order_col: str = "timestamp",
    page_size: int = 1000,
    max_pages: int = 10,
    stop_on_dry_page: bool = False,
) -> dict:
    """Paginate descending by timestamp across PostgREST 1,000-row pages to collect latest row per key."""
    seen: dict = {}
    for page in range(max_pages):
        start = page * page_size
        end = start + page_size - 1
        q = db.table(table).select(select_cols, count="exact") if page == 0 else db.table(table).select(select_cols)
        res = q.order(order_col, desc=True).range(start, end).execute()
        rows = res.data or []
        before = len(seen)
        for row in rows:
            key = row.get(key_field, "")
            if key and key not in seen:
                seen[key] = factory(row)
        if not rows or len(rows) < page_size:
            break
        if res.count is not None and (start + len(rows)) >= res.count:
            break
        if stop_on_dry_page and page >= 1 and len(seen) == before:
            break
    return seen


def get_all_consumers(db) -> List[Consumer]:
    return _fetch_all_paginated(db, "consumers", Consumer.from_dict, order_col="consumer_code")


def get_consumer(db, code: str) -> Optional[Consumer]:
    res = db.table("consumers").select("*").eq("consumer_code", code).limit(1).execute()
    return Consumer.from_dict(res.data[0]) if res.data else None


def get_meter_readings(
    db, consumer_code: str,
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
    order: str = "asc",
) -> List[MeterReading]:
    q = db.table("meter_readings").select("*").eq("consumer_code", consumer_code)
    if since:
        q = q.gte("timestamp", _ts_str(since))
    if until:
        q = q.lt("timestamp", _ts_str(until))
    q = q.order("timestamp", desc=(order == "desc"))
    res = q.execute()
    return [MeterReading.from_dict(r) for r in res.data]


def get_latest_risk_score(db, consumer_code: str) -> Optional[RiskScore]:
    res = (
        db.table("risk_scores")
        .select("*")
        .eq("consumer_code", consumer_code)
        .order("timestamp", desc=True)
        .limit(1)
        .execute()
    )
    return RiskScore.from_dict(res.data[0]) if res.data else None


def add_risk_score(db, score: RiskScore):
    db.table("risk_scores").insert(score.to_dict()).execute()


def get_all_latest_risk_scores(db) -> dict:
    return _collect_latest_by_key(
        db, "risk_scores", "consumer_code", RiskScore.from_dict, max_pages=10
    )


def get_evidence_record(db, case_id: str) -> Optional[EvidenceRecord]:
    res = db.table("evidence_records").select("*").eq("case_id", case_id).limit(1).execute()
    return EvidenceRecord.from_dict(res.data[0]) if res.data else None


def count_evidence_by_status(db, status: str) -> int:
    res = db.table("evidence_records").select("*", count="exact").eq("status", status).execute()
    return res.count or len(res.data)


def add_evidence_record(db, record: EvidenceRecord):
    """Upsert an evidence record (insert or update on case_id conflict)."""
    db.table("evidence_records").upsert(record.to_dict(), on_conflict="case_id").execute()


def get_latest_satellite_obs(db, consumer_code: str) -> Optional[SatelliteObservation]:
    res = (
        db.table("satellite_observations")
        .select("*")
        .eq("consumer_code", consumer_code)
        .order("timestamp", desc=True)
        .limit(1)
        .execute()
    )
    return SatelliteObservation.from_dict(res.data[0]) if res.data else None


def get_all_latest_satellite_obs(db) -> dict:
    """Return a dict {consumer_code -> SatelliteObservation} with the latest obs per consumer."""
    return _collect_latest_by_key(
        db, "satellite_observations", "consumer_code", SatelliteObservation.from_dict, max_pages=10
    )


def get_satellite_history(
    db, consumer_code: str, since: Optional[datetime] = None
) -> List[SatelliteObservation]:
    q = db.table("satellite_observations").select("*").eq("consumer_code", consumer_code)
    if since:
        q = q.gte("timestamp", _ts_str(since))
    res = q.order("timestamp", desc=False).execute()
    return [SatelliteObservation.from_dict(r) for r in res.data]



def get_all_supply_nodes(db) -> List[SupplyNode]:
    nodes = [SupplyNode.from_dict(r) for r in db.table("supply_nodes").select("*").execute().data]
    tracts_res = db.table("transmission_tracts").select("tract_code,supply_node_code").execute()
    by_node: dict = {}
    for row in (tracts_res.data or []):
        by_node.setdefault(row.get("supply_node_code", ""), []).append({"tract_code": row.get("tract_code")})
    for node in nodes:
        node.tracts = by_node.get(node.node_code, [])
    return nodes


def get_supply_node(db, node_code: str) -> Optional[SupplyNode]:
    res = db.table("supply_nodes").select("*").eq("node_code", node_code).limit(1).execute()
    return SupplyNode.from_dict(res.data[0]) if res.data else None


def get_all_tracts(db) -> List[TransmissionTract]:
    return _fetch_all_paginated(db, "transmission_tracts", TransmissionTract.from_dict, order_col="tract_code")


def get_tract_by_consumer(db, consumer_code: str) -> Optional[TransmissionTract]:
    res = db.table("transmission_tracts").select("*").eq("consumer_code", consumer_code).limit(1).execute()
    rows = res.data or []
    return TransmissionTract.from_dict(rows[0]) if rows else None


def get_tract(db, tract_code: str) -> Optional[TransmissionTract]:
    res = db.table("transmission_tracts").select("*").eq("tract_code", tract_code).limit(1).execute()
    if not res.data:
        return None
    t = TransmissionTract.from_dict(res.data[0])
    if t.supply_node_code:
        t.supply_node = get_supply_node(db, t.supply_node_code)
    if t.consumer_code:
        t.consumer = get_consumer(db, t.consumer_code)
    return t


def get_latest_tract_reading(db, tract_code: str) -> Optional[TractReading]:
    res = (
        db.table("tract_readings")
        .select("*")
        .eq("tract_code", tract_code)
        .order("timestamp", desc=True)
        .limit(1)
        .execute()
    )
    return TractReading.from_dict(res.data[0]) if res.data else None


def get_all_latest_tract_readings(db) -> dict:
    """Return a dict {tract_code -> TractReading} with the latest reading per tract."""
    return _collect_latest_by_key(
        db, "tract_readings", "tract_code", TractReading.from_dict, max_pages=10, stop_on_dry_page=True
    )


def get_all_tract_readings_paginated(page_size: int = 1000, max_rows: int = 50000) -> list[dict]:
    """Fetch tract_readings across PostgREST 1,000-row pages using thread-local clients."""
    from concurrent.futures import ThreadPoolExecutor

    db = _get_supabase()
    cnt_res = db.table("tract_readings").select("id", count="exact").limit(0).execute()
    total = min(int(cnt_res.count or 0), max_rows)
    if total <= 0:
        return []

    offsets = list(range(0, total, page_size))

    def _fetch_page(start: int) -> list[dict]:
        end = min(start + page_size - 1, max_rows - 1)
        client = _get_supabase()
        r = (
            client.table("tract_readings")
            .select("tract_code,timestamp,supply_kwh,received_kwh,technical_loss_kwh,theft_kwh,status")
            .order("id")
            .range(start, end)
            .execute()
        )
        return r.data or []

    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for chunk in pool.map(_fetch_page, offsets):
            rows.extend(chunk)
    return rows


def get_tract_readings_since(db, tract_code: str, since: datetime) -> List[TractReading]:
    res = (
        db.table("tract_readings")
        .select("*")
        .eq("tract_code", tract_code)
        .gte("timestamp", _ts_str(since))
        .order("timestamp", desc=False)
        .execute()
    )
    return [TractReading.from_dict(r) for r in res.data]


def get_transformer_loads(db, transformer_id: str, since: datetime) -> List[TransformerLoad]:
    res = (
        db.table("transformer_loads")
        .select("*")
        .eq("transformer_id", transformer_id)
        .gte("timestamp", _ts_str(since))
        .execute()
    )
    return [TransformerLoad.from_dict(r) for r in res.data]


def get_avg_kwh_for_transformer(db, transformer_id: str, since: datetime) -> Optional[float]:
    consumers_res = (
        db.table("consumers")
        .select("consumer_code")
        .eq("transformer_id", transformer_id)
        .execute()
    )
    codes = [r["consumer_code"] for r in (consumers_res.data or []) if r.get("consumer_code")]
    if not codes:
        return None
    res = (
        db.table("meter_readings")
        .select("kwh")
        .in_("consumer_code", codes)
        .gte("timestamp", _ts_str(since))
        .limit(1000)
        .execute()
    )
    rows = res.data or []
    if not isinstance(rows, list) or not rows:
        return None
    vals = [float(r["kwh"]) for r in rows if r.get("kwh") is not None]
    return sum(vals) / len(vals) if vals else None


def get_latest_transformer_loads_bulk(db) -> dict:
    """Return {transformer_id -> TransformerLoad} for the latest reading per transformer."""
    return _collect_latest_by_key(
        db, "transformer_loads", "transformer_id", TransformerLoad.from_dict, max_pages=6, stop_on_dry_page=True
    )


def get_latest_meter_telemetry_bulk(db) -> dict:
    """Return {consumer_code -> telemetry dict} paginating recent readings cleanly."""
    return _collect_latest_by_key(
        db,
        "meter_readings",
        "consumer_code",
        lambda row: {
            "kwh":          float(row.get("kwh") or 0.0),
            "voltage":      float(row.get("voltage") or 230.0),
            "current":      float(row.get("current") or 0.0),
            "power_factor": float(row.get("power_factor") or 0.92),
            "temperature":  float(row.get("temperature") or 28.0),
            "timestamp":    row.get("timestamp"),
        },
        select_cols="consumer_code,voltage,current,power_factor,kwh,temperature,timestamp",
        max_pages=6,
        stop_on_dry_page=True,
    )


def get_latest_meter_kwh_bulk(db) -> dict:
    """Return {consumer_code -> latest kwh} paginating recent readings cleanly."""
    return _collect_latest_by_key(
        db,
        "meter_readings",
        "consumer_code",
        lambda row: float(row.get("kwh") or 0.0),
        select_cols="consumer_code,kwh,timestamp",
        max_pages=6,
        stop_on_dry_page=True,
    )


def init_db():
    """
    Verify the Supabase connection and confirm tables exist.

    Tables are NOT auto-created here — run supabase_migration.sql once in
    the Supabase SQL Editor (Dashboard → SQL Editor → paste → Run).
    """
    db = _get_supabase()
    # Quick sanity-check: confirm the consumers table is accessible
    try:
        db.table("consumers").select("consumer_code").limit(1).execute()
        logger.info("Supabase connection OK — database ready.")
    except Exception as e:
        logger.warning(
            "Supabase table check failed: %s\n"
            "Make sure you have run supabase_migration.sql in the Supabase SQL Editor.",
            e,
        )


def get_db():
    """
    FastAPI dependency: yields the Supabase client.

    Usage in route handlers:
        @app.get("/api/something")
        def my_route(db=Depends(get_db)):
            ...
    """
    yield _get_supabase()
