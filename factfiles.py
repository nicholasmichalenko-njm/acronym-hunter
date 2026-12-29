"""An old name or value in our other files and in pictures (4.362.0, FE-2, open item 294; claude/stationkeeper-little-used-
features-direction.md, "Facts and Numbers, every place a fact is stated"; his card of 2026-12-27: "Drafts, resumes and
graphics").

Read: the newest version of every file on Documents that is ours, the pictures and charts inside the drafts, and pictures not
read before (their text is kept with the effort, picpool). Not read: a customer's file, a redline, a draft the check already
read, an earlier version. Only what changed is looked for (walloftruth.old_uses): a number that merely differs is not
reported here, because a resume or an older report has numbers of its own.

ours(ws, drafts) -> [{"doc", "name", "path", "kept"}]     drafts: [(volume, path)] the check reads; kept(): the words kept at Add
wanted(files, drafts) -> how many files and drafts with pictures there are to read (0: nothing to do)
read(files, drafts, say=None, stop=None) -> {"files": [{"doc", "name", "file", "parts": [(where, text, in a picture)]}],
    "pics": {draft path: [(name, text)]}, "pictures": n, "unread": [name], "stopped": bool}. Touches nothing of the
    effort but the pictures' kept text, so it runs on a worker thread; stop() True ends it, keeping what was read
found(rec, got) -> (rows, look): rows [{"doc", "name", "old", "now", "places", "first", "keys", "labels"}], one a file; look:
    findings to look at, as walloftruth.checked gives them, with "doc"
Rules only (No AI); nothing leaves the PC and no file is changed."""
import os
import re
import zipfile

import diag
import walloftruth as WT

NOT_OURS = ("customer", "qa", "bidders")                 # Documents' words for whose a file is: the customer's, one way or another
_PICTURE = re.compile(r"\(Image\)|, image ")               # app_gui's label for words read from a picture


def ours(ws, drafts):
    import draftvols as DV
    import typemarks as T
    lib = DV._library(ws)
    if lib is None:
        return []
    have = {os.path.normcase(os.path.abspath(p)) for _v, p in drafts}
    out = []
    for d in lib.all:
        kinds = T.of(lib, d)
        if not d.get("versions") or d.get("category", "customer") in NOT_OURS or "customer" in kinds or "redline" in kinds:
            continue
        paths = [os.path.normcase(os.path.abspath(p)) for p in map(lib.path_of, d["versions"]) if p]
        if have & set(paths):
            continue                                     # a draft the check reads, whichever of its versions that was
        v = lib.latest(d)
        out.append({"doc": d["id"], "name": d["name"], "path": lib.path_of(v) or "", "file": v.get("file") or "",
                    "kept": lambda v=v: "\n".join(str(s.get("x") or "") for s in lib.text(v))})
    return out


