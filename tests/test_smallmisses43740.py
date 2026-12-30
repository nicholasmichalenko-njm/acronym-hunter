"""4.374.0 (D97): three small misses. Copy Review checks a caption with a tab after its number (our own captions), and
"The government" at the start of a sentence; the acronym scan offers Eb/N0 whole. Fictional text (the Kestrel program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docx
import app_gui as A
import techedit as T
import techeditdocx as TD

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


d = docx.Document()
d.styles.add_style("TOC 1", 1)
d.add_heading("1.1 Kestrel Approach", 2)
for t in ("Figure 1-1.\tBlock diagram", "Table 2.\tKestrel masses", "Figure 3 Ground path",
          "Figure 4.\tCross-strapped power keeps the payload up through any one failure",
          "Figure 5.\t", "Figure 6 shows the ground path.\tSee it there.",
          "The Government approves each load. The government signs each record. Then the government keeps a copy.",
          "Governments differ. The governmental form is attached."):
    d.add_paragraph(t)
d.add_paragraph("Figure 1-1.\tBlock diagram\t3", style="TOC 1")
src = os.path.join(tmp, "Kestrel Volume I.docx")
d.save(src)
fs = T.review(src, refs={})
caps = [f["hit"] for f in fs if f["rule"] == "captions"]
check("a caption with a tab after its number is checked, as one with a space is", caps == ["Block diagram", "Kestrel masses", "Ground path"], caps)
gov = [f for f in fs if f["rule"] == "government"]
check("The government at the start of a sentence, and the government inside one", [f["hit"] for f in gov] == ["government"] * 2
      and all(f["fix"] == "Government" for f in gov), gov)
d2 = docx.Document()
d2.add_paragraph("The government signs each record. Then the government keeps a copy.")
low = os.path.join(tmp, "Kestrel Volume II.docx")
d2.save(low)
check("... left alone when the draft never capitalizes it", not [f for f in T.review(low, refs={}) if f["rule"] == "government"])


def read(text):
    out = {}
    A.match_chunks(out, [("Kestrel_Tech.docx (section 'x', para 1-1)", text)], A.build_matcher())
    return out


got = read("The link needs Eb/N0 of 10 dB, and Eb/N0 is measured on each pass. (Es/N0) and Ec/I0 follow; C/N0 too.")
check("Eb/N0 is offered whole, with both its uses", got.get("Eb/N0", {}).get("count") == 2, got.get("Eb/N0"))
check("... as C/N0 is, and Es/N0 and Ec/I0 with it", all(got.get(t, {}).get("category") == got["C/N0"]["category"] for t in ("Eb/N0", "Es/N0", "Ec/I0")),
      {k: v.get("category") for k, v in got.items()})
none = read("The file is at Kb/N0/x and Eb/N0-A, or At/A10; we met Mr/Ms Lee.")
check("a piece of a longer term is not offered", not {"Kb/N0", "Eb/N0", "At/A1"} & set(none), sorted(none))

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
