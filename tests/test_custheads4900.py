"""4.90.0 (S7): heading lines and suggested headings under the screen (custstruct). A heading line the reader found is
not a piece; it is marked by its own key and sits just before the piece that follows it, so every reference, the tree,
the counts and the fixes work as for a heading marked on a piece. Suggestions come from the lines' printed numbers and
the PDF's bookmarks and keep nothing until accepted. A new version says which marked headings it touches.
Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C, custstruct as CS, docversions as DV, ideas as ID, whatchanged as WC

checks = []
F = "Kestrel_Section_L.pdf"


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def item(i, text, place, **kw):
    it = {"id": i, "text": text, "decision": "", "suggest": "", "file": F, "section": "L", "type": "Requirement",
          "map": "", "lead": "", "context_for": "", "where": "", "page": int(place.split(":")[0]), "place": place}
    it.update(kw)
    return it


d = tempfile.mkdtemp()
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M.outline = C.parse_outline("1 Technical Approach")
M.items = [item("K-1", "The Offeror shall read these instructions.", "1:120-160", section="L.1"),
           item("K-2", "Proposals are due as stated.", "1:170-200", section="L.1"),
           item("K-3", "The Offeror shall describe its approach.", "1:260-300", section="L.3"),
           item("K-4", "The Offeror shall describe thermal control.", "2:40-80", section="L.3.2"),
           item("K-5", "The Offeror shall list risks.", "2:90-120", section="L.3.2"),
           item("K-6", "The contractor shall test.", "1:30-60", file="Kestrel_SOW.pdf", section="3.1")]
it = {x["id"]: x for x in M.items}
LINES = [{"text": "SECTION L - INSTRUCTIONS TO OFFERORS", "at": "1:20-60"}, {"text": "L.1 General Instructions", "at": "1:90-115"},
         {"text": "L.3 Volume I - Technical", "at": "1:210-235"}, {"text": "L.3.2 Technical Risk", "at": "2:10-30"},
         {"text": "Important Notice", "at": "2:130-146"}, {"text": "Past Performance", "at": "2:150-166"},
         {"text": "1. The offeror shall submit one original and three copies of each volume to the address in block seven of the form, "
                  "no later than the date stated.", "at": "2:170-300"}]
TOC = [(0, "SECTION L - INSTRUCTIONS TO OFFERORS"), (1, "L.1 General Instructions"), (2, "Past Performance")]

s = CS.suggest(M, F, LINES, TOC)
check("suggested: the lines with a printed number, and the PDF's bookmarks; not a bold line that is neither",
      [(x["num"], x["title"], x["level"]) for x in s] == [("Section L", "INSTRUCTIONS TO OFFERORS", 1), ("L.1", "General Instructions", 1),
                                                         ("L.3", "Volume I - Technical", 1), ("L.3.2", "Technical Risk", 2), ("", "Past Performance", 3)], s)
check("... a numbered sentence is not a heading", not any("offeror shall submit" in x["title"] for x in s))
check("... a suggestion keeps nothing", CS.heads(M) == {} and not M.pending)
check("with no bookmarks, only the numbered lines", [x["num"] for x in CS.suggest(M, F, LINES)] == ["Section L", "L.1", "L.3", "L.3.2"])

k1 = CS.mark_line(M, F, "1:90-115", "L.1", "General Instructions", 1)
check("a heading line is marked by its own key, before the piece that follows it", k1 == "@Kestrel_Section_L.pdf|1:90-115" and CS.is_line(k1)
      and CS.heads(M)[k1]["before"] == "K-1" and M.pending, CS.heads(M))
check("... and never added to our outline", [C.outline_label(o) for o in M.outline] == ["1 Technical Approach"])
check("the pieces after it take its reference; another document does not", [CS.ref_of(M, it[k]) for k in ("K-1", "K-2", "K-3", "K-6")] == ["L.1", "L.1", "L.1", "3.1"],
      [CS.ref_of(M, it[k]) for k in ("K-1", "K-2", "K-3", "K-6")])
check("it is no longer suggested", "L.1" not in [x["num"] for x in CS.suggest(M, F, LINES, TOC)])
CS.mark(M, it["K-4"], "L.3.2", "Technical Risk", 2)                 # before 4.90.0: the first piece under the line stood for it
check("a line whose first piece was marked as that heading is not suggested", "L.3.2" not in [x["num"] for x in CS.suggest(M, F, LINES, TOC)]
      and "L.3" in [x["num"] for x in CS.suggest(M, F, LINES, TOC)])
CS.unmark(M, it["K-4"])
check("a line with no number or title, or no place, is not marked", CS.mark_line(M, F, "1:1-2", "", "") == "" and CS.mark_line(M, F, "", "L.9", "X") == "")
CS.mark(M, it["K-3"], "L.3", "Volume I - Technical", 1)             # a heading on a piece, as before
k2 = CS.mark_line(M, F, "2:10-30", "L.3.2", "Technical Risk", 2)
check("lines and pieces in the customer's order in the tree", [(r["label"], r["level"]) for r in CS.tree(M, F)] ==
      [("L.1 General Instructions", 1), ("L.3 Volume I - Technical", 1), ("L.3.2 Technical Risk", 2)], CS.tree(M, F))
check("every piece says the nearest heading above it", [CS.ref_of(M, it[k]) for k in ("K-1", "K-2", "K-3", "K-4", "K-5")] == ["L.1", "L.1", "L.3", "L.3.2", "L.3.2"])
check("the count under each heading", CS.under(M, {"K-1", "K-2", "K-4"}, F) == {k1: 2, "K-3": 0, k2: 1}, CS.under(M, {"K-1", "K-2", "K-4"}, F))
check("the heading above a line, and above a piece", CS.above_head(M, k2) == "K-3" and CS.above_head(M, "K-3") == k1 and CS.above_head(M, k1) is None)
p = CS.by_id(M, k2)
check("a line stands in for a piece where one is expected", p["id"] == k2 and p["file"] == F and p["text"] == "L.3.2 Technical Risk" and p["page"] == 2
      and CS.above(M, p) is CS.heads(M)[k2])
before = CS.refs(M, F)
check("rename and level work on a line", CS.rename(M, k2, "L.3.2: Risk") == "L.3.2 Risk" and CS.set_level(M, k2, 3) and CS.heads(M)[k2]["level"] == 3
      and CS.changed(before, CS.refs(M, F)) == 0)
check("merge a line up: its pieces fall under the heading above", CS.merge_up(M, k2) == "L.3 Volume I - Technical" and CS.ref_of(M, it["K-5"]) == "L.3" and k2 not in CS.heads(M))
check("take a line off", CS.take_off(M, k1) and CS.ref_of(M, it["K-1"]) == "L.1" and CS.above(M, it["K-1"]) is None and not CS.take_off(M, k1))

n = CS.accept(M, F, CS.suggest(M, F, LINES, TOC))
check("Accept all marks every suggestion once", n == 4 and CS.accept(M, F, CS.suggest(M, F, LINES, TOC)) == 0 and len(CS.tree(M, F)) == 5, (n, CS.tree(M, F)))
check("a piece that is itself a heading line is marked on the piece", CS.accept(M, F, [{"id": "K-2", "key": "", "num": "L.1.1", "title": "Due date", "level": 2, "at": "1:170-200"}]) == 1
      and CS.is_head(M, it["K-2"]) and not CS.is_line("K-2"))
CS.unmark(M, it["K-2"])
kk = CS.line_key(F, "2:10-30")
M.items = [x for x in M.items if x["id"] != "K-4"]                  # the piece after the line is combined away
check("the piece after a line goes: the line is put before the next one", CS.heads(M)[kk]["before"] == "K-4" and CS.reanchor(M) == 1
      and CS.heads(M)[kk]["before"] == "K-5" and CS.ref_of(M, it["K-5"]) == "L.3.2" and CS.reanchor(M) == 0)
last = CS.line_key(F, "2:150-166")
check("a line after the last piece comes last in the tree", CS.heads(M)[last]["before"] == "" and CS.tree(M, F)[-1]["id"] == last)
cards = ID.add_heads(M)
check("the idea tray gets a card for a heading line too", cards == 5 and any(c.get("src") == last for c in ID.store(M)) and ID.add_heads(M) == 0, cards)
M.save(); M2 = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel"); M2.load()
check("saved and opened again: the lines are there, in order", CS.heads(M2) == CS.heads(M) and [r["id"] for r in CS.tree(M2, F)] == [r["id"] for r in CS.tree(M, F)])

# ---- a new version and the marked headings
M = C.Matrix(os.path.join(d, "Kestrel_Matrix_2.xlsx"), "Kestrel")
M.items = [item("K-1", "The Offeror shall read these instructions.", "1:120-160", section="L.1"),
           item("K-3", "The Offeror shall describe its approach.", "1:260-300", section="L.3"),
           item("K-4", "The Offeror shall describe thermal control.", "2:40-80", section="L.3.2"),
           item("K-5", "The Offeror shall list risks.", "2:90-120", section="L.3.2"),
           item("K-7", "Key personnel shall be named.", "3:10-40", section="L.4.2"),
           item("K-8", "Resumes shall not exceed two pages.", "3:50-90", section="L.4.2")]
CS.mark_line(M, F, "1:90-115", "L.1", "General Instructions", 1)
CS.mark_line(M, F, "1:210-235", "L.3", "Volume I - Technical", 1)
CS.mark_line(M, F, "2:10-30", "L.3.2", "Technical Risk", 2)
CS.mark_line(M, F, "3:1-9", "L.4.2", "Key Personnel", 2)


def snap(rows):
    return [{"s": s_, "t": t, "x": x, "l": ""} for s_, t, x in rows]


OLD = snap([("L.1", "General Instructions", "The Offeror shall read these instructions."), ("L.3", "Volume I - Technical", "The Offeror shall describe its approach."),
            ("L.3.2", "Technical Risk", "The Offeror shall describe thermal control."), ("L.3.2", "Technical Risk", "The Offeror shall list risks."),
            ("L.4.2", "Key Personnel", "Key personnel shall be named."), ("L.4.2", "Key Personnel", "Resumes shall not exceed two pages.")])
NEW = snap([("L.1", "General Instructions", "The Offeror shall read these instructions."), ("L.3", "Volume I - Technical", "The Offeror shall describe its approach in forty pages."),
            ("L.3.3", "Technical Risk", "The Offeror shall describe thermal control."), ("L.3.3", "Technical Risk", "The Offeror shall list risks."),
            ("L.3.3", "Technical Risk", "Each risk shall have a mitigation.")])
rows = DV.compare(OLD, NEW)
t = CS.touched(M, F, rows, OLD, NEW)
by = {x["label"]: x for x in t}
check("a new version: the marked headings it touches, in order; an untouched one is not listed", [x["label"] for x in t] ==
      ["L.3 Volume I - Technical", "L.3.2 Technical Risk", "L.4.2 Key Personnel"], t)
check("... a change under a heading", by["L.3 Volume I - Technical"]["changed"] == 1 and not by["L.3 Volume I - Technical"]["now"])
check("... a heading the new version renumbered", by["L.3.2 Technical Risk"]["now"] == "L.3.3 Technical Risk" and not by["L.3.2 Technical Risk"]["gone"], by["L.3.2 Technical Risk"])
check("... a heading whose pieces are all gone", by["L.4.2 Key Personnel"]["gone"] and by["L.4.2 Key Personnel"]["removed"] == 2)
check("in words", CS.touched_text(by["L.3.2 Technical Risk"]) == "L.3.2 Technical Risk; now L.3.3 Technical Risk"
      and CS.touched_text(by["L.4.2 Key Personnel"]) == "L.4.2 Key Personnel: 2 removed; none of its pieces is in the new version"
      and CS.touched_text(by["L.3 Volume I - Technical"]) == "L.3 Volume I - Technical: 1 changed", [CS.touched_text(x) for x in t])
check("the same version twice touches nothing", CS.touched(M, F, DV.compare(OLD, OLD), OLD, OLD) == [])
check("a document with no heading marked is not looked at", CS.touched(M, "Kestrel_SOW.pdf", rows, OLD, NEW) == [])


class Lib:
    def text(self, v):
        return OLD if v["id"] == "a" else NEW


va, vb = {"id": "a", "file": F, "label": "Final RFP"}, {"id": "b", "file": "Kestrel_Section_L_Amd1.pdf", "label": "Amendment 0001"}
sm = WC.summary(Lib(), {"id": "d1", "name": "Section L", "versions": [va, vb]}, vb, M=M)
check("What changed's summary carries them, and says so", [x["label"] for x in sm["headings"]] == [x["label"] for x in t]
      and "3 marked customer heading(s) touched" in sm["text"], sm["text"])
sm0 = WC.summary(Lib(), {"id": "d1", "name": "Section L", "versions": [va, vb]}, vb, M=None)
check("... with no matrix, none", sm0["headings"] == [] and "customer heading" not in sm0["text"])
print(f"TEST CUSTHEADS 4900 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
