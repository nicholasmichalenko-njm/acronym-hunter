"""4.229.0 (step DL1 of the acronyms direction; his cards DL-Q1 to DL-Q5, 2026-12-18 19:22 to 19:32 MT, and his words
19:21 MT: "it makes more sense for assigning something as a draft and having it compare against the existing effort
list"): each volume's newest draft is checked against that volume's part of the effort list, not against the draft
before. Found and in the list: plain. In the list, not found in this draft: red (No longer found). Found, not in the
list: green (Not in the list yet). Keep holds a red term plain until that volume's next draft; Take out takes the
volume off the term, and the term off the list when no volume holds it. Fictional terms only; standard library checks."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
import acrchecks as AK, acrdraftlist as DL, effort as E, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def snap(at, *terms, figs=()):
    s = AK.snapshot({"use": {t: 1 for t in terms}, "figures": {"use": {t: 1 for t in figs},
                                                               "where": {t: ["Figure 1-1"] for t in figs}}}, "draft.docx")
    s["at"] = at
    return s


TV, MV = "Technical Volume", "Management Volume"
ws = W.Workspace(os.path.join(tmp, "k"), "Kestrel")
L = E.EffortList(os.path.join(tmp, "k", "Kestrel_Effort_List.xlsx"), "Kestrel")
for t, m, vols in (("KGS", "Kestrel Ground Segment", TV), ("KGONE", "Kestrel Gone Relay", TV), ("KFIG", "Kestrel Figure", TV),
                   ("KMO", "Kestrel Mission Office", MV), ("KCUST", "Kestrel Customer Term", ""),
                   ("KBOTH", "Kestrel Both", f"{TV}; {MV}")):
    L.add_or_update(t, Type="Acronym", Definition=m, **{"Used in volumes": vols})
L.add_or_update("KNOT", Type="Acronym", Definition="")
L.set_status(["KNOT"], E.NOT)

# --- before any draft: nothing red or green ------------------------------------------------------------------------
got = DL.check(ws, L.rows)
check("before any draft is read, nothing is red or green", not got["green"] and not got["red"] and not got["drafts"], got)

# --- a draft of the Technical Volume ------------------------------------------------------------------------------
AK.add(ws, TV, snap("2026-12-01T10:00:00", "KGS", "KNEW", "KNOT", "KBOTH", figs=("KFIG",)))
got = DL.check(ws, L.rows)
check("the draft checked is named, one per volume read", [v for v, _r in got["drafts"]] == [TV], got["drafts"])
check("found, not in the list: green (Not in the list yet)", got["green"] == {"KNEW": [TV]}, got["green"])
check("a term decided Not a term never turns green", "KNOT" not in got["green"], got["green"])
check("in the volume's list, not found in this draft: red", "KGONE" in got["red"] and got["red"]["KGONE"] == [TV], got["red"])
check("found only in a figure counts as found", "KFIG" not in got["red"], got["red"])
check("a term listed only for another volume never goes red here", "KMO" not in got["red"], got["red"])
check("a term listed for no volume goes red when the draft does not use it", got["red"].get("KCUST") == [TV], got["red"])
check("a term found in the draft is not red", "KGS" not in got["red"] and "KBOTH" not in got["red"], got["red"])
check("the count is green plus red", DL.count(got) == 1 + 2, DL.count(got))

# --- a term left out (excluded) never turns green ---------------------------------------------------------------
got2 = DL.check(ws, L.rows, skip={"KNEW"})
check("an excluded term never turns green", not got2["green"], got2["green"])

# --- Meaning differs: the draft's spelled-out form against the list ---------------------------------------------
s3 = snap("2026-12-01T10:00:00", "KGS")
s3["terms"]["KGS"]["spelled_as"] = ["Kestrel Ground Station"]
AK.add(ws, TV, s3)
got = DL.check(ws, L.rows, listed={t: r["Definition"] for t, r in L.rows.items()})
check("a meaning that differs from the list is marked, with the draft's words",
      "KGS" in got["differs"] and "Kestrel Ground Station" in got["differs"]["KGS"], got["differs"])

# --- Keep: plain until that volume's next draft ------------------------------------------------------------------
AK.add(ws, TV, snap("2026-12-02T10:00:00", "KGS", "KBOTH"))
got = DL.check(ws, L.rows)
check("red before Keep", "KGONE" in got["red"], got["red"])
DL.keep(ws, TV, "KGONE")
got = DL.check(ws, L.rows)
check("Keep turns a red term plain", "KGONE" not in got["red"], got["red"])
DL.keep(ws, TV, "KGONE", on=False)
check("Keep taken back (Undo): red again", "KGONE" in DL.check(ws, L.rows)["red"])
DL.keep(ws, TV, "KGONE")
AK.add(ws, TV, snap("2026-12-03T10:00:00", "KGS", "KBOTH"))
check("the volume's next draft clears Keep: red again", "KGONE" in DL.check(ws, L.rows)["red"], DL.check(ws, L.rows)["red"])

# --- one volume at a time, or all ---------------------------------------------------------------------------------
AK.add(ws, MV, snap("2026-12-03T11:00:00", "KBOTH"))
got = DL.check(ws, L.rows)
check("All volumes: each volume's draft against its own part; a no-volume term red in both",
      sorted(got["red"].get("KCUST", [])) == sorted([TV, MV]) and got["red"].get("KMO") == [MV], got["red"])
one = DL.check(ws, L.rows, only=[MV])
check("one volume picked: only its draft", "KGONE" not in one["red"] and "KMO" in one["red"] and [v for v, _r in one["drafts"]] == [MV], one)

# --- Take out of this volume's list -------------------------------------------------------------------------------
check("Take out of one volume of two: the term stays, with the other volume",
      DL.take_out(L, "KBOTH", [MV]) is False and L.rows["KBOTH"]["Used in volumes"] == TV, L.rows["KBOTH"])
check("Take out of its only volume: the term has no volume left (it leaves the list)", DL.take_out(L, "KGONE", [TV]) is True)
check("Put back (Undo): the volumes come back", DL.put_volumes(L, "KBOTH", [MV]) and MV in L.rows["KBOTH"]["Used in volumes"],
      L.rows["KBOTH"])
check("Take out of a term with no volume: it leaves the list", DL.take_out(L, "KCUST", [TV]) is True)

# --- reading a draft adds its volume to a term, never takes it away ------------------------------------------------
import draftoffer as DO
L.add_or_update("KKEEP", Type="Acronym", Definition="Kestrel Keep", **{"Used in volumes": TV})
DO.sync_volumes(L, ws, [TV])
check("a draft that no longer uses a term does not take its volume away (the list is the memory)",
      L.rows["KKEEP"]["Used in volumes"] == TV, L.rows["KKEEP"])

print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
