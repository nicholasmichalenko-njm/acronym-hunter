"""Misread fixes safe to share (TL4, 4.274.0; his pick of 2026-12-21 10:05 MT, "Middle path"): a fix for misread text
("KSTR > KSTL") is plain words and can hold a word from one effort (a program name, a customer term, a part number).
Only the fixes ticked as safe to share go out with a reader update (the Knowledge Pack that Share with everyone makes);
the rest stay on the PC where they were made. Nothing is ticked until someone ticks it. The ticks are kept by the
misread text in ocr_fixes_shared.json in the config folder, beside ocr_corrections.csv, whose form does not change.
Standard library only; rules only (No AI); nothing leaves the PC."""
import csv, json, os

FILE = "ocr_fixes_shared.json"
FORMAT = 1


def _path(config_dir):
    return os.path.join(config_dir, FILE)


def shared(config_dir):
    """The misread texts ticked as safe to share."""
    try:
        with open(_path(config_dir), encoding="utf-8") as f:
            d = json.load(f)
        return set(d.get("shared", [])) if isinstance(d, dict) else set()
    except (OSError, ValueError):
        return set()


def set_shared(config_dir, misreads):
    """Tick exactly these misread texts as safe to share."""
    os.makedirs(config_dir, exist_ok=True)
    tmp = _path(config_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "shared": sorted({" ".join(str(m).split()) for m in misreads if str(m).strip()})}, f)
    os.replace(tmp, _path(config_dir))


def to_share(rows, config_dir):
    """The fix rows ([misread, correct, note]) ticked as safe to share."""
    ok = shared(config_dir)
    return [r for r in rows if r and r[0] in ok]


def count(rows):
    """How many fixes a pack made now carries (for its info)."""
    import app_gui as A
    return len(to_share(rows, A.CONFIG_DIR))


def pack_file(path):
    """The fixes file a Knowledge Pack carries: a copy of path with only the ticked fixes, in the sandbox's temp folder,
    or "" (left out of the pack) when none is ticked or path does not exist."""
    import app_gui as A
    if not os.path.isfile(path):
        return ""
    rows = to_share(A.read_ocr_fix_rows(), A.CONFIG_DIR)
    if not rows:
        return ""
    out = os.path.join(A.SANDBOX_TEMP, "shared_" + os.path.basename(path))
    with open(out, "w", newline="", encoding=A.CSV_WRITE_ENCODING) as f:
        w = csv.writer(f)
        w.writerow(["Misread", "Correct", "Note"])
        w.writerows(rows)
    return out
