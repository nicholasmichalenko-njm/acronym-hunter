"""4.276.0 (fix). His words 2026-12-21 16:11 MT, with a photo of a scanned table: "And here I dragged over U.S. but it
still shows just U". The reader read the cell as one long line ("U.S. - Listed ..."), so a box dragged around U.S. held
no line's middle and no words; only the find U inside it was picked, and U's card stayed. Now the words of a line that
fall inside the box count, by their share of the line. Fictional content; standard library checks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acrpages as AG

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


LINE = "U.S. - Listed on the Kestrel inventory"        # 38 letters on 0..380: 10 per letter
LINES = [((0, 100, 380, 130), LINE, 0.9), ((0, 200, 120, 230), "KQZ panel", 0.9)]
U = {"term": "U", "box": (0, 100, 10, 130), "conf": 0.9, "line": LINE}
box = (-5, 95, 45, 135)                                 # around "U.S." only
got, rest = AG.area_pick([U], LINES, box)
check("the find U inside the box is picked", got == [U], got)
check("area_text: the words of the long line inside the box are U.S.", AG.area_text(LINES, box) == "U.S.",
      AG.area_text(LINES, box))
check("... and with U picked, U.S. is one term around it (combined)", AG.combined(AG.area_text(LINES, box), ["U"]) == "U.S.")
check("a box around a whole short line gives its words", AG.area_text(LINES, (-5, 195, 130, 235)) == "KQZ panel")
check("a box around two lines gives both, top to bottom", AG.area_text(LINES, (-5, 95, 125, 235)) == "U.S. - Listed KQZ panel",
      AG.area_text(LINES, (-5, 95, 125, 235)))
check("a box that holds a word's middle only takes it (Listed)", AG.area_text(LINES, (85, 95, 135, 135)) == "Listed",
      AG.area_text(LINES, (85, 95, 135, 135)))
check("a box below every line holds nothing", AG.area_text(LINES, (0, 300, 400, 340)) == "")
check("a box that misses the line's height holds nothing", AG.area_text(LINES, (-5, 135, 45, 190)) == "")
# His words 2026-12-21 16:46 MT: "I selected just pg but the reader says it sees (see pg 1) ... it shows the term as see.
# I just want it to grab pg". A short reading whose middle is inside the box gives only the words inside it.
SHORT = [((100, 300, 200, 330), "(see pg 1)", 0.9)]       # 10 letters on 100..200: 10 per letter; pg is letters 5-6
check("a box around pg in (see pg 1) gives pg, not the whole reading", AG.area_text(SHORT, (148, 295, 172, 335)) == "pg",
      AG.area_text(SHORT, (148, 295, 172, 335)))
check("... and guess_term makes the term pg", AG.guess_term(AG.area_text(SHORT, (148, 295, 172, 335))) == "pg")
check("a box around all of (see pg 1) still gives it whole", AG.area_text(SHORT, (95, 295, 205, 335)) == "(see pg 1)")
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
