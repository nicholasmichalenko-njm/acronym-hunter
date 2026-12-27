"""An Excel file redlined in the app (4.354.0, RL-A, open item 275; claude/stationkeeper-redlining-in-the-app-direction-
2026-11-25.md, "Excel, in the first release"; his words 2026-12-26 23:03 MT: "Needs to work on word and excel").

Book(path)             the workbook as its cells, as the sheet shows them: .sheets, .grid(i), .cell(sheet, "B2"),
                       .takes(sheet, cell) (the marks a cell can have), .own_red()
plain(base, marks, out) a copy with the marks in red text and strikethrough. Only the marked cells are changed, inside the
                       file: pictures, charts, drop-downs, formats and macros stay, letter for letter. It lists the
                       formulas that now show an error or leave a number out (redlineformula)
check(base, marks, out) every cell not marked is the same, and a marked one with ours undone is the customer's
found(path)            the red and struck words of a copy that came back, as marks
A mark: {"kind", "sheet", "cell", "s", "e", "words", "new", "note", "author", "date"}. A cell that holds a number or a
formula is marked whole. Excel has no tracked changes a file carries, so there is one export.
Rules only (No AI); nothing leaves the PC; no Qt."""
import os, re, zipfile

from lxml import etree
from openpyxl.formula.translate import Translator
from openpyxl.utils import get_column_letter as letter
from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

import redlineformula as RF
import redlinelabels as RL
import sheetformat as SF

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
S = "{%s}" % NS
R_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
XS = "{http://www.w3.org/XML/1998/namespace}space"
RED = "FF0000"
EXCEL = (".xlsx", ".xlsm")
ALL, WHOLE, BLANK, NOTE = ("Strike", "Replace", "Insert", "Comment"), ("Strike", "Replace", "Comment"), ("Insert", "Comment"), ("Comment",)
OLD = "This is an old Excel file (.xls). Save it as .xlsx in Excel, then add it in Documents."


def spot(ref):
    """(row, column) of "B2"."""
    c, r = coordinate_from_string(ref)
    return r, column_index_from_string(c)


def dump(root):
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _on(el):
    return el is not None and (el.get("val") or "1").lower() not in ("0", "false")


