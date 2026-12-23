"""4.313.0 (UF-2, G12): the one line with the next step says it only when the job here has nothing left. Fictional."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nextstep as N

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


P = lambda *a, **k: N.after_piece("L.pdf", *a, **k)       # noqa: E731
check("pieces left, or no pieces: nothing said", P(9, 1, [], True) is None and P(0, 0, [], True) is None)
got = P(9, 0, [("New.pdf (not read yet)", 0, False), ("M.pdf", 1, True), ("C.pdf", 0, True)], True)
check("the next document with open pieces comes first", got[2] == ("file", "M.pdf") and "M.pdf, 1 piece left" in got[0], got)
got = P(9, 0, [("New.pdf (not read yet)", 0, False), ("C.pdf", 0, True)], True)
check("then one not read yet, its label as the list has it", got[2] == ("file", "New.pdf (not read yet)") and "New.pdf, not read yet" in got[0], got)
check("all done: the outline when nobody chose one, else placing", P(9, 0, [("C.pdf", 0, True)], False)[2] == ("page", "outline") and P(9, 0, [], True)[2] == ("page", "place"))


def s(**done):
    return {"job": "acronyms", "lines": [{"line": k, "done": done.get(k, True), "counts": True, "wait": 0, "words": k} for k in
                                         ("scanned", "decided", "meaning", "firstuse", "exported")]}


check("finds left, or the newest draft not scanned: nothing said", N.after_find(s(decided=False)) is None and N.after_find(s(scanned=False)) is None and N.after_find(None) is None)
check("then meanings, first use, the export, in that order", [N.after_find(s(**{k: False}))[2][1] for k in ("meaning", "firstuse", "exported")] == ["acrlist", "draftacr", "acrlist"]
      and N.after_find(s(meaning=False, exported=False))[0].endswith("its meaning."))
check("everything done: no line", N.after_find(s()) is None)
got = N.after_add({"a": [], "b": ["customer"]}, {"a", "b"})
check("a file with no type comes first, and only it is offered", got[2] == ("type", ["a"]) and "1 has no type" in got[0], got)
check("... said right for one and for all", "It has no type" in N.after_add({"a": []}, {"a"})[0] and "None has a type" in N.after_add({"a": [], "b": []}, {"a", "b"})[0])
check("a new customer document: Shred; a new version: what changed; a draft: acronyms; else nothing",
      [(N.after_add({"a": [t]}, n) or ("", "", ("", "")))[2][1] for t, n in (("customer", {"a"}), ("customer", set()), ("draft", {"a"}), ("reference", {"a"}))]
      == ["assign", "compare", "acronyms", ""])
print(f"NEXT STEP 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
