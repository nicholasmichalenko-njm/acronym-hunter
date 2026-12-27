"""Graphics Review on disk (GR1, open item 162; graphics direction page, "Graphics Review: the design as tried").
Standard library only (the program is slim).

The folder is %LOCALAPPDATA%\\Graphics Review (SK_REVIEW_HOME in tests): settings.json (my name, the efforts, the
effort open last, the roles) and efforts\\<id>\\ with review.json (grmodel's state) and pictures\\<fingerprint>.<ext>.
A picture is named by the SHA-256 of its bytes, so the same picture is kept once however often it comes in.

A Review Pack (.skrpack) is a zip of pack.json (one effort's state, who sent it, when) and the pictures it uses, by
fingerprint. Opening one merges it into the effort with the same id (or name), making the effort when it is new; a
picture already there is not written again. Every name inside a pack is checked before anything is written."""
import datetime
import getpass
import hashlib
import json
import os
import re
import struct
import time
import zipfile

import grjoin as J
import grmodel as g

SETTINGS_FORMAT = 2                          # formats.py "review settings"
PACK_FORMAT = 3                              # formats.py "review pack"; 3: a format 4 review (grjoin.py)
PACK_MAX = 4 * 1024 ** 3                     # a pack's files, unpacked: more than this is refused (not read into memory)
PACK_KIND = "graphics-review-pack"
PACK_EXT = ".skrpack"
FIRST_EFFORT = "My effort"
_FILE_RE = re.compile(r"^[0-9a-f]{64}\.(png|jpg|gif|webp|bmp|tif|svg)$")
_ID_RE = re.compile(r"^[0-9A-Za-z_-]{1,40}$")


class NotAPicture(ValueError):
    pass


class NotAPack(ValueError):
    pass


def home():
    return os.environ.get("SK_REVIEW_HOME") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Graphics Review")


def signin_name():
    try:
        return getpass.getuser() or "Reviewer"
    except Exception:                        # noqa: BLE001  no sign-in name to read
        return "Reviewer"


def now_stamp(when=None):
    return (when or datetime.datetime.now()).strftime("%Y-%m-%d %H%M")


def _safe_name(text):
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", text or "")).strip() or "Review"


def pack_name(effort, me, when):
    return "%s - Review Pack - %s - %s%s" % (_safe_name(effort), _safe_name(me), when, PACK_EXT)


