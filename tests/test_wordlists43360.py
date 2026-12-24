"""4.336.0 (GM-2; his card 2026-12-23 18:24 MT: "One page, one table"): the lists behind Words and Terms (wordlists.py),
no window. Each list reads as rows, takes an add, a change to one cell and a remove, says where it is kept, and Undo
takes back the last change made to any of them. Fictional content (Kestrel)."""
import csv, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
os.environ["AH_TEST"] = "1"
import openpyxl
import app_gui as A
import acrdb
import banned as BN
import customdict as CD
import exclusionlists as XL
import teamsheet as TSH
import wordlists as WL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def refused(fn, *a):
    """The words a change is refused with, or None when it went through."""
    try:
        fn(*a)
    except WL.WordsError as e:
        return str(e)
    return None


os.makedirs(A.CONFIG_DIR, exist_ok=True)
WL.PROBE[0] = False                                 # a ~$ file stands for Excel here, on Windows too
L = WL.lists(A.CONFIG_DIR)
H = WL.History()
by = {x.key: x for x in L}
check("the lists under their three headings, in order", [(x.group, x.title) for x in L] == [
    ("How We Write It", "Banned Phrases"), ("How We Write It", "Wall of Truth"), ("How We Write It", "Custom Dictionaries"),
    ("Acronyms", "Acronym Database"), ("Acronyms", "Exclusion Lists"), ("Acronyms", "Ordinary Words"),
    ("Reading Pictures", "Misread Text Fixes")], [(x.group, x.title) for x in L])


def vals(k):
    return [r.vals for r in by[k].rows()]


def row(k, first):
    return next(r for r in by[k].rows() if r.vals[0] == first)


# ---------------------------------------------------------------- banned phrases
b = by["banned"]
n0 = len(b.rows())
b.add(["Kestrel-class", "Avoid", "Kestrel type", "House style"])
check("banned: a phrase added is in the list the checks read", any(r["Phrase"] == "Kestrel-class" and r["Level"] == "Avoid" for r in BN.load()) and len(b.rows()) == n0 + 1)
got = b.change(row("banned", "Kestrel-class"), 1, "Banned")
check("banned: one cell changed, the changed row comes back", got.vals == ["Kestrel-class", "Banned", "Kestrel type", "House style"], got.vals)
check("banned: the same phrase twice is refused in plain words", refused(b.add, ["kestrel-CLASS", "Banned", "", ""]) == "kestrel-CLASS is already on this list.", refused(b.add, ["kestrel-CLASS", "Banned", "", ""]))
check("banned: a phrase cannot be emptied", "cannot be empty" in (refused(b.change, row("banned", "Kestrel-class"), 0, "  ") or ""))
b.remove([row("banned", "Kestrel-class")])
check("banned: removed", len(b.rows()) == n0)
check("banned: says the workbook it is kept in", "Global Standards.xlsx" in b.where() and "Phrases" in b.where(), b.where())

# ---------------------------------------------------------------- Global Wall of Truth
t = by["wall"]
check("wall: a switch, Terms or Facts", [p[1] for p in t.picks()] == ["Terms", "Facts"])
t.add(["PoP", "POP; pop", "Acronym", "period of performance"])
check("wall: a term is on the Global Wall", TSH.rows()[0]["right"] == "PoP" and TSH.rows()[0]["wrong"] == ["POP", "pop"] and TSH.rows()[0]["added"], TSH.rows())
t.change(row("wall", "PoP"), 1, "POP")
check("wall: one cell changed, the rest kept", TSH.rows()[0]["wrong"] == ["POP"] and TSH.rows()[0]["note"] == "period of performance")
check("wall: the right form is never one of the wrong ones", "cannot also be" in (refused(t.change, row("wall", "PoP"), 1, "POP; PoP") or ""))
t.pick = "facts"
t.add(["Cleared staff", "Number", "412", "cleared, staff"])
check("wall: a fact, confirmed today", TSH.facts()[0]["value"] == "412" and TSH.facts()[0]["confirmed"], TSH.facts())
p = TSH.path(); wb = openpyxl.load_workbook(p); ws = wb["Facts"]
heads = [c.value for c in ws[1]]
ws.cell(row=2, column=heads.index("Confirmed") + 1, value="2025-01-01"); ws.cell(row=1, column=len(heads) + 1, value="Mine"); ws.cell(row=2, column=len(heads) + 1, value="kept")
wb.save(p)
t.change(row("wall", "Cleared staff"), t.names().index("Write it as"), "415")
ws = openpyxl.load_workbook(p)["Facts"]
check("wall: a fact changed is confirmed today", TSH.facts()[0]["value"] == "415" and TSH.facts()[0]["confirmed"] != "2025-01-01", TSH.facts())
check("wall: a column of the person's own is kept", ws.cell(row=2, column=len(heads) + 1).value == "kept")
check("wall: Confirmed is not typed in", t.cols[t.names().index("Confirmed")].kind == "fixed")
t.pick = "terms"
check("wall: Terms again", vals("wall") == [["PoP", "POP", "Acronym", "period of performance", "Words and Terms", TSH.rows()[0]["added"]]], vals("wall"))

