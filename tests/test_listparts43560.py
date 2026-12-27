"""4.356.0 (E12): a part of a list that starts with a verb, and Section M's statements of how it is weighed, get a
suggestion. "Mission Architecture: provide a concept of operations" said nothing before: the reader looked for the verb
at the start of the line only."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compliance as C  # noqa: E402
import suggestrules as SG  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))



def read(name, dtype, lines, sec):
    items = C.read_items([(f"{name} (section '{sec}', para 1-9)", "\n".join(lines))], name)
    for n, it in enumerate(items):
        it["id"] = f"X-{n}"
    m = C.Matrix.__new__(C.Matrix)
    m.items = items
    m.docs = {name: {"initial": "RFP", "type": dtype, "doc": name}}
    import setupdoc as SD
    SD.docs_of = lambda _m: _m.docs
    return {it["text"]: SG.suggest(m, it) for it in items}


L = read("L.docx", "Section L", [
    "Mission Architecture: provide a concept of operations with a figure of the flight.",
    "Cargo Handling: describe pressurized and unpressurized cargo.",
    "Proposal volumes and page limits", "Kestrel Program: Overview of the work"], "1.1 Approach")
check("A titled part that says provide is an instruction", L["Mission Architecture: provide a concept of operations with a figure of the flight."]["cat"] == "L", L)
check("So is one that says describe", L["Cargo Handling: describe pressurized and unpressurized cargo."]["cat"] == "L", L)
check("A table's title still gets nothing", L["Proposal volumes and page limits"]["cat"] is None, L)
check("A title with a colon and no verb gets nothing", L["Kestrel Program: Overview of the work"]["cat"] is None, L)

W = read("SOW.docx", "SOW", [
    "The Contractor shall perform all cargo tasks.", "(a) verify mass properties of each cargo item;",
    "(b) record the as-loaded configuration.", "Record drawings", "Test"], "Cargo Integration")
check("A list part of the work that says verify is work", W["verify mass properties of each cargo item"]["cat"] == "SOW", W)
check("So is one that says record", W["record the as-loaded configuration."]["cat"] == "SOW", W)
check("A heading that looks like a verb gets nothing", W["Record drawings"]["cat"] is None and W.get("Test", {"cat": None})["cat"] is None, W)

E = read("M.pdf", "Section M", [
    "The Technical factor is significantly more important than the Management factor.",
    "The total evaluated price is the sum of all CLINs, including options.",
    "Adjectival Ratings Table M-1."], "M.1 Basis for Award")
check("How the factors weigh is evaluation", E["The Technical factor is significantly more important than the Management factor."]["cat"] == "M", E)
check("What the evaluated price is made of is evaluation", E["The total evaluated price is the sum of all CLINs, including options."]["cat"] == "M", E)
check("A table's title in Section M gets nothing", E["Adjectival Ratings Table M-1."]["cat"] is None, E)

print("test_listparts43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
