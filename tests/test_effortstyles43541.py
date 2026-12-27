"""4.354.1 (error E21): the effort's own styles reach its workbook, <effort>_Effort_Standards.xlsx, where Word's macros read
them. The page said a change goes there; only Effort Formatting's changes did. A style the effort changed is written with
the values that differ from the Global set it starts from, one the effort has alone with all of them; the workbook read
back changes the effort's set, never its formatting changes or the Global Standards. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import openpyxl
import app_gui as A
import effortformat as EFM, effortset as ES, macrocapture as MC, prodrules as PRL, stylerows as SR, stylestock as SK, teamlib as T
import styleown as SO, templatelib as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg, exist_ok=True)
A.CONFIG_DIR = cfg
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(LIST))
CAP = os.path.join(tmp, "Kestrel", "Captures"); os.makedirs(CAP)


def edit(fn):
    d = PRL.load(cfg); fn(d["company"].setdefault("style_defs", {})); PRL.save(cfg, d)


edit(lambda s: s.update({"KS Body": {"type": "paragraph", "font": "Georgia", "size": 11, "after": 6},
                         "KS Lead": {"type": "paragraph", "font": "Georgia", "size": 12, "bold": True}}))
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")
ES.enter(cfg, ws.root)
BOOK = T.effort_book_path(LIST, "Kestrel", cfg)
tick = lambda: T.effort_tick(ws, LIST, "Kestrel")      # noqa: E731
mine = lambda: PRL.load(cfg)["company"].get("style_defs") or {}      # noqa: E731


def rows():
    """{name: {header: value}} of the workbook's Styles tab, the empty cells left out."""
    sh = openpyxl.load_workbook(BOOK)["Styles"]
    head = [c.value for c in sh[1]]
    return {r[head.index("Name")]: {h: v for h, v in zip(head, r) if v not in (None, "") and h not in ("ID", "Changed")}
            for r in sh.iter_rows(min_row=2, values_only=True) if r[head.index("Name")]}


def type_in(name, header, value):
    """A person changes a cell in Excel (value), or takes the row out (header None)."""
    wb = openpyxl.load_workbook(BOOK); sh = wb["Styles"]
    head = [c.value for c in sh[1]]
    r = next(x for x in range(2, sh.max_row + 1) if sh.cell(x, head.index("Name") + 1).value == name)
    if header is None:
        sh.delete_rows(r)
    else:
        sh.cell(r, head.index(header) + 1).value = value
    wb.save(BOOK); os.utime(BOOK, ns=(1, os.stat(BOOK).st_mtime_ns + 5_000_000_000))


tick()
check("an effort that changed no style: no rows", rows() == {}, rows())
at = os.stat(BOOK).st_mtime_ns; tick()
check("... and it is not written again on every look", os.stat(BOOK).st_mtime_ns == at)

# ---- a style changed, one of its own, one captured in Word
edit(lambda s: (s["KS Body"].update(size=10), s.update({"KS Callout": {"type": "paragraph", "font": "Arial", "size": 9, "italic": True}})))
with open(os.path.join(CAP, MC.FILES["styles"]), "w", encoding="utf-8") as f:
    json.dump({"format": 1, "added": [{"name": "ZZ Body", "set": "", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 10},
                                       "document": "Kestrel Draft 2.docx", "at": "2026-12-26 09:12:00"}]}, f)
MC.take_in(cfg, CAP, ws)
check("the next look writes it", tick() == "written")
got = rows()
check("a changed style is a row with only what differs from the Global set", got.get("KS Body", {}).get("Size (pt)") == 10 and "Font" not in got.get("KS Body", {}), got)
check("a style of the effort's own is a row with all its values", got.get("KS Callout", {}).get("Font") == "Arial" and got["KS Callout"].get("Size (pt)") == 9, got)
check("a style captured in Word is there too, and says so", got.get("ZZ Body", {}).get("Font") == "Arial" and got["ZZ Body"].get("Notes", "").startswith("Added from Macro, Kestrel Draft 2.docx"), got)
check("one the effort did not change is not", "KS Lead" not in got, got)
check("the effort's formatting changes are not mixed with them", EFM.layer(ws) == {}, EFM.layer(ws))
at = os.stat(BOOK).st_mtime_ns; tick()
check("written once, not on every look", os.stat(BOOK).st_mtime_ns == at)

# ---- a formatting change of the same style, on top
EFM.set_layer(ws, {"style_defs": {"KS Body": {"after": 3}}}); tick()
r = rows()["KS Body"]
check("Effort Formatting's own change of the style is on the same row", r.get("Size (pt)") == 10 and r.get("Space after (pt)") == 3, r)