def _has_figures(path):
    try:
        with zipfile.ZipFile(path) as z:
            return any(n.startswith(("word/media/", "word/charts/", "word/diagrams/", "word/embeddings/")) for n in z.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def wanted(files, drafts):
    return len(files) + sum(1 for _v, p in drafts if _has_figures(p))


def _rows(path):
    """A workbook's sheets with their numbers, a row a line (the scan's own reader leaves numbers out)."""
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        for name in wb.sheetnames:
            lines = [" ".join(str(int(c) if isinstance(c, float) and c.is_integer() else c) for c in r if c is not None)
                     for r in wb[name].iter_rows(values_only=True)]
            yield name, "\n".join(x for x in lines if x)
    finally:
        wb.close()


def _flat(text):
    return " ".join(str(text or "").split())


def _file(f, say):
    """(parts, what could not be read) of one file."""
    import app_gui as A
    path, base = f["path"], os.path.basename(f["path"])
    ext = os.path.splitext(path)[1].lower()
    if not path or not os.path.isfile(path) or ext not in A.SUPPORTED_EXTS:
        text = _flat(f["kept"]())                        # not on this PC, or a kind the scan does not read: its kept words
        here = bool(path) and os.path.isfile(path)
        return ([("", text, False)] if text else []), ([] if here and text else [f["name"]])
    A._typed_only.skips = skipped = []                   # this thread's own: a scan under way keeps what it could not read
    try:
        chunks = A.extract_chunks_from_file(path, say, 1, 1)
    finally:
        del A._typed_only.skips
    sheets = {f"{base} ({n})": t for n, t in _rows(path)} if ext == ".xlsx" else {}
    parts = [(lab[len(base):].strip(" ()"), _flat(x), bool(_PICTURE.search(lab))) for lab, x in chunks if lab not in sheets]
    parts += [(n[len(base):].strip(" ()"), t, False) for n, t in sheets.items() if t]
    return parts, ([f["name"]] if [x for x in skipped if x[1] != A.POOR] or not parts and ext == ".pdf" else [])


def _pictures(path, say):
    """The pictures, charts and SmartArt of a draft: ([(name, text)], how many pictures, [name not read]). A text box is
    the draft's own text, already checked."""
    import draftfigs as FG
    import setupdoc as SD
    own = _flat(" ".join(t for t, _s, _l in SD.docx_paragraphs(path)))
    out, n, unread = [], 0, []
    for f in FG.read(path, say):
        if f["how"] == "count":
            continue
        n += f["how"] in ("picture", "unread")
        if f["how"] == "unread":
            unread.append(f["label"])
        elif _flat(f["text"]) and not (f["how"] == "exact" and all(_flat(x) in own for x in f["text"].split("\n"))):
            out.append((f["label"], _flat(f["text"])))
    return out, n, unread


def read(files, drafts, say=None, stop=None):
    import app_gui as A
    got = {"files": [], "pics": {}, "pictures": 0, "unread": [], "stopped": False}

    def tell(text):
        if stop is not None and stop():
            raise A.ScanCancelled()
        if say is not None and text:
            say(text)

    try:
        for vol, path in drafts:
            if not _has_figures(path):
                continue
            tell(f"Pictures in {vol}")
            try:
                got["pics"][path], n, bad = _pictures(path, lambda m, v=vol: tell(f"{v}: {m}"))
            except Exception:  # noqa: BLE001  the draft's text was checked; its pictures are said to be unread
                diag.swallowed()
                n, bad = 0, ["pictures"]
            got["pictures"] += n
            got["unread"] += [f"{b} in {vol}" for b in bad]
        for i, f in enumerate(files, 1):
            head = f"{f['name']} ({i} of {len(files)})"
            tell(head)
            try:
                parts, bad = _file(f, lambda _m, h=head: tell(h))
            except Exception:  # noqa: BLE001
                diag.swallowed()
                parts, bad = [], [f["name"]]
            got["unread"] += bad
            got["pictures"] += sum(1 for _w, _t, p in parts if p)
            if parts or not bad:
                got["files"].append({"doc": f["doc"], "name": f["name"], "file": f["file"], "parts": parts})
    except A.ScanCancelled:
        got["stopped"] = True
    return got


def _pieces(parts):
    """[(where, one sentence or a picture's whole text, in a picture)]"""
    for where, text, pic in parts:
        if pic:
            yield where, text, True
            continue
        for line in text.split("\n"):
            for s in WT.sentences(line):
                yield where, s, False


def _around(text, words, most=300):
    """The sentence, or the part of a long one round the words."""
    if len(text) <= most:
        return text
    m = re.search(re.escape(words), text, re.I)
    i = max(0, (m.start() if m else 0) - most // 2)
    return ("..." if i else "") + text[i:i + most].strip() + ("..." if i + most < len(text) else "")


def found(rec, got):
    truths, ignored = WT.items(rec), set(rec.data.get("truth_ignored", []))
    rows, look = [], []
    for f in got["files"]:
        hits = []                                        # (truth, found, count, what is shown, key)
        for t in truths:
            for u in WT.old_in_name(t, os.path.splitext(f["file"])[0], f["name"]):
                key = WT._key(t["id"], "file " + f["doc"], "name|" + f["file"])
                hits.append((t, u, 1, "In the file's own name: " + (f["file"] or f["name"]), key, "file name"))
        for where, s, pic in _pieces(f["parts"]):
            for t in truths:
                for u in WT.old_uses(t, s):
                    shown = ("In a picture: " if pic else "") + _around(s, u["found"])
                    hits.append((t, u, u["n"], shown, WT._key(t["id"], "file " + f["doc"], f"{where}|{s}" if pic else s), where))
        hits = [h for h in hits if h[4] not in ignored]
        sure = [h for h in hits if not h[1]["look"]]
        for t, u, _n, shown, key, where in hits:
            if u["look"]:
                look.append({"id": t["id"], "label": t["label"], "value": t["value"], "volume": f["name"], "section": where, "sentence": shown,
                             "problem": u["problem"], "found": u["found"], "key": key, "look": True, "doc": f["doc"]})
        if sure:
            rows.append({"doc": f["doc"], "name": f["name"], "old": ", ".join(dict.fromkeys(h[1]["found"] for h in sure)),
                         "now": ", ".join(dict.fromkeys(h[0]["value"] for h in sure)), "places": sum(h[2] for h in sure),
                         "first": sure[0][3], "keys": list(dict.fromkeys(h[4] for h in sure)), "labels": list(dict.fromkeys(h[0]["label"] for h in sure))})
    return rows, look
