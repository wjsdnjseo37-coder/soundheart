"""사운드하트 저장소 — SQLite(개발·시험) / PostgreSQL(DATABASE_URL, 라이브).

이 모듈이 **유일한 DB 접근 통로**입니다. 화면·API 코드는 SQL을 직접 쓰지 않습니다.

- 테이블 이름은 모두 `sh_` 로 시작합니다. 같은 PostgreSQL 을 다른 서비스와 함께 쓰더라도
  기존 서비스(ai-companion)의 테이블과 부딪히지 않습니다.
- 두 DB 모두에서 같은 SQL 한 벌을 씁니다. 방언 차이(? ↔ %s)는 아래 계층이 흡수합니다.
- 모든 id 는 TEXT(uuid4 hex)입니다. AUTOINCREMENT/SERIAL 차이를 없애기 위해서입니다.
"""

from __future__ import annotations

import os
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
PREFIX = "sh_"


def now_iso() -> str:
    return datetime.now(KST).replace(microsecond=0).isoformat()


def today_kst() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d")


def new_id() -> str:
    return uuid.uuid4().hex[:16]


SCHEMA = """
CREATE TABLE IF NOT EXISTS sh_users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE,
  pw TEXT,
  name TEXT NOT NULL,
  avatar TEXT DEFAULT 'byeolbam',
  coins INTEGER NOT NULL DEFAULT 0,
  is_guest INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  last_seen TEXT
);
CREATE TABLE IF NOT EXISTS sh_sessions (
  token TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_state (
  user_id TEXT PRIMARY KEY,
  data TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_coins (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  delta INTEGER NOT NULL,
  reason TEXT,
  ref TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_attendance (
  user_id TEXT NOT NULL,
  day TEXT NOT NULL,
  coins INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, day)
);
CREATE TABLE IF NOT EXISTS sh_coupons (
  code TEXT PRIMARY KEY,
  amount INTEGER NOT NULL,
  label TEXT,
  max_uses INTEGER NOT NULL DEFAULT 0,
  uses INTEGER NOT NULL DEFAULT 0,
  starts_at TEXT,
  ends_at TEXT
);
CREATE TABLE IF NOT EXISTS sh_coupon_uses (
  user_id TEXT NOT NULL,
  code TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, code)
);
CREATE TABLE IF NOT EXISTS sh_reviews (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  work_id TEXT NOT NULL,
  stars INTEGER NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_char_comments (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  name TEXT NOT NULL,
  body TEXT NOT NULL,
  likes INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_comment_likes (
  user_id TEXT NOT NULL,
  comment_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, comment_id)
);
CREATE TABLE IF NOT EXISTS sh_characters (
  id TEXT PRIMARY KEY,
  user_id TEXT,
  name TEXT NOT NULL,
  rel TEXT,
  role TEXT,
  greeting TEXT,
  prompt TEXT,
  genre TEXT,
  theme TEXT,
  theme_name TEXT,
  tags TEXT,
  voice_id TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_chat_sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  char_name TEXT,
  title TEXT,
  scenario INTEGER NOT NULL DEFAULT 0,
  beat INTEGER NOT NULL DEFAULT 0,
  done INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_chat_msgs (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  char_name TEXT,
  role TEXT NOT NULL,
  narr TEXT,
  text TEXT NOT NULL,
  source TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_char_affinity (
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  value INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, char_id)
);
CREATE TABLE IF NOT EXISTS sh_char_unlocks (
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  card_idx INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, char_id, card_idx)
);
CREATE TABLE IF NOT EXISTS sh_char_favs (
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, char_id)
);
CREATE TABLE IF NOT EXISTS sh_likes (
  user_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  target TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, kind, target)
);
CREATE TABLE IF NOT EXISTS sh_follows (
  user_id TEXT NOT NULL,
  creator_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, creator_id)
);
CREATE TABLE IF NOT EXISTS sh_unlocks (
  user_id TEXT NOT NULL,
  work_id TEXT NOT NULL,
  ep_no INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, work_id, ep_no)
);
CREATE TABLE IF NOT EXISTS sh_shorts_likes (
  user_id TEXT NOT NULL,
  short_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, short_id)
);
CREATE TABLE IF NOT EXISTS sh_works (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  title TEXT NOT NULL,
  genre TEXT,
  summary TEXT,
  cover TEXT,
  author TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_episodes (
  id TEXT PRIMARY KEY,
  work_id TEXT NOT NULL,
  n INTEGER NOT NULL,
  title TEXT NOT NULL,
  body TEXT,
  minutes INTEGER DEFAULT 10,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_gifts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  label TEXT NOT NULL,
  amount INTEGER NOT NULL,
  claimed INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_events (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  summary TEXT,
  reward INTEGER NOT NULL DEFAULT 0,
  kind TEXT,
  starts_at TEXT,
  ends_at TEXT
);
CREATE TABLE IF NOT EXISTS sh_event_joins (
  user_id TEXT NOT NULL,
  event_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, event_id)
);
CREATE INDEX IF NOT EXISTS sh_msg_session_idx ON sh_chat_msgs (session_id, created_at);
CREATE INDEX IF NOT EXISTS sh_msg_char_idx ON sh_chat_msgs (char_id, created_at);
CREATE INDEX IF NOT EXISTS sh_review_work_idx ON sh_reviews (work_id, created_at);
CREATE INDEX IF NOT EXISTS sh_comment_char_idx ON sh_char_comments (char_id, created_at);
CREATE TABLE IF NOT EXISTS sh_adult_verify (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  birth TEXT,
  age INTEGER,
  method TEXT,
  result TEXT,
  provider TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sh_adult_user_idx ON sh_adult_verify (user_id, created_at);
CREATE TABLE IF NOT EXISTS sh_adult_works (
  work_id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_media (
  id TEXT PRIMARY KEY,
  work_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  ep_no INTEGER NOT NULL DEFAULT 1,
  name TEXT,
  mime TEXT,
  size INTEGER NOT NULL DEFAULT 0,
  data TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sh_media_work_idx ON sh_media (work_id, kind, ep_no);
CREATE TABLE IF NOT EXISTS sh_adult_ticket (
  ticket TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sh_persona (
  user_id TEXT PRIMARY KEY,
  name TEXT,
  role TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sh_memory (
  user_id TEXT NOT NULL,
  char_id TEXT NOT NULL,
  note TEXT,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, char_id)
);
"""
# 기존 DB에 뒤늦게 더한 칸 — 있으면 조용히 넘어갑니다(SQLite/PostgreSQL 공통)
MIGRATIONS = [
    "ALTER TABLE sh_characters ADD COLUMN art TEXT",
    "ALTER TABLE sh_characters ADD COLUMN tone TEXT",
    "ALTER TABLE sh_characters ADD COLUMN quote TEXT",
    "ALTER TABLE sh_characters ADD COLUMN intro TEXT",
]


