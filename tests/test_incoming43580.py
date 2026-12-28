"""4.358.0 (ID-1, ID-2): the check of a draft that was just added, what is kept about it, the working copy no tool takes for
a draft, and the copy made the next draft (incoming.py). Fictional (Kestrel)."""
import hashlib, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "app")
import app_gui as A  # noqa: F401
import docchoice as DC, docversions as DV, draftoffer as DO, draftvols as DVO, editednext as EN, incoming as IN, onpurpose as OP
import setupcomments as SC, watch as WA, workspace as W
from incoming43580 import D1, answered, draft, swap

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


root = os.path.join(tmp, "Kestrel"); os.makedirs(root)
ws = W.Workspace(W.data_dir_for(os.path.join(root, "Kestrel_Effort_List.xlsx")), "Kestrel")
sent = os.path.join(tmp, "sent"); os.makedirs(sent)
lib = DVO._library(ws)


def add(lines, name, doc="", volume=""):
    d, how = DO.file_draft(lib, draft(os.path.join(sent, name), lines), doc)
    if volume:
        d["volume"] = volume; lib.save()
    return d


D2 = swap(D1, ("four satellites", "six satellites"), ("eight hours", "four hours"), ("Two operators staff", "Three operators staff"))
D3 = swap(D1, ("ninety days", "one hundred twenty days"))
d = add(D1, "Volume II.docx", volume="Volume II")
check("Draft 1 alone: nothing to say", IN.check(ws, lib, d) is None)
add(D2, "Volume II b.docx", d["id"])
check("Draft 2: nothing in between to lose", IN.check(ws, lib, d) is None)
add(D3, "Volume II c.docx", d["id"])
files = [lib.path_of(v) for v in d["versions"]]
shas = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in files]
r = IN.check(ws, lib, d)
check("Draft 3 is missing three edits from Draft 2", r and r["label"] == "Draft 3" and r["made_from"] == "Draft 1" and len(r["edits"]) == 3
      and {e["from"] for e in r["edits"]} == {"Draft 2"}, r and r["edits"])
check("... said in one line", IN.headline(r) == "Draft 3 is missing 3 edits from Draft 2", IN.headline(r))
check("looking keeps nothing", not ws.get(IN.KEY))
IN.note(ws, r)
check("once it is shown, the draft's row says so", IN.row_words(ws, d) == "3 lost edits", IN.row_words(ws, d))

out = IN.make_copy(ws, r)
check("the copy is beside the draft and says what it is", os.path.dirname(out) == os.path.dirname(files[-1]) and "not the current draft" in os.path.basename(out)
      and EN.is_working(out), out)
check("... every draft is as it was, byte for byte", shas == [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in files])
check("... and the row says the copy waits", IN.row_words(ws, d) == "3 lost edits, in a Word copy", IN.row_words(ws, d))

folder = os.path.dirname(out)
check("no tool lists the copy: not the newest file of a folder", DVO.newest(folder) != out and out not in DVO.every(folder))
check("... not in Select a Document", not any(x.path == out for x in DC.rows(ws, "techedit", folder)))
check("... not a file the effort's folder watch adds", out not in [p for p, _c in WA.check(lib, ws.p(), effort_root=folder)["auto"] + WA.check(lib, ws.p(), effort_root=folder)["new"]])
check("... not a draft of the effort", out not in [x["file"] for x in DVO.drafts(ws, None)])
check("a file only named like it is a file of his own", not EN.is_working("Volume II - not the current draft.docx"))

left = IN.left(out)
check("what waits in the copy is counted", left["changes"] > 0 and left["comments"] == 0, left)
got = IN.make_next(ws, lib, d["id"], out)
v = d["versions"][-1] if (d := lib.doc(d["id"])) else None
check("made the next draft: Draft 4 of the same document, the only live one", got and v["label"] == "Draft 4" and len(d["versions"]) == 4
      and [x["file"] for x in DVO.drafts(ws, None)] == [lib.path_of(v)], got)
