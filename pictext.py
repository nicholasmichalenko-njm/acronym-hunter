"""The text the scan read in each picture, kept with the effort between checks (4.119.0; his words 2026-12-05: "a pass
on a large document that includes images ... fast and seemless").

A volume's next draft usually holds most of the same figures. Each picture's text is kept in picture_text.json in the
effort's working folder (the folder picreadings keeps the readings in), keyed by the picture's bytes, with the reader's
signature (app_gui.ocr_signature: the engine, its settings, the installed reader and the ignore list). The next check
reads only pictures that are new or changed; a different reader empties the store, so a reading is never reused from
another reader. The text is read from the effort's documents and follows the handling of the effort's folder.

get(key, sig) -> text or None     put(key, sig, text)     flush() -> True when it wrote
Nothing is kept when no effort folder is in use (picreadings.active() is False). Rules only (No AI); nothing leaves
the PC."""
import json, os, threading

FILE = "picture_text.json"
FORMAT = 1
MOST = 6000                                  # pictures kept per effort; the oldest go first

_lock = threading.Lock()
_state = {"folder": None, "sig": None, "rows": None, "dirty": False}


def _folder():
    try:
        import picreadings as PR
        return PR._state.get("folder")
    except Exception:                        # noqa: BLE001
        return None


def _load(sig):
    """The rows for the folder in use and this signature (loaded once; another folder or signature starts afresh)."""
    folder = _folder()
    if folder != _state["folder"]:
        _flush_locked()
        _state.update(folder=folder, sig=None, rows=None, dirty=False)
    if not folder:
        return None
    if _state["rows"] is None:
        rows, got_sig = {}, None
        p = os.path.join(folder, FILE)
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict) and int(d.get("format", 0)) <= FORMAT:
                    rows, got_sig = dict(d.get("pictures") or {}), d.get("reader")
            except (OSError, ValueError):
                import diag
                diag.swallowed()
        _state.update(rows=rows, sig=got_sig)
    if _state["sig"] != sig:                 # another reader: nothing kept is used
        _state.update(rows={}, sig=sig, dirty=True)
    return _state["rows"]


def get(key, sig):
    if not key or not sig:
        return None
    with _lock:
        rows = _load(sig)
        return None if rows is None else rows.get(key)


def put(key, sig, text):
    if not key or not sig:
        return False
    with _lock:
        rows = _load(sig)
        if rows is None:
            return False
        rows.pop(key, None)
        rows[key] = str(text or "")
        while len(rows) > MOST:
            rows.pop(next(iter(rows)))
        _state["dirty"] = True
    return True


def _flush_locked():
    if not _state["dirty"] or not _state["folder"] or _state["rows"] is None:
        return False
    p = os.path.join(_state["folder"], FILE)
    tmp = p + ".tmp"
    try:
        os.makedirs(_state["folder"], exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"format": FORMAT, "reader": _state["sig"], "pictures": _state["rows"]}, f)
        os.replace(tmp, p)
        _state["dirty"] = False
        return True
    except OSError:
        import diag
        diag.swallowed()
        return False


def flush():
    with _lock:
        return _flush_locked()


def forget():
    """Drop what is loaded (tests; a folder switch is noticed by itself)."""
    with _lock:
        _state.update(folder=None, sig=None, rows=None, dirty=False)
