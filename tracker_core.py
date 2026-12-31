import threading
import json
import os
import sys
import time
import ctypes
import sqlite3
import math
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple, Optional

import psutil

APP_NAME = "WorkTracker"
APP_VERSION = "1.8.0"

CURRENT_SCHEMA_VERSION = 4

REQUIRED_TABLES = {
    "settings", "tasks", "processes", "sessions",
    "idle_intervals", "todos", "diary", "fg_sessions", "system_logs"
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS settings(
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at REAL NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS processes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    match_type TEXT NOT NULL DEFAULT 'name',
    path TEXT DEFAULT '',
    alias TEXT DEFAULT '',
    deleted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    start_ts REAL NOT NULL,
    end_ts REAL
);
CREATE TABLE IF NOT EXISTS idle_intervals(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_ts REAL NOT NULL,
    end_ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS todos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    important INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    completed_at REAL,
    done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS diary(
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    PRIMARY KEY(task_id, process_id, date)
);
CREATE INDEX IF NOT EXISTS idx_sessions_task_time
    ON sessions(task_id, start_ts, end_ts);
CREATE INDEX IF NOT EXISTS idx_processes_task
    ON processes(task_id, deleted);
CREATE INDEX IF NOT EXISTS idx_todos_task
    ON todos(task_id, done);
CREATE TABLE IF NOT EXISTS fg_sessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    start_ts REAL NOT NULL,
    end_ts REAL
);
CREATE INDEX IF NOT EXISTS idx_fg_sessions_task_time
    ON fg_sessions(task_id, start_ts, end_ts);
CREATE TABLE IF NOT EXISTS system_logs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER,
    ts REAL NOT NULL,
    event_type TEXT NOT NULL,
    process_id INTEGER,
    detail TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_system_logs_task_ts
    ON system_logs(task_id, ts);
"""


def app_data_dir() -> str:
    base = os.getenv("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "WorkTracker")
    os.makedirs(d, exist_ok=True)
    return d


CONFIG_FILE_NAME = "config.json"


def config_path() -> str:
    return os.path.join(app_data_dir(), CONFIG_FILE_NAME)


def load_config() -> dict:
    p = config_path()
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def save_config(data: dict):
    p = config_path()
    tmp = p + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass


def db_path() -> str:
    cfg = load_config()
    p = cfg.get("db_path")
    if p:
        try:
            return os.path.abspath(p)
        except Exception:
            pass
    return os.path.join(app_data_dir(), "work_tracker_data.db")


_main_log_lock = threading.Lock()


def logs_dir() -> str:
    dbp = os.path.abspath(db_path())
    return os.path.join(os.path.dirname(dbp), "logs")


def main_log_path(d: Optional[date] = None) -> str:
    d = d or date.today()
    return os.path.join(logs_dir(), d.strftime("%Y-%m-%d.log"))


def log_main_event(category: str, message: str):
    try:
        now = datetime.now()
        ts = now.strftime("%Y-%m-%d %H:%M:%S.") + f"{now.microsecond // 1000:03d}"
        line = f"[{ts}] [{category}] {message}\n"

        path = main_log_path(now.date())
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        with _main_log_lock:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
    except Exception:
        pass


def cleanup_old_logs(db: Optional["DB"] = None):
    """清理超过保留期限的日志文件与数据库 system_logs 记录。"""
    try:
        own_db = False
        if db is None:
            db = DB(db_path(), init_schema=False)
            own_db = True

        try:
            days = int(db.get_setting("log_retention_days", "7") or 7)
        except Exception:
            days = 7
        days = max(1, days)

        cutoff_date = date.today() - timedelta(days=days)
        cutoff_ts = day_start_ts(cutoff_date)

        ldir = logs_dir()
        if os.path.isdir(ldir):
            for fn in os.listdir(ldir):
                if not fn.lower().endswith(".log"):
                    continue
                try:
                    file_date = datetime.strptime(fn[:10], "%Y-%m-%d").date()
                    if file_date < cutoff_date:
                        os.remove(os.path.join(ldir, fn))
                except Exception:
                    pass

        try:
            db.cleanup_system_logs(cutoff_ts)
        except Exception:
            pass

        if own_db:
            db.close()
    except Exception:
        pass


def set_db_path(path: str):
    cfg = load_config()
    cfg["db_path"] = os.path.abspath(path)
    save_config(cfg)


def now_ts() -> float:
    return time.time()


def ts_to_date(ts: float) -> date:
    return datetime.fromtimestamp(ts).date()


def day_start_ts(d: date) -> float:
    return datetime(d.year, d.month, d.day, 0, 0, 0).timestamp()


def day_end_ts(d: date) -> float:
    return day_start_ts(d + timedelta(days=1))


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def add_months(d: date, n: int) -> date:
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    return date(y, m, 1)


def fmt_hms(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m {s}s"


def fmt_dhms(seconds: float) -> str:
    seconds = max(0, int(seconds))
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, _ = divmod(rem, 60)
    return f"{d}天 {h}小时 {m}分钟"


def fmt_date(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y/%m/%d")


def norm_proc_name(name: str) -> str:
    n = (name or "").strip().lower()
    if n.endswith(".exe"):
        n = n[:-4]
    return n


def display_proc_name(name: str) -> str:
    s = (name or "").strip()
    if s.lower().endswith(".exe"):
        s = s[:-4]
    return s


def proc_display_name(p_or_name, alias=None) -> str:
    if isinstance(p_or_name, str):
        name = p_or_name
        a = (alias or "").strip()
    else:
        try:
            name = p_or_name["name"] or ""
        except Exception:
            name = ""
        try:
            a = (p_or_name["alias"] or "").strip()
        except Exception:
            a = (alias or "").strip()
    return a if a else display_proc_name(name)



def merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not intervals:
        return []
    arr = sorted((min(a, b), max(a, b)) for a, b in intervals if b > a)
    res = []
    for s, e in arr:
        if not res or s > res[-1][1]:
            res.append([s, e])
        else:
            if e > res[-1][1]:
                res[-1][1] = e
    return [(s, e) for s, e in res]


def union_length(intervals: List[Tuple[float, float]]) -> float:
    return sum(e - s for s, e in merge_intervals(intervals))


def overlap_length(a: List[Tuple[float, float]], b: List[Tuple[float, float]]) -> float:
    a = merge_intervals(a)
    b = merge_intervals(b)
    i = j = 0
    total = 0.0
    while i < len(a) and j < len(b):
        s = max(a[i][0], b[j][0])
        e = min(a[i][1], b[j][1])
        if e > s:
            total += e - s
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return total


def subtract_idle(session_iv: List[Tuple[float, float]],
                  idle_iv: List[Tuple[float, float]]) -> float:
    merged_s = merge_intervals(session_iv)
    merged_i = merge_intervals(idle_iv)
    total = sum(e - s for s, e in merged_s)
    return max(0.0, total - overlap_length(merged_s, merged_i))


def compute_bucket_stats(sessions, fg_sessions, idle, bs: float, be: float):
    by_proc: Dict[int, List[Tuple[float, float]]] = {}
    all_iv = []
    for r in sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            by_proc.setdefault(r["process_id"], []).append((s, e))
            all_iv.append((s, e))

    idle_iv = []
    for r in idle:
        s = max(r["start_ts"], bs)
        e = min(r["end_ts"], be)
        if e > s:
            idle_iv.append((s, e))

    total = subtract_idle(all_iv, idle_iv)
    per = {pid: subtract_idle(iv, idle_iv) for pid, iv in by_proc.items()}

    fg_by_proc: Dict[int, List[Tuple[float, float]]] = {}
    fg_all_iv = []
    for r in fg_sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            fg_by_proc.setdefault(r["process_id"], []).append((s, e))
            fg_all_iv.append((s, e))

    fg_total = subtract_idle(fg_all_iv, idle_iv)
    fg_per = {pid: subtract_idle(iv, idle_iv) for pid, iv in fg_by_proc.items()}
    return total, per, fg_total, fg_per


def week_start_date(d: date, week_start: str = "mon") -> date:
    if week_start == "sun":
        offset = (d.weekday() + 1) % 7
        return d - timedelta(days=offset)
    return d - timedelta(days=d.weekday())


def fmt_delta_compact(seconds: float) -> str:
    seconds = int(round(abs(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m}m {s}s"
    if m > 0:
        return f"{m}m {s}s"
    return f"{s}s"


def split_intervals_by_day(rows, min_day: date, max_day: date):
    buckets: Dict[date, List[Tuple[float, float]]] = {}
    if max_day < min_day:
        return buckets
    min_ts = day_start_ts(min_day)
    max_ts = day_end_ts(max_day)
    for r in rows:
        s = max(r["start_ts"], min_ts)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, max_ts)
        if e <= s:
            continue
        cur = ts_to_date(s)
        last = ts_to_date(e - 1e-6)
        while cur <= last:
            bs = day_start_ts(cur)
            be = day_end_ts(cur)
            ss = max(s, bs)
            ee = min(e, be)
            if ee > ss:
                buckets.setdefault(cur, []).append((ss, ee))
            cur += timedelta(days=1)
    return buckets


def total_in_range(sessions, idle, bs: float, be: float) -> float:
    if be <= bs:
        return 0.0
    all_iv = []
    for r in sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            all_iv.append((s, e))
    idle_iv = []
    for r in idle:
        s = max(r["start_ts"], bs)
        e = min(r["end_ts"], be)
        if e > s:
            idle_iv.append((s, e))
    return subtract_idle(all_iv, idle_iv)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_last_input_time() -> float:
    if os.name != "nt":
        return time.time()
    try:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
            return time.time()
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return time.time() - millis / 1000.0
    except Exception:
        return time.time()


def get_foreground_process() -> Tuple[str, str]:
    if os.name != "nt":
        return "", ""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "", ""
        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == 0:
            return "", ""
        p = psutil.Process(pid.value)
        name = p.name() or ""
        try:
            exe = p.exe() or ""
        except Exception:
            exe = ""
        return name, exe
    except Exception:
        return "", ""


def _get_real_exe_path_for_autostart() -> str:
    if os.name == "nt":
        try:
            buf = ctypes.create_unicode_buffer(32768)
            n = ctypes.windll.kernel32.GetModuleFileNameW(None, buf, 32768)
            if n > 0 and buf.value and os.path.isfile(buf.value):
                return os.path.abspath(buf.value)
        except Exception:
            pass
    return os.path.abspath(sys.argv[0])


def set_autostart(enabled: bool):
    if os.name != "nt":
        return
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE
        )
        if enabled:
            is_packaged = (
                getattr(sys, "frozen", False)
                or "__compiled__" in globals()
                or getattr(sys, "compiled", False)
                or (
                    sys.argv
                    and os.path.abspath(sys.argv[0]).lower().endswith(".exe")
                )
            )

            if is_packaged:
                exe_path = _get_real_exe_path_for_autostart()
                cmd = f'"{exe_path}"'
            else:
                exe = sys.executable
                pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
                if os.path.exists(pythonw):
                    exe = pythonw
                script = os.path.abspath(sys.argv[0])
                cmd = f'"{exe}" "{script}"'

            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception:
        pass


def resolve_shortcut_or_exe(path: str) -> str:
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return ""
    if not path.lower().endswith(".lnk"):
        return path

    try:
        import subprocess
        escaped = path.replace("'", "''")
        ps = (
            "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "$s.TargetPath"
        ) % escaped
        kwargs = dict(
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=8,
        )
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-Command", ps],
            **kwargs
        )
        target = (res.stdout or "").strip().strip('"')
        if target and os.path.exists(target):
            return target
    except Exception:
        pass
    return ""


class DB:
    def __init__(self, path: str, init_schema: bool = True):
        self.path = path
        self.first_run = False
        self.recovered = False
        self.recovered_backup = ""

        folder = os.path.dirname(os.path.abspath(path))
        if folder:
            os.makedirs(folder, exist_ok=True)

        file_existed = os.path.exists(path) and os.path.getsize(path) > 0
        if not file_existed:
            self.first_run = True

        try:
            self.conn = sqlite3.connect(path)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.conn.execute("PRAGMA busy_timeout=5000")
            self.conn.execute("PRAGMA synchronous=NORMAL")
            if init_schema:
                self.conn.execute("PRAGMA journal_mode=WAL")
                self.init()
        except sqlite3.DatabaseError as e:
            if not init_schema:
                raise
            self._recover_corrupt_db(e)

    def close(self):
        try:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        try:
            self.conn.commit()
        except Exception:
            pass
        try:
            self.conn.close()
        except Exception:
            pass

    def _recover_corrupt_db(self, error):
        try:
            if getattr(self, "conn", None):
                self.conn.close()
        except Exception:
            pass
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = f"{self.path}.corrupt_{ts}.bak"
        try:
            if os.path.exists(self.path):
                os.replace(self.path, backup)
                self.recovered_backup = backup
        except Exception:
            self.recovered_backup = ""
        self.recovered = True
        self.first_run = True
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.init()

    def _existing_tables(self):
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return {r["name"] for r in rows}

    def init(self):
        before = self._existing_tables()
        was_new_or_missing = (not before) or bool(REQUIRED_TABLES - before)
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

        try:
            cols = {r[1] for r in self.conn.execute("PRAGMA table_info(processes)").fetchall()}
            if "alias" not in cols:
                self.conn.execute("ALTER TABLE processes ADD COLUMN alias TEXT DEFAULT ''")
                self.conn.commit()
        except Exception:
            pass

        after = self._existing_tables()
        missing = REQUIRED_TABLES - after
        if missing:
            raise RuntimeError(f"数据库初始化失败，缺少表：{sorted(missing)}")

        if was_new_or_missing or self.first_run:
            self._init_default_settings()
            self.set_setting("first_run_done", "1")
            self.set_setting("schema_version", str(CURRENT_SCHEMA_VERSION))
        else:
            ver = int(self.get_setting("schema_version", "0") or 0)
            if ver < CURRENT_SCHEMA_VERSION:
                self._migrate(ver)
                self.set_setting("schema_version", str(CURRENT_SCHEMA_VERSION))

    def _init_default_settings(self):
        defaults = {
            "idle_threshold_min": "5",
            "close_behavior": "ask",
            "autostart": "0",
            "week_start": "mon",
            "card_scroll_interval": "3",
            "avg_prorate": "1",
            "log_retention_days": "7",
            "tray_notify": "1",
        }
        for k, v in defaults.items():
            self.conn.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                (k, v)
            )
        self.conn.commit()

    def _migrate(self, old_version: int):
        if old_version < 1:
            self._init_default_settings()
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        r = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def set_setting(self, key: str, value: str):
        self.conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value))
        )
        self.conn.commit()

    def get_tasks(self):
        return self.conn.execute(
            "SELECT * FROM tasks ORDER BY sort_order ASC, id ASC"
        ).fetchall()

    def get_task(self, task_id: int):
        return self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()

    def create_task(self, name: str) -> int:
        mx = self.conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM tasks").fetchone()[0]
        cur = self.conn.execute(
            "INSERT INTO tasks(name,created_at,sort_order) VALUES(?,?,?)",
            (name, now_ts(), mx + 1)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_task_name(self, task_id: int, name: str):
        self.conn.execute("UPDATE tasks SET name=? WHERE id=?", (name, task_id))
        self.conn.commit()

    def delete_task(self, task_id: int):
        self.conn.execute("DELETE FROM diary WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM todos WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM sessions WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM fg_sessions WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM system_logs WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM processes WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self.conn.commit()

    def move_task(self, task_id: int, action: str):
        tasks = list(self.get_tasks())
        ids = [t["id"] for t in tasks]
        if task_id not in ids:
            return
        idx = ids.index(task_id)
        if action == "top":
            new_ids = [task_id] + [i for i in ids if i != task_id]
        elif action == "bottom":
            new_ids = [i for i in ids if i != task_id] + [task_id]
        elif action == "left":
            if idx == 0:
                return
            ids[idx - 1], ids[idx] = ids[idx], ids[idx - 1]
            new_ids = ids
        elif action == "right":
            if idx == len(ids) - 1:
                return
            ids[idx + 1], ids[idx] = ids[idx], ids[idx + 1]
            new_ids = ids
        else:
            return
        for i, tid in enumerate(new_ids):
            self.conn.execute("UPDATE tasks SET sort_order=? WHERE id=?", (i, tid))
        self.conn.commit()

    def get_processes(self, task_id: int, include_deleted: bool = False):
        if include_deleted:
            return self.conn.execute(
                "SELECT * FROM processes WHERE task_id=? ORDER BY id ASC", (task_id,)
            ).fetchall()
        return self.conn.execute(
            "SELECT * FROM processes WHERE task_id=? AND deleted=0 ORDER BY id ASC", (task_id,)
        ).fetchall()

    def add_process(self, task_id: int, name: str, match_type: str, path: str = "", alias: str = "") -> int:
        cur = self.conn.execute(
            "INSERT INTO processes(task_id,name,match_type,path,alias,deleted) VALUES(?,?,?,?,?,0)",
            (task_id, name, match_type, path or "", alias or "")
        )
        self.conn.commit()
        return cur.lastrowid

    def update_process_deleted(self, process_id: int, deleted: int):
        self.conn.execute("UPDATE processes SET deleted=? WHERE id=?", (deleted, process_id))
        self.conn.commit()

    def update_process_alias(self, process_id: int, alias: str):
        self.conn.execute(
            "UPDATE processes SET alias=? WHERE id=?",
            (alias or "", process_id)
        )
        self.conn.commit()

    def get_all_active_processes(self):
        return self.conn.execute("""
            SELECT p.* FROM processes p
            JOIN tasks t ON t.id=p.task_id
            WHERE p.deleted=0
            ORDER BY p.id ASC
        """).fetchall()

    def create_session(self, task_id: int, process_id: int, start_ts: float) -> int:
        cur = self.conn.execute(
            "INSERT INTO sessions(task_id,process_id,start_ts,end_ts) VALUES(?,?,?,?)",
            (task_id, process_id, start_ts, start_ts)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_session_end(self, session_id: int, end_ts: float):
        self.conn.execute("UPDATE sessions SET end_ts=? WHERE id=?", (end_ts, session_id))
        self.conn.commit()

    def end_session(self, session_id: int, end_ts: float):
        self.update_session_end(session_id, end_ts)

    def fix_orphan_sessions(self, now: float):
        rows = self.conn.execute(
            "SELECT id, start_ts FROM sessions WHERE end_ts IS NULL"
        ).fetchall()
        for r in rows:
            end = min(now, r["start_ts"] + 2.0)
            self.conn.execute("UPDATE sessions SET end_ts=? WHERE id=?", (end, r["id"]))
        self.conn.commit()

    def list_runtime_sessions(
            self,
            task_id: Optional[int] = None,
            process_id: Optional[int] = None,
    ):
        """返回全部监控进程的运行时段，包含任务名与进程别名。"""
        sql = """
            SELECT s.id, s.task_id, s.process_id, s.start_ts, s.end_ts,
                   t.name AS task_name,
                   p.name AS process_name,
                   COALESCE(p.alias, '') AS process_alias,
                   COALESCE(p.deleted, 0) AS process_deleted
            FROM sessions AS s
            JOIN tasks AS t ON t.id = s.task_id
            JOIN processes AS p ON p.id = s.process_id
        """
        conditions = []
        params = []
        if task_id is not None:
            conditions.append("s.task_id=?")
            params.append(int(task_id))
        if process_id is not None:
            conditions.append("s.process_id=?")
            params.append(int(process_id))
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY s.start_ts DESC, s.id DESC"
        return self.conn.execute(sql, params).fetchall()

    def _validate_runtime_values(
            self,
            task_id: int,
            process_id: int,
            start_ts: float,
            end_ts: Optional[float],
    ):
        task = self.get_task(int(task_id))
        if task is None:
            raise ValueError("所选任务不存在")
        proc = self.conn.execute(
            "SELECT id, task_id FROM processes WHERE id=?",
            (int(process_id),),
        ).fetchone()
        if proc is None:
            raise ValueError("所选追踪进程不存在")
        if int(proc["task_id"]) != int(task_id):
            raise ValueError("所选追踪进程不属于该任务")
        try:
            start = float(start_ts)
            end = None if end_ts is None else float(end_ts)
        except (TypeError, ValueError):
            raise ValueError("开始时间和结束时间必须是有效的时间")
        if not math.isfinite(start) or (end is not None and not math.isfinite(end)):
            raise ValueError("开始时间和结束时间必须是有效的时间")
        if end is not None and end <= start:
            raise ValueError("结束时间必须晚于开始时间")
        return start, end

    def add_runtime_session(
            self,
            task_id: int,
            process_id: int,
            start_ts: float,
            end_ts: float,
    ) -> int:
        """新增一条运行时段；时间使用 Unix 时间戳（秒）。"""
        start, end = self._validate_runtime_values(
            task_id, process_id, start_ts, end_ts
        )
        try:
            cur = self.conn.execute(
                "INSERT INTO sessions(task_id,process_id,start_ts,end_ts) "
                "VALUES(?,?,?,?)",
                (int(task_id), int(process_id), start, end),
            )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return int(cur.lastrowid)

    def update_runtime_session(
            self,
            session_id: int,
            task_id: int,
            process_id: int,
            start_ts: float,
            end_ts: float,
    ):
        """修改一条运行时段。只更新 sessions，不会改动日志或日记。"""
        start, end = self._validate_runtime_values(
            task_id, process_id, start_ts, end_ts
        )
        try:
            cur = self.conn.execute(
                "UPDATE sessions SET task_id=?, process_id=?, start_ts=?, end_ts=? "
                "WHERE id=?",
                (int(task_id), int(process_id), start, end, int(session_id)),
            )
            if cur.rowcount == 0:
                raise ValueError("要修改的运行记录不存在，可能已被删除")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def delete_runtime_sessions(self, session_ids) -> int:
        """删除一条或多条运行时段，返回实际删除的行数。"""
        ids = []
        for value in session_ids or []:
            try:
                ids.append(int(value))
            except (TypeError, ValueError):
                continue
        ids = list(dict.fromkeys(ids))
        if not ids:
            return 0
        placeholders = ",".join("?" for _ in ids)
        try:
            cur = self.conn.execute(
                f"DELETE FROM sessions WHERE id IN ({placeholders})",
                ids,
            )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return int(cur.rowcount)

    def create_fg_session(self, task_id: int, process_id: int, start_ts: float) -> int:
        cur = self.conn.execute(
            "INSERT INTO fg_sessions(task_id,process_id,start_ts,end_ts) VALUES(?,?,?,?)",
            (task_id, process_id, start_ts, start_ts)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_fg_session_end(self, session_id: int, end_ts: float):
        self.conn.execute("UPDATE fg_sessions SET end_ts=? WHERE id=?", (end_ts, session_id))
        self.conn.commit()

    def end_fg_session(self, session_id: int, end_ts: float):
        self.update_fg_session_end(session_id, end_ts)

    def fix_orphan_fg_sessions(self, now: float):
        rows = self.conn.execute(
            "SELECT id, start_ts FROM fg_sessions WHERE end_ts IS NULL"
        ).fetchall()
        for r in rows:
            end = min(now, r["start_ts"] + 2.0)
            self.conn.execute("UPDATE fg_sessions SET end_ts=? WHERE id=?", (end, r["id"]))
        self.conn.commit()

    def add_idle(self, start_ts: float, end_ts: float):
        if end_ts > start_ts:
            self.conn.execute(
                "INSERT INTO idle_intervals(start_ts,end_ts) VALUES(?,?)",
                (start_ts, end_ts)
            )
            self.conn.commit()

    def stats_for_range(self, task_id: int, start_ts: float, end_ts: float):
        if end_ts <= start_ts:
            return 0.0, {}, 0.0, {}

        rows = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        by_proc: Dict[int, List[Tuple[float, float]]] = {}
        all_iv = []
        for r in rows:
            s = max(r["start_ts"], start_ts)
            raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
            e = min(raw_end, end_ts)
            if e > s:
                by_proc.setdefault(r["process_id"], []).append((s, e))
                all_iv.append((s, e))

        idle_rows = self.conn.execute("""
            SELECT start_ts, end_ts FROM idle_intervals
            WHERE start_ts < ? AND end_ts > ?
        """, (end_ts, start_ts)).fetchall()
        idle_iv = []
        for r in idle_rows:
            s = max(r["start_ts"], start_ts)
            e = min(r["end_ts"], end_ts)
            if e > s:
                idle_iv.append((s, e))

        total = subtract_idle(all_iv, idle_iv)
        per = {pid: subtract_idle(iv, idle_iv) for pid, iv in by_proc.items()}

        fg_rows = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM fg_sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        fg_by_proc: Dict[int, List[Tuple[float, float]]] = {}
        fg_all_iv = []
        for r in fg_rows:
            s = max(r["start_ts"], start_ts)
            raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
            e = min(raw_end, end_ts)
            if e > s:
                fg_by_proc.setdefault(r["process_id"], []).append((s, e))
                fg_all_iv.append((s, e))

        fg_total = subtract_idle(fg_all_iv, idle_iv)
        fg_per = {pid: subtract_idle(iv, idle_iv) for pid, iv in fg_by_proc.items()}
        return total, per, fg_total, fg_per

    def get_todos(self, task_id: int):
        return self.conn.execute(
            "SELECT * FROM todos WHERE task_id=? ORDER BY created_at ASC, id ASC", (task_id,)
        ).fetchall()

    def add_todo(self, task_id: int, content: str, important: bool):
        self.conn.execute(
            "INSERT INTO todos(task_id,content,important,created_at,done) VALUES(?,?,?,?,0)",
            (task_id, content, 1 if important else 0, now_ts())
        )
        self.conn.commit()

    def toggle_todo_done(self, todo_id: int, done: bool):
        if done:
            self.conn.execute(
                "UPDATE todos SET done=1, completed_at=? WHERE id=?",
                (now_ts(), todo_id)
            )
        else:
            self.conn.execute(
                "UPDATE todos SET done=0, completed_at=NULL WHERE id=?",
                (todo_id,)
            )
        self.conn.commit()

    def toggle_todo_important(self, todo_id: int, important: bool):
        self.conn.execute(
            "UPDATE todos SET important=? WHERE id=?",
            (1 if important else 0, todo_id)
        )
        self.conn.commit()

    def delete_todo(self, todo_id: int):
        self.conn.execute("DELETE FROM todos WHERE id=?", (todo_id,))
        self.conn.commit()

    def get_diary(self, task_id: int, process_id: int, d: str):
        r = self.conn.execute(
            "SELECT content FROM diary WHERE task_id=? AND process_id=? AND date=?",
            (task_id, process_id, d)
        ).fetchone()
        return r["content"] if r else None

    def set_diary(self, task_id: int, process_id: int, d: str, content: str):
        self.conn.execute("""
            INSERT INTO diary(task_id,process_id,date,content) VALUES(?,?,?,?)
            ON CONFLICT(task_id,process_id,date) DO UPDATE SET content=excluded.content
        """, (task_id, process_id, d, content))
        self.conn.commit()

    def delete_diary(self, task_id: int, process_id: int, d: str):
        self.conn.execute(
            "DELETE FROM diary WHERE task_id=? AND process_id=? AND date=?",
            (task_id, process_id, d)
        )
        self.conn.commit()

    def add_log(self, task_id, event_type: str, process_id=None, detail: str = ""):
        self.conn.execute(
            "INSERT INTO system_logs(task_id, ts, event_type, process_id, detail) "
            "VALUES(?,?,?,?,?)",
            (task_id, now_ts(), event_type, process_id, detail)
        )
        self.conn.commit()

    def get_logs(self, task_id: int, limit: int = 200):
        return self.conn.execute("""
            SELECT * FROM system_logs
            WHERE task_id=? OR task_id IS NULL
            ORDER BY ts DESC, id DESC
            LIMIT ?
        """, (task_id, limit)).fetchall()

    def get_logs_today(self, task_id: int, process_id: Optional[int] = None, limit: int = 500):
        start_ts = day_start_ts(date.today())
        end_ts = day_end_ts(date.today())
        sql = """
            SELECT * FROM system_logs
            WHERE (task_id=? OR task_id IS NULL)
              AND ts >= ? AND ts < ?
        """
        params = [task_id, start_ts, end_ts]
        if process_id is not None:
            sql += " AND process_id=?"
            params.append(process_id)
        sql += " ORDER BY ts DESC, id DESC LIMIT ?"
        params.append(limit)
        return self.conn.execute(sql, params).fetchall()

    def count_logs(
            self,
            task_id: int,
            process_id: Optional[int] = None,
            start_ts: Optional[float] = None,
            end_ts: Optional[float] = None,
    ) -> int:
        sql = "SELECT COUNT(*) FROM system_logs WHERE (task_id=? OR task_id IS NULL)"
        params = [task_id]
        if process_id is not None:
            sql += " AND process_id=?"
            params.append(process_id)
        if start_ts is not None:
            sql += " AND ts >= ?"
            params.append(start_ts)
        if end_ts is not None:
            sql += " AND ts < ?"
            params.append(end_ts)
        return int(self.conn.execute(sql, params).fetchone()[0])

    def get_logs_page(
            self,
            task_id: int,
            offset: int = 0,
            limit: int = 100,
            process_id: Optional[int] = None,
            start_ts: Optional[float] = None,
            end_ts: Optional[float] = None,
    ):
        sql = """
              SELECT * \
              FROM system_logs
              WHERE (task_id = ? OR task_id IS NULL) \
              """
        params = [task_id]
        if process_id is not None:
            sql += " AND process_id=?"
            params.append(process_id)
        if start_ts is not None:
            sql += " AND ts >= ?"
            params.append(start_ts)
        if end_ts is not None:
            sql += " AND ts < ?"
            params.append(end_ts)
        sql += " ORDER BY ts DESC, id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        return self.conn.execute(sql, params).fetchall()

    def cleanup_system_logs(self, cutoff_ts: float):
        self.conn.execute("DELETE FROM system_logs WHERE ts < ?", (cutoff_ts,))
        self.conn.commit()

    def fetch_stats_rows(self, task_id: int, start_ts: float, end_ts: float):
        sessions = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        fg_sessions = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM fg_sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        idle = self.conn.execute("""
            SELECT start_ts, end_ts FROM idle_intervals
            WHERE start_ts < ? AND end_ts > ?
        """, (end_ts, start_ts)).fetchall()
        return sessions, fg_sessions, idle
