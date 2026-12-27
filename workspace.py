"""Per-effort workspace (2.11.0): everything an effort decides lives in its own folder, saved as it happens.

Folder (next to the Effort List, or config\\no_effort when no effort is open):
  settings.json   the effort's own settings (compliance matrix path, AI and ML switch, team learning)
  choices.json    Apply Choice decisions for this effort only
  session.json    the last scan's results, statuses and choices; restored on the next start
  resume.json     where you were: selected row, filters, open windows
  lock.json       who has the effort open (user, computer, process), refreshed while open
  recovery\\       a copy of unsaved work, written with every change, removed after a successful save
  backups\\        dated copies of the Effort List and compliance matrix (last 10, plus one per day for 14 days)

Nothing here is shared between efforts. The folder holds customer content: keep it on this PC or SharePoint.
Pure Python, no network.
"""
import datetime, getpass, hashlib, json, os, platform, shutil, threading, time

DATA_SUFFIX = " - app data"
LOCK_STALE_HOURS = 12
BACKUP_EVERY_S = 600          # at most one backup of a file every 10 minutes (saves happen every few seconds)
KEEP_RECENT, KEEP_DAYS = 10, 14
BACKUP_TRIES, BACKUP_RETRY_WAIT = 4, 0.25   # 4.276.0: a folder a sync tool is still making is waited out


def replace_retry(src, dst, tries=8, wait=0.25):
    """os.replace that waits a moment when Windows refuses (2.80.0): OneDrive, a virus scanner or the search indexer can
    hold a file for a second while reading it. Excel holding the file keeps refusing, and the last PermissionError is
    raised for the caller to report."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(wait)


def data_dir_for(list_path):
    """The effort's folder: '<list name> - app data' beside the Effort List workbook."""
    d, n = os.path.split(os.path.abspath(list_path))
    return os.path.join(d, os.path.splitext(n)[0] + DATA_SUFFIX)


def _default(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o, key=str)
    if isinstance(o, (datetime.date, datetime.datetime)):
        return o.isoformat()
    return str(o)


def long_path(path):
    """Windows: the extended-length form for paths near or over the 260-character limit (deep OneDrive or SharePoint
    folders), so opening a file there still works. Unchanged elsewhere."""
    p = os.path.abspath(path)
    if os.name != "nt" or len(p) < 240 or p.startswith("\\\\?\\"):
        return p
    return "\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p


class FolderGone(FileNotFoundError):
    """The open effort's folder is not where it was: moved, renamed, or its drive is offline (4.353.3)."""


_HELD = set()                 # the app data folders of the efforts open in this program


def _plain(path):
    """The path as _HELD keeps it, without long_path's form."""
    p = path.replace("\\\\?\\UNC\\", "\\\\", 1) if path.startswith("\\\\?\\UNC\\") else path.replace("\\\\?\\", "", 1)     # long_path's form
    return os.path.normcase(os.path.abspath(p))


def gone(path):
    """4.353.3 (E10): True when path is in the folder of an open effort whose app data folder is not there any more. What
    is written then must not make the folder again at its old place: that hid the move and lost what was decided."""
    p = _plain(path)
    inside = lambda folder: p == folder or p.startswith(folder.rstrip(os.sep) + os.sep)
    held = {root: os.path.isdir(long_path(root)) for root in list(_HELD) if inside(os.path.dirname(root))}
    if any(inside(root) and not there for root, there in held.items()):
        return True
    return bool(held) and not any(held.values())         # two efforts kept in one folder: one that is there says the folder is


def make_folder(folder):
    """os.makedirs for a folder in an effort: never makes a moved effort's folder again (raises FolderGone)."""
    if gone(folder):
        raise FolderGone(2, "The effort's folder is not where it was", folder)
    os.makedirs(folder, exist_ok=True)


def _above_gone(path):
    """True when path is a missing folder above an open effort that is away: made again, even empty, it takes the name and
    Windows will not let the real one be put back."""
    p = _plain(path).rstrip(os.sep) + os.sep
    return any(root.startswith(p) and not os.path.isdir(long_path(root)) for root in list(_HELD)) and not os.path.isdir(p)


_mkdir = os.mkdir


def _guarded_mkdir(path, *a, **k):
    """Every folder this program makes goes through here (os.makedirs, tempfile and shutil use it): some 300 places make
    one, and any of them (the job that copies Word pages did) could make a moved effort's folder again. 4.353.3 (E10)."""
    if _HELD and not k.get("dir_fd") and (gone(os.fsdecode(path)) or _above_gone(os.fsdecode(path))):
        raise FolderGone(2, "The effort's folder is not where it was", path)
    return _mkdir(path, *a, **k)


