"""The lists at the front of a draft (4.206.0, step FL-A of open item 174; his answer CF2 of 2026-12-16 09:30 MT, "Skip
list tables by their heading").

His words (09:24 MT): "running a new draft inevitably finds all the candidates in the existing acronyms abbs units
measurements tables at the front of the doc. I don't want it to grab those."

A list table is a Word table whose top row names Acronym, Abbreviation, Unit, Symbol or Measurement. In our drafts such a
table gives no finds, wherever it sits: its rows are the volume's own list (acrfix reads every one for Show: Differs),
and the meanings it writes are still offered as suggestions (acrtextdef, TX1). The customer's documents keep reading
their lists, since those are the head start. Text before and after the table is read as before.

Which top row counts (calls made in the build, his to change):
- Acronym or Abbreviation anywhere in the top row, as the Acronyms table was known before ("No. | Acronym | Meaning").
- Unit, Symbol or Measurement only in a top-row cell of list words only ("Units", "Units of Measure", "List of
  Symbols") that is the whole top row, or the term column followed by a meaning column ("Unit | Meaning"), so a price
  table's "Unit Price", "Item | Unit | Qty" or "Parameter | Measurement | Threshold" is still read.

is_head(cells) -> True when a table's top row, given as its cells' words, names a list
term_column(cells) -> the column its terms are in (1 for "No. | Acronym | Meaning")
in_list(el) -> True when a Word element sits inside a list table (the nearest table, then the tables around it)
is_label(label) -> True for a passage the scan read from a list table ("..., list table, para 3-9)")
split(chunks) -> (the passages to match, the list tables' passages)
note(findings, path, lists) -> None: each list row's meaning offered as a suggestion on a term the draft uses (TX1)
ours(session, paths) -> the paths (normalized) that are our drafts in the open effort
Rules only (No AI); nothing leaves the PC."""
import os
import re

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TAG = "list table, "
_ACR = re.compile(r"\b(?:acronyms?|abbreviations?)\b", re.I)
_LIST = re.compile(r"\b(?:acronyms?|abbreviations?|units?|symbols?|measurements?)\b", re.I)
_GLUE = {"acronym", "acronyms", "abbreviation", "abbreviations", "unit", "units", "symbol", "symbols", "measurement",
         "measurements", "measure", "measures", "of", "and", "or", "&", "/", "list", "lists", "the", "table", "used"}


_NUM = {"", "no", "no.", "#", "number", "num", "item no.", "s/n"}
_SAYS = {"definition", "definitions", "meaning", "meanings", "description", "descriptions", "name", "full name",
         "stands for", "long form", "expansion", "explanation", "term", "full term", "spelled out", "unit name"}


def _plain(c):
    return " ".join(str(c or "").split())


def _words(c):
    return [w for w in re.split(r"[\s,:;()]+|(?<=\w)(?=[&/])|(?<=[&/])(?=\w)", c.casefold()) if w]


def _listy(c):
    words = _words(c)
    return bool(words) and bool(_LIST.search(c)) and all(w in _GLUE for w in words)


def term_column(cells):
    """The column a list table's terms are in: the first top-row cell that names a list ("No. | Acronym | Meaning"
    gives 1), else the first."""
    cells = [_plain(c) for c in cells]
    return next((i for i, c in enumerate(cells) if _LIST.search(c) and (_ACR.search(c) or _listy(c))), 0)


def is_head(cells):
    """Acronym or Abbreviation anywhere in the top row. Unit, Symbol or Measurement only in a cell of list words only
    that is the table's title (the whole top row) or its term column (first, or after a number column) followed by a
    meaning column ("Unit | Meaning", "Units of Measure | Description"): "Item | Unit | Qty", "Parameter |
    Measurement" and "CLIN | Units" are read as before."""
    cells = [_plain(c) for c in cells]
    if _ACR.search(" ".join(cells)):
        return True
    full = [c for c in cells if c]
    if len(full) == 1 and _listy(full[0]):
        return True
    for i, c in enumerate(cells):
        if _listy(c):
            before = all(x.casefold() in _NUM for x in cells[:i])
            after = next((x.casefold() for x in cells[i + 1:] if x), "")
            return before and after in _SAYS
    return False


