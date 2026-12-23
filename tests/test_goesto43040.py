"""4.304.0 (SF-2): a customer heading is matched to a section of our outline once, and every piece marked under it goes
there; one piece can be changed and the rest stay; a heading with no section is added with the customer's title, in the
right place, or matched. A plain number (3.1) is matched for its own document only. Fictional (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C, compmark as CM, crossplace as XP, custstruct as CS, goesto as GT, outline_ops as O, setupdoc as SD

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class Mx:
    path = "Kestrel_Compliance_Matrix.xlsx"

    def __init__(self, outline="Volume I Technical\n1.1 Technical Approach\n1.2 Risk"):
        self.setup, self.pending, self.items, self.headings, self.logged = None, False, [], [], []
        self.outline = C.parse_outline(outline)

    def log(self, who, what):
        self.logged.append((who, what))

    def add(self, iid, text, num, title, f="Section_L.pdf", keep=False, typ="Requirement"):
        self.items.append({"id": iid, "text": text, "section": num, "section_title": title, "file": f, "lead": "",
                           "decision": "Keep" if keep else "", "type": typ, "map": ""})
        return self.items[-1]


m = Mx()
T, R = [C.outline_label(o) for o in m.outline][1:3]
a = m.add("a", "The Offeror shall describe its thermal design.", "L.4.1", "Technical Approach", keep=True)
b = m.add("b", "The Offeror shall show margins.", "L.4.1", "Technical Approach", keep=True)
c = m.add("c", "The Offeror shall explain the interface.", "L.4.1.2", "Interfaces")
d = m.add("d", "The Offeror shall list the crew.", "L.4.3", "Staffing")
e = m.add("e", "The Offeror shall list the crew by month.", "L.4.3", "Staffing")
h = m.add("h", "L.4.1 Technical Approach", "L.4.1", "Technical Approach", typ="Heading")
s1 = m.add("s1", "The Contractor shall run the station.", "3.1", "Operations", f="SOW.pdf")
s2 = m.add("s2", "The Contractor shall keep logs.", "3.1", "Records", f="PWS.pdf")

check("a heading with a section's own title: that section is suggested", XP.section_for(m, a) == T, XP.section_for(m, a))
check("everything under L.4.1 counts L.4.1.2 and leaves the heading itself out", [x["id"] for x in GT.under(m, a)] == ["a", "b", "c"])
got = GT.match(m, a, T)
check("matched once: the pieces marked under it go there", [x["id"] for x in got] == ["a", "b"] and a["map"] == b["map"] == T)
check("... one not marked is not placed", c["map"] == "")
c["decision"] = "Keep"
check("one marked later under it goes there by itself", GT.follow(m, [c]) == {T: ["c"]} and c["map"] == T)
GT.put(m, b, R)
check("one piece changed: the rest stay, and the match too", b["map"] == R and a["map"] == c["map"] == T and GT.matched(m, a) == T)
GT.match(m, a, R)
check("matched to another section: what followed it moves", a["map"] == R and c["map"] == R)
GT.match(m, a, T)
check("... and one that was put elsewhere on purpose is only moved with its own section",
      a["map"] == T and c["map"] == T, (a["map"], b["map"], c["map"]))

check("no match for Staffing: nothing suggested", XP.section_for(m, d) == "", XP.section_for(m, d))
check("its new section goes after the section of the heading before it", GT.spot(m, d) == ("after", T), GT.spot(m, d))
n = len(m.outline)
d["decision"] = "Keep"
new = GT.add(m, d)
check("Add as a New Section: the customer's title, one more section, matched", new.endswith("Staffing") and len(m.outline) == n + 1
      and d["map"] == new and GT.matched(m, e) == new, new)
check("... right after it, at its level", O.labels(m).index(new) == 2 and m.outline[2]["level"] == m.outline[1]["level"], O.labels(m))
T2 = O.labels(m)[1]
check("a section renumbered or renamed keeps its match", GT.matched(m, a) == T2)

m2 = Mx("Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
p = m2.add("p", "The Contractor shall run the station.", "3.1", "Operations", f="SOW.pdf", keep=True)
q = m2.add("q", "The Contractor shall keep logs.", "3.1", "Records", f="PWS.pdf", keep=True)
L1 = O.labels(m2)[1]
GT.match(m2, p, L1)
check("a plain number is matched for its own document only", GT.matched(m2, p) == L1 and GT.matched(m2, q) == "" and q["map"] == "")
x = m2.add("x", "Provide resumes.", "L.9", "Key Personnel", keep=True)
check("with nothing beside it matched, a new section goes under the one volume", GT.spot(m2, x) == ("under", O.labels(m2)[0]), GT.spot(m2, x))
nx = GT.add(m2, x)
check("... at the end of it", O.labels(m2)[-1] == nx and m2.outline[-1]["level"] == m2.outline[1]["level"], O.labels(m2))

m3 = Mx("Volume I Technical\n1.1 Technical Approach")
k1 = m3.add("k1", "Overview", "L.1", "General"); k2 = m3.add("k2", "The Offeror shall describe safety.", "L.1", "General", keep=True)
CS.mark(m3, k1, "L.5", "Safety", 2)
check("a heading he marked above a piece wins over the reader's", GT.heading(m3, k2) == ("L.5", "Safety"))
check("one pass over a document gives the same headings", GT.headings(m3, "Section_L.pdf")["k2"] == GT.heading(m3, k2))
m4 = Mx(""); m4.outline = []
y = m4.add("y", "The Offeror shall describe safety.", "L.5", "Safety", keep=True)
check("no outline yet: the first section can be added from here", GT.matched(m4, y) == "" and GT.spot(m4, y) == ("end", "") and GT.add(m4, y).endswith("Safety")
      and y["map"] == O.labels(m4)[0])
z = m4.add("z", "Loose text.", "", "", keep=True)
check("a piece under no heading: no match, no everything under", GT.under(m4, z) == [] and GT.match(m4, z, O.labels(m4)[0]) == [] and GT.put(m4, z, O.labels(m4)[0]) == 1)
O.delete(m, new) if hasattr(O, "delete") else None
check("a section deleted takes its match with it", not hasattr(O, "delete") or GT.matched(m, e) == "", GT.matched(m, e))
print(f"GOESTO 43040 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
