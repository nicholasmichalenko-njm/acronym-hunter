"""4.361.0 (G1 of the pressure test, W13): Submission Check names each amendment and says when its signed form is not here;
Deliverables offers the signed form. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import amendforms as AF, deliverables as DL, docversions as DV, effortrec as ER, finalcheck as FC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


def f(name, words="Kestrel"):
    p = os.path.join(tmp, name)
    with open(p, "w") as x:
        x.write(words)
    return p


lib = DV.Library(os.path.join(tmp, "documents")).load()
S = lambda t: [{"x": t}]
lib.add(f("Amendment 0001 (summary of changes).pdf", "a"), S("Due January 22."), dtype="Amendment")
lib.add(f("SF30 Amd 2.pdf", "b"), S("Sign and return."), dtype="Amendment")
lib.add(f("Section L.docx", "c"), S("Submit."), dtype="Section L")
rec = ER.Record(tmp)

got = AF.held(lib)
check("each amendment by its number, in order", [a["name"] for a in got] == ["Amendment 0001", "Amendment 2"], [a["name"] for a in got])
lib2 = DV.Library(os.path.join(tmp, "documents2")).load()
lib2.add(f("Changes to the dates.pdf", "d"), S("x"), dtype="Amendment", doc_name="Changes to the dates")
check("an amendment with no number goes by its document's name", [a["name"] for a in AF.held(lib2)] == ["Changes to the dates"], AF.held(lib2))

rows = AF.offers(lib)
sg = DL.suggestions(rec, rows)
check("the signed form of each is offered", [r["subject"] for r in sg] == ["Amendment 0001, signed", "Amendment 2, signed"], sg)
check("... with its document named", "Amendment 0001" in sg[0]["doc"], sg[0])

st = AF.states(rec, lib)
check("no form here: said, by name", st[0]["said"].startswith("Amendment 0001: the signed form is missing") and not st[0]["here"], st)
run = lambda states: next(x for x in FC.run({"name": "Volume V"}, {"amendments": states, "matrix": None})["lines"] if x["check"] == "Amendments acknowledged")
ln = run(st)
check("Submission Check names it and needs a person", ln["status"] == FC.HUMAN and "Amendment 0001: the signed form is missing" in ln["detail"]
      and "Amendment 2:" in ln["detail"] and ln["open"] == "deliverables", ln)

did = DL.add(rec, "Amendment 0001, signed", kind="Attachment", req_key=sg[0]["key"])
check("once on the list it is offered no more", [r["subject"] for r in DL.suggestions(rec, AF.offers(lib))] == ["Amendment 2, signed"])
check("on the list with no file is still missing", "missing" in AF.states(rec, lib)[0]["said"])
DL.update(rec, did, file=f("Amendment 0001 signed.pdf", "e"))
s = AF.states(rec, lib)[0]
check("its file is named, for a person to look for the signature", s["here"] and "Amendment 0001 signed.pdf" in s["said"], s)
DL.update(rec, did, file=os.path.join(tmp, "gone.pdf"))
check("a file that is gone is missing again", not AF.states(rec, lib)[0]["here"])

DL.dismiss(rec, AF.offers(lib)[1]["key"])
check("Not ours: not asked for again", [x["name"] for x in AF.states(rec, lib)] == ["Amendment 0001"], AF.states(rec, lib))

up = os.path.join(tmp, "Upload"); os.makedirs(up)
with open(os.path.join(up, "KES_Amendment_0001_signed.pdf"), "w") as x:
    x.write("s")
s = AF.states(rec, lib, up)[0]
check("a form in the package folder is found by the amendment's number", s["here"] and "KES_Amendment_0001_signed.pdf" in s["said"], s)
check("... not another amendment's", not AF.states(ER.Record(tempfile.mkdtemp()), lib, up)[1]["here"])
check("no amendment, no line", not [x for x in FC.run({"name": "V"}, {"amendments": []})["lines"] if x["check"] == "Amendments acknowledged"])
print(f"AMENDMENT FORMS 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
