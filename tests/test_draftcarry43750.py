"""4.375.0 (error E38): nothing the effort keeps by a draft's name is left under the old one, after an update or Draft of...
Every place that goes by a draft is filled by its old name, the names are carried over once, and every file of the effort is
searched for the old names. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_test"
import acrdoubt as DB, acrdraftlist as DL, acrfixbox as FB, acrflags as FL, acrpages as AG, acrsession as S, acrskiphere as SH
import docversions as DV, docxw, draftnames as DN, draftof as DO, draftread as DRD, draftrename as DR, draftvols as DVL, effort as E
import effortdata as ED, firstusefix as FX, firstusestart as FS, onpurpose as OP, poorpics as PP, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def put(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f)


def got(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


W0 = DO.WHOLE_WORDS
OLD, OLD3 = W0 + " (Documents)", W0 + " (Documents) (Documents)"
PLACE = f"{DVL.FROM}: {OLD} | section '1 Plan', para 1-3"


def effort(name):
    tmp = tempfile.mkdtemp()
    ws = W.Workspace(os.path.join(tmp, name + "_data"), name)
    lib, ds = DV.Library(ws.p("documents")).load(), []
    for i in range(1, 4):
        p = os.path.join(tmp, f"{name} Draft {i}.docx")
        x = docxw.Doc(); x.heading("1 Plan", 1); x.para(f"The {name} unit flies {i}."); x.save(p)
        d, _ = lib.add(p, [{"x": f"{name}{i}"}], role="reference", category="ours", draft=True)
        d["draft"], d["volume"] = True, DO.WHOLE
        ds.append(d)
    lib.save()
    lst = os.path.join(tmp, name, f"{name}_Effort_List.xlsx"); os.makedirs(os.path.dirname(lst))
    L = E.EffortList(lst, name)
    L.add_or_update("SOW", Type="Acronym", Definition="Statement of Work", **{
        "Used in volumes": f"{W0}; {OLD}", "Found in": f"{name} RFP.docx; {DVL.FROM}: {W0}; {DVL.FROM}: {OLD}; {DVL.FROM}: {OLD3}"})
    L.save()
    for key, one in ((FX.KEY, {"before|SOW|s1": "fix"}), (FX.WHEN, {"before|SOW|s1": "2026-12-01 10:00:00"}), (FX.CHANGED, {"before|SOW|s1": [{"para": 1}]}),
                     (FS.KEY, "1 Plan"), (FS.NEED_KEY, 5), (OP.KEY, [{"term": "SOW", "sentence": "The SOW says."}]), (DL.KEY, {"of": "v1", "terms": ["SOW"]})):
        ws.set(key, {W0: one, OLD: one})
    ws.set(FS.NEED_KEY, {"": 4, OLD: 5})
    ws.set(DRD.KEY, {d["id"]: {"version": "v1", "volume": n, "n": 1, "at": f"2026-12-0{i} 10:00"} for i, (d, n) in enumerate(zip(ds, (W0, OLD, OLD3)), 1)})
    ws.set(PP.KEY, [{"place": PLACE, "name": f"{OLD}, Figure 1", "volume": OLD}])
    ws.set(SH.KEY, {PLACE: ["KTV"]}); ws.set(FB.SPANS, {PLACE: [["KTV", 1, 4, "KTV"]]}); ws.set(FB.MOVED, {PLACE: [["KTV", [1], [2], 1]]})
    ws.set(AG.DRAWN, {PLACE: [["KTV", [1, 2, 3, 4]]]}); ws.set(AG.DONE_KEY, [PLACE]); ws.set(DB.KEY, {"KTV": {f"{DVL.FROM}: {OLD}": {"seen": None}}})
    ws.save_instance_excludes({"KTV": [PLACE, "Kestrel RFP.docx (section '1')"]})
    FL._save(ws, dict(FL._load(ws), flags=[{"volume": OLD, "term": "KTV", "place": PLACE, "file": f"{DVL.FROM}: {W0}"}]))
    ws.save_session({"results": {}, "manual_items": {}, "first_use_set": {"KTV": {f"{DVL.FROM}: {OLD}": PLACE}}})
    put(FX.path(lst), {"format": 2, "volumes": {OLD: {"draft": f"{name} Draft 2.docx", "findings": [{"key": "before|SOW|s1", "answer": "fix"}]}}})
    put(FX.word_path(lst), {"format": 1, "volumes": {OLD: {"answers": {"again|KTV|s2": {"answer": "leave", "at": "2026-12-02 10:00:00"}}}}})
    put(OP.shared_path(lst), {"format": 1, "volumes": {OLD: {"draft": f"{name} Draft 2.docx", "choices": []}}})
    return tmp, ws, lst, ds


def left(top, *names):
    """Every file under top, but a backup, that still has one of the names."""
    import openpyxl
    out = []
    for root, _d, files in os.walk(top):
        for f in files:
            p = os.path.join(root, f)
            if "backup" in p.lower() or "recovery" in p.lower() or not f.endswith((".json", ".xlsx")):
                continue
            if f.endswith(".json"):
                text = json.dumps(got(p), ensure_ascii=False)
            else:
                b = openpyxl.load_workbook(p)
                text = " ".join(str(c) for sh in b if sh.title != "History" for r in sh.iter_rows(values_only=True) for c in r if c)
            out += [(f, n) for n in names if n in text]
    return out


tmp, ws, lst, ds = effort("Kestrel")
check("the old names are there to begin with", len({f for f, _n in left(tmp, "(Documents)")}) >= 7, left(tmp, "(Documents)"))
moved = DN.carry(ws, lst)
s = S.AcronymSession(ws, lst, None)
N2, N3 = moved[OLD], moved[OLD3]
check("after the update no file of the effort has an old name", not left(tmp, "(Documents)"), left(tmp, "(Documents)"))
check("First use's answers, their times and changed fixes are the draft's", FX.answers(ws, N2)["before|SOW|s1"] == "fix"
      and FX.answered(ws, N2)["before|SOW|s1"] == "2026-12-01 10:00:00" and FX.changed(ws, N2) == {"before|SOW|s1": [{"para": 1}]}, ws.get(FX.KEY))
check("... the other draft's stay its own", FX.answers(ws, W0) == {"before|SOW|s1": "fix"})
check("... an answer given in Word is taken in", FX.answers(ws, N2).get("again|KTV|s2") == "leave", FX.answers(ws, N2))
check("... where it counts from, and its number of uses", FS.get(ws, N2) == "1 Plan" and FS.need(ws, N2) == 5 and FS.need(ws, W0) == 4)
check("the choices made on purpose are the draft's", [c["term"] for c in OP.choices(ws, N2)] == ["SOW"])
check("what was kept on Lists is", ws.get(DL.KEY)[N2] == {"of": "v1", "terms": ["SOW"]})
check("Word finds each draft by its new name", all(list(got(p)["volumes"]) == [N2] for p in (FX.path(lst), FX.word_path(lst), OP.shared_path(lst))))
check("the last reading names its draft as Drafts does", {k: m["volume"] for k, m in ws.get(DRD.KEY).items()} == {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)})
here = PLACE.replace(OLD, N2)
check("a term skipped, boxed or left out at a place still is", list(ws.get(SH.KEY)) == [here] and list(ws.get(AG.DRAWN)) == [here] and AG.done_set(ws) == {here}
      and ws.instance_excludes() == {"KTV": [here, "Kestrel RFP.docx (section '1')"]}, ws.instance_excludes())
f = FL._load(ws)["flags"][0]
check("a flag keeps its place and its document", f["place"] == here and f["volume"] == N2, f)
check("the list's Found in names the drafts", s.effort.rows["SOW"]["Found in"] == "; ".join(["Kestrel RFP.docx"] + [f"{DVL.FROM}: {n}" for n in (W0, N2, N3)]), s.effort.rows["SOW"]["Found in"])

# the line at the top of Lists: the same before and after
from types import SimpleNamespace as NS
import acrchecks as AK
tmp, ws, lst, ds = effort("Osprey")
AK.set_history(ws, OLD3, [{"at": "2026-12-03 10:00:00", "file": "Osprey Draft 3.docx", "doc": ds[2]["id"], "terms": {}}])
rows = {"SOW": {"Status": "In the list", "Used in volumes": OLD3, "Definition": "Statement of Work"}}
was = DRD.said(ws, DRD.last(ws), rows)
DN.carry(ws, lst)
now = DRD.said(ws, DRD.last(ws), {"SOW": dict(rows["SOW"], **{"Used in volumes": DN.names(DVL._library(ws))[ds[2]["id"]]})})
check("the last draft's line on Lists says the same by the new name", "1 no longer found" in was and now == was.replace(OLD3, DN.names(DVL._library(ws))[ds[2]["id"]]), (was, now))

# Draft of... with the list open
tmp, ws, lst, ds = effort("Heron")
DN.carry(ws, lst)
s = S.AcronymSession(ws, lst, None); s.restore()
lib = DVL._library(ws); N2 = DN.names(lib)[ds[1]["id"]]
DO.set_volume(lib, lib.doc(ds[1]["id"]), "Volume II Management"); DN.follow(ws, s, lib, lst); s.save_now()     # D109: as Draft of... does
check("after Draft of... no file has the name before", not left(tmp, N2), left(tmp, N2))
check("a name that already has answers keeps them, and takes the others", DR._join({"a": 1}, {"a": 2, "b": 3}) == {"a": 1, "b": 3})
put(OP.shared_path(lst), {"format": 99, "volumes": {"Volume II Management": {}}})
DR.shared(ws, lst, "Volume II Management", "Volume III Cost")
check("a file a newer version wrote is left as it is", list(got(OP.shared_path(lst))["volumes"]) == ["Volume II Management"])
check("an effort with no list path is carried too", DR.shared(ws, "", "a", "b") == 0)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
