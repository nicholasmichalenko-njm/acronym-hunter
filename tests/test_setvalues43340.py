"""4.334.0 (TS-3, open item 243): where each value of a template set comes from. A value taken from another set or typed,
the note when that set changed since, styles and Quick Parts the same way, and a Global set made from an effort.
Fictional."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
DATA = os.path.join(tmp, "Stationkeeper Data")
os.environ["SK_DATA_DIR"] = DATA
import effortformat as EFM, effortset as ES, globalsets as GSS, prodrules as PRL, sectiondesigns as SDZ
import setvalues as SV, stylehistory as SH, stylelib as SL, templatelib as TL, workspace as W
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(DATA, "config"); os.makedirs(cfg)


def put(sid, key, v):
    with ES.as_set(sid):
        d = PRL.load(cfg); d["company"]["variables"][key] = v; PRL.save(cfg, d)


def row(pl, key, kind=SV.FMT, **k):
    return next((r for r in SV.rows(pl, kind, **k) if r["key"] == key), None)


def page(text):
    p = os.path.join(tmp, text + ".docx"); d = Document(); d.add_paragraph(text); d.save(p); return p


put("", "body_font", "Georgia"); put("", "body_size", 12)
lib = TL.Library(cfg)
lib.add("style", "Kestrel Body", {"font": "Georgia", "size": 12}, summary="Georgia 12")
src = lib.keep_file(b"gallery one", "Parts.dotx")
lib.add("quickpart", "Kestrel Callout", {"entry": "Kestrel Callout", "sha": "one", "source": src})
SDZ.add(cfg, "cover", page("Cover one"), name="Blue Cover")
import rulelimits as RL
RL.set_preset(cfg, "caption_size", 8)
GSS.ensure(cfg)
B, S = "fmt:body_size", "style:kestrel body"

# the sets made the first time
lim, first = SV.of_set(cfg, "limited"), SV.of_set(cfg)
check("a value the Page-Limited set holds like Efforts comes from Efforts", (row(lim, "fmt:body_font")["state"], row(lim, "fmt:body_font")["from"]) == (SV.FROM, "Efforts"))
check("... and one written into it is its own", (row(lim, "fmt:caption_size")["state"], row(lim, "fmt:caption_size")["from"]) == (SV.OWN, "Its own value"))
check("the first set came from nothing", {r["state"] for r in SV.rows(first, SV.FMT)} == {SV.OWN})
check("its choices are the other sets, each with its value in words", [(c["name"], c["words"]) for c in row(first, "fmt:body_font")["choices"]] == [("Page-Limited Efforts", "Georgia"), ("Programs", "Georgia")], row(first, "fmt:body_font")["choices"])
check("the settings are in three groups, in order", list(dict.fromkeys(r["group"] for r in SV.rows(first, SV.FMT))) == [SV.TEXT, SV.TABLES, SV.LAYOUT] or
      {r["group"] for r in SV.rows(first, SV.FMT)} == {SV.TEXT, SV.TABLES, SV.LAYOUT})

# a set made from another
navy = GSS.new(cfg, "Navy Efforts", "efforts", "programs"); nv = SV.of_set(cfg, navy["id"])
check("a new set's values come from the set it starts with", {r["from"] for r in SV.rows(nv, SV.FMT)} == {"Programs"} and row(nv, S, SV.STYLE)["from"] == "Programs")
stamp = open(os.path.join(cfg, GSS.FILE)).read()
SV.rows(nv, SV.PART)
check("looking at them writes nothing", open(os.path.join(cfg, GSS.FILE)).read() == stamp)
put("programs", "body_size", 13)
r = row(nv, B)
check("a change there does not change it: the row says what Programs is now", (r["state"], r["words"], r["set_name"], r["now"]) == (SV.MOVED, "12 pt", "Programs", "13 pt"), r)
check("taking it", SV.choose(nv, B, "programs") and (row(nv, B)["state"], row(nv, B)["words"]) == (SV.FROM, "13 pt"))
check("a value from another set", SV.choose(nv, "fmt:space_after_body", "limited") and row(nv, "fmt:space_after_body")["from"] == "Page-Limited Efforts")
SV.put(nv, "body_size", 12.5)
check("a value typed is its own", (row(nv, B)["state"], row(nv, B)["words"], row(nv, B)["from"]) == (SV.OWN, "12.5 pt", "Its own value"))
SV.put(nv, "body_size", 13)
put("programs", "body_size", 14)
check("... and stays its own when another set moves", row(nv, B)["state"] == SV.OWN and row(nv, B)["now"] == "")
SV.choose(nv, "fmt:heading_font", "limited"); SV.put(nv, "heading_font", "Verdana"); SV.put(nv, "caption_table", "below")
with ES.as_set(navy["id"]):
    c = PRL.load(cfg)["company"]
check("headings and captions are written where the standards keep them", [c["style_defs"][h]["font"] for h in EFM.HEADINGS] == ["Verdana"] * 3 and EFM.value(c, "caption_table") == "below")
check("no other set is touched", EFM.value(PRL.load(cfg)["company"], "heading_font") != "Verdana" and row(first, B)["words"] == "12 pt")

# styles and Quick Parts
lib = TL.Library(cfg); it = next(i for i in lib.items if i["kind"] == "style")
SH.save(lib, it["id"], {"font": "Georgia", "size": 15})
pg = SV.of_set(cfg, "programs")
r = row(pg, S, SV.STYLE)
check("a style that changed in the set it came from is offered", r["state"] == SV.MOVED and r["set_name"] == "Efforts", r)
with ES.as_set("programs"):
    pl_ = TL.Library(cfg); k = SL.new_set(pl_, "RFP") if hasattr(SL, "new_set") else None
    n0 = len(pl_.items)
check("taken as its newest version, the one before kept", SV.choose(pg, S, "efforts") and row(pg, S, SV.STYLE)["state"] == SV.FROM)
with ES.as_set("programs"):
    pl_ = TL.Library(cfg)
    top = SV._tops(pl_, "style")["kestrel body"]
    check("... with its values", len(pl_.items) == n0 + 1 and pl_.values(top)["size"] == 15 and top["version"] == 2, top)
lib.add("style", "Kestrel Quote", {"font": "Arial", "size": 9})
check("a style only another set has can be brought in", [m["name"] for m in SV.missing(pg, SV.STYLE)] == ["Kestrel Quote"] and SV.choose(pg, "style:kestrel quote", "")
      is not None and SV.choose(pg, "style:kestrel quote", "efforts") and not SV.missing(pg, SV.STYLE))
lib = TL.Library(cfg); q = next(i for i in lib.items if i["kind"] == "quickpart")
f2 = lib.keep_file(b"gallery two", "Parts.dotx")
lib._new("quickpart", "Kestrel Callout", {"entry": "Kestrel Callout", "sha": "two", "source": f2}, family=q["family"])
Q = "part:q:kestrel callout"
check("a Quick Part the same way", row(pg, Q, SV.PART)["state"] == SV.MOVED and SV.choose(pg, Q, "efforts") and row(pg, Q, SV.PART)["state"] == SV.FROM)
with ES.as_set("programs"):
    pl_ = TL.Library(cfg); t = SV._tops(pl_, "quickpart")["kestrel callout"]
    check("... its kept file comes with it", open(pl_.source_path(pl_.values(t)["source"]), "rb").read() == b"gallery two")
D_ = "part:d:cover:blue cover"
import partlib as PT
PT.new_version(cfg, SDZ.designs(cfg)[0]["id"], page("Cover two"))
check("a cover the same way", row(pg, D_, SV.PART)["state"] == SV.MOVED and SV.choose(pg, D_, "efforts") and row(pg, D_, SV.PART)["state"] == SV.FROM, row(pg, D_, SV.PART))

# an effort
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
GSS.start(cfg, LIST, "limited"); ES.enter(cfg, ws.root)
ek = SV.of_effort(cfg, ws, "Kestrel")
check("an effort's values come from the set it was started from", {r["from"] for r in SV.rows(ek, SV.FMT)} == {"Page-Limited Efforts"}, [(r["key"], r["from"]) for r in SV.rows(ek, SV.FMT) if r["from"] != "Page-Limited Efforts"])
put("limited", "body_size", 10)
r = row(ek, B)
check("the set changed since: said, and nothing changes by itself", r["state"] == SV.MOVED and r["now"] == "10 pt" and r["words"] == "12 pt", r)
SV.choose(ek, B, "limited")
check("taking it", EFM.get(cfg, ws, "body_size")["shown"] == 10 and row(ek, B)["state"] == SV.FROM)
SV.put(ek, "body_font", "Arial")
check("a value of its own", row(ek, "fmt:body_font")["from"] == "Set for Kestrel" and row(ek, "fmt:body_font")["own"])
check("... said to be the customer's when they asked for it", row(ek, "fmt:body_font", wants={"body_font": "Arial"})["state"] == SV.CUSTOMER)
SV.choose(ek, "fmt:body_font", "efforts")
check("back to what its set gives: nothing of its own is kept", EFM.layer(ws).get("variables", {}).get("body_font") is None and row(ek, "fmt:body_font")["from"] == "Efforts")
vol = EFM.ids(cfg, ws)[3][-1]
SV.put(ek, "table_size", 8, vol)
check("one volume's own value", row(ek, "fmt:table_size", tid=vol)["state"] == SV.OWN and row(ek, "fmt:table_size")["state"] == SV.FROM)
SV.choose(ek, S, "efforts")
check("an effort takes a style, in its own set", [i["base_name"] for i in TL.Library(cfg).items if i["kind"] == "style"].count("Kestrel Body") == 2 and row(ek, S, SV.STYLE)["from"] == "Efforts")

# a Global set from the effort
SV.put(ek, "body_font", "Arial"); SV.put(ek, "caption_font", "Verdana")
g = GSS.from_effort(cfg, ws, "Coast Efforts", drop={("body_font", ""): "Arial", ("caption_font", ""): "Georgia", ("table_size", "*"): 7})
gp = SV.of_set(cfg, g["id"])
check("a Global set from an effort holds its values, without what only the customer required", (row(gp, "fmt:body_font")["words"], row(gp, "fmt:caption_font")["words"], g["base"]) == ("Georgia", "Verdana", "limited"), (row(gp, "fmt:body_font"), g))
with ES.as_set(g["id"]):
    d = PRL.load(cfg)
check("... and a volume's own value", PRL.resolved_type(d, vol)["variables"]["table_size"] == 8)
check("... each saying where it comes from", (row(gp, "fmt:body_font")["from"], row(gp, "fmt:caption_font")["from"]) == ("Page-Limited Efforts", "Its own value"))
try:
    GSS.from_effort(cfg, ws, "coast efforts"); check("a name twice is refused", False)
except ValueError:
    check("a name twice is refused", True)
ES.leave()
with ES.as_effort(ws.root):
    check("an effort's set can be read with it closed", ES.base(cfg) == ES.set_dir(ws.root) and not ES.in_global())
    with ES.as_set("limited"):
        check("... and a Global set inside that", ES.base(cfg).endswith("limited") and ES.in_global())
check("... and the config folder after", ES.base(cfg) == cfg)
GSS.remove(cfg, "limited")
check("a set that is gone leaves the values and their words", row(ek, "fmt:caption_font")["state"] == SV.OWN and row(gp, "fmt:body_font")["words"] == "Georgia")

# one from before this release
OLD = os.path.join(tmp, "Heron", "Heron_Effort_List.xlsx"); wo = W.Workspace(W.data_dir_for(OLD), "Heron")
ES.start(cfg, wo.root); wo.set("prod_std", {"over": {"variables": {"body_size": 9}}}); GSS.adopt(cfg, wo, OLD)
old = SV.of_effort(cfg, wo, "Heron")
check("an effort from before says which values are its own", row(old, B)["state"] == SV.OWN and row(old, "fmt:body_font")["from"] == "Efforts" and SV.counts(old) == (1, 0), SV.counts(old))

print(f"SETVALUES43340 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
