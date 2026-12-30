"""D109: a draft's acronym work stays with it when another draft of its volume leaves Documents, takes another volume, comes
back, or is no longer a draft. Through Documents' own Delete, Restore, Draft of... and Type. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_test"
from types import SimpleNamespace as NS
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication.instance() or QApplication([])
import acrchecks as AK, acrflags as FL, acrsession as S, docversions as DV, docxw, draftnames as DN, draftof as DO, draftvols as DVL
import doctrash as T, effort as E, firstusefix as FX, onpurpose as OP, workspace as W
from skqt import docmanage as DM, draftofask as DOA, draftreader as DRR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


V = "Volume I Technical"
_N = [0]


def effort(n=2, vol=V, drafts=True):
    _N[0] += 1
    name = f"Kestrel {_N[0]}"
    tmp = tempfile.mkdtemp()
    ws = W.Workspace(os.path.join(tmp, name + "_data"), name)
    lib = DV.Library(ws.p("documents")).load(); ids = []
    for i in range(1, n + 1):
        p = os.path.join(tmp, f"Kestrel Draft {i}.docx")
        x = docxw.Doc(); x.heading("1 Plan", 1); x.para(f"The Kestrel unit flies {i}."); x.save(p)
        d, _ = lib.add(p, [{"x": f"k{i}"}], role="reference", category="ours", draft=True)
        if drafts:
            d["draft"], d["volume"] = True, vol
        ids.append(d["id"])
    lib.save()
    lst = os.path.join(tmp, name, "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(lst))
    L = E.EffortList(lst, name); L.add_or_update("SOW", Type="Acronym", Definition="Statement of Work"); L.save()
    DN.carry(ws, lst)
    s = S.AcronymSession(ws, lst, None); s.restore()
    ap = NS(session=s, worker=None, fill=lambda *a: None, refresh=lambda *a: None, load=lambda: None)
    host = QWidget()
    for k, v in dict(ws=ws, effort_path=lst, acronym_page=ap, review=None, changed=lambda *a: None, toast=lambda *a, **k: None,
                     refresh_undo=lambda: None, status=lambda *a: None).items():
        setattr(host, k, v)
    page = QWidget(); page.host = host; page.refresh = page.fill = page.fill_tree = lambda *a: None
    page.lib = DM._lib(host)
    return ws, host, page, ids


def work(ws, i, vol):
    """Draft i's own work, by its name now."""
    FX.answer(ws, vol, {"kind": "before", "term": f"T{i}", "where": "s"}, "fix")
    ws.set(OP.KEY, dict(ws.get(OP.KEY, {}) or {}, **{vol: [{"term": f"T{i}", "sentence": "s"}]}))
    AK.set_history(ws, vol, [{"at": f"2026-12-0{i} 10:00:00", "file": f"Kestrel Draft {i}.docx", "terms": {}}])
    FL._save(ws, dict(FL._load(ws), flags=FL._load(ws)["flags"] + [{"volume": vol, "term": f"T{i}"}]))


def mine(ws, vol):
    """What is kept by a name, as the numbers of the drafts it is from."""
    ans = {k.split("|")[1][1:] for k in FX.answers(ws, vol)}
    return {"answers": ans, "purpose": {c["term"][1:] for c in OP.choices(ws, vol)}, "checks": {h["file"][14] for h in AK.history(ws, vol)},
            "flags": {f["term"][1:] for f in FL._load(ws)["flags"] if f.get("volume") == vol}}


def names(ws):
    return {r["doc"]: r["volume"] for r in DVL.drafts(ws, None)}


def all_of(i):
    return dict.fromkeys(("answers", "purpose", "checks", "flags"), {str(i)})


def start(**k):
    ws, host, page, ids = effort(**k)
    for i, d in enumerate(ids, 1):
        work(ws, i, names(ws)[d])
    return ws, host, page, ids


# deleted, and put back
ws, host, page, (a, b) = start()
n0 = names(ws)
check("two drafts of one volume have a name each", n0[a] == V and n0[b] == f"{V} (Kestrel Draft 2)", n0)
eid = DM.delete(page, page.lib.doc(a), answer=True)
check("the first deleted, the second has the volume's name", names(ws) == {b: V}, names(ws))
check("... and all its work, and only its own", mine(ws, V) == all_of(2), mine(ws, V))
check("... nothing is left under its name before", not any(mine(ws, n0[b]).values()), mine(ws, n0[b]))
check("the Trash puts it back", DM.restore(page, eid) is not None and names(ws) == n0, names(ws))
check("... with all its own work", mine(ws, V) == all_of(1), mine(ws, V))
check("... and the second still has its own", mine(ws, n0[b]) == all_of(2), mine(ws, n0[b]))
check("... nothing is under another name", set(FX.answers(ws, V + DN.GONE)) == set(), ws.get(FX.KEY))

# put back after the volume has a third
ws, host, page, (a, b, c) = start(n=3)
DM.delete(page, page.lib.doc(a), answer=True); page.lib = DM._lib(host)
now = names(ws)
check("of three, the ones that stay each keep their own", mine(ws, now[b]) == all_of(2) and mine(ws, now[c]) == all_of(3) and now[b] == V, now)

# given another volume
ws, host, page, (a, b) = start()
got = DOA.change(page, page.lib.doc(a), answer="Volume II Management", run=False)
check("the first given another volume takes its work with it", got == "Volume II Management" and mine(ws, got) == all_of(1), (got, mine(ws, got)))
check("... and the second has the volume's name, with its own", names(ws)[b] == V and mine(ws, V) == all_of(2), mine(ws, V))
DOA.change(page, page.lib.doc(a), answer="Volume III Cost", run=False)
check("... and again", mine(ws, "Volume III Cost") == all_of(1) and mine(ws, V) == all_of(2))