# ---------------------------------------------------------------- dictionaries
d = by["dictionaries"]
check("dictionaries: none yet, no rows and no failure", d.picks() == [] and d.rows() == [])
check("dictionaries: a word with no dictionary is refused", "New Dictionary" in (refused(d.add, ["Talon"]) or ""), refused(d.add, ["Talon"]))
did = d.new("Kestrel Custom")
check("dictionaries: a new one is picked", d.picks() == [(did, "Kestrel Custom")] and d.pick == did)
d.add(["CDRL, Talon  Kestrel-Lander;HERON"])
check("dictionaries: several words typed at once", [v[0] for v in vals("dictionaries")] == ["CDRL", "HERON", "Kestrel-Lander", "Talon"], vals("dictionaries"))
d.change(row("dictionaries", "HERON"), 0, "HERON-1")
d.remove([row("dictionaries", "Talon"), row("dictionaries", "CDRL")])
check("dictionaries: changed and removed", CD.Store(A.CONFIG_DIR).get(did)["words"] == ["HERON-1", "Kestrel-Lander"])
check("dictionaries: no spaces inside a word", "no spaces" in (refused(d.change, row("dictionaries", "HERON-1"), 0, "HERON 1") or ""))

# ---------------------------------------------------------------- acronym database
a = by["database"]
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Term", "Definition", "Category", "Action", "Mine"])
    w.writerow(["LEOPs", "Launch and Early Orbit Operations", "Acronym", "Include", "kept"]); w.writerow(["KGS", "Kestrel ground Station", "Acronym", "Include", ""])
check("database: Term, Type, Meaning, Other forms, Action", a.names() == ["Term", "Type", "Meaning", "Other forms", "Action"] and vals("database")[0][0] == "KGS", vals("database"))
a.change(row("database", "KGS"), 2, "Kestrel Ground Segment")
check("database: a corrected meaning remembers its old wording", next(r for r in A.read_db_rows() if r[0] == "KGS")[4].get(acrdb.FROM_COL) == "Kestrel ground Station")
a.change(row("database", "LEOPs"), 0, "LEOps")
r = next(r for r in A.read_db_rows() if r[0] == "LEOps")
check("database: a corrected term remembers its old letters, and his own column is kept", r[4].get(acrdb.TERM_FROM_COL) == "LEOPs" and r[4].get("Mine") == "kept", r)
a.add(["KTV", "Acronym", "Kestrel Test Vehicle", "KTVs", "Include"])
check("database: added, with its other form", next(r for r in A.read_db_rows() if r[0] == "KTV")[4].get("Alt forms") == "KTVs")
check("database: the same term and meaning is refused", "already" in (refused(a.add, ["KTV", "Acronym", "kestrel test vehicle", "", "Include"]) or ""))
a.add(["KTV", "Acronym", "Kestrel Telemetry Van", "", "Include"])
check("database: the same term with another meaning is its own row", len([v for v in vals("database") if v[0] == "KTV"]) == 2)
a.change(row("database", "KGS"), 4, "Omit")
check("database: put on the omit list", next(r for r in A.read_db_rows() if r[0] == "KGS")[3] == "Omit")
a.remove([row("database", "KGS")])
check("database: removed", "KGS" not in [v[0] for v in vals("database")])

# ---------------------------------------------------------------- exclusion lists
x = by["exclusion"]
x.add(["NASA", "", "Always", "", "Everyone knows it"])
x.add(["IL", "", "Only as this meaning", "Illinois", ""])
check("exclusion: both kinds in one table", [(v[0], v[2]) for v in vals("exclusion")] == [("IL", "Only as this meaning"), ("NASA", "Always")], vals("exclusion"))
check("exclusion: each on its own tab of the workbook", [r["term"] for r in XL.read()[XL.ACRONYMS]] == ["NASA"] and [r["term"] for r in XL.read()[XL.ONLY]] == ["IL"])
check("exclusion: only as a meaning needs the meaning", "Meaning" in (refused(x.change, row("exclusion", "NASA"), 2, "Only as this meaning") or ""))
x.change(row("exclusion", "IL"), 2, "Always")
check("exclusion: a row moves between the two", XL.read()[XL.ONLY] == [] and {r["term"] for r in XL.read()[XL.ACRONYMS]} == {"NASA", "IL"})
check("exclusion: a term it already leaves out is refused", "already" in (refused(x.add, ["NASA.", "", "Always", "", ""]) or ""))
x.change(row("exclusion", "NASA"), 1, "N.A.S.A.")
check("exclusion: other forms", XL.read()[XL.ACRONYMS] and "N.A.S.A." in XL.acronym_writings())
x.remove([row("exclusion", "NASA"), row("exclusion", "IL")])
check("exclusion: removed, so they come back to decide", not XL.acronym_writings())

