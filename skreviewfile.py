"""Stationkeeper Review's file and what a review holds (GR1, open item 162; claude/stationkeeper-graphics-direction-
2026-11-25.md, "Stationkeeper Review: the design"). Standard library only: the Review program is slim (Qt and the network
guard), so nothing here may need the engine, Pillow or any other package.

A review is a list of pictures (PNG and JPEG). Each picture has versions (v1, v2, ...); a version with a newer one above
it is read only. Marks are drawn on a version (box, circle, arrow, highlight, text), in picture pixels, each with the
name of who drew it and when; only that person may move, change or delete it, anyone may duplicate it (the copy is
theirs). Each person's decision on a version is kept; the version's result is the strictest. A newer version ticks the
one before it's marks Fixed or Not fixed.

The file, <name>.skreview, is a zip holding review.json and the pictures under pictures/, so the file alone carries
everything and any zip tool can read it. Its format number is formats.py's "review file"."""
import copy
import datetime
import getpass
import json
import os
import struct
import uuid
import zipfile

FORMAT = 1                                   # formats.py "review file"
SETTINGS_FORMAT = 1                          # formats.py "review settings"
KINDS = ("box", "circle", "arrow", "highlight", "text")
TOOLS = ("select",) + KINDS
DECISIONS = ["Not approved", "Changes required", "Approved with changes", "Approved as is"]   # strictest first
TICKS = ("Fixed", "Not fixed")
DUP_OFFSET = 20                              # a duplicate sits this many picture pixels right and down
UNDO_KEEP = 100


class NotYours(Exception):
    """Only the person who drew a mark may move, change or delete it."""


class ReadOnly(Exception):
    """A version with a newer one above it is kept as it was decided."""


class NotAPicture(ValueError):
    """Only PNG and JPEG pictures."""