class Book:
    def __init__(self, path):
        self.path = path
        try:
            with zipfile.ZipFile(path) as z:
                self.names = list(dict.fromkeys(z.namelist()))
                self.data = {n: z.read(n) for n in self.names}
        except zipfile.BadZipFile as e:
            with open(path, "rb") as f:
                old = f.read(4) == b"\xd0\xcf\x11\xe0"
            raise ValueError(OLD if old and path.lower().endswith(".xls") else
                             "This file is locked with a password, or is not an Excel file the app can read.") from e
        if "xl/workbook.xml" not in self.data:
            raise ValueError("This file is not an Excel workbook the app can read.")
        self.book = etree.fromstring(self.data["xl/workbook.xml"])
        if self.book.tag != S + "workbook":
            raise ValueError("This workbook is in a form the app cannot read (Strict Open XML). Save it as an Excel Workbook first.")
        rels = {r.get("Id"): r.get("Target") for r in etree.fromstring(self.data["xl/_rels/workbook.xml.rels"])}
        self.sheets = []
        for s in self.book.iter(S + "sheet"):
            t = rels.get(s.get(R_ID)) or ""
            part = t.lstrip("/") if t.startswith("/") else os.path.normpath("xl/" + t).replace("\\", "/")
            if part in self.data and "worksheets/" in part:
                self.sheets.append({"name": s.get("name"), "part": part, "hidden": (s.get("state") or "visible") != "visible"})
        self.strings = list(etree.fromstring(self.data["xl/sharedStrings.xml"]).iter(S + "si")) if "xl/sharedStrings.xml" in self.data else []
        self.look = SF.Styles(etree.fromstring(self.data["xl/styles.xml"]) if "xl/styles.xml" in self.data else None,
                              any(p.get("date1904") in ("1", "true") for p in self.book.iter(S + "workbookPr")))
        self._roots, self._cells, self._held, self._head = {}, {}, {}, {}

    # -------------------------------------------------------------- reading
    def _sheet(self, name):
        s = next((x for x in self.sheets if x["name"] == name), None)
        if s is None:
            raise KeyError(name)
        return s

    def root(self, name):
        if name not in self._roots:
            self._roots[name] = etree.fromstring(self.data[self._sheet(name)["part"]])
            self._cells[name] = {c.get("r"): c for c in self._roots[name].iter(S + "c")}
        return self._roots[name]

    def raw(self, name, ref):
        self.root(name)
        return self._cells[name].get(ref)

    def _runs(self, c):
        """[(words, its own rPr or None)] of a cell that holds words."""
        src = None
        if c.get("t") == "s":
            v = c.find(S + "v")
            i = int(v.text) if v is not None and (v.text or "").strip().isdigit() else -1
            src = self.strings[i] if 0 <= i < len(self.strings) else None
        elif c.get("t") == "inlineStr":
            src = c.find(S + "is")
        if src is None:
            return []
        out = [(src.find(S + "t").text or "", None)] if src.find(S + "t") is not None else []
        return out + [("".join(t.text or "" for t in r.findall(S + "t")), r.find(S + "rPr")) for r in src.findall(S + "r")]

    def cell(self, name, ref):
        """{"text" (as the sheet shows it), "kind": text, number, formula or blank, "formula"}"""
        c = self.raw(name, ref)
        if c is None:
            return {"text": "", "kind": "blank", "formula": ""}
        f, v = c.find(S + "f"), c.find(S + "v")
        val = v.text or "" if v is not None else ""
        if c.get("t") in ("s", "inlineStr") and f is None:
            t = "".join(x for x, _p in self._runs(c))
            return {"text": t, "kind": "text" if t else "blank", "formula": ""}
        if f is None and not val:
            return {"text": "", "kind": "blank", "formula": ""}
        t = c.get("t") or "n"
        shown = {"1": "TRUE", "0": "FALSE"}.get(val, val) if t == "b" else val if t in ("str", "e", "d") else self.look.shown(val, c.get("s"))
        if f is not None:
            wrote = self.formulas(name).get(spot(ref), "")
            return {"text": shown or wrote, "kind": "formula", "formula": wrote}
        return {"text": shown, "kind": "text" if t == "str" else "number", "formula": ""}

    def formulas(self, name):
        """{(row, column): "=..."}: a shared formula written out for each cell that uses it."""
        if name in self._held:
            return self._held[name]
        self.root(name)
        out, shared = {}, {}
        for ref, c in self._cells[name].items():
            f = c.find(S + "f")
            if f is None:
                continue
            if f.get("t") == "shared" and (f.text or ""):
                shared[f.get("si")] = (f.text, ref)
            if f.text:
                out[spot(ref)] = "=" + f.text
        for ref, c in self._cells[name].items():
            f = c.find(S + "f")
            if f is not None and not f.text and f.get("t") == "shared" and f.get("si") in shared:
                text, first = shared[f.get("si")]
                out[spot(ref)] = Translator("=" + text, origin=first).translate_formula(ref)
        self._held[name] = out
        return out

    def grid(self, i, rows=2000, cols=60):
        """{"name", "rows": [[cell]], "more": rows left out, "widths", "merged"}: trailing empty rows and columns dropped."""
        name = self.sheets[i]["name"]
        root = self.root(name)
        full = {spot(r): r for r, c in self._cells[name].items() if len(c)}
        last = max((r for r, _c in full), default=0)
        n, m = min(last, rows), min(max((c for _r, c in full), default=0), cols)
        out = [[dict(self.cell(name, f"{letter(c)}{r}"), ref=f"{letter(c)}{r}") for c in range(1, m + 1)] for r in range(1, n + 1)]
        widths = {}
        for c in root.iter(S + "col"):
            for k in range(int(c.get("min")), min(int(c.get("max")), m) + 1):
                widths[k] = 0.0 if c.get("hidden") in ("1", "true") else float(c.get("width") or 0)
        return {"name": name, "rows": out, "more": last - n, "widths": widths,
                "merged": [x for x in (RF.box(g.get("ref") or "") for g in root.iter(S + "mergeCell")) if x]}

    def tables(self):
        """{table's name: {"sheet", "box", "columns", "head"}}"""
        out = {}
        for s in self.sheets:
            d, n = os.path.split(s["part"])
            rel = f"{d}/_rels/{n}.rels"
            for r in etree.fromstring(self.data[rel]) if rel in self.data else []:
                if not (r.get("Type") or "").endswith("/table"):
                    continue
                t = r.get("Target") or ""
                part = t.lstrip("/") if t.startswith("/") else os.path.normpath(f"{d}/{t}").replace("\\", "/")
                if part in self.data:
                    x = etree.fromstring(self.data[part])
                    out[(x.get("displayName") or x.get("name") or "").casefold()] = {
                        "sheet": s["name"], "box": RF.box(x.get("ref") or "A1"), "head": int(x.get("headerRowCount") or 1),
                        "columns": [c.get("name") or "" for c in x.iter(S + "tableColumn")]}
        return out

    def _fixed(self, name):
        """The cells whose words Excel holds elsewhere too: a list formula's cells, a table's headings."""
        if name not in self._head:
            boxes = [b for b in (RF.box(f.get("ref") or "") for f in self.root(name).iter(S + "f") if f.get("t") in ("array", "dataTable")) if b]
            for t in self.tables().values():
                if t["sheet"] == name and t["head"]:
                    r, c, _r2, c2 = t["box"]
                    boxes.append((r, c, r + t["head"] - 1, c2))
            self._head[name] = boxes
        return self._head[name]

    def takes(self, name, ref):
        r, c = spot(ref)
        if any(b[0] <= r <= b[2] and b[1] <= c <= b[3] for b in self._fixed(name)):
            return NOTE
        k = self.cell(name, ref)["kind"]
        return {"text": ALL, "blank": BLANK}.get(k, WHOLE)

    def names_of(self):
        out = {}
        for n in self.book.iter(S + "definedName"):
            i = n.get("localSheetId")
            every = [s.get("name") for s in self.book.iter(S + "sheet")]
            out[(every[int(i)].casefold() if i else "", (n.get("name") or "").casefold())] = n.text or ""
        return out

    def colors(self, name, ref):
        """[(words, color or "", struck)] of a cell as the sheet shows it."""
        c = self.raw(name, ref)
        if c is None:
            return []
        font = self.look.font(c.get("s"))
        base = (_rgb(font.find(S + "color") if font is not None else None), _on(font.find(S + "strike")) if font is not None else False)
        runs = self._runs(c) or [(self.cell(name, ref)["text"], None)]
        out = []
        for i, (t, p) in enumerate(runs):
            out.append((t, *base) if p is None else (t, _rgb(p.find(S + "color")), _on(p.find(S + "strike"))))
        return [x for x in out if x[0]]

    def own_red(self):
        out = []
        for s in self.sheets:
            self.root(s["name"])
            for ref in self._cells[s["name"]]:
                at = 0
                for t, color, struck in self.colors(s["name"], ref):
                    how = " and ".join(w for w, on in (("red", RL.is_red(color)), ("struck", struck)) if on)
                    if how and t.strip():
                        out.append({"sheet": s["name"], "cell": ref, "s": at, "e": at + len(t), "words": t, "how": how})
                    at += len(t)
        return out