# ---- changed in Excel
type_in("KS Body", "Size (pt)", 10.5); tick()
check("a value changed in Excel changes the effort's set", mine()["KS Body"]["size"] == 10.5 and mine()["KS Body"]["font"] == "Georgia", mine()["KS Body"])
check("... and leaves the formatting change as it was", EFM.layer(ws).get("style_defs") == {"KS Body": {"after": 3}}, EFM.layer(ws))
type_in("KS Body", "Space after (pt)", 4); tick()
check("the formatting change's own value goes where it came from", EFM.layer(ws).get("style_defs") == {"KS Body": {"after": 4}}
      and mine()["KS Body"]["after"] == 6, (EFM.layer(ws), mine()["KS Body"]))
with ES.as_global():
    check("the Global Standards are never changed by it", mine()["KS Body"]["size"] == 11 and "KS Callout" not in mine())

# ---- both sides changed between two looks: nothing is lost
edit(lambda s: s["KS Callout"].update(size=8)); type_in("ZZ Body", "Font", "Calibri"); tick()
check("the app and Excel each changed a style: both are kept", mine()["KS Callout"]["size"] == 8 and mine()["ZZ Body"]["font"] == "Calibri"
      and rows()["KS Callout"]["Size (pt)"] == 8 and rows()["ZZ Body"]["Font"] == "Calibri", (mine(), rows()))
check("... and still none in the formatting changes", EFM.layer(ws).get("style_defs") == {"KS Body": {"after": 4}}, EFM.layer(ws))

# ---- rows taken out in Excel
type_in("KS Callout", None, None); type_in("KS Body", None, None); tick(); tick()
check("a style of the effort's own, its row taken out: gone from the set", "KS Callout" not in mine(), list(mine()))
check("a changed one: the Global values again", mine()["KS Body"] == {"type": "paragraph", "font": "Georgia", "size": 11, "after": 6}
      and "KS Body" not in rows(), (mine()["KS Body"], rows()))
type_in("ZZ Body", "Size (pt)", 12); edit(lambda s: s.pop("ZZ Body")); edit(lambda s: s.update({"KS New": {"type": "paragraph", "font": "Arial"}})); tick()
check("a row a person changed while the app took the style out stays", rows().get("ZZ Body", {}).get("Size (pt)") == 12 and "KS New" in rows(), rows())

# ---- a value the effort turned off
edit(lambda s: s["KS Lead"].pop("bold")); tick()
check("a setting turned off in the effort is said, not left blank (blank means the Global value)", rows().get("KS Lead", {}).get("Bold") in (False, "No", "Off", "FALSE"), rows().get("KS Lead"))

# ---- the Styles page's side: the same rows
lib = TL.Library(cfg)
p = SR.apply(cfg, lib); lib.fresh()
it = next((i for i in lib.items if i["kind"] == "style" and lib.base_of(i) == "KS New"), None)
check("with an effort open the page joins the effort's own rows", "counts" in p and it is not None, p)
with open(os.path.join(CAP, MC.FILES["styles"]), "w", encoding="utf-8") as f:
    json.dump({"format": 1, "added": [{"name": "ZZ Quote", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 10, "Italic": True},
                                       "document": "Kestrel Draft 3.docx", "at": "2026-12-26 10:00:00"}]}, f)
MC.take_in(cfg, CAP, ws); SR.apply(cfg, lib); lib.fresh()
it = next((i for i in lib.items if i["kind"] == "style" and lib.base_of(i) == "ZZ Quote"), None)
check("a captured style is one of the page's styles, not a greyed row", it is not None and SK.tab_only(lib, SK.tab(cfg)) == [], SK.tab_only(lib, SK.tab(cfg)))
check("... and says Added from Macro with the document", it is not None and "Added from Macro, Kestrel Draft 3.docx, 2026-12-26" in SO.source_words(lib, it), it and SO.source_words(lib, it))
SO.save(lib, it["id"], dict(lib.values(it), size=14)); SR.apply(cfg, lib); tick()
check("changed on the page: the effort's row and the workbook follow", mine()["ZZ Quote"]["size"] == 14 and rows()["ZZ Quote"]["Size (pt)"] == 14, (mine().get("ZZ Quote"), rows().get("ZZ Quote")))
check("the source words are still there", "Added from Macro" in rows()["ZZ Quote"].get("Notes", ""), rows()["ZZ Quote"])
ES.leave()
glib = TL.Library(cfg)
check("no style of the effort is in the Global library", not any(glib.base_of(i) in ("ZZ Quote", "KS New") for i in glib.items))

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
