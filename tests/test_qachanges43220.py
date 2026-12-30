"""4.322.0 (QA-3): an answer that changes a requirement, without windows: the requirement carries the new direction, marked until an
amendment has it; its own words stay; an amendment that comes in lists the marked ones against it, and a person clears each;
where the amendment says otherwise it is what counts; Submission Check warns and does not fail. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import custqaset as S, docversions as DV, effortrec as R, finalcheck as FC, qaanswers as QA, qachanges as QC, sendto as ST

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp(); root = os.path.join(tmp, "data"); rec = R.Record(root)
row = lambda no, q, a: {"no": str(no), "question": q, "answer": a, "ref": ""}
QA.take(rec, [row(1, "Is the page limit for Volume II 20 pages?", "The limit for Volume II is increased to 30 pages."),
              row(2, "Which font is allowed in tables?", "Arial 8 point or larger is allowed in tables."),
              row(3, "Is CDRL A003 due monthly?", "CDRL A003 is due quarterly.")], "Q&A Set 1.xlsx", version="v1")
k = [x["key"] for x in QA.items(rec)]
today = datetime.date.today()

check("changes comes first of the four picks", [p[0] for p in QA.PICKS] == ["changes", "explains", "fact", "nothing"])
check("it needs its requirement and the new direction", not QA.review(rec, k[0], "changes", place="R1") and not QA.review(rec, k[0], "changes", value="30 pages") and QA.get(rec, k[0])["to_review"])
check("kept", QA.review(rec, k[0], "changes", place="R1", label="L.4.2", value="Volume II may be up to 30 pages.", who="Pat Lee"))
QA.review(rec, k[1], "changes", place="R2", label="L.4.5", value="Arial 8 point or larger in tables.")
QA.review(rec, k[2], "changes", place="R3", label="C.3.1", value="CDRL A003 is due quarterly.")
rec = R.Record(root)
line = "New direction, not in an amendment yet (Q&A Set 1.xlsx, question 1): Volume II may be up to 30 pages."
check("the requirement carries it, marked", QA.notes(rec)["R1"] == [line], QA.notes(rec))
check("the customer's answer itself is as they wrote it", QA.get(rec, k[0])["answer"] == "The limit for Volume II is increased to 30 pages.")
x = QA.for_requirements(rec, ["R1"])
check("the author's packet says it is not in an amendment yet", len(x) == 1 and x[0]["answer"] == "New direction, not in an amendment yet: Volume II may be up to 30 pages.", x)
check("three marks", [m["place"]["label"] for m in QC.marks(rec)] == ["L.4.2", "L.4.5", "C.3.1"] and QC.marked(rec, "R1") and not QC.marked(rec, "R9"))
check("no amendment yet: one quiet line", not S.state(rec, None, today)["loud"] and S.state(rec, None, today)["says"] == "3 requirements not in an amendment yet", S.state(rec, None, today))

# ---- an amendment comes in
lib = DV.Library(os.path.join(tmp, "docs")).load()


def add(name, sents, dtype, when=None, **more):
    p = os.path.join(tmp, name); open(p, "w").write(" ".join(sents))
    d = lib.add(p, [{"text": s} for s in sents], dtype=dtype, when=when, **more)[0]
    return d


add("RFP.txt", ["The offeror shall limit Volume II to 20 pages."], "RFP")
old = add("Amendment 0001.txt", ["The due date is extended."], "Amendment", when="2020-01-02T08:00")
check("one that came in long before is not asked about", QC.due(rec, lib) == [], QC.due(rec, lib))
new = add("Amendment 0002.txt", ["This amendment changes Section L.", "Volume II is limited to 30 pages.", "Tables may use Arial 9 point or larger."], "Amendment")
due = QC.due(rec, lib)
check("the new one lists the marked requirements against it", len(due) == 1 and due[0]["name"] == "Amendment 0002" and len(due[0]["marks"]) == 3, due)
s = S.state(rec, None, today, amended=due)
check("the line stands out again", s["loud"] and s["answers"] and s["says"] == f"Amendment 0002 is in, 3 requirements to check against it", s)
m1, m2, m3 = QC.marks(rec)
check("the closest words in it are found", QC.closest(lib, due[0]["key"], m1["text"]) == "Volume II is limited to 30 pages.", QC.closest(lib, due[0]["key"], m1["text"]))
check("... not a heading that only shares its number", QC._like("Volume II may be up to 30 pages.", "Volume II is limited to 30 pages.") > QC._like("Volume II may be up to 30 pages.", "Volume II Pages"))
check("... and nothing when nothing is close", QC.closest(lib, due[0]["key"], "Offerors attend the industry day in person") == "")

check("a way to clear there is no such thing as is refused", not QC.clear(rec, m1["id"], "maybe"))
check("it is in the amendment", QC.clear(rec, m1["id"], "in", due[0]["key"], due[0]["name"], who="Pat Lee"))
check("... the mark is off, the answer stays with the requirement", QA.notes(rec)["R1"] == [f"Customer's answer, now in Amendment 0002 (Q&A Set 1.xlsx, question 1): Volume II may be up to 30 pages."] and not QC.marked(rec, "R1"), QA.notes(rec))
check("the amendment says otherwise: it is what counts", QC.clear(rec, m2["id"], "otherwise", due[0]["key"], due[0]["name"]) and "R2" not in QA.notes(rec) and not QA.for_requirements(rec, ["R2"]))
check("... and the record keeps what was said", ST.get(rec, m2["id"])["cleared"]["how"] == "otherwise" and QA.get(rec, k[1])["pick"] == "changes")
check("not in this one: still marked, not asked again for it", QC.clear(rec, m3["id"], "not_in", due[0]["key"], due[0]["name"]) and QC.marked(rec, "R3") and QC.due(rec, lib) == [])
check("... and the line is quiet", S.state(rec, None, today, amended=QC.due(rec, lib))["says"] == "1 requirement not in an amendment yet")
add("Amendment 0003.txt", ["CDRL A003 is due quarterly."], "Amendment")
check("the next amendment asks about that one", [m["id"] for m in QC.due(R.Record(root), lib)[0]["marks"]] == [m3["id"]])
check("a mark cleared by mistake can be put back", QC.unclear(rec, m1["id"]) and QC.marked(rec, "R1") and QC.state_of(ST.get(rec, m1["id"])) == "open")

# ---- a release of an amendment, with no document of the type Amendment
lib2 = DV.Library(os.path.join(tmp, "docs2")).load(); was, lib = lib, lib2
add("Section L.txt", ["Volume II is limited to 30 pages."], "RFP")
check("documents alone are no amendment", QC.due(rec, lib) == [])
add("L 2.txt", ["Volume II is limited to 30 pages."], "RFP", arrived_as="Q&A set 2")
check("... nor is a release of answers", QC.due(rec, lib) == [])
add("L 3.txt", ["Volume II may have 30 pages."], "RFP", arrived_as="Amendment 0004", part_of="Solicitation")
d4 = QC.due(rec, lib)
check("a release named Amendment is one, and its documents are looked in", [a["name"] for a in d4] == ["Solicitation: Amendment 0004"] and QC.closest(lib, d4[0]["key"], m1["text"]) == "Volume II may have 30 pages.", d4)
# ---- 4.374.0 (D101): the final RFP added with the answers is what they are about; one that comes later amends
lib = DV.Library(os.path.join(tmp, "docs3")).load()
add("L 4.txt", ["Volume II is limited to 20 pages."], "RFP", arrived_as="Final RFP", part_of="Solicitation")
check("the final RFP of the answers' own day is not checked against them", QC.due(rec, lib) == [], QC.due(rec, lib))
later = (today + datetime.timedelta(days=3)).isoformat()
lib = DV.Library(os.path.join(tmp, "docs4")).load()
add("L 5.txt", ["Volume II is limited to 30 pages."], "RFP", arrived_as="Final RFP", part_of="Solicitation", arrived_on=later)
check("... one that comes after them is", [a["name"] for a in QC.due(rec, lib)] == ["Solicitation: Final RFP"], QC.due(rec, lib))
lib = was

# ---- Submission Check
w = FC.whole({"not_amended": QC.said(rec)})["lines"]
check("Submission Check warns and does not fail", len(w) == 1 and w[0]["status"] == FC.HUMAN and "L.4.2" in w[0]["detail"] and w[0]["open"] == "custqa" and FC.OPENS["custqa"], w)
check("... and says nothing with none marked", not FC.whole({"not_amended": []})["lines"])

# ---- reviewed another way
check("reviewed again: the mark goes with it", QA.review(rec, k[0], "nothing") and not QC.marked(rec, "R1"))
check("an answer that explains is no mark", QA.review(rec, k[0], "explains", place="R1", label="L.4.2") and not QC.marked(rec, "R1") and QA.notes(rec)["R1"][0].startswith("Customer's answer (Q&A"))
print(f"TEST QACHANGES 43220 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
