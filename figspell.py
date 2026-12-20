"""The graphics spelling check (GS1, 4.265.0; open item 211, claude/stationkeeper-technical-editing-direction.md,
"Graphics spelling"; his idea I-018, 2026-12-14 09:53 MT: "Also a OCR tool for images and graphics that catch things
like spelling errors", and his cards of 2026-12-20: "Both, one check", "Show the picture, sort sure from unsure",
"Both: Word comment and Graphics Review").

One rule, fig_spelling ("A misspelled word in a figure"), for Copy Review (a draft's figures, with its text) and for the
Graphics tab's Check (one graphic file before it is placed). A word of four letters or more, in any case, that no list
knows (the word list, the effort's Style Sheet, the dictionaries, the acronym lists, the proper nouns) is found. A word
stored in the file exactly (SmartArt, charts, text boxes, embedded files) is always sure; a word read from a picture is
sure when the reader's confidence for its line is at or above the sure level on Rules, else it goes to Check by eye
(never dropped). Capitals-only words of two to five letters are left to the acronym tools. The reader's fixes list
(misread > right) is applied first, as at every read.

figures(path, say=None) -> the draft's figures, with each picture's bytes   (draftfigs.read(keep=True))
one_file(path) -> the figures of one graphic file (a picture, a drawing, a PowerPoint, Visio, Excel or Word file)
check(figs, known=(), sure=SURE) -> [find]: {"figure", "word", "suggest", "sure", "conf", "boxes", "line", "para",
                                             "how", "data", "key"}
findings(finds) -> Copy Review findings (techedit's shape, rule fig_spelling; the unsure ones in the Check by eye group)
cutout(data, boxes) -> PNG bytes of the picture around the word, the word boxed, or b""
suggest(word) -> the nearest word-list word one or two letters away, in the word's case, or ""
note(f) -> the comment the edited copy writes on the figure
Rules and word lists only (No AI); the same sandboxed reader as the scan; nothing leaves the PC."""
import hashlib
import io
import os
import re

RULE = "fig_spelling"
BY_EYE = "Check by eye"
SURE = 0.80                                  # the starting sure level (Rules: fig_sure); a reading below it is Check by eye
SURE_CHOICES = ("60%", "70%", "80%", "90%")
MIN_LEN = 4
_WORD = re.compile(r"[A-Za-z][A-Za-z'’]+")
_ABC = "abcdefghijklmnopqrstuvwxyz"


def sure_level(values):
    """The sure level (0 to 1) from the writing rules' values ({"fig_sure": "80%"}), else the starting value."""
    v = str((values or {}).get("fig_sure") or "").strip().rstrip("%")
    try:
        n = float(v)
    except ValueError:
        return SURE
    return n / 100 if n > 1 else n


# ------------------------------------------------------------------ reading the figures
def figures(path, say=None):
    import draftfigs as FG
    return [f for f in FG.read(path, say, keep=True) if f.get("how") in ("exact", "picture")]


def one_file(path):
    """The figures of one graphic file, for the Graphics tab's Check."""
    import acrgraphic as AGR
    import app_gui as A
    import draftfigs as FG
    ext = os.path.splitext(path)[1].lower()
    name = os.path.basename(path)
    with open(path, "rb") as f:
        data = f.read()
    if ext in AGR.PICTURES:
        text = A.read_image_bytes(data)
        return [{"label": name, "text": text, "how": "picture", "para": None, "data": data, "ext": ext}] if text.strip() else []
    if ext in AGR.VECTORS:
        text, how = A.read_vector(data, ext)
        if not text.strip():
            return []
        f = {"label": name, "text": text, "how": "picture" if how == "OCR" else "exact", "para": None}
        if how == "OCR":
            f.update(data=data, ext=ext)
        return [f]
    if ext in AGR.FILES:
        lines = FG._package_text(data, ext)
        out = [{"label": name, "text": "\n".join(lines), "how": "exact", "para": None}] if lines else []
        if ext == ".docx":                                      # a Word file holding a graphic: its figures too
            out += figures(path)
        return out
    return []


