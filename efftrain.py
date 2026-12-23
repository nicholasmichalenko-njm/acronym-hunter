"""The effort is the training packet (3.76.0): every fix made in the moment saves a training sample.

A misread fixed, a find that is not text, a part of a longer term, a term the scan missed: each quietly adds one line to
training_samples.json in the effort's working folder (the app data folder), so the samples travel with the effort's
folder, its package and Add to this effort. No one makes a training pack. The Training app's Learn from an effort...
reads them; the same sample twice counts once (each has an id from its content).
The samples hold the text read, the right text, the place it was found and when, and (3.80.0) the picture's part
as a PNG in training_crops; the crops are customer content and follow the handling of the effort's folder. Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib, os, re
import workspace as W

FILE = "training_samples.json"
FORMAT = 1
KINDS = ("misread", "not text", "part", "missed", "confirmed")
TEACH = ("misread", "missed", "confirmed")        # LR1 (4.165.0): the kinds whose picture and right text teach the reader


def path_of(root):
    return os.path.join(root, FILE)


def _root(s):
    ws = getattr(s, "ws", None)
    return getattr(ws, "root", "") if ws is not None else ""


def load(root):
    d = W.read_json(path_of(root), {}) if root else {}
    return list(d.get("samples", [])) if isinstance(d, dict) else []


def sample_id(kind, read, right, where):
    return hashlib.sha1("|".join([kind, read or "", right or "", where or ""]).encode("utf-8")).hexdigest()[:12]


CROPS = "training_crops"
CROP_NAME = re.compile(r"^[0-9a-f]{12}\.png$")


def add(s, kind, read, right="", places=(), crop=None, extra=None):
    """One sample for the effort of session s (no effort: nothing is kept). crop (3.80.0): the picture's part as a PIL
    image, kept as training_crops/<id>.png beside the samples. extra: as add_at. Returns the sample or None.
    4.159.0 (D27): nothing is kept in SCIF-ready, nor for an effort above CUI or with its sensitivity not set
    (secure.training_ok, the rule the status line states)."""
    import secure
    root = _root(s)
    if not root or getattr(s, "effort", None) is None or not secure.training_ok():
        return None
    return add_at(root, kind, read, right, places, crop, extra)


def add_at(root, kind, read, right="", places=(), crop=None, extra=None):
    """4.272.0 (TL1): one sample in the samples folder root (an effort's working folder, or the Training library's own
    folder for lines not in an effort). extra: more keys kept on the sample (a loose line's sensitivity "level").
    The caller has checked that training data may be kept. Returns the sample or None."""
    if not root or kind not in KINDS:
        return None
    if kind == "confirmed" and (crop is None or isinstance(crop, str)):
        return None                                      # LR1: a confirmed reading teaches only with its picture
    where = str((list(places) or [""])[0])
    sid = sample_id(kind, read, right, where)
    name = ""
    if crop is not None and not isinstance(crop, str):
        try:
            os.makedirs(os.path.join(root, CROPS), exist_ok=True)
            name = f"{CROPS}/{sid}.png"
            crop.save(os.path.join(root, CROPS, f"{sid}.png"), format="PNG")
        except (OSError, ValueError, AttributeError):
            import diag
            diag.swallowed()
            name = ""
    x = {"id": sid, "kind": kind, "read": read or "", "right": right or "", "where": where,
         "crop": name or (crop if isinstance(crop, str) else ""), "when": datetime.datetime.now().isoformat(timespec="seconds")}
    x.update(extra or {})
    rows = load(root)
    if any(r.get("id") == x["id"] for r in rows):
        return x
    rows.append(x)
    try:
        W.write_json(path_of(root), {"format": FORMAT, "samples": rows})
    except OSError:
        import diag
        diag.swallowed()
        return None
    return x


def own_crop(x):
    """4.272.0: the sample's picture is its own training_crops/<id>.png (never a path that leaves its folder, from a
    samples file another PC wrote)."""
    c = str(x.get("crop") or "")
    return c.startswith(CROPS + "/") and bool(CROP_NAME.match(c[len(CROPS) + 1:]))


def remove(s, sid):
    """4.56.0: Undo of a fix: the sample with this id leaves the effort's samples (its crop, if any, too). True when
    it was there."""
    return remove_at(_root(s), sid)


def remove_at(root, sid):
    """4.272.0 (TL1): remove one sample (and its crop) from the samples folder root. True when it was there."""
    rows = load(root)
    keep = [r for r in rows if r.get("id") != sid]
    if not root or len(keep) == len(rows):
        return False
    gone = [r for r in rows if r.get("id") == sid]
    try:
        W.write_json(path_of(root), {"format": FORMAT, "samples": keep})
        for r in gone:
            if own_crop(r) and os.path.isfile(os.path.join(root, r["crop"])):
                os.remove(os.path.join(root, r["crop"]))
    except OSError:
        import diag
        diag.swallowed()
        return False
    return True


def fix_at(root, sid, right):
    """4.272.0 (TL1): Fix the text of one sample: its right text becomes right. A line whose right text is what was
    read becomes "confirmed" (with its picture), one that differs "misread"; "missed" stays missed. The id stays, so
    a sample sent before is not sent twice. Returns the sample or None."""
    right = " ".join(str(right or "").split())
    rows = load(root)
    for r in rows:
        if r.get("id") == sid:
            if not right:
                return None
            r["right"] = right
            if r.get("kind") in ("misread", "confirmed", "not text", "part"):
                r["kind"] = "confirmed" if right == (r.get("read") or "") and r.get("crop") else "misread"
            r["fixed"] = datetime.datetime.now().isoformat(timespec="seconds")
            try:
                W.write_json(path_of(root), {"format": FORMAT, "samples": rows})
            except OSError:
                import diag
                diag.swallowed()
                return None
            return r
    return None


def learn(roots, have=(), crops_to=""):
    """Learn from an effort: the samples of the effort folders in roots that are not in have (ids). With crops_to, each
    sample's picture crop is copied there (3.80.0) and the sample names the copy. Returns [sample]."""
    import shutil
    seen, out = set(have), []
    for root in roots:
        for x in load(root):
            if x.get("id") and x["id"] not in seen:
                seen.add(x["id"])
                y = dict(x, effort=os.path.basename(os.path.normpath(root)))
                src = os.path.join(root, *x["crop"].split("/")) if x.get("crop") else ""
                if crops_to and src and os.path.isfile(src):
                    try:
                        os.makedirs(crops_to, exist_ok=True)
                        shutil.copy2(src, os.path.join(crops_to, os.path.basename(src)))
                        y["crop"] = os.path.basename(src)
                    except OSError:
                        import diag
                        diag.swallowed()
                out.append(y)
    return out


