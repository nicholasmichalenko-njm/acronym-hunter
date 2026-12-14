"""4.187.5 (Matrix walk 1, items 2, 5 and 11; MX1, MX2): a lead and what goes with it travel together in Matrix.
MX1: a lead placed in Matrix (its Section cell, Also in this section, Take the suggestions) takes the Evaluation Criterion
(M) that goes with it and its supporting text into the section, as Enter in Shred always did; Take out takes them out of
that section with it. MX2: the matrix By section (and its export) shows a lead's supporting text in the lead's cell even
when the supporting text was never put in a section itself (efforts placed before this fix). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import assignlinks as AL, compliance as C, matrixdesign as MD, setupdoc as SD, shredtypes as ST

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def fresh():
    M = C.Matrix(os.path.join(tempfile.mkdtemp(), "m.xlsx"))
    M.outline = C.parse_outline("L.3 Volume I - Technical\nL.3.1 Technical Approach\nL.3.2 Technical Risk")
    L = {"id": "L.4.1-02", "text": "The offeror shall:", "section": "L.4.1", "decision": "Keep", "map": "", "file": "RFP.docx"}
    S1 = {"id": "L.4.1-03", "text": "(a) identify the five highest technical risks", "section": "L.4.1", "decision": "Context",
          "context_for": "L.4.1-02", "map": "", "file": "RFP.docx"}
    S2 = {"id": "L.4.1-04", "text": "(b) describe mitigation plans for each risk", "section": "L.4.1", "decision": "Context",
          "context_for": "L.4.1-02", "map": "", "file": "RFP.docx"}
    Mx = {"id": "M.2-02", "text": "The Government will assess the risk register and mitigation plans.", "section": "M.2",
          "decision": "Keep", "map": "", "file": "RFP.docx", "goes_with": "L.4.1-02", "lm": "M"}
    M.items += [L, S1, S2, Mx]
    ST.set_types([L], ["instruction"]); ST.set_types([Mx], ["evaluation"])
    return M


labs = lambda M: [C.outline_label(o) for o in M.outline]
secs = lambda M, i: SD.item_sections(M, SD.by_id(M)[i])

# MX1: the Section cell (assign)
M = fresh(); risk = labs(M)[2]
AL.assign(M, ["L.4.1-02"], risk)
check("MX1 a lead assigned in Matrix takes the M that goes with it", secs(M, "M.2-02") == [risk], secs(M, "M.2-02"))
check("MX1 ... and its supporting text", secs(M, "L.4.1-03") == [risk] and secs(M, "L.4.1-04") == [risk])
check("MX1 the M is no longer counted not assigned", [r["id"] for r in AL.rows(M, "unplaced")] == [], AL.rows(M, "unplaced"))
other = labs(M)[1]
AL.assign(M, ["L.4.1-02"], other)
check("MX1 the lead moved: what went with it in its old section moves too", secs(M, "M.2-02") == [other] and secs(M, "L.4.1-03") == [other],
      (secs(M, "M.2-02"), secs(M, "L.4.1-03")))
# Also in this section
AL.also(M, ["L.4.1-02"], risk)
check("MX1 Also in this section: the M is there too", set(secs(M, "M.2-02")) == {other, risk}, secs(M, "M.2-02"))
# Take out
AL.take_out(M, ["L.4.1-02"], risk)
check("MX1 Take out of a section: what went with it leaves that section too", secs(M, "M.2-02") == [other] and secs(M, "L.4.1-03") == [other],
      (secs(M, "M.2-02"), secs(M, "L.4.1-03")))
# an M placed on its own elsewhere is left where the person put it
M = fresh(); SD.place(M, "M.2-02", labs(M)[0])
AL.assign(M, ["L.4.1-02"], labs(M)[2])
check("MX1 an M the person put elsewhere stays there", secs(M, "M.2-02") == [labs(M)[0]], secs(M, "M.2-02"))
# Take the suggestions
M = fresh()
M.outline = C.parse_outline("L.4 Technical Volume\nL.4.1 Technical Approach")
n = AL.take_suggestions(M)
lab = C.outline_label(M.outline[1])
check("MX1 Take the suggestions places the lead and what goes with it", n >= 1 and secs(M, "L.4.1-02") == [lab]
      and secs(M, "M.2-02") == [lab] and secs(M, "L.4.1-03") == [lab], (n, secs(M, "M.2-02"), secs(M, "L.4.1-03")))

# MX2: supporting text shows with its lead By section even when it has no section of its own
M = fresh(); risk = labs(M)[2]
SD.place(M, "L.4.1-02", risk)                 # placed before the fix: the lead alone
d = MD.default()
_h, rows, _n = MD.preview(M, d)
row = next(r for r in rows if r[0].strip().startswith("L.3.2"))
check("MX2 By section: the lead's supporting text is in its cell", "identify the five highest" in row[5] and "mitigation plans for each" in row[5], row[5])
check("MX2 ... and not in the row of pieces not in the outline", not any("identify the five highest" in r[5] for r in rows if r[0] == MD.UNPLACED))
AL.assign(M, ["L.4.1-02"], risk)
_h, rows, _n = MD.preview(M, d)
row = next(r for r in rows if r[0].strip().startswith("L.3.2"))
check("MX2 supporting text placed with it is there once, not twice", row[5].count("identify the five highest") == 1, row[5])

# review of 4.187.5: the lead still in a section keeps its group there; a change to the group alone is a change
M = fresh(); A, B, Cc = labs(M)
SD.place(M, "L.4.1-02", A); SD.add_section(M, SD.by_id(M)["L.4.1-02"], B); SD.place(M, "L.4.1-03", B)
AL.assign(M, ["L.4.1-02"], Cc)
check("MX1 the lead keeps a copy in B: its supporting text in B stays there", B in secs(M, "L.4.1-03") and Cc in secs(M, "L.4.1-03"),
      secs(M, "L.4.1-03"))
M = fresh(); A = labs(M)[0]
SD.place(M, "L.4.1-02", A)
check("MX1 the lead already there, its group not: assigning it again places the group and says so", AL.assign(M, ["L.4.1-02"], A) >= 1
      and secs(M, "L.4.1-03") == [A], secs(M, "L.4.1-03"))
M = fresh(); A = labs(M)[0]
L2 = {"id": "L.4.1-06", "text": "The offeror shall also:", "section": "L.4.1", "decision": "Keep", "map": "", "file": "RFP.docx"}
M.items.append(L2); ST.set_types([L2], ["instruction"])
SD.by_id(M)["L.4.1-04"]["context_for"] = "L.4.1-02, L.4.1-06"
AL.assign(M, ["L.4.1-02", "L.4.1-06"], A)
AL.take_out(M, ["L.4.1-02"], A)
check("MX1 Take out: supporting text that another lead still in the section needs stays", secs(M, "L.4.1-04") == [A], secs(M, "L.4.1-04"))
M = fresh(); A = labs(M)[0]
SD.place(M, "L.4.1-02", A); SD.by_id(M)["L.4.1-02"]["left_out"] = "not a requirement"
_h, rows, _n = MD.preview(M, MD.default())
check("MX2 the lead left out of the matrix: its supporting text is not shown alone", not any("identify the five highest" in r[5] for r in rows), rows)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
