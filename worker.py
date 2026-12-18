import time
import psutil

from tracker_core import (
    DB, db_path, now_ts,
    norm_proc_name, display_proc_name,
    get_foreground_process,
)


class TaskWorker:
    def __init__(self, task_id: int):
        self.task_id = task_id
        self.db = DB(db_path(), init_schema=False)
        self.active = {}
        self.fg_active = {}
        self.active_names = {}
        self.fg_names = {}

    def cleanup(self):
        now = now_ts()
        for sid in list(self.active.values()):
            try:
                self.db.end_session(sid, now)
            except Exception:
                pass
        self.active.clear()
        self.active_names.clear()

        for sid in list(self.fg_active.values()):
            try:
                self.db.end_fg_session(sid, now)
            except Exception:
                pass
        self.fg_active.clear()
        self.fg_names.clear()

    def tick(self) -> bool:
        if self.db.get_task(self.task_id) is None:
            return False

        now = now_ts()
        procs = list(self.db.get_processes(self.task_id, include_deleted=False))

        running_names = set()
        running_paths = set()
        for p in psutil.process_iter(["name", "exe"]):
            try:
                name = p.info.get("name") or ""
                if name:
                    running_names.add(norm_proc_name(name))
                exe = p.info.get("exe") or ""
                if exe:
                    import os
                    running_paths.add(os.path.normcase(exe).lower())
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        active_keys = set()
        for proc in procs:
            key = proc["id"]
            if proc["match_type"] == "path":
                import os
                target = os.path.normcase(proc["path"] or "").lower()
                matched = bool(target) and target in running_paths
            else:
                target = norm_proc_name(proc["name"] or "")
                matched = bool(target) and target in running_names

            if matched:
                active_keys.add(key)
                if key not in self.active:
                    sid = self.db.create_session(self.task_id, key, now)
                    self.active[key] = sid
                    pname = display_proc_name(proc["name"])
                    self.active_names[key] = pname
                    self.db.add_log(
                        self.task_id, "process_start", key,
                        f"进程 {pname} 打开"
                    )
                else:
                    self.db.update_session_end(self.active[key], now)

        for key, sid in list(self.active.items()):
            if key not in active_keys:
                self.db.end_session(sid, now)
                del self.active[key]
                pname = self.active_names.pop(key, "")
                self.db.add_log(
                    self.task_id, "process_end", key,
                    f"进程 {pname} 关闭" if pname else "进程关闭"
                )

        fg_name, fg_exe = get_foreground_process()
        fg_name_norm = norm_proc_name(fg_name) if fg_name else ""
        import os
        fg_exe_norm = os.path.normcase(fg_exe or "").lower()

        fg_active_keys = set()
        if fg_name_norm or fg_exe_norm:
            for proc in procs:
                key = proc["id"]
                if key not in active_keys:
                    continue
                if proc["match_type"] == "path":
                    target = os.path.normcase(proc["path"] or "").lower()
                    matched_fg = bool(target) and target == fg_exe_norm
                else:
                    target = norm_proc_name(proc["name"] or "")
                    matched_fg = bool(target) and target == fg_name_norm
                if matched_fg:
                    fg_active_keys.add(key)

        for key in fg_active_keys:
            if key not in self.fg_active:
                sid = self.db.create_fg_session(self.task_id, key, now)
                self.fg_active[key] = sid
                pname = self.active_names.get(key, "")
                if not pname:
                    p = next((x for x in procs if x["id"] == key), None)
                    pname = display_proc_name(p["name"]) if p else ""
                self.fg_names[key] = pname
                self.db.add_log(
                    self.task_id, "fg_start", key,
                    f"进程 {pname} 进入前台" if pname else "进程进入前台"
                )
            else:
                self.db.update_fg_session_end(self.fg_active[key], now)

        for key, sid in list(self.fg_active.items()):
            if key not in fg_active_keys:
                self.db.end_fg_session(sid, now)
                del self.fg_active[key]
                pname = self.fg_names.pop(key, "")
                self.db.add_log(
                    self.task_id, "fg_end", key,
                    f"进程 {pname} 离开前台" if pname else "进程离开前台"
                )

        return True

    def run(self):
        try:
            while True:
                try:
                    ok = self.tick()
                    if not ok:
                        break
                except Exception:
                    pass
                time.sleep(2)
        finally:
            self.cleanup()


def run_task_worker(task_id: int):
    TaskWorker(task_id).run()