def to_lines(samples, crops_dir, save=None):
    """LR1 (4.165.0): each learned sample of a kind in TEACH that has its picture and the right text becomes one corrected
    line the reader is taught from (Stationkeeper Training's labels.txt, corrections.save_sample), so Check, Train and
    Measure use it; a "confirmed" one teaches what the reader already reads right, so it does not unlearn it.
    Returns how many lines were added."""
    if save is None:
        import corrections
        save = corrections.save_sample
    from PIL import Image
    n = 0
    for x in samples:
        name = os.path.basename(str(x.get("crop") or "").replace("\\", "/"))
        text = " ".join(str(x.get("right") or "").split())
        p = os.path.join(crops_dir, name) if name and crops_dir else ""
        if x.get("kind") not in TEACH or not text or not p or not os.path.isfile(p):
            continue
        try:
            with Image.open(p) as im:
                img = im.convert("RGB")
            save(img, text, x.get("read", ""), 1.0, "effort " + (x.get("kind") or ""), (0, 0, img.width, img.height))
            n += 1
        except (OSError, ValueError, PermissionError):
            import diag
            diag.swallowed()
    return n


def for_pack(roots, have=()):
    """TR0 (4.160.0): the samples of the effort folders in roots not in have (ids), for Send training data...: the place
    and the effort's name are coded (customer file names and effort names never leave the PC), the crop is named by its
    file only. Returns [(sample, crop path or "")]."""
    seen, out = set(have), []
    for root in roots:
        for x in load(root):
            if x.get("id") and x["id"] not in seen:
                seen.add(x["id"])
                src = os.path.join(root, *x["crop"].split("/")) if x.get("crop") else ""
                src = src if src and os.path.isfile(src) else ""
                y = {k: x.get(k, "") for k in ("id", "kind", "read", "right", "when")}
                y.update(where=_code(x.get("where", "")), effort=_code(os.path.basename(os.path.normpath(root))),
                         crop=os.path.basename(src) if src else "")
                out.append((y, src))
    return out


def _code(text):
    return hashlib.sha1(str(text or "").encode("utf-8")).hexdigest()[:10] if text else ""


def keep(keep_path, samples, crops=None, crops_dir=""):
    """Add samples to Stationkeeper Training's kept samples (training_data/from_efforts.json), the same id once. crops:
    {file name: bytes} written to crops_dir; a name that is not a plain .png file name is not written. Returns the new
    samples."""
    import workspace as W
    have = W.read_json(keep_path, {}) or {}
    ids = set(have.get("ids", []))
    new = []
    for x in samples:
        if not isinstance(x, dict) or not x.get("id") or x["id"] in ids or x.get("kind") not in KINDS:
            continue
        ids.add(x["id"])
        x = dict(x)
        name = str(x.get("crop") or "")
        if name and not CROP_NAME.match(name):              # only <sample id>.png: no folder, drive or device name
            name = ""
        x["crop"] = name
        if name and crops and name in crops and crops_dir:
            try:
                os.makedirs(crops_dir, exist_ok=True)
                with open(os.path.join(crops_dir, name), "wb") as f:
                    f.write(crops[name])
            except OSError:
                import diag
                diag.swallowed()
        new.append(x)
    if new:
        os.makedirs(os.path.dirname(keep_path), exist_ok=True)
        W.write_json(keep_path, {"format": 1, "ids": list(have.get("ids", [])) + [x["id"] for x in new],
                                 "samples": list(have.get("samples", [])) + new})
    return new
