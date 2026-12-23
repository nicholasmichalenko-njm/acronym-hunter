"""4.306.0 (SF-4): Not Marked Yet: the sentences with shall, must, should or will that carry no mark; Not a Requirement is
kept on the piece and can be taken back. Fictional (Kestrel)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compmark as CM, notmarked as NM, shredoptions as SO, shredcards as SC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class Mx:
    def __init__(self, items):
        self.items, self.setup, self.outline, self.pending = items, {}, [], False

    def log(self, *_a):
        pass


def P(i, text, **k):
    return dict({"id": f"L-{i}", "text": text, "type": "Shall", "file": "L.pdf", "decision": ""}, **k)


M = Mx([P(1, "Section L shall apply", type="Heading"), P(2, "The Offeror shall describe its approach."), P(3, "Offerors must sign."),
        P(4, "Volumes should be bound."), P(5, "The Government will provide a site visit."), P(6, "The site is in Boulder."),
        P(7, "The Marshall plan and a goodwill visit."), P(8, "Offers shall be sealed.", file="M.pdf"),
        P(9, "Offers SHALL be dated.", decision="Keep", ptypes="instruction"), P(10, "It shall support 1.1.", goes_with="L-2")])
ids = [x["id"] for x in M.items if x["file"] == "L.pdf"]


def left(**k):
    return [x["id"] for x in NM.left(M, "L.pdf", **k)]


check("shall, must, should and will, in the document's order; no heading, no part of a word, no other document", left() == ["L-2", "L-3", "L-4", "L-5"], left())
check("a capture is a mark; a question or a task about it is not", left(page_marks={"L-2": ["format"], "L-3": ["question"], "L-4": ["task"]}) == ["L-3", "L-4", "L-5"])
CM.not_needed(M, M.items[4])
check("Not a Requirement leaves the count and is kept", left() == ["L-2", "L-3", "L-4"] and NM.is_not(M, M.items[4]) and M.pending)
CM.not_needed(M, M.items[4], False)
check("... and can be taken back", "L-5" in left() and not NM.is_not(M, M.items[4]))
r = NM.left(M, "L.pdf")
check("stepping goes on from the piece selected, and around", NM.step(r, ids, "L-2") == "L-3" and NM.step(r, ids, "L-6") == "L-2" and NM.step(r, ids) == "L-2"
      and NM.step([], ids, "L-2") == "")
opts = {k: w for _g, _n, o in SO.groups() for k, w, _t in o}
check("the menu has it, with a card", opts.get("notreq") == "Not a Requirement" and "notreq" in SC.CARDS)
print(f"NOT MARKED 43060 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