def _top(tbl):
    tr = tbl.find(W + "tr")
    if tr is None:
        return []
    return ["".join(t.text or "" for t in tc.iter(W + "t")) for tc in tr.findall(W + "tc")]


_SEEN = {}


def is_table(tbl):
    """A w:tbl element names a list in its top row (kept per element while one file is read)."""
    key = id(tbl)
    got = _SEEN.get(key)
    if got is None or got[0] is not tbl:
        if len(_SEEN) > 2000:
            _SEEN.clear()
        got = _SEEN[key] = (tbl, is_head(_top(tbl)))
    return got[1]


def in_list(el):
    return any(a.tag == W + "tbl" and is_table(a) for a in el.iterancestors())


def is_label(label):
    return f", {TAG}" in label or f"({TAG}" in label


def split(chunks):
    keep, lists = [], []
    for c in chunks:
        (lists if is_label(c[0]) else keep).append(c)
    return keep, lists


def note(findings, path, lists):
    """A list table's rows ("ABC | A Better Coil") give their meanings as suggestions, with the
    table's place, to the terms the rest of the draft uses (the scan has read them by then)."""
    if not lists or not findings:
        return
    import zipfile
    from lxml import etree
    import acrfix
    import acrtextdef as TX
    try:
        with zipfile.ZipFile(path) as z:
            root = etree.fromstring(z.read("word/document.xml"), parser=etree.XMLParser(resolve_entities=False,
                                    no_network=True, load_dtd=False, huge_tree=True))
        rows, _paras, forms = acrfix._acr_table(root)
    except Exception:  # noqa: BLE001  a table it cannot read suggests nothing
        __import__("diag").swallowed()
        return
    where = lists[0][0]
    back = {}
    for a, t in forms.items():
        back.setdefault(t, []).append(a)
    for term, dfn in rows:
        dfn = " ".join(str(dfn or "").split())
        if not dfn:
            continue
        for t in [term] + back.get(term, []):
            d = findings.get(t)
            if d is None:
                continue
            TX.spell(d, dfn, where)
            mine = d.setdefault("text_defs", [])
            if len(mine) < TX.MOST and not any(TX._same(x["definition"], dfn) for x in mine):
                mine.append({"definition": dfn, "where": where})


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def ours(session, paths):
    """Our drafts among the paths: a document filed on Documents as ours or as a draft (any version), one of the
    effort's volumes, or a file in its Volumes folder (as acrrules.kw_sources tells them). Anything else, and every
    file when no effort is open, is read as before."""
    want = {_norm(p) for p in paths or ()}
    if not want or session is None or getattr(session, "effort", None) is None:
        return set()
    mine = set()
    try:
        ws = getattr(session, "ws", None)
        if ws is not None:
            import docversions as DV
            lib = DV.Library(ws.p("documents")).load()
            for d in lib.all:
                if d.get("category") == "ours" or d.get("draft"):
                    for v in d.get("versions") or []:
                        mine.add(_norm(lib.path_of(v)))
    except Exception:  # noqa: BLE001  Documents that cannot be read leave the files read as before
        __import__("diag").swallowed()
    try:
        vols = session.volumes() if hasattr(session, "volumes") else []
    except Exception:  # noqa: BLE001
        __import__("diag").swallowed(); vols = []
    for v in vols:
        for f in v.get("files", []) or []:
            try:
                p = session.path_for(f)                          # None for a volume file not read here
            except Exception:  # noqa: BLE001
                p = None
            if p:
                mine.add(_norm(p))
    try:
        import effortfolders as EF
        epath = ((getattr(session, "efforts", None) or {}).get(session.effort.name) or {}).get("path") or ""
        vdir = _norm(EF.folder(epath, "volumes", make=False)) if epath else ""
        if vdir:
            mine |= {p for p in want if p.startswith(vdir + os.sep)}
    except Exception:  # noqa: BLE001
        __import__("diag").swallowed()
    return want & mine
