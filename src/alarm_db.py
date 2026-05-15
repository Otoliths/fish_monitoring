"""Alarm database — SQLite storage for detection/alarm records."""

import os
import shutil
import sqlite3
import threading
import time

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "alarms.db")

# Disk thresholds
DISK_WARN_PCT = 80    # Warn when disk usage exceeds 80%
DISK_PRUNE_PCT = 90   # Auto-prune old records when disk usage exceeds 90%
PRUNE_TARGET_PCT = 75 # After pruning, target disk usage below 75%

SCHEMA = """
CREATE TABLE IF NOT EXISTS alarms (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    camera_id       INTEGER DEFAULT 1,
    camera_name     TEXT DEFAULT '',
    data_source     TEXT DEFAULT 'rtsp',
    ip_address      TEXT DEFAULT '',
    species         TEXT NOT NULL,
    confidence      REAL DEFAULT 0,
    bbox_x1         INTEGER DEFAULT 0,
    bbox_y1         INTEGER DEFAULT 0,
    bbox_x2         INTEGER DEFAULT 0,
    bbox_y2         INTEGER DEFAULT 0,
    length_cm       REAL DEFAULT 0,
    count           INTEGER DEFAULT 1,
    detection_type  TEXT DEFAULT 'detection',
    danger_level    TEXT DEFAULT 'info',
    alarm_type      TEXT DEFAULT '',
    snapshot_jpeg   BLOB,
    original_jpeg   BLOB,
    processed_status TEXT DEFAULT 'unprocessed',
    processed_by    TEXT DEFAULT '',
    processed_opinion TEXT DEFAULT '',
    processed_time  TEXT DEFAULT '',
    alarm_time      TEXT NOT NULL,
    created_at      TEXT DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS idx_alarms_time    ON alarms(alarm_time DESC);
CREATE INDEX IF NOT EXISTS idx_alarms_species ON alarms(species);
CREATE INDEX IF NOT EXISTS idx_alarms_status  ON alarms(processed_status);
CREATE INDEX IF NOT EXISTS idx_alarms_level   ON alarms(danger_level);
CREATE INDEX IF NOT EXISTS idx_alarms_source  ON alarms(data_source);
"""