def _rgb(el):
    v = (el.get("rgb") or "") if el is not None else ""
    return v[-6:].upper()


# ------------------------------------------------------------------ writing
def gap(text, m):
    import redlinewrite as RW
    return RW.gap(text, m)


def _fits(book, m):
    try:
        t = book.cell(m["sheet"], m["cell"])["text"]
        return t[m["s"]:m["e"]] == m["words"] and m["e"] <= len(t) and m["kind"] in book.takes(m["sheet"], m["cell"])
    except (KeyError, ValueError):
        return False


def _pieces(book, name, ref, marks):
    """[(words, rPr or None, "" or "struck" or "added")] of a cell with its marks."""
    c = book.raw(name, ref)
    text = book.cell(name, ref)["text"]
    runs = (book._runs(c) if c is not None else []) or [(text, None)]
    spans, at = [], 0
    for t, p in runs:
        spans.append((at, at + len(t), p)); at += len(t)
    prop = lambda i: next((p for a, b, p in spans if a <= i < b), spans[-1][2] if spans else None)   # noqa: E731
    cuts = sorted({0, len(text), *[x for a, b, _p in spans for x in (a, b)], *[x for m in marks for x in (m["s"], m["e"])]})
    out = []
    ordered = sorted(enumerate(marks), key=lambda x: (x[1]["e"], x[0]))

    def added(i):
        for _k, m in ordered:
            if m["e"] == i and m["new"]:
                out.append((gap(text, m) + m["new"], prop(max(0, i - 1)), "added"))
    added(0)
    for a, b in zip(cuts, cuts[1:]):
        out.append((text[a:b], prop(a), "struck" if any(m["s"] <= a and b <= m["e"] and m["kind"] in ("Strike", "Replace") for m in marks) else ""))
        added(b)
    return out