def _readings(data):
    """[(box, text, confidence)] of a picture: kept with the effort, read at this session, or read now."""
    import app_gui as A
    got = None
    try:
        import picreadings as PR
        got = PR.get(PR.key_of_bytes(data))
    except Exception:  # noqa: BLE001
        got = None
    if not got:
        got = A._OCR_READINGS.get(hashlib.sha1(data).hexdigest())
    if not got:
        try:
            got = A.scan_readings(data)
        except Exception:  # noqa: BLE001  the reader could not run: the text alone, every word Check by eye
            import diag
            diag.swallowed()
            got = []
    return [(tuple(b), str(t), float(c)) for b, t, c, *_how in got]


def _lines(fig):
    """[(text, confidence, box or None)] of one figure. Words stored exactly are sure (confidence 1)."""
    if fig.get("how") == "exact" or not fig.get("data"):
        conf = 1.0 if fig.get("how") == "exact" else 0.0
        return [(t, conf, None) for t in (fig.get("text") or "").split("\n") if t.strip()]
    got = _readings(fig["data"])
    if not got:
        return [(t, 0.0, None) for t in (fig.get("text") or "").split("\n") if t.strip()]
    return [(t, c, b) for b, t, c in got if t.strip()]


def _fix_line(text, fixes):
    for wrong, right in (fixes or {}).items():
        if wrong and wrong.casefold() in text.casefold():
            text = re.sub(r"(?<![\w])" + re.escape(wrong) + r"(?![\w])", right, text, flags=re.I)
    return text


def _word_box(box, line, a, b):
    """The word's box inside its line's box, by its share of the line's letters."""
    if not box:
        return None
    x0, y0, x1, y1 = box
    n = max(1, len(line))
    w = x1 - x0
    return (x0 + w * a / n, y0, x0 + w * b / n, y1)


# ------------------------------------------------------------------ the check
def _skip(w):
    return len(w) < MIN_LEN or (w.isupper() and len(w) <= 5)


def check(figs, known=(), sure=SURE, fixes=None, words=None):
    """The unknown words of the figures, one find per figure and word (every place of it boxed)."""
    import techedit as T
    if fixes is None:
        try:
            import app_gui as A
            fixes = A.load_ocr_fixes()
        except Exception:  # noqa: BLE001
            fixes = {}
    words = T.word_list() if words is None else words
    extra = {str(k).lower() for k in known if k}
    out, at = [], {}
    for fig in figs:
        if fig.get("how") not in ("exact", "picture"):
            continue
        for line, conf, box in _lines(fig):
            text = _fix_line(line, fixes) if fig.get("how") == "picture" else line
            for m in _WORD.finditer(text):
                w = m.group(0).strip("'’")
                if _skip(w) or T._known(w, words, extra):
                    continue
                k = (fig["label"], w.casefold())
                wb = _word_box(box, text, m.start(), m.end())
                f = at.get(k)
                if f is None:
                    f = {"figure": fig["label"], "word": w, "suggest": "", "conf": conf, "boxes": [], "line": text.strip(),
                         "para": fig.get("para"), "how": fig["how"], "data": fig.get("data"), "ext": fig.get("ext", ""),
                         "key": f"{RULE}|{fig['label']}|{w}"}
                    at[k] = f
                    out.append(f)
                f["conf"] = max(f["conf"], conf)
                if wb and not any(_overlaps(wb, x) for x in f["boxes"]):
                    f["boxes"].append(wb)
    for f in out:
        f["sure"] = f["how"] == "exact" or f["conf"] >= sure
        f["suggest"] = suggest(f["word"], words)
    return out


def _overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