class Store:
    """얇은 SQL 계층. `?` 자리표시자를 PostgreSQL 에서는 `%s` 로 바꿔 씁니다."""

    def __init__(self, path: str | None = None, url: str | None = None):
        self.url = (url if url is not None else os.environ.get("DATABASE_URL") or "").strip()
        self.path = path or os.environ.get("SH_DB") or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".data", "soundheart.db"
        )
        self.is_pg = bool(self.url)
        self._local = threading.local()
        self._write_lock = threading.Lock()

    # ---------------- connection ----------------
    def _conn(self):
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            return conn
        if self.is_pg:
            import psycopg2
            import psycopg2.extras

            kw = {"connect_timeout": 20, "cursor_factory": psycopg2.extras.RealDictCursor}
            if "sslmode" not in self.url:
                kw["sslmode"] = "require"
            conn = psycopg2.connect(self.url, **kw)
            conn.autocommit = True   # SELECT 후에도 트랜잭션을 남기지 않음(스키마 변경 잠금 방지)
        else:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            conn = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
        self._local.conn = conn
        return conn

    def _reset(self):
        conn = getattr(self._local, "conn", None)
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass
        self._local.conn = None

    @staticmethod
    def _sql(sql: str, is_pg: bool) -> str:
        return sql.replace("?", "%s") if is_pg else sql

    def q(self, sql: str, params=()) -> list[dict]:
        for attempt in (1, 2):
            try:
                conn = self._conn()
                cur = conn.cursor()
                cur.execute(self._sql(sql, self.is_pg), tuple(params))
                rows = [dict(r) for r in cur.fetchall()]
                cur.close()
                return rows
            except Exception:
                self._reset()
                if attempt == 2:
                    raise
        return []

    def one(self, sql: str, params=()) -> dict | None:
        rows = self.q(sql, params)
        return rows[0] if rows else None

    def x(self, sql: str, params=()) -> int:
        """쓰기. 바뀐 행 수를 돌려줍니다."""
        for attempt in (1, 2):
            try:
                conn = self._conn()
                with self._write_lock:
                    cur = conn.cursor()
                    cur.execute(self._sql(sql, self.is_pg), tuple(params))
                    n = cur.rowcount
                    conn.commit()
                    cur.close()
                return n
            except Exception:
                self._reset()
                if attempt == 2:
                    raise
        return 0

    def insert(self, table: str, row: dict):
        cols = list(row.keys())
        ph = ",".join("?" for _ in cols)
        self.x(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({ph})", [row[c] for c in cols])

    def upsert(self, table: str, row: dict, key: list[str], update: list[str] | None = None):
        cols = list(row.keys())
        ph = ",".join("?" for _ in cols)
        sets = update if update is not None else [c for c in cols if c not in key]
        clash = ",".join(key)
        if sets:
            action = "DO UPDATE SET " + ",".join(f"{c}=excluded.{c}" for c in sets)
        else:
            action = "DO NOTHING"
        self.x(
            f"INSERT INTO {table} ({','.join(cols)}) VALUES ({ph}) ON CONFLICT ({clash}) {action}",
            [row[c] for c in cols],
        )

    def init(self):
        stmts = [s.strip() for s in SCHEMA.split(";") if s.strip()]
        for stmt in stmts:
            self.x(stmt)
        if self.is_pg:
            # 잠금이 걸린 ALTER 로 시작이 멈추지 않게 (다른 인스턴스가 테이블을 읽는 중일 수 있음)
            try:
                self.q("SET lock_timeout = '4000'")
            except Exception:
                pass
        for stmt in MIGRATIONS:
            try:
                self.x(stmt)
            except Exception:
                pass


_store: Store | None = None


def store() -> Store:
    global _store
    if _store is None:
        _store = Store()
    return _store
