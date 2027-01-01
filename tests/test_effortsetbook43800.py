"""4.380.0 (open item D70): every value of an effort's own set reaches its workbook, <effort>_Effort_Standards.xlsx, where
Word's macros read it. Since 4.354.1 its styles did; its fonts, settings, captions, table looks, page setups, numbering, a
style set's own rows and a Global style it deleted did not, so the macros went on using the Global ones.

The main check lays the effort's workbook over the Global one the way the Stationkeeper Macros do (SKW_Overlay: by row key,
filled cells win, a Retired row takes the Global row out) and compares it with the workbook the effort's whole set would
make. Fictional (Kestrel)."""
import copy, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import openpyxl
import app_gui as A
import bookshape as BS
import effortformat as EFM, effortset as ES, prodrules as PRL, standardsbook as SB, teamlib as T
import workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg, exist_ok=True)
A.CONFIG_DIR = cfg
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(LIST))


def edit(fn):
    d = PRL.load(cfg); fn(d["company"]); PRL.save(cfg, d)


def set_row(name, st, **props):
    return {"name": name, "set": st, "status": "Approved", "props": props, "meta": {"id": f"{name}{st}".replace(" ", "")}}


def glob(c):
    c.setdefault("style_defs", {}).update({
        "KS Body": {"type": "paragraph", "font": "Georgia", "size": 11, "shading": "D9E2F3"},
        "KS Lead": {"type": "paragraph", "font": "Georgia", "size": 12}, "KS Old": {"type": "paragraph", "font": "Georgia"}})
    c.setdefault("book_meta", {}).setdefault("Styles", {})["_sets"] = [
        set_row("KS Body", "Program", type="paragraph", font="Arial", size=10), set_row("KS Lead", "Program", type="paragraph", size=9)]
    c["page_setups"]["a3"] = dict(c["page_setups"]["tabloid"], name="A3 foldout", w=16.5, h=11.7)
    for t in ("std", "cm"):                                   # two types with the same change share one look in the workbook
        c["table_types"][t]["override"]["total"] = {"fill": "CCCCCC"}
    c["fonts"]["body"].update(fonts=["Georgia", "Arial"], min_size=10, max_size=12)
    c["fonts"]["table"].update(fonts=["Arial"], min_size=8)


edit(glob)
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")
ES.enter(cfg, ws.root)
BOOK = T.effort_book_path(LIST, "Kestrel", cfg)
tick = lambda: T.effort_tick(ws, LIST, "Kestrel")      # noqa: E731
mine = lambda: PRL.load(cfg)["company"]                # noqa: E731
GLOBAL = copy.deepcopy(T.ES and mine())                # the effort's set starts as the Global one
SKIP = ("ID", "Changed", "Volume", "Category", "Notes")
LOOK = {h: kind for h, kind in BS.LOOKS}
HAS = {h: next((c for c, r in BS.HAS if r == kind), "") for h, kind in BS.LOOKS}
KEY2 = {"Styles": "Set", "Fonts allowed": "Used for"}


def book(path):
    """{tab: {row key: {column: value}}}, the empty cells left out, as the macros key the rows."""
    out, wb = {}, openpyxl.load_workbook(path)
    for tab in [s[0] for s in SB.SHEETS] + ["Settings"]:
        sh = wb[tab]
        head = [c.value for c in sh[1]]
        rows = {}
        for r in sh.iter_rows(min_row=2, values_only=True):
            d = {h: v for h, v in zip(head, r) if v not in (None, "")}
            if d.get("Name") and not d.get("Volume"):
                rows[(d["Name"].casefold(), str(d.get(KEY2.get(tab), "")).casefold())] = d
        out[tab] = rows
    return out


def rows(tab):
    return {(k[0] if not k[1] else k): {h: v for h, v in r.items() if h not in SKIP} for k, r in book(BOOK)[tab].items()}


def laid():
    """The Global workbook with the effort's over it: what the macros use."""
    gp = os.path.join(tmp, "g.xlsx"); SB.write(gp, GLOBAL)
    g, e = book(gp), book(BOOK)
    for tab, rs in e.items():
        for k, r in rs.items():
            if r.get("Status") == "Retired":
                g[tab].pop(k, None)
            else:
                was = g[tab].setdefault(k, {})
                for h, kind in LOOK.items() if tab == "Table types" else ():     # another look for a kind: the Global type's under it
                    if was.get(h) and r.get(h) and r[h] not in (was[h], kind):
                        was["under " + h] = was[h]
                was.update(r)
    return g