_FONT = ("rFont", "charset", "family", "b", "i", "strike", "outline", "shadow", "condense", "extend", "color", "sz", "u", "vertAlign", "scheme")


def _props(book, style, own, how, color):
    """A run's format, whole: its own, else the cell's font. Ours is in our color; struck or not; never underlined for it."""
    have = {}
    font = book.look.font(style)
    for el in (own if own is not None else font if font is not None else ()):
        k = etree.QName(el).localname
        have["rFont" if k == "name" else k] = dict(el.attrib)
    if how:
        have["color"] = {"rgb": "FF" + color}
        have.pop("strike", None)
        if how == "struck":
            have["strike"] = {}
        else:
            have.pop("u", None)
    rpr = etree.Element(S + "rPr")
    for k in _FONT:
        if k in have:
            etree.SubElement(rpr, S + k, have[k])
    return rpr


def _place_cell(book, name, ref):
    """The cell's element, made in its row when the file has none for it."""
    c = book.raw(name, ref)
    if c is not None:
        return c
    r, col = spot(ref)
    data = book.root(name).find(S + "sheetData")
    row = next((x for x in data if int(x.get("r") or 0) == r), None)
    if row is None:
        row = etree.Element(S + "row"); row.set("r", str(r))
        after = [x for x in data if int(x.get("r") or 0) < r]
        data.insert(len(after), row)
    c = etree.Element(S + "c"); c.set("r", ref)
    style = row.get("s") if row.get("customFormat") in ("1", "true") else next(
        (x.get("style") for x in book.root(name).iter(S + "col") if int(x.get("min")) <= col <= int(x.get("max"))), None)
    if style:
        c.set("s", style)
    row.insert(sum(1 for x in row if x.tag == S + "c" and spot(x.get("r"))[1] < col), c)
    book._cells[name][ref] = c
    return c


def _write_cell(book, name, ref, marks, color):
    pieces = _pieces(book, name, ref, marks)
    c = _place_cell(book, name, ref)
    f = c.find(S + "f")
    if f is not None and f.get("t") == "shared" and f.text:      # the cells that share its formula get it written out
        all_ = book.formulas(name)
        for ref2, c2 in book._cells[name].items():
            f2 = c2.find(S + "f")
            if c2 is not c and f2 is not None and f2.get("t") == "shared" and f2.get("si") == f.get("si") and not f2.text:
                f2.text = all_[spot(ref2)][1:]
                for k in ("t", "si", "ref"):
                    f2.attrib.pop(k, None)
    for el in list(c):
        c.remove(el)
    c.set("t", "inlineStr")
    is_ = etree.SubElement(c, S + "is")
    for words, own, how in pieces:
        if not words:
            continue
        r = etree.SubElement(is_, S + "r")
        r.append(_props(book, c.get("s"), own, how, color))
        t = etree.SubElement(r, S + "t"); t.text = _held(words); t.set(XS, "preserve")
    row = c.getparent()
    if row.get("customHeight") not in ("1", "true"):             # the row grows with the added words when it opens
        row.attrib.pop("ht", None)


def _held(t):
    return re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t)


