"""4.380.0 (B29, D70): the files the Stationkeeper Macros' tests read to prove both tools give the same result (G7), written by
the app's own code. All fictional (Kestrel).

    python tools/macro_fixtures.py <the macros repository>/test/fixtures

- Allowed values.txt: what each column of a standards workbook accepts, its message in Excel and its words (bookguard).
  The app keeps the same two texts as tests/macro_*.txt; test_macrofixtures43800 stops a change the macros' SKW_Allowed has not had.
- Wrong cells.xlsx and Wrong cells.txt: one workbook with cells the tools cannot use, and the app's line for each.
- Names lists.txt and Names cases.txt (4.382.0): the names check's word lists, and made-up paragraphs with the app's places in them.
- Kestrel set (Global).xlsx, Kestrel set (effort).xlsx, Kestrel set (whole).xlsx: an effort whose own set differs from the
  Global Standards. The effort's workbook laid over the Global one must read as the whole set does."""
import copy, os, re, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import openpyxl
import bookguard as BG, bookwrite as BW

ORG = ("Category", "Status", "Changed", "Used on", "Set", "Menu group", "Show in menu", "Notes", "Tags", "Owner")


def allowed():
    """One line a column: tab, column, kind, what it accepts, Excel's message, then its words."""
    import listsbook as LB
    out = []
    for tab in BG.tabs():
        cols = list(ORG) + list(BW.FULL.get(tab, ())) + [c for c in (LB.SHEETS[tab][0] if tab in LB.SHEETS else ())]
        for c in dict.fromkeys(cols):
            a = BG.accepts(tab, c)
            if a:
                out.append("\t".join((tab, c, a["kind"], BG.says(tab, c), BG.message(tab, c)) + tuple(a.get("words") or ())))
    return "\n".join(out) + "\n"


def names_lists():
    """4.382.0 (NC-1, NC-2): the word lists the names check and the macros' SKW_TeNames both hold, one a line."""
    import namecheck as NC
    rows = (("NICKNAMES", NC.NICKNAMES), ("GIVEN", NC.GIVEN), ("DOUBTFUL", " ".join(NC.DOUBTFUL)), ("TITLES", " ".join(NC.TITLES)), ("SUFFIXES", " ".join(NC.SUFFIXES)),
            ("PARTICLES", " ".join(NC.PARTICLES)), ("CAP_PARTICLES", " ".join(NC.CAP_PARTICLES)), ("PLAIN", NC._PLAIN))
    return "".join(f"{k}\t{v}\n" for k, v in rows)