# ---------------------------------------------------------------- ordinary words, misread text
o = by["ordinary"]
o.add(["WILL", "", "", ""])
check("ordinary: added to Ordinary Words.xlsx", "WILL" in XL.word_keys() and "Ordinary Words.xlsx" in o.where())
check("ordinary: any capitals are the same word", "already" in (refused(o.add, ["will", "", "", ""]) or ""))
o.change(row("ordinary", "WILL"), o.names().index("Note"), "A verb")
check("ordinary: a note", XL.read()[XL.TERMINOLOGY][0]["note"] == "A verb")
f = by["ocrfix"]
f.add(["KSF", "KSE", ""])
f.change(row("ocrfix", "KSF"), 1, "KSC")
check("misread: added and changed", A.read_ocr_fix_rows() == [["KSF", "KSC", ""]])
check("misread: a fix to itself is refused", "the same" in (refused(f.change, row("ocrfix", "KSF"), 1, "KSF") or ""))

# ---------------------------------------------------------------- undo, for every list
check("nothing to undo at first", not H.last() and "Nothing" in (refused(H.undo) or ""))
for lst, new in ((b, ["Zed phrase", "Banned", "", ""]), (t, ["Kestrel One", "Kestrel 1", "Name", ""]), (d, ["Zed"]), (a, ["ZED", "Acronym", "Zed", "", "Include"]),
                 (x, ["ZED", "", "Always", "", ""]), (o, ["ZED", "", "", ""]), (f, ["ZED", "ZEB", ""])):
    before = [r.vals for r in lst.rows()]
    H.run(lst, "Added", lambda lst=lst, new=new: lst.add(new))
    did_add = len(lst.rows()) == len(before) + 1
    H.run(lst, "Removed", lambda lst=lst: lst.remove([r for r in lst.rows() if r.vals[0] == new[0]]))
    gone = [r.vals for r in lst.rows()] == before
    back = H.undo()
    again = any(r.vals[0] == new[0] for r in lst.rows())
    H.undo()
    check(f"undo: {lst.title}", did_add and gone and back[0] is lst and again and [r.vals for r in lst.rows()] == before, (did_add, gone, again))
H.run(a, "Added ZED", lambda: a.add(["ZED", "Acronym", "Zed", "", "Include"]))
H.run(o, "Added ZED", lambda: o.add(["ZED", "", "", ""]))
check("undo takes back the last change, whichever list it was in", H.undo()[0] is o and H.last()[0] is a)
A.db_add("KQZ", "Acronym", "Kestrel Quartz Zone")
said = refused(H.undo)
check("undo is refused when the list changed since, and that change is kept", said and "changed" in said and any(r[0] == "KQZ" for r in A.read_db_rows()), said)
check("... and what cannot be undone is not offered again", H.last() is None)
n = len(b.rows())
refused(lambda: H.run(b, "Added", lambda: b.add(["", "", "", ""])))
check("a change that was refused is nothing to undo", H.last() is None and len(b.rows()) == n)

# ---------------------------------------------------------------- held by Excel, changed by someone else
r = row("ordinary", "WILL")
own = os.path.join(os.path.dirname(XL.path(tab=XL.TERMINOLOGY)), "~$Ordinary Words.xlsx")
check("not held", o.held() == "")
open(own, "w").close()
check("held by Excel: says which workbook", "Ordinary Words.xlsx is open in Excel" in o.held() and x.held() == "", o.held())
check("... and nothing is written", "open in Excel" in (refused(o.add, ["OF", "", "", ""]) or ""))
os.remove(own)
wb = openpyxl.load_workbook(XL.path(tab=XL.TERMINOLOGY)); wb[XL.ORDINARY].cell(row=2, column=4, value="someone else"); wb.save(XL.path(tab=XL.TERMINOLOGY))
check("a row changed by someone else is not written over", "changed" in (refused(o.change, r, 2, "mine") or "") and vals("ordinary")[0][2] == "someone else", vals("ordinary"))
with open(XL.path(tab=XL.TERMINOLOGY), "wb") as fh:
    fh.write(b"not a workbook")