def resolved(b):
    """The look each table type gives each kind of row: the kind's own, with the looks the type names laid over it, filled
    cells only (SKW_Tables, AppRoles). The names of those looks do not matter."""
    looks, out = b["Table looks"], {}
    for k, t in b["Table types"].items():
        for h, kind in LOOK.items():
            v, named_ = dict(looks.get((kind, ""), {})), (t.pop("under " + h, None), t.pop(h, None))
            if t.get(HAS[h], True) is False:                   # a kind the type does not have
                continue
            for named in named_:
                v.update(looks.get((str(named or "").casefold(), ""), {}))
            out[(k[0], kind)] = v
    b["Table looks"] = {k: v for k, v in looks.items() if k[0] in LOOK.values()}
    b["Table looks of types"] = out
    return b


def same():
    """[what the macros would use] against [the effort's whole set], row by row; the differences."""
    wp = os.path.join(tmp, "w.xlsx"); SB.write(wp, mine())
    a, b, out = resolved(laid()), resolved(book(wp)), []
    for tab in b:
        for k in sorted(set(a[tab]) | set(b[tab])):
            if "Retired" in (a[tab].get(k, {}).get("Status"), b[tab].get(k, {}).get("Status")) and not (k in a[tab] and k in b[tab]):
                continue                               # taken out on one side and a Retired row on the other: not used in either
            x = {h: str(v) for h, v in a[tab].get(k, {}).items() if h not in SKIP + (("Name",) if " of " in tab else ()) and str(v).lower() != "none"}
            y = {h: str(v) for h, v in b[tab].get(k, {}).items() if h not in SKIP + (("Name",) if " of " in tab else ()) and str(v).lower() != "none"}
            if x != y:
                out.append((tab, k, {h: (x.get(h), y.get(h)) for h in set(x) | set(y) if x.get(h) != y.get(h)}))
    return out


def type_in(tab, name, header, value, second=None):
    """A person changes a cell in Excel, or takes the row out (header None)."""
    wb = openpyxl.load_workbook(BOOK); sh = wb[tab]
    head = [c.value for c in sh[1]]
    at = lambda r, h: sh.cell(r, head.index(h) + 1)        # noqa: E731
    r = next(x for x in range(2, sh.max_row + 1) if at(x, "Name").value == name and (second is None or (at(x, KEY2[tab]).value or "") == second))
    if header is None:
        sh.delete_rows(r)
    else:
        at(r, header).value = value
    wb.save(BOOK); os.utime(BOOK, ns=(1, os.stat(BOOK).st_mtime_ns + 5_000_000_000))


def add_row(tab, **cells):
    wb = openpyxl.load_workbook(BOOK); sh = wb[tab]
    head = [c.value for c in sh[1]]
    sh.append([cells.get(h) for h in head])
    wb.save(BOOK); os.utime(BOOK, ns=(1, os.stat(BOOK).st_mtime_ns + 5_000_000_000))


tick()
check("an effort that changed nothing says nothing", all(not rows(t) for t in book(BOOK)), {t: rows(t) for t in book(BOOK) if rows(t)})


# ---- everything changed in the effort's own set
def change(c):
    c["variables"].update(body_font="Georgia", body_size=10.5, margin_left=0.75)
    c["heading_numbering"]["on"] = True
    c["heading_numbering"]["levels"][1].update(text="%1-%2")
    c["list_numbering"]["lists"][0]["levels"][1].update(left=0.6)
    c["captions"][2].update(position="above", separator=":")
    del c["captions"][3]
    c["page_setups"]["landscape"].update(top=0.8, rules={"restart": True, "linked": True})
    del c["page_setups"]["a3"]
    c["row_types"]["header"].update(fill="1F4E79", repeat=False)
    c["row_types"]["header"]["edges"]["top"] = None
    c["table_types"]["std"].update(width_pct=90)
    c["table_types"]["std"]["override"]["total"] = {"fill": "DDDDDD", "size": 7}
    c["table_types"]["kp"]["override"]["header"] = {"fill": "FFF2CC"}
    c["fonts"]["body"].update(fonts=["Georgia", "Calibri"], min_size=10.5)
    s = c["style_defs"]
    s["KS Body"].update(size=10); s["KS Body"].pop("shading"); s.pop("KS Old")
    sets = c["book_meta"]["Styles"]["_sets"]
    sets[0]["props"]["size"] = 9.5; del sets[1]
    sets.append(set_row("KS Lead", "White paper", type="paragraph", font="Arial", size=14))


drop_ = lambda c: {k: v for k, v in c.items() if k != "book_meta"}      # noqa: E731
edit(change); got = tick()
check("the next look writes it", got == "written", got)
check("settings: only the ones the effort changed", {k: v["Value"] for k, v in rows("Settings").items()} ==
      {"body_font": "Georgia", "body_size": 10.5, "margin_left": 0.75, "heading numbering on": True}, rows("Settings"))
