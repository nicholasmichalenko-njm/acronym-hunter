"""QP-6 (open item 269): a Quick Part saved from a Word selection goes on the open effort's own Quick Parts and never on
the Global ones; one that replaces a part becomes its new version, in every part set that had it, under its own name and
menu; the effort's template has it. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docx
import effortset as ES, macrocapture as MC, partcapture as PC, partmark as PM, prodquickparts as QP, prodrules as PRL, stylelib as SL, templatelib as TL, templatesets as TS, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
root = os.path.join(tmp, "Kestrel", "work"); os.makedirs(root)
data = os.path.join(tmp, "Kestrel", "Stationkeeper Data"); os.makedirs(os.path.join(data, PC.PARTS))
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")


def saved(fn, words, table=False):
    d = docx.Document()
    if table:
        d.add_table(2, 2).cell(0, 0).text = words
    else:
        d.add_paragraph(words)
    d.save(os.path.join(data, PC.PARTS, fn))


def put(rows):
    with open(os.path.join(data, MC.FILES["parts"]), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "added": rows}, f)


def row(name, fn, **k):
    return dict({"name": name, "category": "", "kind": "", "replaces": "", "file": fn, "document": "Kestrel Draft 2.docx", "at": "2026-12-24 09:00:00"}, **k)


ES.enter(cfg, root)
R1 = row("Site hours", "a.docx", category="Tables", kind="Table"); put([R1])
check("a capture whose Word file is not here yet waits", MC.take_in(cfg, data, ws) == [] and not (ws.get(MC.TAKEN) or {}).get("parts"))
saved("a.docx", "Hours", table=True)
got = MC.take_in(cfg, data, ws)
lib = TL.Library(cfg)
it = next((i for i in lib.shelf("quickpart") if lib.base_of(i) == "Site hours"), None)
check("a new part goes on the effort's Quick Parts", got == [("parts", "Site hours")] and it is not None and lib.menu_of(it) == ("Tables", "tbls"), (got, it))
check("... marked Added from Macro", it["label"].startswith("Added from Macro, Kestrel Draft 2.docx"), it["label"])
e = (PRL.load(cfg)["company"].get("quick_parts") or {}).get("entries") or []
check("... and in the effort's template with no part set in use", [x["name"] for x in e] == ["Site hours"], e)
with ES.as_global():
    check("never on the Global ones", not TL.Library(cfg).shelf("quickpart") and not (PRL.load(cfg)["company"].get("quick_parts") or {}).get("entries"))
check("taken once", MC.take_in(cfg, data, ws) == [])

# replaced, in a part set
sid = SL.new_set(lib, "Kestrel parts", "part") if hasattr(SL, "new_set") else lib.add_kit("Kestrel parts", ["q:" + it["id"]], {"kind": "part"})
sid = sid["id"] if isinstance(sid, dict) else sid
lib.fresh(); k = lib.kit(sid); k["items"] = ["q:" + it["id"]]; lib.save()
lib.rename(it["id"], "Hours by site"); lib.set_menu(it["id"], "05 Tables")
saved("b.docx", "Crew hours", table=True)
put([R1, row("Hours by site", "b.docx", replaces=PM.short(it["family"]), at="2026-12-24 10:00:00")])
got = MC.take_in(cfg, data, ws); lib = TL.Library(cfg); new = lib.latest(it["id"])
check("replaced: a new version under the name and menu on its row", got == [("parts", "Hours by site")] and new["id"] != it["id"] and lib.menu_of(new) == ("05 Tables", "tbls"), (got, new))
check("... in the part set", lib.kit(sid)["items"] == ["q:" + new["id"]], lib.kit(sid)["items"])
check("... with the new words, found in its file", any(x["text"].startswith("Crew hours") and x["name"] == lib.values(new)["entry"] for x in QP.read(lib.source_path(lib.values(new)["source"]))), QP.read(lib.source_path(lib.values(new)["source"])))

# new, with a part set in use
d = PRL.load(cfg); TS.set_recipe(d["company"], part_set=sid); PRL.save(cfg, d)
saved("c.docx", "Read this first"); put([row("Safety note", "c.docx", kind="Text", at="2026-12-24 11:00:00")])
MC.take_in(cfg, data, ws); lib = TL.Library(cfg)
q = TS.quick_parts(lib, cfg, TS.recipe(PRL.for_effort(cfg, ws)))
check("a new part joins the part set the template uses", [x["name"] for x in q] == ["Hours by site", "Safety note"], q)
saved("d.docx", "Another"); put([row("Safety note", "d.docx", at="2026-12-24 12:00:00")])
check("a name taken meanwhile gets a number, and nothing is written over", MC.take_in(cfg, data, ws) == [("parts", "Safety note (2)")])
docx.Document().save(os.path.join(data, PC.PARTS, "e.docx"))
put([row("Empty", "e.docx", at="1"), row("Away", "..\\..\\secret.txt", at="2"), row("", "c.docx", at="3")])
check("an empty file, another kind of file and no name add nothing", MC.take_in(cfg, data, ws) == [] and MC.take_in(cfg, data, ws) == [])
print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
