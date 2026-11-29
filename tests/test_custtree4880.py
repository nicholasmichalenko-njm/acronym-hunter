"""4.88.0 (S5): the Customer Doc Structure tree's rules (custstruct): rename, level, merge with the heading above, take
off, the level a drag gives, how many captured pieces sit under each heading, the references a fix changes, and the
customer reference kept on a deliverable marked in Shred following the fix. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C, custstruct as CS, deliverables as DL, delivmark as DM, effortrec as RR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def item(i, text, **kw):
    it = {"id": i, "text": text, "decision": "", "suggest": "", "file": "Kestrel_Section_L.pdf", "section": "L", "type": "Requirement",
          "map": "", "lead": "", "context_for": "", "where": "", "page": 1}
    it.update(kw)
    return it


d = tempfile.mkdtemp()
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M.items = [item("K-1", "L.3 Proposal Content"), item("K-2", "The Offeror shall describe its approach."),
           item("K-3", "L.3.2 Technical Approach"), item("K-4", "The Offeror shall describe thermal control."),
           item("K-5", "The Offeror shall describe its test plan."), item("K-6", "L.3.3 Management"),
           item("K-7", "The Offeror shall describe staffing."), item("K-8", "The contractor shall test.", file="Kestrel_SOW.pdf", section="3.1")]
it = {x["id"]: x for x in M.items}
CS.mark(M, it["K-1"], "L.3", "Proposal Content", 1)
CS.mark(M, it["K-3"], "L.3.2", "Technical Approach", 2)
CS.mark(M, it["K-6"], "L.3.3", "Management", 2)
check("the tree, in the customer's order, for one document", [r["label"] for r in CS.tree(M, "Kestrel_Section_L.pdf")] ==
      ["L.3 Proposal Content", "L.3.2 Technical Approach", "L.3.3 Management"] and CS.tree(M, "Kestrel_SOW.pdf") == [])

check("under each heading: the pieces captured from that sit directly under it", CS.under(M, {"K-2", "K-4", "K-5", "K-7", "K-8"}, "Kestrel_Section_L.pdf")
      == {"K-1": 1, "K-3": 2, "K-6": 1}, CS.under(M, {"K-2", "K-4", "K-5", "K-7"}))
check("... a piece nothing was captured from is not counted", CS.under(M, {"K-4"}) == {"K-1": 0, "K-3": 1, "K-6": 0})

b = CS.refs(M)
check("rename in place: number and title from what was typed, the level kept", CS.rename(M, "K-3", "L.3.2: Technical Approach and Design") ==
      "L.3.2 Technical Approach and Design" and CS.heads(M)["K-3"]["level"] == 2)
check("... a rename that changes only the title changes no reference", CS.changed(b, CS.refs(M)) == 0)
b = CS.refs(M)
CS.rename(M, "K-3", "L.3.4 Technical Approach")
check("... a new number changes the references under it (3: the heading's own piece and the two under it)", CS.changed(b, CS.refs(M)) == 3
      and CS.ref_of(M, it["K-4"]) == "L.3.4", CS.changed(b, CS.refs(M)))
check("... an empty rename is refused", CS.rename(M, "K-3", "   ") == "")
CS.rename(M, "K-3", "L.3.2 Technical Approach")

check("set a level: Subhead", CS.set_level(M, "K-6", 3) and CS.heads(M)["K-6"]["level"] == 3 and not CS.set_level(M, "K-6", 3) and not CS.set_level(M, "K-6", 7))
CS.set_level(M, "K-6", 2)
check("a drag onto a heading: one level under it", CS.dropped_level(M, "K-6", "K-3", "into") == 3 and CS.dropped_level(M, "K-3", "K-1", "into") == 2)
check("... above or below one: its level", CS.dropped_level(M, "K-6", "K-1", "before") == 1 and CS.dropped_level(M, "K-6", "K-3", "after") == 2)
check("... onto a subhead: still a subhead at most", CS.heads(M).update() or (CS.set_level(M, "K-3", 3) and CS.dropped_level(M, "K-6", "K-3", "into") == 3))
CS.set_level(M, "K-3", 2)
check("... onto itself or a piece that is no heading: nothing", CS.dropped_level(M, "K-6", "K-6", "into") is None and CS.dropped_level(M, "K-6", "K-2", "into") is None)

check("the heading above in the same document", CS.above_head(M, "K-6") == "K-3" and CS.above_head(M, "K-1") is None)
b = CS.refs(M)
check("merge with the heading above: its mark comes off, the one above keeps its number and title", CS.merge_up(M, "K-6") == "L.3.2 Technical Approach"
      and not CS.is_head(M, it["K-6"]) and CS.heads(M)["K-3"]["num"] == "L.3.2")
check("... the pieces under it now say the heading above (2: its own piece and the one under it)", CS.ref_of(M, it["K-7"]) == "L.3.2"
      and CS.changed(b, CS.refs(M)) == 2, CS.changed(b, CS.refs(M)))
check("... the first heading cannot be merged up", CS.merge_up(M, "K-1") == "" and CS.is_head(M, it["K-1"]))
check("take it off: its pieces fall under the one above", CS.take_off(M, "K-3") and CS.ref_of(M, it["K-4"]) == "L.3" and not CS.take_off(M, "K-3"))
check("... nothing outside the headings was changed, and the other document is untouched", CS.ref_of(M, it["K-8"]) == "3.1")

# a deliverable marked in Shred keeps the reference that follows
CS.mark(M, it["K-3"], "L.3.2", "Technical Approach", 2)
os.makedirs(os.path.join(d, "eff"))
rec = RR.Record(os.path.join(d, "eff"))
did, how = DM.mark(rec, it["K-4"], "write", "Thermal plan", ref=CS.ref_of(M, it["K-4"]))
check("a deliverable marked in Shred has its piece's reference", how == "added" and DL.get(rec, did)["cust_ref"] == "L.3.2")
other = DL.add(rec, "Typed by hand", kind="", req_key="")
check("nothing to follow while the heading is unchanged", DM.sync_refs(rec, M) == 0)
CS.rename(M, "K-3", "L.3.5 Technical Approach")
check("after a rename it follows: the row and its piece say L.3.5", DM.sync_refs(rec, M) == 1 and DL.get(rec, did)["cust_ref"] == "L.3.5"
      and DL.get(rec, did)["pieces"][0]["loc"] == "L.3.5", DL.get(rec, did))
rec2 = RR.Record(os.path.join(d, "eff"))
check("... and is saved", DL.get(rec2, did)["cust_ref"] == "L.3.5")
CS.take_off(M, "K-3")
check("after a take-off it says the heading above", DM.sync_refs(rec, M) == 1 and DL.get(rec, did)["cust_ref"] == "L.3")
check("a deliverable not marked in Shred is never touched", not DL.get(rec, other).get("cust_ref"))

print(f"TEST CUSTTREE 4880 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