# ------------------------------------------------------------------------------------------------ pictures
def picture_kind(data):
    """The picture's kind from its first bytes (never its name), or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[:2] == b"BM":
        return "bmp"
    if data[:4] in (b"II*\x00", b"MM\x00*"):
        return "tif"
    head = data[:512].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return "svg"
    return None


def picture_size(data):
    """[width, height] where the header says it simply; [0, 0] otherwise (the window measures those)."""
    kind = picture_kind(data)
    try:
        if kind == "png":
            return list(struct.unpack(">II", data[16:24]))
        if kind == "gif":
            return list(struct.unpack("<HH", data[6:10]))
        if kind == "bmp":
            w, h = struct.unpack("<ii", data[18:26])
            return [abs(w), abs(h)]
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


def fingerprint_name(data):
    kind = picture_kind(data)
    if not kind:
        raise NotAPicture("not a picture")
    return hashlib.sha256(data).hexdigest() + "." + kind


def free_path(path):
    """path, or the same name with (2), (3)... when a file is already there: a pack never replaces another (4.360.0)."""
    stem, ext = os.path.splitext(path)
    n = 1
    while os.path.exists(path):
        n += 1
        path = "%s (%d)%s" % (stem, n, ext)
    return path


def _put(tmp, path):
    """tmp under its own name. A folder kept in step with SharePoint can hold a new file for a moment: it is tried again."""
    for wait in (0.2, 0.5, 1.0, None):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def _write(path, data):
    tmp = path + ".saving"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


class Store:
    here = None                              # where this PC's own notes go (grhere.py); None: beside the settings
    folded = None                            # what another PC saved, folded in by the last save (skqt/gredition.shared)

    def __init__(self, folder=None):
        self.home = folder or home()
        os.makedirs(os.path.join(self.home, "efforts"), exist_ok=True)
        self.s = self._read_settings()
        if not self.s["efforts"]:
            self.new_effort(FIRST_EFFORT)

    # -------------------------------------------------------------------------------------------- settings
    def _read_settings(self):
        s = {}
        try:
            with open(os.path.join(self.home, "settings.json"), encoding="utf-8") as f:
                s = json.load(f)
        except (OSError, ValueError):
            pass
        if not isinstance(s, dict):
            s = {}
        s.setdefault("me", "")
        s["efforts"] = [e for e in s.get("efforts") or [] if isinstance(e, dict) and _ID_RE.match(str(e.get("id")))]
        s.setdefault("cur", "")
        roles = [r for r in s.get("roles") or [] if isinstance(r, str) and r.strip()]
        s["roles"] = list(g.BASE_ROLES) + [r for r in roles if r not in g.BASE_ROLES]
        s["format"] = SETTINGS_FORMAT
        return s

    def _save_settings(self):
        _write(os.path.join(self.home, "settings.json"), json.dumps(self.s, indent=1, ensure_ascii=False).encode())

    def me(self):
        return self.s["me"] or signin_name()

    def set_me(self, name):
        name = (name or "").strip()
        if not name:
            raise ValueError("A name is needed.")
        self.s["me"] = name
        self._save_settings()

    def roles(self):
        return list(self.s["roles"])

    def set_roles(self, roles):
        self.s["roles"] = list(g.BASE_ROLES) + [r for r in roles if r not in g.BASE_ROLES]
        self._save_settings()

    # -------------------------------------------------------------------------------------------- efforts
    def efforts(self):
        return list(self.s["efforts"])

    def effort(self, eid):
        for e in self.s["efforts"]:
            if e["id"] == eid:
                return e
        raise KeyError(eid)

    def current(self):
        ids = [e["id"] for e in self.s["efforts"]]
        return self.s["cur"] if self.s["cur"] in ids else ids[0]

    def set_current(self, eid):
        self.effort(eid)
        self.s["cur"] = eid
        self._save_settings()

    def _check_name(self, name, but=None):
        name = (name or "").strip()
        if not name:
            raise ValueError("An effort needs a name.")
        if any(e["name"].lower() == name.lower() and e["id"] != but for e in self.s["efforts"]):
            raise ValueError("There is already an effort called " + name + ".")
        return name

    def new_effort(self, name, eid=None):
        name = self._check_name(name)
        eid = eid if eid and _ID_RE.match(eid) else g.uid()
        self.s["efforts"].append({"id": eid, "name": name})
        if not self.s["cur"]:
            self.s["cur"] = eid
        os.makedirs(os.path.join(self.folder(eid), "pictures"), exist_ok=True)
        self.save(eid, g.new_state(eid, name))
        self._save_settings()
        return eid

    def rename_effort(self, eid, name):
        name = self._check_name(name, but=eid)
        self.effort(eid)["name"] = name
        st = self.load(eid)
        st["effort"]["name"] = name
        self.save(eid, st)
        self._save_settings()

    def folder(self, eid):
        if not _ID_RE.match(eid):
            raise ValueError(eid)
        return os.path.join(self.home, "efforts", eid)

    # -------------------------------------------------------------------------------------------- one effort
    def load(self, eid):
        try:
            with open(os.path.join(self.folder(eid), "review.json"), encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = g.new_state(eid, self.effort(eid)["name"])
        st.setdefault("gone", {"pics": [], "marks": [], "comments": []})
        return J.upgrade(st)

    def read_saved(self, eid):
        """The review as saved now, or None when there is no file yet. A file that cannot be read raises OSError, so
        nothing is saved over it (4.287.0 review: Graphics Review in Stationkeeper shares the effort's folder)."""
        path = os.path.join(self.folder(eid), "review.json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                st = json.load(f)
            if not isinstance(st, dict) or not isinstance(st.get("pics"), list):
                raise ValueError("not a review file")
        except ValueError as e:
            raise OSError("the saved file could not be read, so nothing was saved over it (%s)" % e) from e
        st.setdefault("gone", {"pics": [], "marks": [], "comments": []})
        st.setdefault("people", [])
        return J.upgrade(st)

    def save(self, eid, st):
        os.makedirs(os.path.join(self.folder(eid), "pictures"), exist_ok=True)
        st["format"] = g.FORMAT
        st["saved"] = g.now()
        _write(os.path.join(self.folder(eid), "review.json"), json.dumps(st, indent=1, ensure_ascii=False).encode())

    def saved_at(self, eid):
        try:
            return datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(self.folder(eid), "review.json")))
        except OSError:
            return None

    def picture_path(self, eid, file):
        if not _FILE_RE.match(file or ""):
            raise ValueError(file)
        return os.path.join(self.folder(eid), "pictures", file)

    def take_bytes(self, eid, data):
        name = fingerprint_name(data)
        path = self.picture_path(eid, name)
        if not os.path.exists(path):
            _write(path, data)
        w, h = picture_size(data)
        return {"file": name, "w": w, "h": h}

    def take_picture(self, eid, path):
        with open(path, "rb") as f:
            data = f.read()
        try:
            got = self.take_bytes(eid, data)
        except NotAPicture:
            raise NotAPicture(os.path.basename(path) + " is not a picture.") from None
        got["name"] = os.path.basename(path)
        return got

    # -------------------------------------------------------------------------------------------- Review Packs
    def export_pack(self, eid, me, path):
        st = self.load(eid)
        head = {"kind": PACK_KIND, "format": PACK_FORMAT, "effort": dict(self.effort(eid)), "from": me,
                "role": g.role_of(st, me), "at": g.now(), "state": g.pack_state(st)}
        tmp = path + ".tmp"
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("pack.json", json.dumps(head, ensure_ascii=False))
                for name in sorted(g.files_used(st)):
                    p = self.picture_path(eid, name)
                    if os.path.exists(p):
                        z.write(p, "pictures/" + name, zipfile.ZIP_STORED)
            _put(tmp, path)
        except OSError:                          # a full disk, a folder gone: no half of a pack is left there
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        return path

    def export_packs(self, eids, me, folder, stamp=None):
        when = stamp or now_stamp()
        return [self.export_pack(e, me, free_path(os.path.join(folder, pack_name(self.effort(e)["name"], me, when))))
                for e in eids]

    @staticmethod
    def _check_pack(head, names):
        if not isinstance(head, dict) or head.get("kind") != PACK_KIND or not isinstance(head.get("state"), dict):
            raise NotAPack("not a Review Pack")
        st = head["state"]
        if not isinstance(st.get("pics"), list) or not isinstance(st.get("people", []), list):
            raise NotAPack("not a Review Pack")
        for p in st["pics"]:
            for v in p.get("versions") or []:
                if not _FILE_RE.match(str(v.get("file"))):
                    raise NotAPack("a picture name in the pack is not allowed")
                for m in v.get("marks") if isinstance(v.get("marks"), list) else []:
                    geom = m.get("geom") if isinstance(m, dict) else None
                    if geom is not None and (not isinstance(geom, list) or len(geom) > g.SCRIBBLE_MAX * 2):
                        raise NotAPack("a mark in the pack is larger than a mark can be")
        for n in names:
            if n != "pack.json" and not (n.startswith("pictures/") and _FILE_RE.match(n[9:])):
                raise NotAPack("a file in the pack is not allowed: " + n)

    @staticmethod
    def pack_effort(path):
        """(effort id, effort name) a Review Pack says it is from; ("", "") when it says nothing or cannot be read."""
        try:
            with zipfile.ZipFile(path) as z:
                head = json.loads(z.read("pack.json").decode("utf-8"))
            eff = head.get("effort") or (head.get("state") or {}).get("effort") or {}
            return str(eff.get("id") or ""), str(eff.get("name") or "")
        except (zipfile.BadZipFile, KeyError, ValueError, OSError, UnicodeDecodeError, AttributeError):
            return "", ""

    def import_pack(self, path, into=None):
        """Merge a Review Pack. Returns (effort id, counts; counts["news"] says what came in, by picture). into: the effort to merge it into, whatever the pack's
        (4.285.0: Graphics Review inside Stationkeeper keeps one effort, the open one)."""
        try:
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                head = json.loads(z.read("pack.json").decode("utf-8"))
                self._check_pack(head, names)
                if sum(i.file_size for i in z.infolist()) > PACK_MAX:
                    raise NotAPack("the pack is larger than a Review Pack can be")
                pics = {}
                for n in names:
                    if n.startswith("pictures/"):
                        data = z.read(n)
                        if fingerprint_name(data) != n[9:]:
                            raise NotAPack("a picture in the pack does not match its name")
                        pics[n[9:]] = data
        except (zipfile.BadZipFile, KeyError, ValueError, OSError, UnicodeDecodeError) as e:
            if isinstance(e, NotAPack):
                raise
            if isinstance(e, OSError):           # 4.360.0: still in the cloud, or its folder is away
                raise NotAPack("it could not be read. If it is in a OneDrive or SharePoint folder, let it finish downloading, "
                               "then open it again") from e
            raise NotAPack("not a Review Pack") from e
        src = head["state"]
        src.setdefault("people", [])
        src.setdefault("gone", {"pics": [], "marks": [], "comments": []})
        eff = head.get("effort") or src.get("effort") or {}
        eid = into or next((e["id"] for e in self.s["efforts"] if e["id"] == eff.get("id")), None) or \
            next((e["id"] for e in self.s["efforts"] if e["name"].lower() == str(eff.get("name", "")).lower()), None)
        sender = str(head.get("from") or "")
        try:                                     # a trial merge first: a damaged pack changes nothing
            saved = self.read_saved(eid) if eid else None        # one that cannot be read stops here: nothing is saved over it
            J.merge(saved or g.new_state("trial", "trial"), g.clone(src), sender=sender)
        except (TypeError, AttributeError, KeyError, ValueError, IndexError) as e:
            raise NotAPack("the pack's review could not be read") from e
        if eid is None:
            eid = self.new_effort(str(eff.get("name") or "Review Pack"), eid=str(eff.get("id") or ""))
        for name, data in pics.items():
            p = self.picture_path(eid, name)
            if not os.path.exists(p):
                _write(p, data)
        st = self.read_saved(eid) or self.load(eid)
        before = g.clone(st)
        counts = J.merge(st, src, sender=sender)
        counts["news"] = self._notes(head, eid, src) + J.news(before, st, src)
        counts["before"] = before
        self.save(eid, st)
        return eid, counts

    def _notes(self, head, eid, src):
        """4.356.0 (E34): what the person should know about the pack itself: a newer program made it, or pictures are missing."""
        out = []
        fmt = head.get("format")
        if isinstance(fmt, int) and fmt > PACK_FORMAT:
            out.append("A newer Graphics Review made this pack. What this one can read is here; update it to see the rest.")
        k = sum(1 for f in g.files_used(src) if not os.path.exists(self.picture_path(eid, f)))
        if k:
            out.append("%d picture%s missing from this pack. Ask %s to send it again." % (
                k, " is" if k == 1 else "s are", head.get("from") or "the sender"))
        return out

    # -------------------------------------------------------------------------------------------- old files
    def import_skreview(self, path):
        """A Stationkeeper Review file (format 1, GR1's first build) becomes an effort of its own."""
        import skreviewfile
        r = skreviewfile.load(path)
        base = os.path.splitext(os.path.basename(path))[0]
        name, i = base, 2
        while any(e["name"].lower() == name.lower() for e in self.s["efforts"]):
            name, i = "%s (%d)" % (base, i), i + 1
        eid = self.new_effort(name)
        st = self.load(eid)
        for p in r.pictures:
            np = {"id": p["id"], "name": p.get("name", "Picture"), "by": p["versions"][0].get("by", ""),
                  "at": p["versions"][0].get("at", g.now()), "versions": []}
            for v in p["versions"]:
                got = self.take_bytes(eid, r.files[v["file"]])
                nv = {"n": v["n"], "name": np["name"], "file": got["file"], "w": got["w"], "h": got["h"],
                      "by": v.get("by", ""), "at": v.get("at", g.now()), "marks": [], "next": v.get("next_no", 1),
                      "decisions": {}, "dlog": []}
                for m in v["marks"]:
                    nm = {"id": m["id"], "no": m["no"], "kind": m["kind"], "geom": [round(x) for x in m["geom"]],
                          "by": m["by"], "at": m["at"], "text": m.get("text", ""), "style": {}, "resolved": None,
                          "comments": []}
                    if (m.get("note") or "").strip():
                        nm["comments"].append({"id": g.uid(), "by": m["by"], "at": m["at"], "text": m["note"],
                                               "acks": []})
                    nv["marks"].append(nm)
                for d in v.get("decisions") or []:
                    nv["decisions"][d["by"]] = g.renamed(d["decision"])
                    nv["dlog"].append({"by": d["by"], "d": g.renamed(d["decision"]), "at": d["at"]})
                for who in {m["by"] for m in v["marks"]} | set(nv["decisions"]):
                    g.add_person(st, who)
                np["versions"].append(nv)
            st["pics"].append(np)
        self.save(eid, st)
        return eid