check("... under a plain name", "not the current" not in v["file"] and v["file"].endswith(".docx"), v["file"])
check("... with both people's words", answered(lib.path_of(v)) == answered(draft(os.path.join(tmp, "w.docx"), swap(D2, ("ninety days", "one hundred twenty days")))))
check("... the working copy is gone, the row is quiet, and Draft 4 has nothing to say", not os.path.exists(out) and IN.row_words(ws, d) == "" and IN.check(ws, lib, d) is None)

add(swap(D3, ("every quarter", "every month")), "Volume II e.docx", d["id"])
r = IN.check(ws, lib, d)
check("a later file made from the older draft again: the same three edits are said again", r and r["label"] == "Draft 5" and len(r["edits"]) == 3
      and {x["from"] for x in r["edits"]} == {"Draft 2"}, r and r["edits"])

# ------------------------------------------------------------------ closed without a copy, settled, and the next draft
def of(n, lines):                                          # each volume's files are files of their own
    return lines + [f"This is Volume {n}."]


e = add(of(3, D1), "Volume III.docx", volume="Volume III"); add(of(3, D2), "III b.docx", e["id"]); add(of(3, D3), "III c.docx", e["id"])
r = IN.check(ws, lib, e); IN.note(ws, r)
add(swap(of(3, D3), ("every quarter", "every month")), "III d.docx", e["id"])
r = IN.check(ws, lib, e)
check("closed and not settled: the next draft made from it still says them", r and len(r["edits"]) == 3 and r["label"] == "Draft 4", r)
IN.note(ws, r); IN.settle(ws, e, r)
check("settled: the row is quiet", IN.row_words(ws, e) == "" and IN.check(ws, lib, e) is None)
add(swap(of(3, D3), ("every quarter", "every week")), "III e.docx", e["id"])
check("... and they are not said again", IN.check(ws, lib, e) is None, IN.check(ws, lib, e))

add(swap(of(3, D3), ("every quarter", "every month")), "III f.docx", e["id"])
r = IN.check(ws, lib, e)
check("the same file sent again is the draft it was", r is None, r)
last = swap(of(3, D3), ("every quarter", "every week"), ("day ahead", "week ahead"), ("each morning", "each night"))
add(last, "III g.docx", e["id"]); add(swap(of(3, D3), ("every quarter", "every week"), ("a backup", "two backups")), "III h.docx", e["id"])
r = IN.check(ws, lib, e)
check("edits of a later draft, lost after that, are said", r and {x["new"].split()[-1] for x in r["edits"]} >= {"night."} and len(r["edits"]) == 2, r and r["edits"])

# ------------------------------------------------------------------ on purpose, files gone, other kinds of file
T1 = D1 + ["The Mission Operations Center (MOC) is staffed at all hours."]
T2 = swap(T1, ("Mission Operations Center (MOC)", "MOC"), ("eight hours", "four hours"))
f = add(T1, "Volume IV.docx", volume="Volume IV"); add(T2, "IV b.docx", f["id"])
p2 = lib.path_of(f["versions"][-1])
import draftlost as DL
s = next(x for x in DL.read(p2)["sents"] if "MOC" in x["key"])
OP.mark(ws, "Volume IV", p2, "MOC", "Mission Operations Center", s["para"], s["a"], s["b"])
add(T1 + ["A last line."], "IV c.docx", f["id"])
r = IN.check(ws, lib, f)
check("an edit the on-purpose check already says is not said twice", r and [x["new"] for x in r["edits"]] == ["Faults are cleared within four hours."], r and r["edits"])
os.remove(p2)
check("the draft in between is not on this PC: nothing is guessed", IN.check(ws, lib, f) is None)
bad = os.path.join(sent, "bad.docx"); open(bad, "wb").write(b"not a Word file")
g = add(of(5, D1), "Volume V.docx", volume="Volume V"); add(of(5, D2), "V b.docx", g["id"])
lib.add(bad, [], doc_id=g["id"]); lib.save()
check("a file Word cannot read is no news", IN.check(ws, lib, lib.doc(g["id"])) is None)
other = lib.add(draft(os.path.join(sent, "Notes.docx"), of(6, D1)), [], category="ours")[0]
check("a document that is not a draft is not checked", IN.check(ws, lib, other) is None)

