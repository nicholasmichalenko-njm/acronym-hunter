"""4.314.0 (BD-D): whose job each one is (jobpeople.py): given by name, on the whole job or one document of it; with no name, the
roles that open its tool; Mine and Everyone on the board; a job given to a person is in My Work. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docversions as DV, docxw, donelist as DL, effort as E, jobpeople as JP, mywork as MW, roleaccess as RA, standboard as SB, toollists as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib, ids = DV.Library(ws.p("documents")), {}
c, _ = lib.add(docx("Section L.docx", "The Offeror shall describe it."), [{"x": "The Offeror shall describe it."}], role="matrix")
for n, v in (("I", "Volume I Technical"), ("II", "Volume II Management")):
    d, _ = lib.add(docx(f"Kestrel {v} Draft 1.docx", f"The KTV flies {n}."), [{"x": f"The KTV flies {n}."}], role="reference", category="ours", draft=True)
    d["draft"], d["volume"] = True, v; ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [c["id"]])
t1, t2 = f"techedit|{ids['I']}", f"techedit|{ids['II']}"
keys = lambda b: [r["key"] for r in b["jobs"]]
kids = lambda b, j: [k["key"] for r in b["jobs"] if r["key"] == j for k in r["kids"]]

check("nothing given: no names", JP.given(ws) == {} and JP.who(JP.given(ws), t1) == "")
JP.give(ws, "techedit", "Dana Reed"); JP.give(ws, t2, " Lee Park ")
g = JP.given(ws)
check("a job given by name; one document of it to someone else", JP.who(g, t1) == "Dana Reed" and JP.who(g, t2) == "Lee Park" and JP.who(g, "techedit") == "Dana Reed", g)
check("... said on the row's own words: from the job, or its own", JP.own(g, t2) == "Lee Park" and JP.own(g, t1) == "")
pm = lambda page: RA.allowed(RA.PM, page)
author = lambda page: RA.allowed("Author", page)
check("named: only that person's, whatever the role", JP.mine(g, t1, "dana reed", pm) and not JP.mine(g, t1, "Lee Park", pm) and JP.mine(g, t2, "Lee Park", author))
check("no name on it: the roles that open its tool", JP.mine(g, "graphics", "Lee Park", pm) and JP.mine(g, "acronyms", "Lee Park", author) and not JP.mine(g, "formatting", "Lee Park", author))
check("4.363.0: Check a Draft is on for every role; the Formatting job stays with the roles that check formatting", RA.allowed("Author", "audit")
      and set(RA.roles_for(JP.role_page("formatting"))) == {RA.PM, "Production", "Reviewer"}, RA.roles_for(JP.role_page("formatting")))
check("a person who gave no name still has the role's jobs", JP.mine(g, "acronyms", "", author) and not JP.mine(g, t1, "", pm))

b = SB.board(ws, path)
lee = SB.pick(b, lambda k: JP.mine(g, k, "Lee Park", author))
check("Mine: the jobs of the role and the ones given, no others", "techedit" in keys(lee) and "formatting" not in keys(lee) and "formatting" in keys(b) and kids(lee, "techedit") == [t2], keys(lee))
check("... the job counts only this person's drafts", next(r for r in lee["jobs"] if r["key"] == "techedit")["says"] == "0 of 1 draft complete", lee["jobs"])
dana = SB.pick(b, lambda k: JP.mine(g, k, "Dana Reed", lambda page: False))
check("only a name: that job, that document", keys(dana) == ["techedit"] and kids(dana, "techedit") == [t1])
check("... by document: that draft with that job, and no whole effort", [r["key"] for r in dana["docs"]] == [ids["I"]] and [k["name"] for k in dana["docs"][0]["kids"]] == ["Technical edit"], dana["docs"])
check("the orange button goes to this person's own", SB.next_key(dana) == t1 and SB.next_key(lee, {"job": "techedit", "doc": ids["I"]}) != t1)
check("the whole board is untouched", kids(b, "techedit") == [t1, t2] and len(b["jobs"]) > 5)
JP.give(ws, f"acronyms|{ids['II']}", "Sam Ito"); g = JP.given(ws)
sam = SB.pick(b, lambda k: JP.mine(g, k, "Sam Ito", lambda page: False))
check("one draft of the acronyms: the job shows with that draft, and the orange button is on it", keys(sam) == ["acronyms"] and kids(sam, "acronyms") == [f"acronyms|{ids['II']}"]
      and SB.next_key(sam) == f"acronyms|{ids['II']}" and [r["key"] for r in sam["docs"]] == [ids["II"]], (keys(sam), SB.next_key(sam), sam["docs"]))
check("nobody's: an empty board, no error", SB.pick(b, lambda k: False)["jobs"] == [] and SB.pick(b, lambda k: False)["docs"] == [] and SB.next_key(SB.pick(b, lambda k: False)) == "")
JP.give(ws, t2, ""); check("taken back: the job's name holds again", JP.who(JP.given(ws), t2) == "Dana Reed" and t2 not in JP.given(ws))
ws.set(JP.KEY, "damaged"); check("a damaged setting reads as nothing given", JP.given(ws) == {})

JP.give(ws, "techedit", "Dana Reed"); JP.give(ws, t2, "Lee Park")
got = MW.for_effort("Kestrel", {"path": path}, "Dana Reed")
mine = [i for i in got["items"] if i["kind"] == "job"]
check("My Work lists a job given by name", [i["text"] for i in mine] == ["Technical edit"] and MW.KIND_WORDS["job"] == "Job", got["items"])
got = MW.for_effort("Kestrel", {"path": path}, "Lee Park")
check("... and one document of it, named", [i["text"] for i in got["items"] if i["kind"] == "job"] == ["Technical edit: Volume II Management, Draft 1"], got["items"])

# a name typed with two spaces is the same person
JP.give(ws, "techedit", "Dana  Reed"); g = JP.given(ws)
check("a name with extra spaces in Settings is still that person", JP.mine(g, t1, " Dana  Reed ", lambda page: False) and [k for k, _w, _s in JP.named(ws, path, "Dana   Reed")] == ["techedit"], g)

# Outline and Setup, and Matrix, need the matrix: My Work reads it, so a finished one is not listed
import compliance as C, setupdoc as SD


class Made:
    def __init__(self, _path=""):
        self.name, self.setup, self.history, self.path, self.pending, self.items = "Kestrel", {}, [], "", False, []
        self.outline = C.parse_outline("1 Technical\n1.1 Approach\n")
        if Made.fresh:
            SD.setup_of(self)["exports"] = [dict(SD.snapshot(self), time="2026-12-01 09:00")]
            self.history.append(["2026-12-01 09:00", "x", "(setup)", "setup made: 1 file(s)"])

    def load(self):
        return self


mp = os.path.join(eff, "Matrix.xlsx"); open(mp, "w").close(); ws.set("compliance_path", mp)
real, C.Matrix = C.Matrix, Made
JP.give(ws, "setup", "Dana Reed")
jobs = lambda **k: [(i["id"], i["where"]) for i in MW.for_effort("Kestrel", {"path": path}, "Dana Reed", **k)["items"] if i["kind"] == "job" and i["id"] == "setup"]
Made.fresh = False
check("My Work: a setup not made yet is listed with its state", jobs() == [("setup", DL.NOT_STARTED)], jobs())
Made.fresh = True
check("... a finished one is not", jobs() == [], jobs())
check("... where the matrix is not read, it is listed and no state is claimed", jobs(load_matrix=False) == [("setup", "")], jobs(load_matrix=False))
C.Matrix = real

n = sum(checks); print(f"{n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