check("a font the effort took off is a Retired row, its others are Approved with the sizes",
      {k: (v["Status"], v.get("Min size (pt)")) for k, v in rows("Fonts allowed").items()} ==
      {("georgia", "body"): ("Approved", 10.5), ("calibri", "body"): ("Approved", 10.5), ("arial", "body"): ("Retired", None)}, rows("Fonts allowed"))
check("a Global style the effort deleted is a Retired row", rows("Styles").get("ks old", {}).get("Status") == "Retired", rows("Styles"))
check("a style set's own row, with what differs", rows("Styles").get(("ks body", "program"), {}).get("Size (pt)") == 9.5
      and "Font" not in rows("Styles")[("ks body", "program")], rows("Styles"))
check("a caption and a page setup taken out are Retired rows", [rows("Captions").get("figure appendix", {}).get("Status"),
      rows("Page setups").get("a3", {}).get("Status")] == ["Retired"] * 2, (rows("Captions"), rows("Page setups")))
check("a line the effort took away is said as none", rows("Table looks").get("header", {}).get("Edge above") == "none", rows("Table looks").get("header"))
check("laid over the Global workbook as the macros do, it is the effort's whole set", same() == [], same())
for what, over in (("has the kind's own look again", None), ("changes its shading only", {"fill": "EEEEEE"}), ("changes another value of it", {"fill": "CCCCCC", "bold": False})):
    full = mine()["table_types"]["cm"]["override"]["total"]      # two Global types share that look, and the effort changes both
    edit(lambda c: c["table_types"]["cm"]["override"].pop("total") if over is None else c["table_types"]["cm"]["override"].update(total=over))
    tick(); check("two types with one Global look, both changed: the second " + what, same() == [], same())
    now = drop_(mine()); type_in("Settings", "body_size", "Notes", what); tick()
    check("... and read back, the set is what it was", drop_(mine()) == now, mine()["table_types"]["cm"])
    edit(lambda c: c["table_types"]["cm"]["override"].update(total=full)); tick()
at = os.stat(BOOK).st_mtime_ns; tick(); tick()
check("written once, not on every look", os.stat(BOOK).st_mtime_ns == at)
was = mine()
os.utime(BOOK, ns=(1, at + 5_000_000_000)); type_in("Settings", "body_size", "Notes", "why"); tick()
drop = lambda c: {k: v for k, v in c.items() if k != "book_meta"}      # noqa: E731
check("read back with no value changed: the set is what it was", drop(mine()) == drop(was),
      {k: (v, was.get(k)) for k, v in drop(mine()).items() if v != was.get(k)})
check("... and the set's own rows too", mine()["book_meta"]["Styles"]["_sets"] == was["book_meta"]["Styles"]["_sets"])
check("... and nothing became a formatting change", EFM.layer(ws) == {}, EFM.layer(ws))

# ---- changed in Excel: into the effort's set, the Global Standards as they were
type_in("Settings", "body_size", "Value", 11.5); type_in("Captions", "Figure body", "Separator", "Period")
type_in("List numbering", "Bullets 2", "Left indent (in)", 0.7); type_in("Heading numbering", "Heading 2", "Number text", "%1/%2")
type_in("Fonts allowed", "Calibri", "Max size (pt)", 13, "body"); type_in("Styles", "KS Body", "Size (pt)", 8, "Program"); tick()
c = mine()
check("a setting", c["variables"]["body_size"] == 11.5, c["variables"])
check("a caption, the other rows kept", c["captions"][2]["separator"] == "." and len(c["captions"]) == 3, c["captions"])
check("a list level, the others kept", [x["left"] for x in c["list_numbering"]["lists"][0]["levels"]] == [0.25, 0.7, 0.75] and len(c["list_numbering"]["lists"]) == 2, c["list_numbering"])
check("a heading level, the others kept", c["heading_numbering"]["levels"][1]["text"] == "%1/%2" and len(c["heading_numbering"]["levels"]) == 9, c["heading_numbering"])
check("a font's size", c["fonts"]["body"]["max_size"] == 13 and c["fonts"]["body"]["fonts"] == ["Georgia", "Calibri"], c["fonts"]["body"])
check("a style set's own row", [x["props"]["size"] for x in c["book_meta"]["Styles"]["_sets"] if x["set"] == "Program"] == [8], c["book_meta"]["Styles"]["_sets"])
check("still none of it a formatting change", EFM.layer(ws) == {}, EFM.layer(ws))
tick(); check("and the macros still read the effort's whole set", same() == [], same())
with ES.as_global():
    check("the Global Standards are never changed by it", drop(mine()) == drop(GLOBAL))

