"""4.375.0 (error E38, PC night of 2026-12-29): several drafts of one volume are told apart by their files, not by one more
"(Documents)" each. Drafts and the kept readings give a draft the same name, and what was kept by the old names (checks,
flags, finds) is found under the new ones, once. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_test"
import acrchecks as AK, acrflags as FL, acrreadings as AR, docversions as DV, docxw, draftnames as DN, draftof as DO, draftvols as DVL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
ws = W.Workspace(os.path.join(tmp, "Kestrel_data"), "Kestrel")
lib = DV.Library(ws.p("documents")).load()


def add(stem, volume, sub="in", ext=".docx"):
    d = os.path.join(tmp, sub); os.makedirs(d, exist_ok=True); p = os.path.join(d, stem + ext)
    if ext == ".docx":
        x = docxw.Doc(); x.heading("1 " + stem, 1); x.para(f"The Kestrel unit flies. {stem} {sub}"); x.save(p)
    else:
        from pptx import Presentation
        q = Presentation(); q.core_properties.title = stem; q.save(p)
    doc, _ = lib.add(p, [{"x": stem + sub}], role="reference", category="ours", draft=True)
    doc["draft"] = True
    if volume:
        doc["volume"] = volume
    lib.save()
    return doc


ds = [add(f"Kestrel Draft {i}", DO.WHOLE) for i in range(1, 6)]
got = [r["volume"] for r in DVL.drafts(ws, None)]
W0 = DO.WHOLE_WORDS
check("each further whole-response draft is named by its file", got == [W0] + [f"{W0} (Kestrel Draft {i})" for i in range(2, 6)], got)
check("no name has (Documents)", not any("(Documents)" in n for n in got), got)
docs = AR._docs(ws)
check("the kept readings name each draft as Drafts does", {n: d["id"] for n, d in docs.items()} == {r["volume"]: r["doc"] for r in DVL.drafts(ws, None)}, list(docs))

a, b = add("Kestrel Plan", "", "one"), add("Kestrel Plan", "", "two")
got = {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}
check("two drafts with a file of one name and no volume are told apart by a number", got[a["id"]] == "Kestrel Plan" and got[b["id"]] == "Kestrel Plan 2", got)
e = add("Kestrel Plan 2", "")
got = {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}
check("... and a draft whose own file has that name keeps it", got[e["id"]] == "Kestrel Plan 2" and got[b["id"]] == "Kestrel Plan 3", got)
check("a draft's name is the same wherever it is asked", all(DO.name_of(lib, lib.doc(i)) == n for i, n in got.items()), got)
c = add("Kestrel Orals", DO.WHOLE, ext=".pptx")
got = {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}
check("a deck beside a Word draft still says PowerPoint", got[c["id"]] == f"{W0} (PowerPoint)", got)
c2 = add("Kestrel Orals 2", DO.WHOLE, ext=".pptx")
got = {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}
check("a second deck is named by its file", got[c2["id"]] == f"{W0} (PowerPoint, Kestrel Orals 2)", got)
os.remove(lib.path_of(lib.latest(ds[1])))
now = {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}
check("a file missing from this PC does not rename the others", all(now[k] == got[k] for k in now), (got, now))

# an effort kept by the names before 4.375.0
ws2 = W.Workspace(os.path.join(tmp, "Osprey_data"), "Osprey")
lib = DV.Library(ws2.p("documents")).load()
es = [add(f"Osprey Draft {i}", DO.WHOLE, "old") for i in range(1, 4)]
olds = [W0, W0 + " (Documents)", W0 + " (Documents) (Documents)"]
for i, n in enumerate(olds, 1):
    AK.set_history(ws2, n, [{"at": f"2026-12-0{i} 10:00:00", "file": f"Osprey Draft {i}.docx", "doc": es[i - 1]["id"], "terms": {}}])
FL._save(ws2, dict(FL._load(ws2), flags=[{"volume": olds[2], "term": "KTV"}]))
ws2.save_session({"results": {"KTV": {"from_drafts": [olds[1], olds[2]], "locations": [f"{DVL.FROM}: {olds[2]}"],
                                      "text_defs": [{"definition": "Kestrel Test Vehicle", "where": f"{DVL.FROM}: {olds[1]} | section '1'"}]}}, "manual_items": {}})
import acrdraftlist as DL, acrfound as AF, acrsession as S, draftrename as DR, effort as E
ws2.set(AF.TEXT_KEY, {"SOW": {olds[0]: 3, olds[1]: 4, olds[2]: 4}, "KTV": {olds[2]: 1}}); ws2.set(AF.FIG_KEY, {"SOW": {olds[1]: ["Figure 1"]}})
LST = os.path.join(tmp, "Osprey_Effort_List.xlsx"); L = E.EffortList(LST, "Osprey")
L.add_or_update("SOW", Type="Acronym", Definition="Statement of Work", **{"Used in volumes": "; ".join(olds)})
L.add_or_update("KTV", Type="Acronym", Definition="Kestrel Test Vehicle", **{"Used in volumes": f"{olds[0]}; Written out in {olds[2]}"}); L.save()
moved = DN.carry(ws2)
new = [f"{W0} (Osprey Draft {i})" for i in (2, 3)]
check("the names that changed are carried over", moved == {olds[1]: new[0], olds[2]: new[1]}, moved)
check("... each draft's kept checks are under its new name", [[c["file"] for c in AK.history(ws2, n)] for n in [W0] + new] == [[f"Osprey Draft {i}.docx"] for i in (1, 2, 3)]
      and not AK.history(ws2, olds[1]) and not AK.history(ws2, olds[2]))
check("... and its flags and finds", FL._load(ws2)["flags"][0]["volume"] == new[1])
k = W.Workspace(ws2.root).load_session()["results"]["KTV"]
check("... and the terms it sent to Decide", sorted(k["from_drafts"]) == new and k["locations"] == [f"{DVL.FROM}: {new[1]}"], k)
check("... with where each spells a term out", k["text_defs"][0]["where"] == f"{DVL.FROM}: {new[0]} | section '1'", k["text_defs"])
check("Found in names each draft by its new name", AF.label({"text": ws2.get(AF.TEXT_KEY)["SOW"], "figure": ws2.get(AF.FIG_KEY)["SOW"]})
      == f"Our text ({W0}: 3, {new[0]}: 4, {new[1]}: 4) \u00b7 Our figure ({new[0]}: Figure 1)" and ws2.get(AF.TEXT_KEY)["KTV"] == {new[1]: 1}, ws2.get(AF.TEXT_KEY))
s2 = S.AcronymSession(ws2, LST, None)
want = {"SOW": "; ".join([W0] + new), "KTV": f"{W0}; Written out in {new[1]}"}
check("the acronym list's Used in volumes does too, as the list opens", {t: s2.effort.rows[t]["Used in volumes"] for t in want} == want, s2.effort.rows)
check("... it is saved, once", {t: E.EffortList(LST, "Osprey").load().rows[t]["Used in volumes"] for t in want} == want and ws2.get(DR.LIST) == {})
AK.set_history(ws2, new[0], [{"at": "2026-12-05 10:00:00", "file": "Osprey Draft 2.docx", "doc": es[1]["id"], "terms": {}}])
check("a term a draft no longer has is shown for it by its new name", DL.check(ws2, s2.effort.rows)["red"]["SOW"] == [W0] + new, DL.check(ws2, s2.effort.rows)["red"])
AF.record(ws2, new[0], {"use": {"SOW": 9}})
check("a new check takes the place of the one before", ws2.get(AF.TEXT_KEY)["SOW"] == {W0: 3, new[0]: 9, new[1]: 4}, ws2.get(AF.TEXT_KEY))
DR.rename(ws2, s2, new[0], "Volume II Management")
check("Draft Of... with the list open renames it there at once", s2.effort.rows["SOW"]["Used in volumes"] == f"{W0}; Volume II Management; {new[1]}"
      and "Volume II Management" in ws2.get(AF.TEXT_KEY)["SOW"], s2.effort.rows["SOW"])
DR.rename(ws2, None, "Volume II Management", "A"); DR.rename(ws2, None, "A", "Volume III Cost")
check("... and two renames before the list opens are one", S.AcronymSession(ws2, LST, None).effort.rows["SOW"]["Used in volumes"] == f"{W0}; Volume III Cost; {new[1]}")
check("it is done once", DN.carry(ws2) == {} and ws2.get(DN.KEY) == DN.NOW)
check("an effort with nothing to carry says so", DN.carry(ws) == {} or ws.get(DN.KEY) == DN.NOW)
src = open(os.path.join(os.path.dirname(HERE), "skqt", "mainwin.py"), encoding="utf-8").read()
check("it runs as an effort opens, before its acronyms are read", "draftnames" in src)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