def _calculate_again(book):
    """The order Excel worked in is dropped (it makes a new one) and it is told to work everything out when it opens."""
    if "xl/calcChain.xml" in book.data:
        book.names.remove("xl/calcChain.xml"); book.data.pop("xl/calcChain.xml")
        for n, key in (("xl/_rels/workbook.xml.rels", "Target"), ("[Content_Types].xml", "PartName")):
            root = etree.fromstring(book.data[n])
            for el in [x for x in root if (x.get(key) or "").endswith("calcChain.xml")]:
                root.remove(el)
            book.data[n] = dump(root)
    calc = book.book.find(S + "calcPr")
    if calc is None:
        calc = etree.Element(S + "calcPr")
        before = [x for x in book.book if etree.QName(x).localname in ("fileVersion", "fileSharing", "workbookPr", "workbookProtection",
                  "bookViews", "sheets", "functionGroups", "externalReferences", "definedNames")]
        before[-1].addnext(calc)
    calc.set("fullCalcOnLoad", "1")
    book.data["xl/workbook.xml"] = dump(book.book)


def _no_names(book):
    for n in ("docProps/core.xml", "docProps/app.xml"):
        if n in book.data:
            root = etree.fromstring(book.data[n])
            for el in root.iter():
                if isinstance(el.tag, str) and etree.QName(el).localname in ("creator", "lastModifiedBy", "Manager"):
                    el.text = None
            book.data[n] = dump(root)


def _ref(k):
    return {"sheet": k[0], "cell": f"{letter(k[2])}{k[1]}"}


def upset(book, marks):
    """The formulas the marks upset: {"errors", "leaves_out", "reads"}: [{"sheet", "cell"}]."""
    was_number = {(m["sheet"], *spot(m["cell"])) for m in marks if m["kind"] != "Comment" and book.cell(m["sheet"], m["cell"])["kind"] in ("number", "formula")}
    got = RF.upset({(s["name"], *k): f for s in book.sheets for k, f in book.formulas(s["name"]).items()}, was_number,
                   book.names_of(), book.tables(), [s["name"] for s in book.sheets])
    return {k: [_ref(x) for x in v] for k, v in got.items()}


def plain(base, marks, out, color=RED):
    book = Book(base)
    changes = [m for m in marks if m["kind"] != "Comment"]
    good = [m for m in changes if _fits(book, m)]
    hurt = upset(book, good)
    cells = {}
    for m in good:
        cells.setdefault((m["sheet"], m["cell"]), []).append(m)
    for (name, ref), ms in cells.items():
        _write_cell(book, name, ref, ms, color)
    for name in {n for n, _r in cells}:
        book.data[book._sheet(name)["part"]] = dump(book.root(name))
    if cells:
        _calculate_again(book)
    _no_names(book)
    tmp = out + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n in book.names:
            z.writestr(n, book.data[n])
    os.replace(tmp, out)
    return dict({"path": out, "kind": "plain", "made": len(good), "comments": 0, "left_out": len(marks) - len(changes), "color": color,
                 "not_placed": [m for m in changes if m not in good], "differences": check(base, good, out, color), "left": left(out)}, **hurt)


# ------------------------------------------------------------------ the check, from the file as it was written
def _undone(book, name, ref, color, mine=()):
    """A cell's words without what is red and not struck in our color. mine: the marks on it, so words of theirs in our
    color that we struck count as theirs in both files."""
    out, at = [], 0
    hold = lambda i: any(m["s"] <= i < m["e"] and m["kind"] in ("Strike", "Replace") for m in mine)   # noqa: E731
    for t, c, struck in book.colors(name, ref):
        out += [x for i, x in enumerate(t, start=at) if c != color.upper() or struck or hold(i)]
        at += len(t)
    return "".join(out)


def _added(book, name, ref, color):
    return "".join(t for t, c, struck in book.colors(name, ref) if c == color.upper() and not struck)