def names_cases():
    """The made-up paragraphs both tools must answer alike (tests/names_cases.py), with the app's own places and reasons."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import namecheck as NC, names_cases as C, peoplenames as PN
    out = []
    for what, people, keep, paras, _want in C.CASES:
        rows = PN.says([{"name": n, "from": f} for n, f in people])
        out.append(f"CASE\t{what}")
        words = {NC.squash(w) for t in paras + [r["name"] for r in rows] for w in NC._WORD.findall(re.sub("['\u2019][sS]\\b", "", t))}
        out.append("KNOWN\t" + " ".join(sorted(w for w in words if NC._known(w))))     # Word asks its own speller; the test gives it these
        out += [f"PERSON\t{r['name']}\t{r['from']}" for r in rows] + [f"KEEP\t{k}" for k in keep] + [f"PARA\t{t}" for t in paras]
        out += [f"PLACE\t{x['para']}\t{x['start']}\t{x['hit']}\t{x['fix'] or ' / '.join(x['choices'])}\t{x['why']}"
                for x in NC.places([{"i": i, "text": t} for i, t in enumerate(paras)], rows, keep)]
    return "\n".join(out) + "\n"


TEXT = "text:"                                   # = and a name typed as text, not as a formula
WRONG = {
    "Settings": (("Name", "Value"), ("table_size", 9), ("body_size", 11)),
    "Styles": (("ID", "Name", "Status", "Set", "Font", "Size (pt)", "Bold", "Alignment", "Line rule", "Outline level", "Left indent (pt)",
                "Tab stops", "Border above", "Border below", "My own column"),
               ("1", "Kestrel Body", "Approved", None, "Arial", 11, True, "Justified", "Exactly", "Body Text", -7.2, "0.5; 3.25 Center", "None", "0.5, 1F3864, Double, 4", "anything"),
               ("2", "Kestrel Lead", "aproved", None, "Arial", 0.5, "maybe", "Middle", "Exact", 3, 2000, "6.5 Rigth", 0.5, "0.5, blue", 7),
               ("3", "Kestrel Note", "draft", "Program", None, "eleven", 1, " centered ", "twice", "level 4", TEXT + "=table_size", 30, "0.5, 1F3864", "0.5, 1F3864, Wavy", None),
               ("4", None, "Maybe", None, None, 9999, None, "Nowhere", None, None, None, "x", None, None, None),
               ("5", "Kestrel Formula", None, None, None, "=heron_size", "Yes", None, None, None, "=1+1", None, None, None, None)),
    "Table looks": (("Name", "Status", "Size (pt)", "Vertical alignment", "Bold"), ("header", "Approved", TEXT + "= table_size", "Centered", "TRUE"),
                    ("body", "Approved", "9 pt", "Middle", "x"), ("total", "Retired", "1,5", None, None)),
    "Table types": (("Name", "Status", "Alignment", "Width (%)", "Caption position", "Has header row", "Rows may break across pages"),
                    ("Standard", "Approved", "Left", 100, "above", "yes", False), ("Kestrel Key", "Approved", "Justified", 0, "Beside", "perhaps", "yes")),
    "List numbering": (("Name", "Status", "List", "Level", "Left indent (in)"), ("Bullets 1", "Approved", "Bullets", 1, 0.25), ("Bullets 2", "Approved", "Bullets", 10, 23.5)),
    "Page setups": (("Name", "Status", "Paper width (in)", "Orientation", "Page numbers restart"), ("letter", "Approved", 8.5, "Portrait", 0), ("odd", "Approved", 40, "Sideways", "often")),
    "Captions": (("Name", "Status", "Label", "Part", "Chapter level", "Separator"), ("Table body", "Approved", "Table", "body", 1, "\u2014"), ("Figure body", "Approved", "Figure", "body", 0, "slash")),
    "Fonts allowed": (("Name", "Status", "Used for", "Min size (pt)"), ("Arial", "Approved", "headings", 10), ("Georgia", "Approved", "Footers", -1)),
    "Phrases": (("Phrase", "Level", "Use instead", "Status"), ("leverage", "avoid", "use", "Approved"), ("synergy", "Sometimes", None, "Later")),
    "Kestrel notes": (("Name", "Status"), ("A tab of one's own", "Whatever")),
}


def wrong_cells(path):
    """Writes the workbook; gives the app's own list of the cells it cannot use, a line each."""
    import bookreadme as BR, standardsbook as SB
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for tab, rows in WRONG.items():
        ws = wb.create_sheet(tab)
        for n, r in enumerate(rows, 1):
            for c, v in enumerate(r, 1):
                text = isinstance(v, str) and v.startswith(TEXT)
                cell = ws.cell(n, c, v[len(TEXT):] if text else v)
                if text:
                    cell.data_type = "s"
    BR.write(wb, BR.GLOBAL, "Kestrel", SB.FORMAT, "Stationkeeper")
    wb.save(path)
    return [BG.line(r) for r in SB.read(path)["refused"]]


def _set_row(name, st, **props):
    return {"name": name, "set": st, "status": "Approved", "props": props, "meta": {"id": f"{name}{st}".replace(" ", "")}}


def effort_set(out):
    """An effort's own set that differs in every kind of value; its workbook, the Global one and the whole set's."""
    tmp = tempfile.mkdtemp()
    try:
        return _effort_set(tmp, out)
    finally:                                                  # 4.382.0 (D119): its own folder goes, also when something fails
        shutil.rmtree(tmp, ignore_errors=True)


