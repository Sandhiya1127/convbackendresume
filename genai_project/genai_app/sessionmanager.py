# session_manager.py
import os, json, time, uuid, threading, logging
from typing import Optional, Dict, Any
from sqlalchemy import create_engine
import redis

log = logging.getLogger(__name__)

_DEFAULT_TTL = int(os.getenv("SESSION_TTL_SECONDS", "3600"))
_REDIS_URL   = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

class SessionManager:
    _use_redis = True
    _r = redis.from_url(_REDIS_URL, decode_responses=True) if _use_redis else None

    _engine_cache: Dict[str, Any] = {}
    _engine_lock = threading.Lock()

    @staticmethod
    def _key(sid: str) -> str:
        return f"sess:{sid}"

    @classmethod
    def create_session(cls, *, user_id: str, schema_catalog: dict,
                       conn_str: str | None = None, extra: dict | None = None, **legacy):
        if conn_str is None and (eng := legacy.get("engine")) is not None:
            try:
                conn_str = str(getattr(eng, "url", "")) or None
            except Exception:
                conn_str = None
        if not conn_str:
            raise TypeError("create_session requires conn_str (or legacy engine)")

        sid = str(uuid.uuid4())
        payload = {
            "session_id": sid,
            "user_id": user_id,
            "conn_str": conn_str,
            "schema_catalog": schema_catalog,
            "created_at": int(time.time()),
            "extra": extra or {},
        }
        if not cls._r:
            raise RuntimeError("Redis is required for sessions (_use_redis=True)")

        cls._r.setex(cls._key(sid), _DEFAULT_TTL, json.dumps(payload))
        ttl = cls._r.ttl(cls._key(sid))
        log.info("[SessionManager] create_session sid=%s ttl=%s redis=%s", sid, ttl, _REDIS_URL)
        return sid

    @classmethod
    def get_session(cls, sid: str) -> Optional[dict]:
        if not cls._r:
            return None
        raw = cls._r.get(cls._key(sid))
        if not raw:
            log.warning("[SessionManager] get_session miss sid=%s ttl=%s redis=%s",
                        sid, cls._r.ttl(cls._key(sid)), _REDIS_URL)
            return None
        # sliding TTL
        cls._r.expire(cls._key(sid), _DEFAULT_TTL)
        return json.loads(raw)

    @classmethod
    def get_engine(cls, sid: str):
        s = cls.get_session(sid)
        if not s:
            return None
        dsn = s["conn_str"]
        with cls._engine_lock:
            eng = cls._engine_cache.get(dsn)
            if eng is None:
                eng = create_engine(
                    dsn, pool_pre_ping=True, pool_recycle=1800,
                    connect_args={"connect_timeout": 8}, future=True,
                )
                cls._engine_cache[dsn] = eng
        return eng

    @classmethod
    def get_conversation_history(cls, sid: str) -> list[dict]:
        # Optional: promote to Redis keys hist:{sid}
        return []