def check(base, marks, out, color=RED):
    """[{"place", "was", "now"}]"""
    a, b = Book(base), Book(out)
    mine = {}
    for m in marks:
        if m["kind"] != "Comment":
            mine.setdefault((m["sheet"], m["cell"]), []).append(m)
    diffs = []
    if [s["name"] for s in a.sheets] != [s["name"] for s in b.sheets]:
        return [{"place": "The sheets", "was": ", ".join(s["name"] for s in a.sheets), "now": ", ".join(s["name"] for s in b.sheets)}]
    for s in a.sheets:
        n = s["name"]
        a.root(n); b.root(n)
        for ref in dict.fromkeys([*a._cells[n], *b._cells[n]]):
            ms = mine.get((n, ref))
            if ms:
                was, now = _undone(a, n, ref, color, ms), _undone(b, n, ref, color)
                want = "".join(gap(a.cell(n, ref)["text"], m) + m["new"] for m in sorted(ms, key=lambda m: m["e"]) if m["new"])
                own = "".join(t for i, t in enumerate(_letters(a, n, ref, color)) if t and not any(m["s"] <= i < m["e"] for m in ms))
                if was != now:
                    diffs.append({"place": f"{n}, {ref}", "was": was, "now": now})
                elif sorted(want + own) != sorted(_added(b, n, ref, color)):
                    diffs.append({"place": f"{n}, {ref}", "was": want, "now": _added(b, n, ref, color)})
                continue
            x, y = a.cell(n, ref), b.cell(n, ref)
            same = (x["kind"], x["formula"]) == (y["kind"], y["formula"]) and _value(a, n, ref) == _value(b, n, ref)
            if not same:
                diffs.append({"place": f"{n}, {ref}", "was": x["formula"] or x["text"], "now": y["formula"] or y["text"]})
    return diffs


def _letters(book, name, ref, color):
    """Each letter of a cell that is in our color and not struck in the customer's own file, else ""."""
    return [x if c == color.upper() and not struck else "" for t, c, struck in book.colors(name, ref) for x in t]


def _value(book, name, ref):
    c = book.raw(name, ref)
    if c is None:
        return ("", "")
    v = c.find(S + "v")
    return (c.get("s") or "0", book.cell(name, ref)["text"] if c.get("t") in ("s", "inlineStr") else (v.text if v is not None else "") or "")


def left(path):
    """What a copy to send still holds that a person should know of: the customer's own comments, a person's name. They
    were in the customer's file and stay as they were."""
    with zipfile.ZipFile(path) as z:
        xml = lambda start: " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.startswith(start) and n.endswith(".xml"))   # noqa: E731
        props, notes, people = xml("docProps/"), xml("xl/comments") + xml("xl/threadedComments"), xml("xl/persons")
    who = re.findall(r"<(?:\w+:)?(?:creator|lastModifiedBy|Manager)(?: [^>]*)?>([^<]+)</", props)
    who += [x for x in re.findall(r"<(?:\w+:)?author(?: [^>]*)?>([^<]+)</", notes) if not x.startswith("tc=")]     # tc=: Excel's own mark, not a name
    who += re.findall(r'<(?:\w+:)?person [^>]*displayName="([^"]+)"', people)
    has = re.search(r"<(?:\w+:)?(?:comment|threadedComment)[ >]", notes)
    return (["comments"] if has else []) + (["a person's name"] if any(w.strip() for w in who) else [])


# ------------------------------------------------------------------ a copy that came back
def found(path, color=""):
    """The marks in a copy, from its red and struck words (color: ours, when another was chosen). The places count the words without what was added."""
    book, out = Book(path), []
    for s in book.sheets:
        book.root(s["name"])
        for ref in book._cells[s["name"]]:
            at, got = 0, []
            for t, c, struck in book.colors(s["name"], ref):
                red = RL.is_red(c) or bool(color) and c == color
                if red and struck:
                    if got and got[-1]["e"] == at and got[-1]["kind"] == "Strike":
                        got[-1]["words"] += t; got[-1]["e"] += len(t)
                    else:
                        got.append({"kind": "Strike", "s": at, "e": at + len(t), "words": t, "new": ""})
                elif red:
                    if got and got[-1]["e"] == at and (got[-1]["new"] or got[-1]["kind"] == "Strike"):
                        got[-1]["new"] += t
                        got[-1]["kind"] = "Replace" if got[-1]["words"] else "Insert"
                    else:
                        got.append({"kind": "Insert", "s": at, "e": at, "words": "", "new": t})
                    continue
                at += len(t)
            for m in got:
                if m["kind"] == "Replace" and m["new"][:1] == " " and not m["words"][-1:].isspace():
                    m["new"] = m["new"][1:]            # the space that kept the two apart
                out.append(dict(m, sheet=s["name"], cell=ref, note="", author="", date="", group=""))
    return out
