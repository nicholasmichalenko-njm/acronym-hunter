"""One graphic's file checked against the effort's acronym list before it is placed in a volume (4.125.0; AC5 of
claude/stationkeeper-acronyms-direction.md: "checking one graphic's file from Graphics before it is placed, so a wrong
meaning is caught before it reaches a volume").

check(path, entries, reads=None) -> {"file", "at", "how", "terms": {term: n}, "not_listed": [terms],
                                     "differ": [(term, as written, the list's meaning)], "unread": bool}
A picture is read by OCR (the same reader as the scan); a vector drawing by its own words first; an embedded-style file
(PowerPoint, Visio, Excel, Word) by the words stored in it. Kept with the effort by its Graphics row and version (graphic_checks in
its settings; 4.125.1), so the Graphics register can show it. Reads only; the file is not changed. Rules only (No AI)."""
import datetime, os, re
from counted import s as _pl

KEY = "graphic_checks"
PICTURES = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp")
VECTORS = (".svg", ".svgz", ".emf", ".wmf", ".emz", ".wmz")
FILES = (".pptx", ".vsdx", ".xlsx", ".docx")


def read(path):
    """(text, how): how "exact", "picture" or "" when the words could not be read."""
    import app_gui as A
    import draftfigs as FG
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        data = f.read()
    if ext in PICTURES:
        text = A.read_image_bytes(data)
        return text, "picture" if text.strip() else ""
    if ext in VECTORS:
        text, how = A.read_vector(data, ext)
        return text, ("picture" if how == "OCR" else "exact") if text.strip() else ""
    if ext in FILES:
        lines = FG._package_text(data, ext)
        if ext == ".docx":                                      # a Word file holding a graphic: its figures too
            lines += [f["text"] for f in FG.read(path) if f.get("text")]
        return "\n".join(lines), "exact" if lines else ""
    return "", ""


def check(path, entries, reads=None):
    import acrfix as F
    import app_gui as A
    listed = {t: (d or "") for t, d in entries if t}
    text, how = read(path)
    terms = {}
    for t in listed:
        n = len(F._term_rx(t).findall(text))
        if n:
            terms[t] = n
    common = A.common_words()
    not_listed = []
    for m in F._ACR.finditer(text):
        t = m.group(1)
        if reads is not None and t not in listed:
            t = reads(t) or t
        if t in listed or t in F._SKIP or len(t) < 2 or t.lower() in common or t in not_listed:
            continue
        not_listed.append(t)
        terms[t] = terms.get(t, 0) + 1
    differ = []
    for t in sorted(terms):
        for m in re.finditer(r"\(\s*" + re.escape(t) + r"s?\s*\)", text):
            lf = " ".join(str(A._long_form_before(t, text, m.start()) or "").split())
            mine = listed.get(t, "")
            if lf and mine and not mine.upper().startswith("MULTIPLE") and _norm(lf) != _norm(mine):
                differ.append((t, lf, mine))
                break
    return {"file": os.path.basename(path), "at": datetime.datetime.now().isoformat(timespec="seconds"), "how": how,
            "terms": terms, "not_listed": not_listed, "differ": differ, "unread": not how}


def _norm(x):
    return re.sub(r"[^a-z0-9]+", " ", str(x or "").casefold()).strip()


def keep(ws, result, row="", version=""):
    """4.125.1: kept by the Graphics row (its document) and the version checked, not by the file's name alone, so a file of
    the same name elsewhere, or a newer version, never shows this result."""
    if ws is None or not result:
        return False
    d = dict(ws.get(KEY, {}) or {})
    r = {k: (list(map(list, v)) if k == "differ" else v) for k, v in result.items()}
    r["version"] = str(version or "")
    d[row or result["file"]] = r
    ws.set(KEY, d)
    return True


def kept(ws):
    """Every kept check, by Graphics row; each is also found by its file's name (the newest of that name), for reading only.
    The Graphics register matches by row and version (for_row)."""
    d = dict((ws.get(KEY, {}) if ws is not None else {}) or {})
    by_name = {}
    for r in sorted(d.values(), key=lambda r: str(r.get("at", ""))):
        by_name[r.get("file", "")] = r
    return {**by_name, **d}


def for_row(got, g):
    """The check kept for this Graphics row: its result, "earlier" when an earlier version was checked, or None."""
    r = got.get(g.get("id", ""))
    if not r or r.get("file") != g.get("file"):
        return None
    return r if str(r.get("version", "")) == str(g.get("version") or "") else "earlier"


def said(r):
    """The Acronyms mark of a checked graphic, in one line."""
    if not r:
        return ""
    if r.get("unread"):
        return "Checked: could not read its words, check by eye"
    bits = []
    if r.get("not_listed"):
        bits.append(f"{len(r['not_listed'])} not in the list ({', '.join(r['not_listed'][:5])})")
    if r.get("differ"):
        bits.append(f"{len(r['differ'])} meaning{_pl(len(r['differ']))} {_pl(len(r['differ']), 'differ', 'differs')} ({', '.join(x[0] for x in r['differ'][:5])})")
    return "Checked: " + ("; ".join(bits) if bits else (f"{len(r.get('terms') or {})} term{_pl(len(r.get('terms') or {}))}, all in the list"
                                                         if r.get("terms") else "no terms found"))