def _effort_set(tmp, out):
    os.environ["AH_TEST"], os.environ["SK_DATA_DIR"] = "1", os.path.join(tmp, "Stationkeeper Data")
    import app_gui as A
    import effortset as ES, prodrules as PRL, standardsbook as SB, teamlib as T, workspace as W
    cfg = A.CONFIG_DIR = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg, exist_ok=True)
    lst = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(lst))

    def edit(fn):
        d = PRL.load(cfg); fn(d["company"]); PRL.save(cfg, d)

    def glob(c):
        c.setdefault("style_defs", {}).update({
            "KS Body": {"type": "paragraph", "font": "Georgia", "size": 11, "shading": "D9E2F3"},
            "KS Lead": {"type": "paragraph", "font": "Georgia", "size": 12}, "KS Old": {"type": "paragraph", "font": "Georgia"}})
        c.setdefault("book_meta", {}).setdefault("Styles", {})["_sets"] = [
            _set_row("KS Body", "Program", type="paragraph", font="Arial", size=10), _set_row("KS Lead", "Program", type="paragraph", size=9)]
        c["page_setups"]["a3"] = dict(c["page_setups"]["tabloid"], name="A3 foldout", w=16.5, h=11.7)
        for t in ("std", "cm"):
            c["table_types"][t]["override"]["total"] = {"fill": "CCCCCC"}
        c["fonts"]["body"].update(fonts=["Georgia", "Arial"], min_size=10, max_size=12)
        c["fonts"]["table"].update(fonts=["Arial"], min_size=8)

    def change(c):
        c["variables"].update(body_font="Georgia", body_size=10.5, margin_left=0.75)
        c["heading_numbering"]["on"] = True
        c["heading_numbering"]["levels"][1].update(text="%1-%2")
        c["list_numbering"]["lists"][0]["levels"][1].update(left=0.6)
        c["captions"][2].update(position="above", separator=":")
        del c["captions"][3], c["page_setups"]["a3"]
        c["page_setups"]["landscape"].update(top=0.8, rules={"restart": True, "linked": True})
        c["row_types"]["header"].update(fill="1F4E79", repeat=False)
        c["row_types"]["header"]["edges"]["top"] = None
        c["table_types"]["std"].update(width_pct=90)
        c["table_types"]["std"]["override"]["total"] = {"fill": "DDDDDD", "size": 7}
        c["table_types"]["cm"]["override"].pop("total")            # back to the kind's own look, which the Global type does not have
        c["table_types"]["kp"]["override"]["header"] = {"fill": "FFF2CC"}
        c["fonts"]["body"].update(fonts=["Georgia", "Calibri"], min_size=10.5)
        s = c["style_defs"]
        s["KS Body"].update(size=10); s["KS Body"].pop("shading"); s.pop("KS Old")
        sets = c["book_meta"]["Styles"]["_sets"]
        sets[0]["props"]["size"] = 9.5; del sets[1]
        sets.append(_set_row("KS Lead", "White paper", type="paragraph", font="Arial", size=14))

    edit(glob)
    ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")
    was = copy.deepcopy(PRL.load(cfg)["company"])
    ES.enter(cfg, ws.root)
    edit(change)
    T.effort_tick(ws, lst, "Kestrel")
    names = [os.path.join(out, f"Kestrel set ({x}).xlsx") for x in ("Global", "effort", "whole")]
    with open(T.effort_book_path(lst, "Kestrel", cfg), "rb") as f, open(names[1], "wb") as g:
        g.write(f.read())
    whole = copy.deepcopy(PRL.load(cfg)["company"])
    SB.write(names[0], was); SB.write(names[2], whole)
    return names


def _write(name, text, out):
    for path, end in ((os.path.join(ROOT, "tests", "macro_" + name.replace(" ", "_").lower() + ".txt"), "\n"), (os.path.join(out, name + ".txt"), "\r\n")):
        with open(path, "w", encoding="utf-8", newline=end) as f:
            f.write(text)


def main(out):
    os.makedirs(out, exist_ok=True)                            # before the app's own copies are written
    _write("Allowed values", allowed(), out)
    _write("Names lists", names_lists(), out)
    _write("Names cases", names_cases(), out)
    lines = wrong_cells(os.path.join(out, "Wrong cells.xlsx"))
    _write("Wrong cells", "\n".join(lines) + "\n", out)
    effort_set(out)
    print(f"{len(lines)} wrong cells")


if __name__ == "__main__":
    main(sys.argv[1])