os.mkdir = _guarded_mkdir


def _new_name(folder, prefix, suffix, make):
    for _i in range(100):
        p = os.path.join(os.path.abspath(folder), prefix + os.urandom(6).hex() + suffix)
        try:
            return make(p), p
        except FileExistsError:
            continue
    raise FileExistsError(17, "No free name for a file", folder)


def temp_file(folder, prefix="", suffix=""):
    """A new empty file in folder, open: (number, path), as tempfile.mkstemp. 4.353.3 (E9): on Windows that one tries
    two billion names when the folder refuses writing, and the window stops for as long; here the refusal comes at once."""
    flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0)
    return _new_name(folder, prefix, suffix, lambda p: os.open(p, flags, 0o600))


def temp_folder(folder, prefix=""):
    """A new folder in folder, as tempfile.mkdtemp, which has the same fault."""
    return _new_name(folder, prefix, "", lambda p: os.mkdir(p, 0o700))[1]


def _there(folder):
    """The folder, or the nearest one above it that is there."""
    while not os.path.isdir(folder) and os.path.dirname(folder) != folder:
        folder = os.path.dirname(folder)
    return folder


def refuses(folder):
    """True when nothing can be written in the folder, not only in the one file."""
    try:
        fd, p = temp_file(folder, ".sk_", ".tmp")
    except OSError:
        return True
    os.close(fd)
    try:
        os.remove(p)
    except OSError:
        pass
    return False


def save_book(wb, tmp):
    """A workbook written to tmp by way of memory (4.353.3, E8). Written straight to a full disk, openpyxl leaves the file
    open: Windows then refuses to remove it, the real reason is hidden, and each try leaves one more behind."""
    import io
    held = io.BytesIO()
    wb.save(held)
    with open(tmp, "wb") as f:
        f.write(held.getbuffer())


_SAVING, _SAVING_LOCK = {}, threading.Lock()


def saving(path):
    """4.353.2: one save of a file at a time. The file for the macros is written on its own thread and saves settings
    too; a page saving at that moment used the same temporary file, and one of the two failed or was lost."""
    key = os.path.normcase(os.path.abspath(path))
    with _SAVING_LOCK:
        return _SAVING.setdefault(key, threading.RLock())


def write_json(path, data):
    """Atomic write (temp file, then replace); retries while OneDrive holds the file for an upload, or has not
    finished creating a new folder (2.36.0)."""
    with saving(path):
        return _write_json(path, data)


def _write_json(path, data):
    if gone(path):
        raise FolderGone(2, "The effort's folder is not where it was", path)
    path = long_path(path)
    folder = os.path.dirname(path)
    tmp = path + ".tmp"
    new = not os.path.isdir(folder)
    for attempt in range(6):
        try:
            os.makedirs(folder, exist_ok=True)
            f = open(tmp, "w", encoding="utf-8")
            break
        except (FileNotFoundError, PermissionError) as e:
            if attempt == 5 or isinstance(e, FolderGone) or refuses(_there(os.path.dirname(folder)) if new else folder):
                raise                                  # 4.353.3 (E9): no waiting for a folder that takes nothing at all
            time.sleep(0.3)
    try:
        with f:
            json.dump(data, f, ensure_ascii=False, default=_default, separators=(",", ":"))
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
    except OSError:                                    # 4.353.3 (E8): a full disk leaves no half-written copy behind
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return True
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.3)