os.utime(XL.path(tab=XL.TERMINOLOGY), (time.time() + 5,) * 2)
check("a workbook that cannot be read is said, never written over", "could not be read" in (refused(o.add, ["OF", "", "", ""]) or "") and open(XL.path(tab=XL.TERMINOLOGY), "rb").read() == b"not a workbook")

# ---------------------------------------------------------------- a large database stays quick
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f_:
    w = csv.writer(f_); w.writerow(["Term", "Definition", "Category", "Action"])
    for i in range(12000):
        w.writerow([f"K{i:05d}", f"Kestrel item {i}", "Acronym", "Include"])
s = time.time(); rows = a.rows(); a.change(rows[6000], 2, "Kestrel changed"); took = time.time() - s
check("12,000 terms: read and one change in under 2 seconds", took < 2 and len(rows) == 12000, took)
# ---------------------------------------------------------------- what a cell may hold (the review of 4.336.0)
b.add(["Kestrel-grade", "Avoid", "", ""])
said = refused(b.change, row("banned", "Kestrel-grade"), 1, "Sometimes")
check("a choice column takes only its choices, and says them", said == "Level is one of these: Banned, Avoid." and row("banned", "Kestrel-grade").vals[1] == "Avoid", said)
check("... typed in other capitals it is still that choice", b.change(row("banned", "Kestrel-grade"), 1, "banned").vals[1] == "Banned")
said = refused(b.add, ["Kestrel-ready", "Sometimes", "", ""])
check("... for a new row too, and nothing is written", said == "Level is one of these: Banned, Avoid." and "Kestrel-ready" not in [v[0] for v in vals("banned")], said)
d = by["dictionaries"]
d.new("Kestrel cells"); d.add(["Kestrel"])
NOT = "A dictionary word needs a letter or a number in it."
check("a dictionary word of punctuation only is refused, and says why", [refused(d.add, [x]) for x in (",;", "---", "...")] == [NOT] * 3, [refused(d.add, [x]) for x in (",;", "---", "...")])
check("... on a change too", refused(d.change, row("dictionaries", "Kestrel"), 0, "--") == NOT, refused(d.change, row("dictionaries", "Kestrel"), 0, "--"))
long_ = "K" * (CD.MAX_WORD + 1); said = f"A dictionary word is at most {CD.MAX_WORD} letters."
check("a word that is too long says so, added or changed", refused(d.add, [long_]) == said and refused(d.change, row("dictionaries", "Kestrel"), 0, long_) == said,
      refused(d.change, row("dictionaries", "Kestrel"), 0, long_))
check("a space inside a changed word says so", refused(d.change, row("dictionaries", "Kestrel"), 0, "Kestrel One") == "A dictionary word has no spaces in it.")
check("nothing refused was written", vals("dictionaries") == [["Kestrel"]], vals("dictionaries"))
# ---------------------------------------------------------------- the review after 4.336.0
import master_db as MD
f1 = os.path.join(tempfile.mkdtemp(), "Kestrel terms.csv")
with open(f1, "w", encoding="utf-8", newline="") as f_:
    w = csv.writer(f_); w.writerow(["Term", "Definition"]); w.writerow(["KZZQ", "Kestrel zone"])
was = MD.master_info()
H.run(a, "Database loaded", lambda: MD.load_master(f1))
check("Load a Database is on the list and noted as loaded", "KZZQ" in [v[0] for v in vals("database")] and MD.master_info() != was, MD.master_info())
H.undo()
check("Undo takes back the rows and the note of what was loaded", "KZZQ" not in [v[0] for v in vals("database")] and MD.master_info() == was, MD.master_info())
o = by["ordinary"]
os.remove(o.path()); o.forget()                     # left unreadable by a check above
word = o.add(["Kestrelwise", "", ""]).vals[0]
real, o._cache = openpyxl.load_workbook, {}
o.forget()


def once(*x, **k):
    openpyxl.load_workbook = real                   # the first reading fails, the next one works
    raise OSError("half written")


openpyxl.load_workbook = once
before = open(o.path(), "rb").read()
said = refused(o.add, [word, "", ""])
openpyxl.load_workbook = real
check("a workbook that cannot be read just now takes no change, so nothing is on the list twice", said and "could not be read" in said and open(o.path(), "rb").read() == before, said)
o.forget()
check("... and the same row is refused once it can be read", "already on this list" in (refused(o.add, [word, "", ""]) or ""))
n = sum(checks)
print(f"WORDLISTS 43360 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