# ------------------------------------------------------------------ the suggestion
def _edits1(w):
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = {a + b[1:] for a, b in splits if b}
    out |= {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
    out |= {a + c + b[1:] for a, b in splits if b for c in _ABC}
    out |= {a + c + b for a, b in splits for c in _ABC}
    return out


def _case(src, new):
    if src.isupper():
        return new.upper()
    if src[:1].isupper():
        return new[:1].upper() + new[1:]
    return new


def suggest(word, words=None):
    """The nearest word-list word one or two letters away ("Telemtry" -> "Telemetry"), or ""."""
    import techedit as T
    words = T.word_list() if words is None else words
    lw = word.lower().replace("’", "'")

    def best(c):
        return sorted(c, key=lambda x: (x[:1] != lw[:1], abs(len(x) - len(lw)), x))[0] if c else ""
    one = {x for x in _edits1(lw) if x in words}
    if one:
        return _case(word, best(one))
    if len(lw) > 12:
        return ""
    two = {y for x in _edits1(lw) for y in _edits1(x) if y in words}
    return _case(word, best(two)) if two else ""


# ------------------------------------------------------------------ for Copy Review and the edited copy
TITLE = "A misspelled word in a figure"
WHY = "Graphics spelling: no word list, Style Sheet or acronym list knows it. Fix it in the graphic's source file."
WHY_EYE = "Graphics spelling, Check by eye: the reader was not sure of this word. Look at the picture."


def findings(finds):
    """Copy Review findings: Check level, group Mechanics, or Check by eye when the reader was not sure."""
    out = []
    for f in finds:
        out.append({"key": f["key"], "rule": RULE, "title": TITLE, "group": "Mechanics" if f["sure"] else BY_EYE,
                    "level": "Check", "para": f["para"] if f["para"] is not None else -1, "start": 0, "end": 0,
                    "hit": f["word"], "fix": f["suggest"], "sentence": f["line"], "section": f["figure"],
                    "why": WHY if f["sure"] else WHY_EYE, "figure": f["figure"], "sure": f["sure"],
                    "conf": round(f["conf"], 2), "boxes": [list(map(float, b)) for b in f["boxes"]], "how": f["how"],
                    "data": f["data"], "ext": f["ext"], "note": note(f)})
    return out


def note(f):
    word, right = f.get("word") or f.get("hit"), f.get("suggest") if "suggest" in f else f.get("fix")
    return (f"Spelling in the graphic: {word}" + (f" > {right}" if right else "") +
            ". Fix it in the graphic's source file.")


def cutout(data, boxes, pad=40):
    """PNG bytes: the picture around the word's boxes, each boxed in red; b"" when the picture cannot be opened."""
    if not data or not boxes:
        return b""
    try:
        from PIL import Image, ImageDraw
        im = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:  # noqa: BLE001  a drawing PIL cannot open (EMF): no cut-out
        return b""
    x0 = max(0, int(min(b[0] for b in boxes)) - pad)
    y0 = max(0, int(min(b[1] for b in boxes)) - pad)
    x1 = min(im.width, int(max(b[2] for b in boxes)) + pad)
    y1 = min(im.height, int(max(b[3] for b in boxes)) + pad)
    if x1 <= x0 or y1 <= y0:
        return b""
    d = ImageDraw.Draw(im)
    for b in boxes:
        d.rectangle([b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2], outline=(220, 38, 38), width=3)
    buf = io.BytesIO()
    im.crop((x0, y0, x1, y1)).save(buf, "PNG")
    return buf.getvalue()


def known_words(refs, sheet):
    """Every word the check knows beyond the word list: the effort's Style Sheet (words, terms and proper nouns), the
    dictionaries, the acronym lists (and their meanings' words)."""
    out = set()
    sheet, refs = sheet or {}, refs or {}
    out |= {str(w) for w in sheet.get("words") or []}
    for k, v in (sheet.get("terms") or {}).items():
        out |= set(_WORD.findall(str(k))) | set(_WORD.findall(str(v)))
    for p in sheet.get("proper") or []:
        out |= set(_WORD.findall(str(p)))
    out |= {str(w) for w in refs.get("dictionaries") or []}
    for t, d in (refs.get("acronyms") or {}).items():
        out.add(str(t))
        out |= set(_WORD.findall(str(d or "")))
    out |= {str(w) for w in refs.get("more_words") or []}
    return out
