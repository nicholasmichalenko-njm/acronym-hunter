"""4.89.0 (S6), 4.363.0 (LU-4): what the outline keeps of an idea (ideas): a heading made from a note, the writing notes put on a
heading before 4.363.0, key points among them; what the setup and the packet say; and all of it kept when the matrix is
saved and opened again, through a renumbering. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C, custstruct as CS, effortrec as RR, excerpts as EX, ideas as I, outline_ops as O, setupdoc as SD
import structmark as SMK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def item(i, text, **kw):
    it = {"id": i, "text": text, "decision": "", "suggest": "", "file": "Kestrel_Section_L.pdf", "section": "L", "type": "Requirement",
          "map": "", "lead": "", "context_for": "", "where": "", "page": 3}
    it.update(kw)
    return it


d = tempfile.mkdtemp()
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M.items = [item("K-1", "L.3.2 Technical Approach"), item("K-2", "The Offeror shall describe its approach to thermal control in the vacuum chamber."),
           item("K-3", "Volume II shall be organized as follows"), item("K-4", "The Offeror shall describe staffing.")]
it = {x["id"]: x for x in M.items}
M.outline[:] = []
O.add(M, "Technical Approach"); O.add(M, "Management")
rec = RR.Record(os.path.join(d, "rec"))
CS.mark(M, it["K-1"], "L.3.2", "Technical Approach", 2)

S = SD.setup_of(M)                                     # an effort from before 4.363.0, when ideas were cards of the idea tray
S["ideas_n"] = 2
c = {"id": "i1", "title": "The Offeror shall describe ...", "note": "", "tag": "Requirement", "on": "2026-12-01", "src": "K-2", "ref": "L.3.2", "page": "3"}
t = {"id": "i2", "title": "Digital twin discriminator", "note": "Proof: the pilot", "tag": "Theme", "on": "2026-12-01"}
S["ideas"] = [c, t]
ta = C.outline_label(M.outline[0])
lab, cid = I.make_heading(M, "Schedule and risk", "Weekly", nid="n1", after=ta)
check("a heading from a note, after the one named, at its level", [o["title"] for o in M.outline] == ["Technical Approach", "Schedule and risk", "Management"]
      and M.outline[1]["idea"] == cid == "i3" and I.placed_in(M, cid) == [lab] and I.own(M, cid)["nid"] == "n1", [o["title"] for o in M.outline])
check("none without a title", I.make_heading(M, "  ") is None and len(I.store(M)) == 3)
M.outline[0]["ideas"] = ["i1", "kp:x1"]; M.outline[2]["idea"] = "i2"
xk = EX.add(rec, "keypoint", [EX.part_of(it["K-4"])], note="staffing is a hot spot")
M.outline[0]["ideas"][1] = "kp:" + xk
lines = I.setup_lines(M, M.outline[0], EX.excerpts(rec))
check("the setup: Idea: title. note (source), a key point too", lines[0] == ("Idea: " + c["title"] + " (L.3.2, p. 3)", "pm") and "staffing is a hot spot" in lines[1][0], lines)
check("a heading made from a typed idea says Inspired by with its title", I.setup_lines(M, M.outline[2]) == [("Inspired by: Digital twin discriminator", "note")])
check("the packet's rows", I.packet_rows(M, ta)[0] == {"text": c["title"], "note": "", "where": "L.3.2, p. 3"}, I.packet_rows(M, ta))
O.move(M, lab, -1)
M.pending = True; M.save()
M2 = C.Matrix(M.path, "Kestrel").load()
by = {o["title"]: o for o in M2.outline}
check("after a renumbering, a save and a reopen each heading keeps its ideas", by["Schedule and risk"].get("idea") == "i3" and by["Technical Approach"].get("ideas") == ["i1", "kp:" + xk]
      and [x["id"] for x in SD.setup_of(M2).get("ideas", [])] == ["i1", "i2", "i3"], list(by))
print(f"IDEAS 4890 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
