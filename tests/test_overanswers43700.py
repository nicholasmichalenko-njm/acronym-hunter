"""4.370.0 (item 302, MO-1): the answers kept with the effort, and where the rows and the solicitation come from."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docx
import matrixover as MO
import overanswers as OA
import overrows as OR
import outside_fixture as F
import over_fixture as V
import workspace as W
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


class WS:
    root = os.path.join(tmp, "Effort - app data")
    def p(self, *a): return os.path.join(self.root, *a)


ws = WS(); os.makedirs(ws.root)
P, R = "The Project Manager must present.", "The PM presents."
a = OA.Answers(ws)
check("nothing is written by looking", a.get(P, R) == "" and not a.about(P) and not a.adds(P) and not os.path.exists(ws.p(OA.FILE)))
a.say(P, R, "yes")
b = OA.Answers(ws)
check("an answer is kept with the effort", b.get(P, R) == "yes" and b.about(P))
check("... by the words, not the spacing", b.get("The  project manager\nmust present", "The PM presents") == "yes")
check("... and not for other words", b.get(P, "The PM presents twice.") == "" and not b.about("The Project Manager shall present."))
b.say(P, R, "no"); b.add(P, True)
c = OA.Answers(ws)
check("answered again: the last one counts", c.get(P, R) == "no" and c.adds(P))
c.add(P, False)
check("taken out of the new version", not OA.Answers(ws).adds(P))
d = W.read_json(ws.p(OA.FILE)); d["later"] = {"x": 1}; W.write_json(ws.p(OA.FILE), d)
OA.Answers(ws).say(P, R, "yes")
check("what a later version kept there stays", W.read_json(ws.p(OA.FILE)).get("later") == {"x": 1})
check("the words themselves are not in the file", "present" not in json.dumps(W.read_json(ws.p(OA.FILE))).lower())

# ---- this effort's own matrix
M = F.matrix(os.path.join(tmp, "m"))
F.by_text(M, F.L51)["decision"] = "Keep"; F.by_text(M, F.IMS)["decision"] = "Context"; F.by_text(M, F.VEH)["decision"] = "Drop"
rows = OR.own(M)
check("this effort's rows are the requirements and context it kept", [r["text"] for r in rows] == [F.L51, F.IMS], rows)
S = OR.solicitation(None, M)
o = MO.Over(S.passages, rows)
got = {p["text"]: o.state(p["id"]) for p in S.passages}
check("a kept piece is Found and one left out is Not Found", got[F.L51] == "ok" and got[F.VEH] == "no" and got[F.CARGO] == "no", got)
check("... an ignored one says so", next(p for p in S.passages if p["text"] == F.VEH)["decision"] == "Drop")
o = MO.Over(MO.passages([{"id": "1", "text": "5.2 (2)", "strength": "Mandatory"}]), [{"n": 2, "text": "5.2 (2)"}])
check("the same text is Found even with no words in it", o.state("1") == "ok")

# ---- rows from their matrix are not the solicitation
import outsideplan as OP
M2 = F.matrix(os.path.join(tmp, "m2"), files=())
import outsidematrix as OM
bk = OM.read(F.book(os.path.join(tmp, "theirs.xlsx"))); sh = bk["sheets"][bk["best"]]
their, _n = OM.rows(sh, OM.roles_for(sh))
from assign_ops import Review
OP.Plan(M2, their, "theirs.xlsx").apply(Review(M2), "", "")
check("their rows, brought in, are not taken for the customer's words", OP.theirs(M2) and not OR.solicitation(None, M2).passages, len(OR.solicitation(None, M2).passages))

# ---- the documents, with nothing shredded, and beside what is
def doc(name, *lines):
    p = os.path.join(tmp, name); d = docx.Document()
    for t in lines:
        d.add_heading(t[1:], 1) if t[0] == "#" else d.add_paragraph(t)
    d.save(p); return p
one = doc("Instructions.docx", "#L.2 Submission", "Offerors shall submit proposals through the portal.", "Table L-1 lists the volumes.")
two = doc("Work.docx", "#3.1 Cranes", "The Contractor shall install three cranes.")
two2 = doc("Work Amendment 1.docx", "#3.1 Cranes", "The Contractor shall install four cranes.")
docs = [("Instructions", [one]), ("Work", [two, two2])]
OR.documents = lambda _ws: docs
S = OR.solicitation(ws, None)
check("nothing shredded: the documents' own words, the newest version of each", [p["text"] for p in S.passages if p["kind"]] ==
      ["Offerors shall submit proposals through the portal.", "The Contractor shall install four cranes."], [(p["file"], p["text"]) for p in S.passages])
check("... in their sections", S.passages[0]["section"] == "L.2", S.passages[0])
M3 = F.matrix(os.path.join(tmp, "m3"), files=())
import compliance_read as CR
its, heads, src, _e = CR.read_files([two], OR.chunks)
CR.add_read(M3, its, heads, src)
S = OR.solicitation(ws, M3)
new = [p for p in S.passages if not p["old"]]
check("shredded and not: both are there, each once, with ids of their own", {p["file"] for p in new} == {"Instructions.docx", "Work Amendment 1.docx"}
      and len({p["id"] for p in S.passages}) == len(S.passages), [(p["id"], p["file"], p["old"]) for p in S.passages])
o = MO.Over(S.passages, [{"n": 2, "text": "The Contractor shall install three cranes."}])
check("a version that was replaced is left out of the count, and says where its row came from",
      o.counts()["all"] == 2 and [p["file"] for p in o.old_places(2)] == ["Work.docx"], (o.counts(), o.old_places(2)))
check("the matrix was not changed", len(M3.items) == len(its))
docs.append(("Broken", [doc("x.docx", "a")])); open(docs[-1][1][0], "wb").write(b"no")
S = OR.solicitation(ws, None)
check("a document that cannot be read is named, and the others are checked", [n for n, _w in S.failed] == ["x.docx"] and len(S.passages) > 2, S.failed)

# ---- matrices brought in before
ef = os.path.join(tmp, "Eff"); os.makedirs(ef)
lst = os.path.join(ef, "list.xlsx"); F.book(lst)
kept = OP.keep_copy(os.path.join(tmp, "theirs.xlsx"), lst)
check("a matrix brought in before is offered again", [p for _n, p in OR.books(lst)] == [kept], OR.books(lst))
check("... none for an effort with none", OR.books(os.path.join(tmp, "zz", "list.xlsx")) == [] and OR.books("") == [])

print(f"OVER ANSWERS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