def read_json(path, default=None):
    try:
        with open(long_path(path), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (OSError, ValueError):
        return default


def _key(path):
    return hashlib.sha1(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()[:12]


def _pid_alive(pid):
    """Is a process with this id running on this PC? (Windows: OpenProcess; elsewhere: signal 0.)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259          # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


class Workspace:
    def __init__(self, root, name="", choices_file=None):
        self.root = root
        self.name = name
        self.choices_file = choices_file or os.path.join(root, "choices.json")
        self.locked_by, self.lost, self.closed = None, False, False
        self._backup_times = {}
        try:
            os.makedirs(root, exist_ok=True)
        except FolderGone:                                # the open effort's, moved: read as empty, never made again
            pass

    def _put(self, path, data):
        """write_json for this effort. 4.353.3 (E10): a job that ends after an effort closed with its folder away writes
        nothing, so it does not make the folder again."""
        if self.lost or (self.closed and not os.path.isdir(long_path(self.root))):
            raise FolderGone(2, "The effort's folder is not where it was", path)
        return write_json(path, data)

    def p(self, *parts):
        return os.path.join(self.root, *parts)

    # ------------------------------------------------------------ settings
    def settings(self):
        d = read_json(self.p("settings.json"), {})
        return d if isinstance(d, dict) else {}

    def get(self, key, default=None):
        return self.settings().get(key, default)

    def set(self, key, value):
        with saving(self.p("settings.json")):         # read and written as one step: another thread's setting is kept
            d = self.settings()
            d[key] = value
            self._put(self.p("settings.json"), d)

    # ------------------------------------------------------------ choices
    def load_choices(self):
        d = read_json(self.choices_file, {})
        return d if isinstance(d, dict) else {}

    def save_choice(self, term, choice):
        d = self.load_choices()
        d[term] = choice
        self._put(self.choices_file, d)

    # ------------------------------------------------------------ excluded instances (2.13.0)
    def instance_excludes(self):
        """{term: [location labels]} excluded one by one in this effort (the term stays elsewhere)."""
        d = read_json(self.p("excluded_instances.json"), {})
        return {k: list(v) for k, v in d.items() if isinstance(v, list)} if isinstance(d, dict) else {}

    def save_instance_excludes(self, data):
        self._put(self.p("excluded_instances.json"), {k: v for k, v in data.items() if v})

    # ------------------------------------------------------------ session and resume
    def save_session(self, data):
        data = dict(data, saved_at=datetime.datetime.now().isoformat(timespec="seconds"))
        self._put(self.p("session.json"), data)

    def load_session(self):
        d = read_json(self.p("session.json"), None)
        return d if isinstance(d, dict) else None

    def save_resume(self, data):
        data = dict(data, saved_at=datetime.datetime.now().isoformat(timespec="seconds"))
        self._put(self.p("resume.json"), data)

    def load_resume(self):
        d = read_json(self.p("resume.json"), {})
        return d if isinstance(d, dict) else {}

    def last_worked(self):
        """When this effort was last saved (resume or session), or None."""
        times = [t for t in ((self.load_resume() or {}).get("saved_at"), ((self.load_session() or {}).get("saved_at")))
                 if t]
        try:
            return max(datetime.datetime.fromisoformat(t) for t in times) if times else None
        except ValueError:
            return None

    # ------------------------------------------------------------ lock (one window per effort)
    @staticmethod
    def _me():
        return {"user": getpass.getuser(), "computer": platform.node(), "pid": os.getpid()}

    def acquire_lock(self, force=False):
        """True when this window holds the effort. False when another window or person has it (self.locked_by)."""
        info = read_json(self.p("lock.json"), None)
        if info and not force:
            try:
                age_h = (datetime.datetime.now() - datetime.datetime.fromisoformat(info["time"])).total_seconds() / 3600
            except (KeyError, ValueError, TypeError):
                age_h = LOCK_STALE_HOURS + 1
            me = self._me()
            same_pc = (info.get("user"), info.get("computer")) == (me["user"], me["computer"])
            if age_h < LOCK_STALE_HOURS:
                if not same_pc or (info.get("pid") != me["pid"] and _pid_alive(info.get("pid", 0))):
                    self.locked_by = info
                    return False
        self.locked_by, self.lost, self.closed = None, False, False
        _HELD.add(os.path.normcase(os.path.abspath(self.root)))     # 4.353.3: open here until release_lock
        self._put(self.p("lock.json"), dict(self._me(), time=datetime.datetime.now().isoformat(timespec="seconds")))
        return True

    def refresh_lock(self):
        info = read_json(self.p("lock.json"), None) or {}
        me = self._me()
        if (info.get("user"), info.get("computer"), info.get("pid")) == (me["user"], me["computer"], me["pid"]):
            self._put(self.p("lock.json"), dict(me, time=datetime.datetime.now().isoformat(timespec="seconds")))

    def release_lock(self):
        self.lost, self.closed = not os.path.isdir(long_path(self.root)), True
        _HELD.discard(os.path.normcase(os.path.abspath(self.root)))
        info = read_json(self.p("lock.json"), None) or {}
        me = self._me()
        if (info.get("user"), info.get("computer"), info.get("pid")) == (me["user"], me["computer"], me["pid"]):
            try:
                os.remove(self.p("lock.json"))
            except OSError:
                pass

    # ------------------------------------------------------------ recovery (unsaved work)
    def write_recovery(self, kind, path, state):
        self._put(self.p("recovery", f"{kind}_{_key(path)}.json"),
                   {"kind": kind, "path": os.path.abspath(path), "time": datetime.datetime.now().isoformat(timespec="seconds"),
                    "stamp": time.time(), "state": state})

    def read_recovery(self, kind, path):
        """The unsaved copy for this file when it is newer than the file on disk, else None."""
        rec = read_json(self.p("recovery", f"{kind}_{_key(path)}.json"), None)
        if not isinstance(rec, dict) or "state" not in rec:
            return None
        try:                                            # 4.56.1: the exact time when kept (the time to the second may
            t = float(rec["stamp"]) if "stamp" in rec else datetime.datetime.fromisoformat(rec["time"]).timestamp()
        except (KeyError, TypeError, ValueError):       # be earlier than a save made in the same second)
            return None
        slack = 0.5 if "stamp" in rec else 0.0          # 4.56.1: Windows can give a file a time a few ms past the clock
        if os.path.isfile(path) and os.path.getmtime(path) >= t + slack:
            self.clear_recovery(kind, path)            # the file was saved after the copy: nothing to recover
            return None
        return rec

    def clear_recovery(self, kind, path):
        try:
            os.remove(self.p("recovery", f"{kind}_{_key(path)}.json"))
        except OSError:
            pass

    # ------------------------------------------------------------ backups
    def backup(self, path, kind, force=False):
        """Copy the saved workbook into backups\\ (throttled), then prune. Returns the backup path or None.
        4.276.0: written in the long-path form (a deep Desktop or OneDrive folder passes Windows' 260-character limit
        once the dated name is added, and Windows then says the path is not found), tried again a moment later when the
        folder is not there yet (a sync tool still making it), and a copy refused every time raises OSError for the
        caller to report without spending the 10-minute wait, so the next try makes it."""
        if not os.path.isfile(long_path(path)):
            return None
        now = time.time()
        if not force and now - self._backup_times.get(path, 0) < BACKUP_EVERY_S:
            return None
        d = self.p("backups")
        stem = os.path.splitext(os.path.basename(path))[0]
        dest = os.path.join(d, f"{kind}__{stem}__{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.xlsx")
        for i in range(BACKUP_TRIES):
            try:
                make_folder(long_path(d))
                shutil.copy2(long_path(path), long_path(dest))
                break
            except (FileNotFoundError, PermissionError):
                if not os.path.isfile(long_path(path)):
                    return None                        # the file itself went (renamed or replaced): nothing to copy
                if i == BACKUP_TRIES - 1:
                    raise
                time.sleep(BACKUP_RETRY_WAIT)
        self._backup_times[path] = now
        self.prune(kind, stem)
        return dest

    def backups(self, kind=None):
        """[(path, kind, stem, datetime)] newest first."""
        out = []
        d = self.p("backups")
        try:
            names = os.listdir(long_path(d))           # 4.276.0: a folder past 260 characters is listed too
        except OSError:
            names = []
        for n in names:
            if not n.lower().endswith(".xlsx"):
                continue
            f = os.path.join(d, n)
            parts = n[:-5].split("__")
            if len(parts) != 3 or (kind and parts[0] != kind):
                continue
            try:
                when = datetime.datetime.strptime(parts[2], "%Y%m%d-%H%M%S")
            except ValueError:
                continue
            out.append((f, parts[0], parts[1], when))
        out.sort(key=lambda r: r[3], reverse=True)
        return out

    def prune(self, kind, stem):
        rows = [r for r in self.backups(kind) if r[2] == stem]
        keep = set(r[0] for r in rows[:KEEP_RECENT])
        cutoff = datetime.datetime.now() - datetime.timedelta(days=KEEP_DAYS)
        seen_days = set()
        for r in rows:                                 # newest first: the first one of each day stays
            day = r[3].date()
            if r[3] >= cutoff and day not in seen_days:
                keep.add(r[0]); seen_days.add(day)
        for r in rows:
            if r[0] not in keep:
                try:
                    os.remove(long_path(r[0]))
                except OSError:
                    pass

    def restore(self, backup_path, dest):
        """Put a backup back in place. The current file is backed up first, so a restore can be undone."""
        tmp = dest + ".restore.tmp"
        shutil.copy2(long_path(backup_path), long_path(tmp))   # first: keeping the current file may prune the chosen copy
        try:
            if os.path.isfile(dest):
                kind = os.path.basename(backup_path).split("__")[0]
                self.backup(dest, kind, force=True)
            os.replace(long_path(tmp), long_path(dest))
        finally:
            if os.path.exists(long_path(tmp)):
                os.remove(long_path(tmp))
