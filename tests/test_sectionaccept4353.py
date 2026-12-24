"""4.353.0, HT-3 (open item 274): a tagged section renamed or moved in the draft is listed with our heading and the draft's; Accept
puts the draft's name or place in our outline, Keep Ours leaves it as a heading to fix in the draft. Fictional content."""
import copy, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()
import compliance as C, docxw, outlinelive as OL, sectionaccept as SA, sectiontags as ST, setupdoc as SD, subsections as SUB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
OUTLINE = "Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\n1.2 Payload\n2 Management\n2.1 Risk Management\n2.2 Staffing\n3 Past Performance"
n = [0]


def matrix(text=OUTLINE):
    M = C.Matrix(os.path.join(tmp, "Kestrel_Matrix.xlsx"), "Kestrel")
    M.outline = C.parse_outline(text)
    OL.ensure_ids(M)
    return M


def labels(M):
    return [C.outline_label(o) for o in M.outline]


def draft(M, heads):
    """A Word file with these headings: (level, words, our heading whose tag it has, or None)."""
    ids = {C.outline_label(o): o["oid"] for o in M.outline}
    d = docxw.Doc()
    for lvl, words, ours in heads:
        d.heading(words, lvl)
        if ours:
            d.body[-1] = ST.put(d.body[-1], ids[ours])
        d.para("The Kestrel bus carries the payload.")
    n[0] += 1
    p = os.path.join(tmp, f"draft{n[0]}.docx"); d.save(p)
    ST.finish(p, M.outline)
    return p


def line(p, M, kept=None):
    return SUB.outline_lines({"name": "Volume I Technical", "docx": p}, {"matrix": M, "n_volumes": 1, "outline_kept": kept or {}})[0]


ALL = [(1, "1 Technical Approach"), (2, "1.1 Thermal Design"), (2, "1.2 Payload"), (1, "2 Management"), (2, "2.1 Risk Management"), (2, "2.2 Staffing"), (1, "3 Past Performance")]
own = lambda *drop: [(a, b, b) for a, b in ALL if b not in drop]

# ---- renamed
M = matrix()
heads = [(a, "2.2 Retiring Surprises" if b.startswith("2.1") else b, b) for a, b in ALL]
p = draft(M, heads)
ln = line(p, M)
rows = ln["sections"]
risk = next(o["oid"] for o in M.outline if o["title"] == "Risk Management")
check("a renamed section is one row, our heading and the draft's", len(rows) == 1 and rows[0]["oid"] == risk and rows[0]["ours"] == "2.1 Risk Management"
      and rows[0]["draft"] == "2.2 Retiring Surprises" and rows[0]["what"] == "Renamed" and not rows[0]["kept"], rows)
SD.setup_of(M)["mgmt"]["2.1 Risk Management"] = "Lead with the register."
new = SA.accept(M, rows[0])
check("Accept puts the draft's words in our outline, our number kept", new == "2.1 Retiring Surprises" and "2.1 Retiring Surprises" in labels(M), labels(M))
check("... what was on the section stays on it", SD.setup_of(M)["mgmt"].get("2.1 Retiring Surprises") == "Lead with the register.")
check("... and the check passes", line(p, M)["status"] == SUB.PASS and not line(p, M).get("sections"), line(p, M))

# ---- Keep Ours
M = matrix(); p = draft(M, heads := [(a, "Retiring Surprises" if b.startswith("2.1") else b, b) for a, b in ALL])
row = line(p, M)["sections"][0]
kept = SA.keep({}, row)
ln = line(p, M, kept)
check("Keep Ours: still listed, as a heading to fix in the draft", ln["status"] == SUB.FAIL and "To fix in the draft: 2.1 Risk Management reads \u201cRetiring Surprises\u201d" in ln["detail"]
      and "Renamed" not in ln["detail"] and ln["sections"][0]["kept"], ln)
p2 = draft(M, [(a, "Retiring Hazards" if b.startswith("2.1") else b, b) for a, b in ALL])
check("... another name in a later draft is asked again", not line(p2, M, kept)["sections"][0]["kept"], line(p2, M, kept))
check("... put right in the draft, it is gone", line(draft(M, own()), M, kept)["status"] == SUB.PASS)

M = matrix(); p = draft(M, [T0 for T0 in own()[3:6] + own()[:3] + own()[6:]])
ln = line(p, M); ln = line(p, M, SA.keep({}, ln["sections"][0]))
check("Keep Ours on a chapter holds for the sections in it", "Out of order" not in ln["detail"] and "is out of order" in ln["detail"], ln["detail"])

# ---- moved
def moved(heads, name):
    M = matrix(); p = draft(M, heads)
    ln = line(p, M); rows = [r for r in ln.get("sections") or [] if "oved" in r["what"]]
    check(f"{name}: one row says it moved", len(rows) == 1 and "Out of order" in ln["detail"], ln)
    got = SA.accept(M, rows[0]) if rows else None
    after = line(p, M)
    check(f"{name}: Accept puts it where the draft has it", bool(got) and after["status"] == SUB.PASS, (labels(M), after["detail"]))
    return M


T = {b: (a, b, b) for a, b in ALL}
g = lambda *names: [T[k] for k in names]
A1, A11, A12, B, B1, B2, C3 = [b for _a, b in ALL]
moved(g(A1, A11, A12, B, B2, B1, C3), "two sections changed places")
m = moved(g(A1, A12, B, B1, B2, A11, C3), "a section taken to the end of another chapter")
check("... and it is in that chapter now", [o["title"] for o in m.outline][-2:] == ["Thermal Design", "Past Performance"] and m.outline[-2]["level"] == 2, labels(m))
moved(g(A1, A12, B, A11, B1, B2, C3), "a section taken to the start of another chapter")
m = moved(g(B, B1, B2, A1, A11, A12, C3), "a chapter with its sections")
check("... its sections go with it", [o["title"] for o in m.outline][1:4] == ["Management", "Risk Management", "Staffing"], labels(m))
moved(g(C3, A1, A11, A12, B, B1, B2), "the last chapter taken to the front")
M = matrix(); both = [(2, "Heat", A11) if b == A11 else (a, b, b) for a, b, _c in g(A1, A12, A11, B, B1, B2, C3)]
p = draft(M, both); row = [r for r in line(p, M)["sections"] if r["what"] == "Renamed and moved"]
if not row:                                                    # either of the two that changed places may be the one said to have moved
    rows = line(p, M)["sections"]
    check("renamed and moved: both are said", {r["what"] for r in rows} == {"Renamed", "Moved"}, rows)
    for r in rows:
        SA.accept(M, r)
else:
    check("renamed and moved: both are said", True); SA.accept(M, row[0])
check("... and accepted, the check passes", line(p, M)["status"] == SUB.PASS, line(p, M)["detail"])

# ---- sure only
M = matrix(); p = draft(M, [(a, "2.1 Risk Management Plan" if b.startswith("2.1") else b, None) for a, b in ALL])
ln = line(p, M)
check("a file with no tags is said as before, with nothing to accept", "Renamed: 2.1 Risk Management reads" in ln["detail"] and not ln.get("sections"), ln)
gone = dict(oid="Hdeadbeef", ours="x", draft="y", what="Renamed", after="", kept=False)
check("a heading that left our outline since the check: nothing happens", SA.accept(M, gone) is None)
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