class AlarmDB:
    def __init__(self, max_records: int = 100_000):
        os.makedirs(DB_DIR, exist_ok=True)
        self.max_records = max_records
        self._lock = threading.Lock()
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        with self._lock:
            conn = self._get_conn()
            conn.executescript(SCHEMA)
            conn.commit()
            conn.close()

    def insert(self, record: dict) -> int:
        bbox = record.get("bbox", [0, 0, 0, 0])
        with self._lock:
            conn = self._get_conn()
            c = conn.execute("""
                INSERT INTO alarms (camera_id, camera_name, data_source, ip_address,
                    species, confidence, bbox_x1, bbox_y1, bbox_x2, bbox_y2,
                    length_cm, count, detection_type, danger_level, alarm_type,
                    snapshot_jpeg, original_jpeg, alarm_time)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                record.get("camera_id", 1),
                record.get("camera_name", ""),
                record.get("data_source", "rtsp"),
                record.get("ip_address", ""),
                record.get("species", ""),
                round(float(record.get("confidence", 0)), 3),
                int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]),
                round(float(record.get("length_cm", 0)), 1),
                int(record.get("count", 1)),
                record.get("detection_type", "detection"),
                record.get("danger_level", "info"),
                record.get("alarm_type", ""),
                record.get("snapshot_jpeg"),
                record.get("original_jpeg"),
                record.get("alarm_time", time.strftime("%Y-%m-%d %H:%M:%S")),
            ))
            conn.commit()
            row_id = c.lastrowid
            # Prune by record count
            count = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if count > self.max_records:
                excess = count - self.max_records
                conn.execute(
                    "DELETE FROM alarms WHERE id IN (SELECT id FROM alarms ORDER BY alarm_time ASC LIMIT ?)",
                    (excess,))
                conn.commit()
            # Prune by disk usage if storage is tight
            self._prune_by_disk(conn)
            conn.close()
            return row_id

    def query(self, filters: dict, limit: int = 50, offset: int = 0):
        with self._lock:
            conn = self._get_conn()
            where = ["1=1"]
            params: list = []

            if filters.get("data_source"):
                where.append("data_source = ?")
                params.append(filters["data_source"])
            if filters.get("detection_type"):
                where.append("detection_type = ?")
                params.append(filters["detection_type"])
            if filters.get("danger_level"):
                where.append("danger_level = ?")
                params.append(filters["danger_level"])
            if filters.get("processed_status"):
                where.append("processed_status = ?")
                params.append(filters["processed_status"])
            if filters.get("species"):
                where.append("species = ?")
                params.append(filters["species"])
            if filters.get("camera_name"):
                where.append("camera_name = ?")
                params.append(filters["camera_name"])
            if filters.get("start_time"):
                where.append("alarm_time >= ?")
                params.append(filters["start_time"])
            if filters.get("end_time"):
                where.append("alarm_time <= ?")
                params.append(filters["end_time"])
            if filters.get("search"):
                where.append("(species LIKE ? OR camera_name LIKE ?)")
                q = f"%{filters['search']}%"
                params.extend([q, q])

            where_clause = " AND ".join(where)
            count_row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM alarms WHERE {where_clause}", params
            ).fetchone()
            total = count_row["cnt"]

            rows = conn.execute(
                f"SELECT * FROM alarms WHERE {where_clause} ORDER BY alarm_time DESC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            conn.close()
            return total, [dict(r) for r in rows]

    def get_by_id(self, alarm_id: int):
        with self._lock:
            conn = self._get_conn()
            row = conn.execute("SELECT * FROM alarms WHERE id = ?", (alarm_id,)).fetchone()
            conn.close()
            return dict(row) if row else None

    def process(self, alarm_id: int, status: str, handler: str = "",
                opinion: str = "") -> bool:
        with self._lock:
            conn = self._get_conn()
            conn.execute("""
                UPDATE alarms SET processed_status=?, processed_by=?,
                    processed_opinion=?, processed_time=?
                WHERE id=?
            """, (status, handler, opinion,
                  time.strftime("%Y-%m-%d %H:%M:%S"), alarm_id))
            conn.commit()
            ok = conn.total_changes > 0
            conn.close()
            return ok

    def batch_process(self, ids: list[int], status: str, handler: str = "",
                      opinion: str = "") -> int:
        with self._lock:
            conn = self._get_conn()
            now = time.strftime("%Y-%m-%d %H:%M:%S")
            conn.executemany("""
                UPDATE alarms SET processed_status=?, processed_by=?,
                    processed_opinion=?, processed_time=?
                WHERE id=?
            """, [(status, handler, opinion, now, aid) for aid in ids])
            conn.commit()
            n = conn.total_changes
            conn.close()
            return n

    def batch_delete(self, ids: list[int]) -> int:
        with self._lock:
            conn = self._get_conn()
            conn.executemany("DELETE FROM alarms WHERE id=?", [(aid,) for aid in ids])
            conn.commit()
            n = conn.total_changes
            conn.close()
            return n

    def get_statistics(self):
        with self._lock:
            conn = self._get_conn()
            total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            unprocessed = conn.execute(
                "SELECT COUNT(*) FROM alarms WHERE processed_status='unprocessed'"
            ).fetchone()[0]
            conn.close()
            return {"total": total, "unprocessed": unprocessed}

    @staticmethod
    def get_db_size_mb() -> float:
        """Return the alarm DB file size in MB."""
        try:
            return os.path.getsize(DB_PATH) / (1024 * 1024)
        except OSError:
            return 0.0

    @staticmethod
    def get_disk_usage():
        """Return disk usage stats for the data partition.
        Returns dict with total_gb, used_gb, free_gb, used_pct, db_size_mb.
        """
        try:
            stat = shutil.disk_usage(DB_DIR)
            total_gb = round(stat.total / (1024 ** 3), 1)
            used_gb = round(stat.used / (1024 ** 3), 1)
            free_gb = round(stat.free / (1024 ** 3), 1)
            used_pct = round(stat.used / stat.total * 100, 1)
            db_size = AlarmDB.get_db_size_mb()
            return {
                "total_gb": total_gb,
                "used_gb": used_gb,
                "free_gb": free_gb,
                "used_pct": used_pct,
                "db_size_mb": round(db_size, 1),
                "warn_pct": DISK_WARN_PCT,
                "prune_pct": DISK_PRUNE_PCT,
            }
        except Exception:
            return {
                "total_gb": 0, "used_gb": 0, "free_gb": 0,
                "used_pct": 0, "db_size_mb": 0,
                "warn_pct": DISK_WARN_PCT, "prune_pct": DISK_PRUNE_PCT,
            }

    def _prune_by_disk(self, conn: sqlite3.Connection):
        """Auto-prune oldest records until disk usage falls below target threshold.
        Called after insert when disk usage exceeds DISK_PRUNE_PCT.
        """
        try:
            used_pct = shutil.disk_usage(DB_DIR).used / shutil.disk_usage(DB_DIR).total * 100
        except Exception:
            return

        if used_pct < DISK_PRUNE_PCT:
            return

        # Delete oldest 10% of records at a time until disk is below target
        for _ in range(20):  # safety limit
            try:
                used_pct = shutil.disk_usage(DB_DIR).used / shutil.disk_usage(DB_DIR).total * 100
            except Exception:
                break
            if used_pct <= PRUNE_TARGET_PCT:
                break
            # Delete oldest 10% (processing unprocessed records last)
            total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            batch = max(int(total * 0.1), 50)
            # Prefer deleting already-processed records first
            conn.execute(
                "DELETE FROM alarms WHERE id IN ("
                "  SELECT id FROM alarms WHERE processed_status != 'unprocessed'"
                "  ORDER BY alarm_time ASC LIMIT ?"
                ")", (batch,))
            deleted = conn.total_changes
            if deleted < batch:
                # Also delete oldest unprocessed if needed
                conn.execute(
                    "DELETE FROM alarms WHERE id IN ("
                    "  SELECT id FROM alarms ORDER BY alarm_time ASC LIMIT ?"
                    ")", (batch - deleted,))
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.commit()

    def cleanup_old_records(self, keep_days: int = 30) -> int:
        """Delete records older than keep_days. Returns number deleted."""
        with self._lock:
            conn = self._get_conn()
            cutoff = time.strftime(
                "%Y-%m-%d %H:%M:%S",
                time.localtime(time.time() - keep_days * 86400))
            conn.execute(
                "DELETE FROM alarms WHERE alarm_time < ?", (cutoff,))
            deleted = conn.total_changes
            if deleted > 0:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.commit()
            conn.close()
            return deleted

    def cleanup_by_count(self, keep_count: int = 10_000) -> int:
        """Keep only the latest keep_count records, delete the rest.
        Uses ID-range-based batching for fast deletion on large databases."""
        with self._lock:
            conn = self._get_conn()
            total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if total <= keep_count:
                conn.close()
                return 0

            # Find the id threshold using alarm_time ordering
            row = conn.execute(
                "SELECT id FROM alarms ORDER BY alarm_time DESC LIMIT 1 OFFSET ?",
                (keep_count - 1,)
            ).fetchone()
            if not row:
                conn.close()
                return 0

            cutoff_id = row["id"]

            # Find min id below cutoff for range-based batching
            min_row = conn.execute(
                "SELECT MIN(id) FROM alarms WHERE id < ?", (cutoff_id,)
            ).fetchone()
            min_id = min_row[0] if min_row else None
            if min_id is None:
                conn.close()
                return 0

            # Delete in id-range batches (uses PK index, no LIMIT needed)
            total_deleted = 0
            step = 5000
            lo = min_id
            while lo < cutoff_id:
                hi = min(lo + step, cutoff_id + 1)
                conn.execute(
                    "DELETE FROM alarms WHERE id >= ? AND id < ?", (lo, hi))
                batch = conn.total_changes
                total_deleted += batch
                conn.commit()
                if batch == 0:
                    lo += step  # skip empty ranges
                else:
                    lo = hi
                if total_deleted % 15000 == 0:
                    conn.execute("PRAGMA wal_checkpoint(PASSIVE)")

            # Trim any excess at the cutoff boundary
            current = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if current > keep_count:
                excess = current - keep_count
                conn.execute(
                    "DELETE FROM alarms WHERE id IN ("
                    "  SELECT id FROM alarms ORDER BY alarm_time ASC LIMIT ?"
                    ")", (excess,))
                total_deleted += conn.total_changes

            if total_deleted > 0:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.commit()
            conn.close()
            return total_deleted

    def rebuild_compact(self) -> dict:
        """Rebuild the database file to reclaim disk space from deleted records.
        Reads all records into memory, deletes the DB file, creates a fresh DB,
        and reinserts. This instantly frees space that VACUUM can't (due to disk
        constraints). Only safe when record count is small (< 10000)."""
        with self._lock:
            conn = self._get_conn()
            total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if total > 10000:
                conn.close()
                return {"error": f"too many records ({total}) for compact rebuild, use cleanup first"}

            db_size_before = os.path.getsize(DB_PATH) / (1024 * 1024)

            # Read all records into memory (without BLOBs for speed, then re-fetch)
            rows = conn.execute(
                "SELECT id, camera_id, camera_name, data_source, ip_address, "
                "species, confidence, bbox_x1, bbox_y1, bbox_x2, bbox_y2, "
                "length_cm, count, detection_type, danger_level, alarm_type, "
                "snapshot_jpeg, original_jpeg, processed_status, processed_by, "
                "processed_opinion, processed_time, alarm_time, created_at "
                "FROM alarms ORDER BY alarm_time DESC"
            ).fetchall()
            records = [dict(r) for r in rows]
            conn.close()

        # Close all connections and rebuild
        import gc
        gc.collect()

        # Rename old DB
        backup_path = DB_PATH + ".old"
        if os.path.exists(backup_path):
            os.remove(backup_path)
        os.rename(DB_PATH, backup_path)

        try:
            # Create fresh DB
            os.makedirs(DB_DIR, exist_ok=True)
            conn = sqlite3.connect(DB_PATH)
            conn.executescript(SCHEMA)
            conn.commit()

            # Reinsert records
            for rec in records:
                rec.pop("id", None)  # let SQLite auto-assign
                bbox = [
                    rec.get("bbox_x1", 0), rec.get("bbox_y1", 0),
                    rec.get("bbox_x2", 0), rec.get("bbox_y2", 0),
                ]
                conn.execute("""
                    INSERT INTO alarms (camera_id, camera_name, data_source, ip_address,
                        species, confidence, bbox_x1, bbox_y1, bbox_x2, bbox_y2,
                        length_cm, count, detection_type, danger_level, alarm_type,
                        snapshot_jpeg, original_jpeg, processed_status, processed_by,
                        processed_opinion, processed_time, alarm_time, created_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    rec.get("camera_id", 1),
                    rec.get("camera_name", ""),
                    rec.get("data_source", "rtsp"),
                    rec.get("ip_address", ""),
                    rec.get("species", ""),
                    rec.get("confidence", 0),
                    bbox[0], bbox[1], bbox[2], bbox[3],
                    rec.get("length_cm", 0),
                    rec.get("count", 1),
                    rec.get("detection_type", "detection"),
                    rec.get("danger_level", "info"),
                    rec.get("alarm_type", ""),
                    rec.get("snapshot_jpeg"),
                    rec.get("original_jpeg"),
                    rec.get("processed_status", "unprocessed"),
                    rec.get("processed_by", ""),
                    rec.get("processed_opinion", ""),
                    rec.get("processed_time", ""),
                    rec.get("alarm_time", ""),
                    rec.get("created_at", ""),
                ))

            conn.commit()
            conn.close()

            # Remove backup
            os.remove(backup_path)

            db_size_after = os.path.getsize(DB_PATH) / (1024 * 1024)
            return {
                "rebuilt": True,
                "records": len(records),
                "db_size_before_mb": round(db_size_before, 1),
                "db_size_after_mb": round(db_size_after, 1),
                "freed_mb": round(db_size_before - db_size_after, 1),
            }
        except Exception as e:
            # Restore backup on failure
            if os.path.exists(DB_PATH):
                os.remove(DB_PATH)
            os.rename(backup_path, DB_PATH)
            return {"error": str(e)}

    # ---- Background cleanup with status tracking ----

    _cleanup_status: dict = {}  # class-level: shared across instances

    @classmethod
    def get_cleanup_status(cls) -> dict:
        """Return current cleanup operation status."""
        base = {"running": False, "progress": 0, "phase": "idle",
                "deleted": 0, "total_before": 0, "error": ""}
        base.update(cls._cleanup_status)
        return base

    def start_cleanup_async(self, keep_days: int = 0, keep_count: int = 0):
        """Start background cleanup. Returns immediately with status tracking."""
        s = self.__class__._cleanup_status
        if s.get("running"):
            return {"error": "cleanup already in progress", "progress": s.get("progress", 0)}

        s["running"] = True
        s["progress"] = 0
        s["phase"] = "starting"
        s["deleted"] = 0
        s["total_before"] = 0
        s["error"] = ""

        def _run():
            try:
                s["phase"] = "counting"
                # Get current count for progress tracking
                with self._lock:
                    conn = self._get_conn()
                    total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
                    conn.close()
                s["total_before"] = total
                s["progress"] = 5

                deleted = 0
                if keep_days > 0:
                    s["phase"] = "deleting_by_age"
                    deleted += self.cleanup_old_records(keep_days)
                    s["deleted"] = deleted
                    s["progress"] = 50

                if keep_count > 0:
                    s["phase"] = "deleting_by_count"
                    # Do the delete in smaller steps, updating progress
                    deleted += self._cleanup_by_count_with_progress(keep_count)
                    s["deleted"] = deleted

                s["phase"] = "checkpoint"
                s["progress"] = 90

                # If DB is mostly empty after cleanup, rebuild to reclaim disk space
                current_total = 0
                try:
                    with self._lock:
                        conn = self._get_conn()
                        current_total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
                        conn.close()
                    if current_total < 10000:
                        db_mb = os.path.getsize(DB_PATH) / (1024 * 1024)
                        # Only rebuild if file is bloated (>10MB per record indicates bloat)
                        if db_mb > current_total * 1.5:
                            s["phase"] = "vacuum"
                            s["progress"] = 92
                            rebuild_result = self.rebuild_compact()
                            if "freed_mb" in rebuild_result:
                                s["freed_mb"] = rebuild_result["freed_mb"]
                except Exception:
                    pass

                # Try VACUUM only if enough free disk space
                try:
                    from shutil import disk_usage
                    stat = disk_usage(DB_DIR)
                    free_gb = stat.free / (1024 ** 3)
                    db_size_gb = os.path.getsize(DB_PATH) / (1024 ** 3)
                    # Only vacuum if free space > 2x current DB (for safety)
                    if free_gb > db_size_gb * 2 and db_size_gb > 0.5:
                        s["phase"] = "vacuum"
                        with self._lock:
                            conn = self._get_conn()
                            conn.execute("VACUUM")
                            conn.close()
                        s["freed_mb"] = round(db_size_gb * 1024 - os.path.getsize(DB_PATH) / (1024 * 1024), 1)
                except Exception:
                    pass

                s["phase"] = "done"
                s["progress"] = 100
            except Exception as e:
                s["error"] = str(e)
                s["phase"] = "error"
            finally:
                s["running"] = False

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return {"started": True, "message": "cleanup started in background"}

    def _cleanup_by_count_with_progress(self, keep_count: int) -> int:
        """Variant of cleanup_by_count that updates self._cleanup_status progress."""
        s = self.__class__._cleanup_status
        with self._lock:
            conn = self._get_conn()
            total = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if total <= keep_count:
                conn.close()
                return 0

            row = conn.execute(
                "SELECT id FROM alarms ORDER BY alarm_time DESC LIMIT 1 OFFSET ?",
                (keep_count - 1,)
            ).fetchone()
            if not row:
                conn.close()
                return 0

            cutoff_id = row["id"]

            # Find min id below cutoff for range-based batching
            min_row = conn.execute(
                "SELECT MIN(id) FROM alarms WHERE id < ?", (cutoff_id,)
            ).fetchone()
            min_id = min_row[0] if min_row else None
            if min_id is None:
                conn.close()
                return 0

            total_deleted = 0
            step = 5000
            # Estimate total batches for progress
            to_delete_est = total - keep_count
            batches_est = max((to_delete_est + step - 1) // step, 1)

            batch_num = 0
            lo = min_id
            while lo < cutoff_id:
                hi = min(lo + step, cutoff_id + 1)
                conn.execute(
                    "DELETE FROM alarms WHERE id >= ? AND id < ?", (lo, hi))
                batch = conn.total_changes
                total_deleted += batch
                conn.commit()
                batch_num += 1
                s["progress"] = min(5 + int(80 * batch_num / batches_est), 85)
                s["deleted"] = total_deleted

                if batch == 0:
                    lo += step
                else:
                    lo = hi
                if total_deleted % 15000 == 0:
                    conn.execute("PRAGMA wal_checkpoint(PASSIVE)")

            # Trim excess
            current = conn.execute("SELECT COUNT(*) FROM alarms").fetchone()[0]
            if current > keep_count:
                excess = current - keep_count
                conn.execute(
                    "DELETE FROM alarms WHERE id IN ("
                    "  SELECT id FROM alarms ORDER BY alarm_time ASC LIMIT ?"
                    ")", (excess,))
                total_deleted += conn.total_changes
                s["deleted"] = total_deleted

            if total_deleted > 0:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.commit()
            conn.close()
            return total_deleted


# Singleton
alarm_db: AlarmDB | None = None


def get_alarm_db() -> AlarmDB:
    global alarm_db
    if alarm_db is None:
        alarm_db = AlarmDB()
    return alarm_db
