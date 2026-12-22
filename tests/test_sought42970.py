"""FP-A (4.297.0), the rules with no window: a part he decides from a find is looked for in the text already read, at once
(his words 2026-12-22 15:21 MT: "if what I decided upon is found later in the document, I want those to be boxed as found.
Does this require a rescan"), on every later scan, and stays decided. Invented terms, fictional files."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docx
import app_gui as A
import effort as E
import workspace as W
import acrkeep as KP
import acrpages as AG
import acrsought as SO
from acrsession import AcronymSession
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
DOC = os.path.join(tmp, "Kestrel_Parts_SOW.docx")
d = docx.Document()
for h, t in (("1. SCOPE", "The JovMon rack and the LH MLG bracket are mounted first."),
             ("2. POWER", "Jov runs on its own supply. The MLG is checked, and two MLGs ship. JOV and Jovial are other words."),
             ("3. DELIVERY", "The QXH-MLV unit ships with the LH cable. MLV alone is spare.")):
    d.add_heading(h, 1); d.add_paragraph(t)
d.save(DOC)
root = os.path.join(tmp, "Kestrel"); os.makedirs(root)
LIST = os.path.join(root, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()


def session():
    s = AcronymSession(W.Workspace(os.path.join(root, "ws"), "Kestrel"), LIST, {}, {})
    s.restore()
    return s


def state(s, t):
    return AG.state_of(s.results.get(t) or {})


def where(s, t):
    return " ".join(x.split("section '", 1)[-1][:2] for x in (s.results.get(t) or {}).get("locations") or [])


s = session()
s.scan([DOC])
if "LH MLG" not in s.results:                             # one find on a picture (his photo); typed, the scan splits it
    s.results["LH MLG"] = dict(s.results["JovMon"], locations=list(s.results["JovMon"]["locations"]))
check("the scan finds JovMon, never Jov by itself", state(s, "JovMon") == "decide" and "Jov" not in s.results, sorted(s.results))

# ---- at once, no scan
back = SO.seek(s, "Jov", ["JovMon"])
check("Jov is found where it stands alone, and inside JovMon, with no scan", where(s, "Jov") == "1. 2.", where(s, "Jov"))
check("... whole word, capitals counting: not JOV, not Jovial", s.results["Jov"]["count"] == 2, s.results["Jov"]["count"])
check("... it is a find to decide", state(s, "Jov") == "decide")
back()
check("Undo: Jov is gone, nothing is kept", "Jov" not in s.results and not s.rules_extra.get(SO.KEY), s.rules_extra)

# ---- JovMon Not a term, Jov In the list: both hold after a scan and after a reopen
SO.seek(s, "Jov", ["JovMon"]); s.add(["Jov"], "Kestrel Join Of Vanes"); s.set_status(["JovMon"], "Not a term")
for how in ("now", "after Scan again", "after the app is reopened"):
    if how == "after Scan again":
        s.scan([DOC])
    elif how.startswith("after the app"):
        s.flush(); s.save_now(); s = session()
    check(f"Jov In the list and JovMon Not a term, {how}", (state(s, "Jov"), state(s, "JovMon")) == ("list", "not"),
          (state(s, "Jov"), state(s, "JovMon")))
    check(f"... Jov at both its places, {how}", where(s, "Jov") == "1. 2.", where(s, "Jov"))

# ---- the app reopened: no text in memory; it is read again, then boxed
SO.TEXTS.clear()
check("with no text in memory the file is named to read", SO.missing(s) == [DOC], SO.missing(s))
back = SO.seek(s, "MLV", ["QXH-MLV"])
check("... until then the part is where its find is", where(s, "MLV").startswith("3."), where(s, "MLV"))
SO.load(SO.missing(s)); n = SO.place_all(s)
check("... then everywhere it is written", SO.missing(s) == [] and s.results["MLV"]["count"] == 2, s.results["MLV"])
back()

# ---- the fault: a part kept before 4.297.0 (found only by its form) stays decided
s.rules_extra = {}
s.set_form("QXH-MLV", "MLV"); s.results["MLV"]["from_forms"] = True
s.add(["MLV"], "Kestrel Main Lift Valve")
check("MLV kept from QXH-MLV is In the list", state(s, "MLV") == "list")
s.scan([DOC])
check("... and stays In the list after Scan again", state(s, "MLV") == "list", s.results.get("MLV"))
s.save_now(); s = session()
check("... and after a reopen", state(s, "MLV") == "list", s.results.get("MLV"))

# ---- a find added as well holds its parts; not when it is only tied
import acrheld as H
H.use(s)
s.results["LH MLG"] = dict(s.results["JovMon"], excluded=False, effort=None, locations=list(s.results["JovMon"]["locations"]))
s.results["LH MLG"].pop("effort", None)
SO.seek(s, "MLG", ["LH MLG"]); s.add(["LH"], ""); s.set_form("LH MLG", "LH")
check("LH MLG tied to LH does not hold MLG out", "LH MLG" not in H.held_of(s) and s.results["MLG"]["count"] >= 3,
      (H.held_of(s), s.results["MLG"]))
s.clear_form("LH MLG"); s.add(["LH MLG"], ""); s.scan([DOC])
check("LH MLG on the list holds the MLG inside it: MLG counts where it stands alone", "LH MLG" in H.held_of(s)
      and where(s, "MLG") == "2.", (where(s, "MLG"), s.results["MLG"]["count"]))
SO.seek(s, "Jov", ["JovMon"])
check("a draft's JovMon reads as Jov, and MLG as itself", (KP.reads(s)("JovMon"), KP.reads(s)("MLG")) == ("Jov", ""),
      (KP.reads(s)("JovMon"), KP.reads(s)("MLG")))

# ---- what is drawn
R = {"JovMon": {"effort": "Not a term", "excluded": True, "split": ["Jov"]}, "Jov": {"effort": "In the list"},
     "LH MLG": {"form_of": "LH", "split": ["LH", "MLG"]}, "LH": {"effort": "In the list"}, "MLG": {"effort": "In the list"}}
text = "JovMon and LH MLG"
got = AG.resolve(AG.all_spans(text, list(R)), R)
check("Jov is boxed on its letters inside JovMon, LH and MLG inside LH MLG",
      sorted((x["term"], x["span"], x["in_find"]["term"]) for x in got)
      == [("Jov", (0, 3), "JovMon"), ("LH", (11, 13), "LH MLG"), ("MLG", (14, 17), "LH MLG")],
      [(x["term"], x["span"], (x.get("in_find") or {}).get("term")) for x in got])
R["LH MLG"] = {"effort": "In the list", "split": ["LH", "MLG"]}
check("LH MLG on the list takes the spot, as today", [x["term"] for x in AG.resolve(AG.all_spans("LH MLG", list(R)), R)] == ["LH MLG"])
check("a sought term is boxed only as written", AG.resolve(AG.all_spans("JOV", ["Jov"]), {"Jov": {"effort": "In the list", "sought": True}}) == [])

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