# no longer a draft, and one again
ws, host, page, (a, b) = start()
DOA.names_follow(host, page.lib, lambda: DVL.set_draft(page.lib, page.lib.doc(a), False))
check("the first no longer a draft: the second has its own work", names(ws) == {b: V} and mine(ws, V) == all_of(2), mine(ws, V))
DOA.names_follow(host, page.lib, lambda: DVL.set_draft(page.lib, page.lib.doc(a), True))
check("... a draft again, both have their own", mine(ws, names(ws)[a]) == all_of(1) and mine(ws, names(ws)[b]) == all_of(2), names(ws))

# made a newer version of the other
ws, host, page, (a, b) = start(vol="")
DOA.change(page, page.lib.doc(b), answer=V, run=False)
DOA.change(page, page.lib.doc(a), answer=V, taken=DOA.AS_VERSION, run=False)
check("one made a newer version of the other: their work is one", names(ws) == {b: V} and mine(ws, V) == dict.fromkeys(all_of(1), {"1", "2"}), (names(ws), mine(ws, V)))

ws, host, page, (a, b) = effort(drafts=False)
DOA.tick(page, page.lib.doc(b), answer=V); work(ws, 2, V)
DOA.tick(page, page.lib.doc(a), answer=V, taken=DOA.AS_VERSION)
check("a document ticked Draft and made its newer version leaves the work where it is", names(ws) == {b: V} and mine(ws, V) == all_of(2), (names(ws), mine(ws, V)))

# only draft replaced: the next draft of the volume goes on from its answers, as before
ws, host, page, (a,) = start(n=1)
DM.delete(page, page.lib.doc(a), answer=True); page.lib = DM._lib(host)
p = os.path.join(tempfile.mkdtemp(), "Kestrel Draft 9.docx"); x = docxw.Doc(); x.para("New."); x.save(p)
d, _ = page.lib.add(p, [{"x": "9"}], role="reference", category="ours", draft=True); d["volume"] = V
DOA.names_follow(host, page.lib, lambda: DVL.set_draft(page.lib, d, True))
check("a volume's only draft replaced: the new one goes on from the volume's answers", mine(ws, V)["answers"] == {"1"}, mine(ws, V))

# done elsewhere (no window told us): the next look at Documents, or the next opening, puts it right
for how in ("look", "opening"):
    ws, host, page, (a, b) = start()
    lib = DM._lib(host); lib.doc(a).pop("draft"); lib.save()
    if how == "look":
        DRR.Reader(host).look()
    else:
        DN.carry(ws, host.effort_path)
    check(f"a change made without asking is put right at the next {how}", mine(ws, V) == all_of(2), mine(ws, V))
was = dict(ws.settings())
check("nothing changed: nothing is written", DN.follow(ws, None, DVL._library(ws)) == {} and ws.settings() == was)
ws, host, page, (a, b) = start()
k = ws.get(DN.KEPT); ws.set(DN.KEPT, {a: k[b], b: k[a]})
DN.follow(ws, None, DVL._library(ws))
check("two that change names with each other", mine(ws, V) == all_of(2) and mine(ws, k[b]) == all_of(1), mine(ws, V))

ws, host, page, (a, b, c) = effort(n=3)
k = names(ws)
for first in (k[a], k[b]):                               # a volume whose name is the one used to step aside
    lib = DM._lib(host); DO.set_volume(lib, lib.doc(c), first + " \u2026"); DN.follow(ws, None, DVL._library(ws))
    k = names(ws)
    for key in (FX.KEY, OP.KEY):
        ws.set(key, {})
    FL._save(ws, dict(FL._load(ws), flags=[]))
    ws.set(DN.KEPT, dict(k, **{a: k[b], b: k[a]}))
    work(ws, 2, k[a]); work(ws, 1, k[b]); work(ws, 3, k[c])
    DN.follow(ws, None, DVL._library(ws))
    check("... and a third draft named like the step between keeps its own", [mine(ws, k[d]) for d in (a, b, c)] == [all_of(1), all_of(2), all_of(3)], [mine(ws, k[d]) for d in (a, b, c)])

# moving the names fails (a full disk): Delete and Restore still do the rest, and the next look puts the names right
import acrdocpart as P, draftrename as DR
ws, host, page, (a, b) = start()
res = {f"T{i}": {"category": "Acronym", "count": 1, "from_drafts": [names(ws)[d]], "draft_uses": {names(ws)[d]: 1}, "locations": []}
       for i, d in enumerate((a, b), 1)}
host.acronym_page.session.results.update(res)
filled, real = [], DR.rename
host.acronym_page.fill = lambda *x: filled.append(1)


def full(*_a, **_k):
    raise OSError("No space left")


DR.rename = full
eid = DM.delete(page, page.lib.doc(a), answer=True, moved="Kestrel Two")
check("the names can't be moved: Delete still fills Acronyms and says in the Trash where it went",
      filled == [1] and any(e.get("moved_to") == "Kestrel Two" or (e.get("payload") or {}).get("moved_to") == "Kestrel Two" for e in T.entries(ws)), (filled, T.entries(ws)))
DR.rename = real; DRR.Reader(host).look()
DR.rename = full
DM.restore(page, eid)
DR.rename = real
R = host.acronym_page.session.results
check("... Restore still brings its finds back", len(filled) == 2 and "T1" in R, (filled, sorted(R)))
DRR.Reader(host).look()
check("... and the next look gives each draft its own", mine(ws, V) == all_of(1) and mine(ws, names(ws)[b]) == all_of(2)
      and R["T1"]["from_drafts"] == [V] and R["T2"]["from_drafts"] == [names(ws)[b]], (mine(ws, V), R.get("T1"), R.get("T2")))

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