# ------------------------------------------------------------------ only a picture is wrong; the copy added by hand
import grmodel as G, grstore
from incoming43580 import figure, png, with_pictures
B = [("Antenna", "#dbe9ff"), ("Receiver", "#ffe9cc"), ("Console", "#d8f5d8")]
V2, V3 = png(figure(B)), png(figure(B[:2] + [("Display", "#ffc9c9")]))
store = grstore.Store(ws.p("graphics_review")); eid = store.new_effort("Kestrel"); store.set_current(eid)
st = store.load(eid); G.add_person(st, "Dana", "Designer"); G.add_person(st, "Lee", "Author"); pid = None
for name, data in (("Flow v2.png", V2), ("Flow v3.png", V3)):
    t = store.take_bytes(eid, data); a = (name, t["file"], t["w"], t["h"], "Dana")
    pid = G.add_version(st, pid, *a) and pid if pid else G.add_picture(st, *a)
G.version(st, pid, 2)["decisions"]["Lee"] = G.APPROVED_AS_IS; store.save(eid, st)


def pic(name, data, doc="", volume=""):
    d, how = DO.file_draft(lib, with_pictures(sent, name, [data], lines=of(7, D1)), doc)
    if volume:
        d["volume"] = volume; lib.save()
    return d


h = pic("Volume VII.docx", V2, volume="Volume VII")
r = IN.arrived(ws, lib, h)
check("an old picture in a first draft is said", r and not r["edits"] and IN.headline(r) == "Draft 1 has 1 picture older than the approved one" and IN.row_words(ws, h) == "1 old picture", r)
v = IN.make_next(ws, lib, h["id"], IN.make_copy(ws, r))
check("a copy with only its picture put right is still made the next draft", v and v["label"] == "Draft 2" and IN.check(ws, lib, lib.doc(h["id"])) is None, v)
k = add(of(8, D1), "Volume VIII.docx", volume="Volume VIII"); add(of(8, D2), "VIII b.docx", k["id"]); add(of(8, D3), "VIII c.docx", k["id"])
c = IN.make_copy(ws, IN.arrived(ws, lib, k))
DO.file_draft(lib, c, k["id"]); k = lib.doc(k["id"])
check("the copy added to Documents by hand answers it too", len(k["versions"]) == 4 and IN.arrived(ws, lib, k) is None and IN.row_words(ws, k) == "", IN.row_words(ws, k))

# one draft settled on the window's thread while another's check is saved on its own: both are kept
import threading
two = [{"id": f"doc{i}", "versions": [{"id": f"v{i}"}]} for i in range(2)]
found_ = lambda d, key: {"doc": d["id"], "version": d["versions"][0]["id"], "edits": [{"key": key}], "pictures": []}
for d_ in two:
    IN.note(ws, found_(d_, "k0"))
real, met, slow, reads = ws.get, threading.Event(), [], []


def get(key, default=None):
    got = real(key, default)
    if key == IN.KEY and threading.current_thread() in slow:       # the check has read the list and has not saved yet
        reads.append(1)
        if len(reads) == 2:                                        # the whole list, just before it is saved
            met.set(); time.sleep(.3)
    return got


ws.get = get
job = threading.Thread(target=IN.note, args=(ws, found_(two[0], "k1"))); slow.append(job)
job.start(); met.wait(5); IN.settle(ws, two[1]); job.join()
ws.get = real
kept = [IN._state(ws, d_)["versions"][d_["versions"][0]["id"]] for d_ in two]
check("a check saved while another draft is settled: neither is lost", kept[0]["keys"] == ["k1"] and kept[1].get("settled"), kept)
IN.note(ws, found_(two[1], "k0"))
check("a check that ends after its draft was settled does not bring it back", IN._state(ws, two[1])["versions"]["v1"].get("settled"))
IN.note(ws, found_(two[1], "k2"))
check("... and something new is said", not IN._state(ws, two[1])["versions"]["v1"].get("settled"))

print(f"INCOMING {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