# ---- back to the Global value: a cell made blank, a row taken out, a Retired row made Approved
type_in("Settings", "body_font", "Value", None); type_in("Settings", "margin_left", None, None); type_in("Settings", "Heading numbering on", None, None)
type_in("Captions", "Figure appendix", "Status", "Approved"); type_in("Page setups", "a3", None, None)
type_in("Fonts allowed", "Arial", None, None, "body"); type_in("Styles", "KS Old", "Status", "Approved")
type_in("Styles", "KS Body", None, None, "Program"); type_in("Table looks", "header", None, None); tick()
c = mine()
check("a setting", (c["variables"]["body_font"], c["variables"]["margin_left"], c["heading_numbering"]["on"]) == ("Times New Roman", 1.0, False), c["variables"])
check("a caption", c["captions"] == c["captions"][:3] + [GLOBAL["captions"][3]], c["captions"])
check("a page setup", c["page_setups"].get("a3") == GLOBAL["page_setups"]["a3"], list(c["page_setups"]))
check("a font", c["fonts"]["body"]["fonts"] == ["Georgia", "Calibri", "Arial"], c["fonts"]["body"])
check("a style", c["style_defs"].get("KS Old") == GLOBAL["style_defs"]["KS Old"], c["style_defs"].get("KS Old"))
check("a style set's own row", [x["props"]["size"] for x in c["book_meta"]["Styles"]["_sets"] if x["set"] == "Program"] == [10], c["book_meta"]["Styles"]["_sets"])
check("a table look", c["row_types"]["header"] == GLOBAL["row_types"]["header"], c["row_types"]["header"])
tick(); check("and the macros read the same", same() == [], same())

# ---- rows a person adds or retires in Excel
add_row("Fonts allowed", Name="Verdana", Status="Approved", **{"Used for": "heading"})
add_row("Captions", Name="Equation body", Status="Approved", Label="Equation", Part="body", Position="below", **{"Chapter level": 1})
type_in("Styles", "KS Lead", "Status", "Retired", ""); tick()
c = mine()
check("a font added joins the ones there are", c["fonts"]["heading"]["fonts"] == ["Verdana"], c["fonts"]["heading"])
check("a caption added joins the others, never replaces them", [x["label"] for x in c["captions"]] == ["Table", "Table", "Figure", "Figure", "Equation"], c["captions"])
check("a Global style retired in the effort's workbook is off in the effort", "KS Lead" not in c["style_defs"], list(c["style_defs"]))
tick(); check("... and stays said as Retired", rows("Styles").get("ks lead", {}).get("Status") == "Retired", rows("Styles"))
check("and the macros read the same again", same() == [], same())

# ---- Effort Formatting on top, and its own lists
EFM.set_layer(ws, {"variables": {"body_size": 12}, "captions": [dict(x, position="below") for x in mine()["captions"][:2]]}); tick()
check("a formatting change of a setting wins", rows("Settings")["body_size"]["Value"] == 12, rows("Settings"))
check("its own list of captions: every other Global one is Retired", {k: v["Status"] for k, v in rows("Captions").items()} ==
      {"table body": "Approved", "table appendix": "Approved", "figure body": "Retired", "figure appendix": "Retired"}, rows("Captions"))
type_in("Settings", "body_size", "Value", 12.5); type_in("Captions", "Table body", "Position", "above"); tick()
check("changed in Excel, it goes back to the formatting changes", EFM.layer(ws)["variables"] == {"body_size": 12.5} and
      [x["position"] for x in EFM.layer(ws)["captions"]] == ["above", "below"] and mine()["variables"]["body_size"] == 11.5
      and len(mine()["captions"]) == 5, (EFM.layer(ws), mine()["variables"]))

# ---- a workbook 4.354.1 to 4.379.0 wrote (its part of the set kept under "styles", the styles only)
import effortsetbook as EB  # noqa: E402
eb = dict(ws.get("effort_book")); eb["styles"] = {"style_defs": eb["values"]["style_defs"], "book_meta": {}}; eb.pop("values"); ws.set("effort_book", eb)
was = copy.deepcopy(mine())
check("an older version's workbook is written again with the whole set, and the set stays as it is", EB.moved(cfg, ws, eb) and tick() == "written"
      and mine()["variables"] == was["variables"] and mine()["style_defs"] == was["style_defs"] and "styles" not in ws.get("effort_book"), ws.get("effort_book").keys())
real, EB.rows = EB.rows, lambda *_a: {}
check("... also when the set now says nothing of its own", EB.moved(cfg, ws, {"styles": eb["styles"]}) and not EB.moved(cfg, ws, {}))
EB.rows = real

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