class NotAReview(ValueError):
    """The file is not a Stationkeeper Review file (or is damaged)."""


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def picture_kind(data):
    """'png', 'jpg' or None, from the file's first bytes (never its name)."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    return None


def picture_size(data):
    """[width, height] read from a PNG's header or a JPEG's frame marker; [0, 0] when it cannot be read."""
    kind = picture_kind(data)
    try:
        if kind == "png":
            return list(struct.unpack(">II", data[16:24]))
        if kind == "jpg":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                    i += 2
                    continue
                seg = struct.unpack(">H", data[i + 2:i + 4])[0]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return [w, h]
                i += 2 + seg
    except struct.error:
        pass
    return [0, 0]


class Review:
    def __init__(self, data=None, files=None):
        self.data = data or {"format": FORMAT, "app": "Stationkeeper Review", "pictures": []}
        self.files = files or {}             # name in the zip -> bytes
        self.newer = False                   # opened from a newer format: what this version knows is kept
        self._undo = []

    # ---------------------------------------------------------------- reading
    @property
    def pictures(self):
        return self.data["pictures"]

    def picture(self, pid):
        for p in self.pictures:
            if p["id"] == pid:
                return p
        raise KeyError(pid)

    def version(self, pid, n):
        for v in self.picture(pid)["versions"]:
            if v["n"] == n:
                return v
        raise KeyError((pid, n))

    def newest(self, pid):
        return self.picture(pid)["versions"][-1]

    def read_only(self, pid, n):
        return n < self.newest(pid)["n"]

    def mark(self, pid, n, mid):
        for m in self.version(pid, n)["marks"]:
            if m["id"] == mid:
                return m
        raise KeyError(mid)

    def picture_bytes(self, pid, n):
        return self.files[self.version(pid, n)["file"]]

    def result(self, pid, n):
        """The strictest decision anyone made on this version, or None."""
        got = {d["decision"] for d in self.version(pid, n)["decisions"]}
        return next((d for d in DECISIONS if d in got), None)

    def earlier_marks(self, pid, n):
        """The marks of the version before n (what n is to fix)."""
        return list(self.version(pid, n - 1)["marks"]) if n > 1 else []

    def ticked(self, pid, n, mid):
        return self.version(pid, n)["ticks"].get(mid)

    def strip(self, pid):
        """Each version with its result and its decisions (who and when), oldest first."""
        return [{"n": v["n"], "result": self.result(pid, v["n"]), "decisions": list(v["decisions"]),
                 "added_by": v["added_by"], "added_at": v["added_at"]} for v in self.picture(pid)["versions"]]

    # ---------------------------------------------------------------- changing
    def _writable(self, pid, n):
        if self.read_only(pid, n):
            raise ReadOnly(f"v{n} has a newer version")
        return self.version(pid, n)

    def _own(self, pid, n, mid, by):
        self._writable(pid, n)
        m = self.mark(pid, n, mid)
        if m["by"] != by:
            raise NotYours(m["by"])
        return m

    def _take(self, path):
        with open(path, "rb") as f:
            data = f.read()
        kind = picture_kind(data)
        if not kind:
            raise NotAPicture(os.path.basename(path))
        return data, kind

    def _version(self, pid, n, data, kind, by):
        name = f"pictures/{pid}_v{n}.{kind}"
        self.files[name] = data
        return {"n": n, "file": name, "size": picture_size(data), "added_by": by, "added_at": now(),
                "marks": [], "decisions": [], "ticks": {}, "next_no": 1}

    def add_picture(self, path, by):
        data, kind = self._take(path)
        pid = uuid.uuid4().hex[:10]
        p = {"id": pid, "name": os.path.basename(path), "versions": []}
        p["versions"].append(self._version(pid, 1, data, kind, by))
        self.pictures.append(p)
        return p

    def add_version(self, pid, path, by):
        data, kind = self._take(path)
        p = self.picture(pid)
        v = self._version(pid, p["versions"][-1]["n"] + 1, data, kind, by)
        p["versions"].append(v)
        return v

    def add_mark(self, pid, n, kind, geom, by, note="", text=""):
        if kind not in KINDS:
            raise ValueError(kind)
        v = self._writable(pid, n)
        m = {"id": uuid.uuid4().hex[:10], "no": v["next_no"], "kind": kind, "geom": [round(float(g), 1) for g in geom],
             "by": by, "at": now(), "note": note, "text": text}
        v["next_no"] += 1
        v["marks"].append(m)
        return m

    def move_mark(self, pid, n, mid, dx, dy, by):
        m = self._own(pid, n, mid, by)
        g = m["geom"]
        if m["kind"] == "arrow":
            m["geom"] = [g[0] + dx, g[1] + dy, g[2] + dx, g[3] + dy]
        else:
            m["geom"] = [g[0] + dx, g[1] + dy, g[2], g[3]]
        return m

    def set_geom(self, pid, n, mid, geom, by):
        m = self._own(pid, n, mid, by)
        m["geom"] = [round(float(g), 1) for g in geom]
        return m

    def set_note(self, pid, n, mid, note, by):
        self._own(pid, n, mid, by)["note"] = note

    def set_text(self, pid, n, mid, text, by):
        self._own(pid, n, mid, by)["text"] = text

    def delete_mark(self, pid, n, mid, by):
        m = self._own(pid, n, mid, by)
        self.version(pid, n)["marks"].remove(m)

    def duplicate_mark(self, pid, n, mid, by):
        v = self._writable(pid, n)
        src = self.mark(pid, n, mid)
        g = list(src["geom"])
        g[0] += DUP_OFFSET; g[1] += DUP_OFFSET
        if src["kind"] == "arrow":
            g[2] += DUP_OFFSET; g[3] += DUP_OFFSET
        m = dict(src, id=uuid.uuid4().hex[:10], no=v["next_no"], geom=g, by=by, at=now())
        v["next_no"] += 1
        v["marks"].append(m)
        return m

    def decide(self, pid, n, by, decision):
        if decision not in DECISIONS:
            raise ValueError(decision)
        v = self._writable(pid, n)
        v["decisions"] = [d for d in v["decisions"] if d["by"] != by] + [{"by": by, "at": now(), "decision": decision}]

    def tick(self, pid, n, mid, state, by):
        v = self._writable(pid, n)
        if mid not in {m["id"] for m in self.earlier_marks(pid, n)}:
            raise KeyError(mid)
        if state is None:
            v["ticks"].pop(mid, None)
        elif state in TICKS:
            v["ticks"][mid] = {"state": state, "by": by, "at": now()}
        else:
            raise ValueError(state)

    # ---------------------------------------------------------------- undo
    def undo_point(self):
        """Call before a change; undo() puts the review back as it was here."""
        self._undo.append((copy.deepcopy(self.data), dict(self.files)))
        del self._undo[:-UNDO_KEEP]

    def undo(self):
        if not self._undo:
            return False
        self.data, self.files = self._undo.pop()
        return True

    def can_undo(self):
        return bool(self._undo)

    # ---------------------------------------------------------------- the file
    def save(self, path):
        """Write the .skreview beside its final name, then put it in place, so a failed save never spoils the old one."""
        self.data["format"] = max(FORMAT, self.data.get("format", FORMAT)) if self.newer else FORMAT
        tmp = path + ".saving"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("review.json", json.dumps(self.data, indent=1, ensure_ascii=False))
            used = {v["file"] for p in self.pictures for v in p["versions"]}
            for name in sorted(used):
                z.writestr(name, self.files[name], zipfile.ZIP_STORED)   # pictures are already compressed
        os.replace(tmp, path)


def _safe(name):
    return isinstance(name, str) and name.startswith("pictures/") and ".." not in name and "\\" not in name \
        and name.count("/") == 1


def load(path):
    try:
        with zipfile.ZipFile(path) as z:
            data = json.loads(z.read("review.json").decode("utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("pictures"), list):
                raise NotAReview(path)
            files = {}
            for p in data["pictures"]:
                for v in p["versions"]:
                    if not _safe(v.get("file")):
                        raise NotAReview(path)
                    files[v["file"]] = z.read(v["file"])
                    v.setdefault("marks", []); v.setdefault("decisions", []); v.setdefault("ticks", {})
                    v.setdefault("next_no", max([m["no"] for m in v["marks"]] or [0]) + 1)
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError, OSError) as e:
        if isinstance(e, NotAReview):
            raise
        raise NotAReview(path) from e
    r = Review(data, files)
    r.newer = int(data.get("format", 1)) > FORMAT
    return r


# -------------------------------------------------------------------- the version
def app_version():
    """Stationkeeper's version, which Stationkeeper Review carries: from review_version.txt in the built program (the
    build writes it from app_gui.py), else read from app_gui.py beside this file."""
    import re
    import sys
    here = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(here, "review_version.txt"), encoding="ascii") as f:
            return f.read().strip()
    except OSError:
        pass
    try:
        with open(os.path.join(here, "app_gui.py"), encoding="utf-8") as f:
            m = re.search(r'^APP_VERSION = "([0-9.]+)"', f.read(), re.M)
        return m.group(1) if m else ""
    except OSError:
        return ""


# -------------------------------------------------------------------- the name on this PC
def _home():
    return os.environ.get("SK_REVIEW_HOME") or os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                                                            "Stationkeeper Review")


def signin_name():
    try:
        return getpass.getuser() or "Reviewer"
    except Exception:                        # noqa: BLE001  no sign-in name to read
        return "Reviewer"


def my_name():
    try:
        with open(os.path.join(_home(), "settings.json"), encoding="utf-8") as f:
            name = (json.load(f).get("name") or "").strip()
        if name:
            return name
    except (OSError, ValueError, AttributeError):
        pass
    return signin_name()


def set_my_name(name):
    name = (name or "").strip()
    if not name:
        raise ValueError("a name is needed")
    os.makedirs(_home(), exist_ok=True)
    path = os.path.join(_home(), "settings.json")
    with open(path + ".saving", "w", encoding="utf-8") as f:
        json.dump({"format": SETTINGS_FORMAT, "name": name}, f)
    os.replace(path + ".saving", path)
