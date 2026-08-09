import json
import time
import sqlite3
from marey.types import Region
from marey.config import get_config
from marey.core.exceptions import AtlasError
from marey.core.retries import retry_db

try:
    import psycopg2
    import psycopg2.extras
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False


class WorldModel:
    """
    Dual-backend world model: SQLite (default) or PostgreSQL (opt-in).
    - DSN read exclusively from config (which loads from .env / env vars).
    - No hardcoded credentials anywhere.
    - All DB calls wrapped with retry_db decorator.
    """

    def __init__(self, connection_string: str | None = None, db_path: str = "marey.db"):
        config = get_config()
        dsn = connection_string or getattr(config, 'ATLAS_POSTGRES_DSN', None)

        if dsn and POSTGRES_AVAILABLE:
            self._backend = "postgres"
            self._init_postgres(dsn)
        else:
            self._backend = "sqlite"
            self._init_sqlite(db_path)

    def _init_sqlite(self, db_path: str):
        self._db_path = db_path
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_postgres(self, dsn: str):
        self._connection_string = dsn
        self._conn = None
        if POSTGRES_AVAILABLE:
            self._connect()

    @retry_db
    def _connect(self):
        if not POSTGRES_AVAILABLE:
            raise AtlasError("psycopg2 not installed")
        try:
            self._conn = psycopg2.connect(self._connection_string)
            self._init_db()
        except psycopg2.OperationalError as e:
            raise AtlasError(f"PostgreSQL connection failed: {e}") from e

    def connect(self):
        if self._backend == "postgres" and not self._conn:
            self._connect()

    def _init_db(self):
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS regions (
                    id TEXT PRIMARY KEY,
                    roi_id TEXT NOT NULL,
                    content TEXT,
                    content_type TEXT,
                    confidence REAL,
                    coords TEXT,
                    last_changed REAL,
                    precise_coords TEXT,
                    label TEXT,
                    role TEXT,
                    is_secure INTEGER DEFAULT 0,
                    is_blacklisted INTEGER DEFAULT 0,
                    is_flagged INTEGER DEFAULT 0,
                    history TEXT,
                    updated_at REAL
                )
            ''')
            self._conn.commit()
            cur.close()
        else:
            cur = self._conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS regions (
                    id TEXT PRIMARY KEY,
                    roi_id TEXT NOT NULL,
                    content TEXT,
                    content_type TEXT,
                    confidence REAL,
                    coords JSONB,
                    last_changed REAL,
                    precise_coords JSONB,
                    label TEXT,
                    role TEXT,
                    is_secure BOOLEAN DEFAULT FALSE,
                    is_blacklisted BOOLEAN DEFAULT FALSE,
                    is_flagged BOOLEAN DEFAULT FALSE,
                    history JSONB,
                    updated_at REAL
                )
            ''')
            self._conn.commit()
            cur.close()

    @retry_db
    def commit(self, region: Region, enrichment: dict | None = None) -> None:
        if self._backend == "sqlite":
            self._commit_sqlite(region, enrichment)
        else:
            self._commit_postgres(region, enrichment)

    def _commit_sqlite(self, region: Region, enrichment: dict | None = None):
        if enrichment:
            region.label = enrichment.get('label', region.label)
            region.role = enrichment.get('role', region.role)
            region.precise_coords = enrichment.get('precise_coords', region.precise_coords)
            region.is_secure = enrichment.get('is_secure', region.is_secure)

        config = get_config()
        if region.confidence < config.ATLAS_MIN_CONFIDENCE:
            region.is_flagged = True

        history_json = json.dumps(region.history[-config.REGION_HISTORY_CAP:])
        coords_json = json.dumps(list(region.coords))
        precise_json = json.dumps(list(region.precise_coords)) if region.precise_coords else None

        cur = self._conn.cursor()
        cur.execute('''
            INSERT INTO regions
            (id, roi_id, content, content_type, confidence, coords, last_changed,
             precise_coords, label, role, is_secure, is_blacklisted, is_flagged, history, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                content = excluded.content,
                content_type = excluded.content_type,
                confidence = excluded.confidence,
                coords = excluded.coords,
                last_changed = excluded.last_changed,
                precise_coords = excluded.precise_coords,
                label = excluded.label,
                role = excluded.role,
                is_secure = excluded.is_secure,
                is_blacklisted = excluded.is_blacklisted,
                is_flagged = excluded.is_flagged,
                history = excluded.history,
                updated_at = excluded.updated_at
        ''', (
            region.id, region.roi_id, region.content, region.content_type.value,
            region.confidence, coords_json, region.last_changed,
            precise_json,
            region.label, region.role, int(region.is_secure), int(region.is_blacklisted),
            int(region.is_flagged), history_json, time.time()
        ))
        self._conn.commit()
        cur.close()

    def _commit_postgres(self, region: Region, enrichment: dict | None = None):
        if not self._conn:
            self._connect()

        if enrichment:
            region.label = enrichment.get('label', region.label)
            region.role = enrichment.get('role', region.role)
            region.precise_coords = enrichment.get('precise_coords', region.precise_coords)
            region.is_secure = enrichment.get('is_secure', region.is_secure)

        config = get_config()
        if region.confidence < config.ATLAS_MIN_CONFIDENCE:
            region.is_flagged = True

        history_json = region.history[-config.REGION_HISTORY_CAP:]

        cur = self._conn.cursor()
        cur.execute('''
            INSERT INTO regions
            (id, roi_id, content, content_type, confidence, coords, last_changed,
             precise_coords, label, role, is_secure, is_blacklisted, is_flagged, history, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                content = EXCLUDED.content,
                content_type = EXCLUDED.content_type,
                confidence = EXCLUDED.confidence,
                coords = EXCLUDED.coords,
                last_changed = EXCLUDED.last_changed,
                precise_coords = EXCLUDED.precise_coords,
                label = EXCLUDED.label,
                role = EXCLUDED.role,
                is_secure = EXCLUDED.is_secure,
                is_blacklisted = EXCLUDED.is_blacklisted,
                is_flagged = EXCLUDED.is_flagged,
                history = EXCLUDED.history,
                updated_at = EXCLUDED.updated_at
        ''', (
            region.id, region.roi_id, region.content, region.content_type.value,
            region.confidence, json.dumps(list(region.coords)), region.last_changed,
            json.dumps(list(region.precise_coords)) if region.precise_coords else None,
            region.label, region.role, region.is_secure, region.is_blacklisted,
            region.is_flagged, history_json, time.time()
        ))
        self._conn.commit()
        cur.close()

    @retry_db
    def delta(self, since: float) -> list[Region]:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions WHERE updated_at > ?', (since,))
            regions = [self._row_to_region(row) for row in cur.fetchall()]
            cur.close()
            return regions
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions WHERE updated_at > %s', (since,))
            regions = [self._row_to_region(row) for row in cur.fetchall()]
            cur.close()
            return regions

    def snapshot(self) -> dict[str, Region]:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions')
            result = {}
            for row in cur.fetchall():
                region = self._row_to_region(row)
                result[region.id] = region
            cur.close()
            return result
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions')
            result = {}
            for row in cur.fetchall():
                region = self._row_to_region(row)
                result[region.id] = region
            cur.close()
            return result

    def query(self, semantic: str, top_k: int = 5) -> list[Region]:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('''
                SELECT * FROM regions
                WHERE content LIKE ? OR label LIKE ?
                LIMIT ?
            ''', (f'%{semantic}%', f'%{semantic}%', top_k))
            results = [self._row_to_region(row) for row in cur.fetchall()]
            cur.close()
            return results
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('''
                SELECT * FROM regions
                WHERE content ILIKE %s OR label ILIKE %s
                LIMIT %s
            ''', (f'%{semantic}%', f'%{semantic}%', top_k))
            results = [self._row_to_region(row) for row in cur.fetchall()]
            cur.close()
            return results

    def get_region(self, region_id: str) -> Region | None:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions WHERE id = ?', (region_id,))
            row = cur.fetchone()
            cur.close()
            return self._row_to_region(row) if row else None
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('SELECT * FROM regions WHERE id = %s', (region_id,))
            row = cur.fetchone()
            cur.close()
            return self._row_to_region(row) if row else None

    def invalidate(self, region_id: str) -> None:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('UPDATE regions SET is_flagged = 1 WHERE id = ?', (region_id,))
            self._conn.commit()
            cur.close()
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('UPDATE regions SET is_flagged = true WHERE id = %s', (region_id,))
            self._conn.commit()
            cur.close()

    def reset(self) -> None:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            cur.execute('DELETE FROM regions')
            self._conn.commit()
            cur.close()
        else:
            if not self._conn:
                self._connect()
            cur = self._conn.cursor()
            cur.execute('DELETE FROM regions')
            self._conn.commit()
            cur.close()

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def _row_to_region(self, row) -> Region:
        from marey.types import Region as RegionCls, ContentType
        if self._backend == "sqlite":
            coords = json.loads(row[5]) if row[5] else (0, 0, 0, 0)
            precise = json.loads(row[7]) if row[7] else None
            history = json.loads(row[13]) if row[13] else []
        else:
            coords = tuple(row[5]) if row[5] and isinstance(row[5], (list, tuple)) else (0, 0, 0, 0)
            precise = tuple(row[7]) if row[7] and isinstance(row[7], (list, tuple)) else None
            history = list(row[13]) if row[13] and isinstance(row[13], list) else []

        return RegionCls(
            id=row[0],
            roi_id=row[1],
            content=row[2],
            content_type=ContentType(row[3]),
            confidence=row[4],
            coords=coords,
            last_changed=row[6],
            precise_coords=precise,
            label=row[8],
            role=row[9],
            is_secure=bool(row[10]) if self._backend == "sqlite" else row[10],
            is_blacklisted=bool(row[11]) if self._backend == "sqlite" else row[11],
            is_flagged=bool(row[12]) if self._backend == "sqlite" else row[12],
            history=history,
        )