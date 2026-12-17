"""UO-B (open item 177; claude/stationkeeper-acronyms-direction.md, "Acronyms used only once", design 5 to 8). His answer
UO1, 2026-12-16 10:51 MT: "Kept, marked Written out": a term written out where it was used once stays on the effort
list marked Written out, is left out of the export and the volume's table check, and the next draft does not ask again.

effort: a third status, Written out (format 5). writtenout: mark / unmark / settle and the words in Used in volumes
("Written out in Volume II"). The status is Written out only once no volume uses the term as an acronym. Put back in
the list (status In the list) takes the marks off. The volume's Acronyms table check says to take it out of the table.
First use (Excel) says Used once: written out, acronym kept, or waiting. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import effort as E, writtenout as WO, draftoffer as DO, firstuseexport as FE, formats as FM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


def fresh():
    L = E.EffortList(os.path.join(tmp, f"Kestrel_{len(checks)}.xlsx"), "Kestrel")
    for t, d, vols in (("KPO", "Kestrel Program Office", "Volume II"), ("KGS", "Kestrel Ground Station", "Volume I; Volume II"),
                       ("QRV", "Quick Response Vehicle", "Volume I")):
        L.add_or_update(t, Definition=d, Type="Acronym", Status=E.IN)
        L.rows[t]["Used in volumes"] = vols
    return L


# 1. the status itself
check("Written out is a status, after In the list and Not a term", E.STATUSES == [E.IN, E.NOT, E.WRITTEN] and E.WRITTEN == "Written out")
check("the effort list's format is 5, as formats.py says", E.FORMAT == 5 == FM.number("effort acronym list"), (E.FORMAT, FM.number("effort acronym list")))
check("a typed 'written out' reads as Written out", E._norm_status("written out") == E.WRITTEN)
L = fresh()
L.set_status(["QRV"], E.WRITTEN); L.save()
L2 = E.EffortList(L.path, "Kestrel").load()
check("saved and read again, Written out stays", L2.rows["QRV"]["Status"] == E.WRITTEN, L2.rows["QRV"])
check("a Written out term is not ready (not on Lists to Submit, the database or the checks)", not E.ready(L2.rows["QRV"]))

# 2. mark: the only volume that used it
L = fresh()
check("mark: KPO written out in Volume II, its only volume", WO.mark(L, "KPO", "Volume II") is True)
check("... its status is Written out", L.rows["KPO"]["Status"] == E.WRITTEN, L.rows["KPO"])
check("... Used in volumes names where it was written out", L.rows["KPO"]["Used in volumes"] == "Written out in Volume II", L.rows["KPO"])
check("... the history says so", any("Written out in Volume II" in h[3] for h in L.history if h[2] == "KPO"), L.history)

# 3. mark: another volume still uses it
WO.mark(L, "KGS", "Volume II")
check("mark: KGS written out in Volume II but used in Volume I: stays In the list", L.rows["KGS"]["Status"] == E.IN, L.rows["KGS"])
check("... Used in volumes: Volume I; Written out in Volume II", L.rows["KGS"]["Used in volumes"] == "Volume I; Written out in Volume II", L.rows["KGS"])
WO.mark(L, "KGS", "Volume I")
check("... and written out in Volume I too: now Written out", L.rows["KGS"]["Status"] == E.WRITTEN
      and L.rows["KGS"]["Used in volumes"] == "Written out in Volume II; Written out in Volume I", L.rows["KGS"])
check("written_in: the volumes it was written out in", WO.written_in(L.rows["KGS"]) == ["Volume II", "Volume I"])

# 4. unmark (Keep the acronym, or Undo)
WO.unmark(L, "KPO", "Volume II")
check("unmark: KPO is In the list again, used in Volume II", L.rows["KPO"]["Status"] == E.IN and L.rows["KPO"]["Used in volumes"] == "Volume II", L.rows["KPO"])

# 5. Put back in the list takes every mark off
L.set_status(["KGS"], E.IN)
check("Put back in the list: In the list, the Written out marks gone, the volumes back",
      L.rows["KGS"]["Status"] == E.IN and L.rows["KGS"]["Used in volumes"] == "Volume II; Volume I", L.rows["KGS"])

# 6. the drafts read again keep the mark
L = fresh()
WO.mark(L, "KPO", "Volume II")


class WS(dict):
    def set(self, k, v):
        self[k] = v


import acrfound as AF
ws = WS({AF.TEXT_KEY: {"KGS": {"Volume II": 2}}, AF.FIG_KEY: {}})
DO.sync_volumes(L, ws, ["Volume II"])
check("a read of Volume II that no longer uses KPO keeps Written out in Volume II", L.rows["KPO"]["Used in volumes"] == "Written out in Volume II"
      and L.rows["KPO"]["Status"] == E.WRITTEN, L.rows["KPO"])

# 7. settle: the acronym comes back in the volume
once_fix = {"term": "KPO", "kind": "once", "answered": "fix"}
check("settle: the next draft's only use is the same Used once answered Write it out: stays Written out",
      WO.settle(L, "Volume II", {"use": {"KPO": 1}}, [once_fix]) == 0 and L.rows["KPO"]["Status"] == E.WRITTEN)
check("settle: the acronym used again in Volume II: In the list again, the mark gone",
      WO.settle(L, "Volume II", {"use": {"KPO": 3}}, []) == 1 and L.rows["KPO"]["Status"] == E.IN
      and L.rows["KPO"]["Used in volumes"] == "", L.rows["KPO"])
WO.mark(L, "KPO", "Volume II")
check("settle: used only in a figure there: In the list again", WO.settle(L, "Volume II", {"use": {}, "figures": {"use": {"KPO": 1}}}, []) == 1
      and L.rows["KPO"]["Status"] == E.IN, L.rows["KPO"])

# 8. the table check words
L = fresh(); WO.mark(L, "KPO", "Volume II")
got = WO.table_words(L, "Volume II", "KPO")
check("the volume's Acronyms table check: written out in the text, take it out of the table",
      got == "written out in Volume II's text: take it out of its Acronyms table", got)
check("... and nothing for a term not written out there", WO.table_words(L, "Volume I", "QRV") == "")

# 9. First use (Excel): Used once with its answer
check("First use (Excel): Used once answered Write it out reads Used once: written out", FE.once_status("fix") == "Used once: written out")
check("... Keep the acronym: Used once: acronym kept", FE.once_status("leave") == "Used once: acronym kept")
check("... Fixed in Word: Used once: written out", FE.once_status("fixed") == "Used once: written out")
check("... not answered: Used once: waiting", FE.once_status("") == "Used once: waiting")

# 10. answers given in Word's First Use window (first_use_word.json, taken in by First use) mark the list too
class _S:
    def __init__(self, L):
        self.effort, self.saved = L, 0
    def _save_effort_list(self):
        self.saved += 1
    def apply_effort(self):
        pass
    def save(self):
        pass


L = fresh(); S = _S(L)
fs = [{"kind": "once", "term": "KPO", "where": "the KPO team"}, {"kind": "once", "term": "QRV", "where": "one QRV"},
      {"kind": "before", "term": "KGS", "where": "KGS first"}]
key = lambda f: f["term"]
n = WO.from_answers(S, "Volume II", fs, {"KPO": "fixed", "QRV": "leave", "KGS": "fix"}, key)
check("Word's Write it out here (Fixed in Word) marks the term Written out; Keep and other kinds change nothing",
      n == 1 and L.rows["KPO"]["Status"] == E.WRITTEN and L.rows["QRV"]["Status"] == E.IN
      and L.rows["KGS"]["Used in volumes"] == "Volume I; Volume II", (n, L.rows))
check("... taken in again: nothing more changes", WO.from_answers(S, "Volume II", fs, {"KPO": "fixed"}, key) == 0)
check("... Keep the acronym in Word later takes the mark off", WO.from_answers(S, "Volume II", fs, {"KPO": "leave"}, key) == 1
      and L.rows["KPO"]["Status"] == E.IN, L.rows["KPO"])

# 11. the effort's acronym lists (Word and Excel, Acronyms > Lists export) leave a Written out term out
import types, acrrules as R
L = fresh(); WO.mark(L, "KPO", "Volume II")
fake = types.SimpleNamespace(effort=L, efforts={"Kestrel": {}}, results={})
got = [r["Term"] for r in R.AcronymRules._list_rows(fake)]
check("the exported acronym lists leave out KPO (Written out), keep KGS and QRV", got == ["KGS", "QRV"], got)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
