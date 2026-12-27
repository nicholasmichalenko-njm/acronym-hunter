"""4.356.0 (E15): Copy Review reads the cover as a cover. Its lines are not one long sentence, and the wording checks
leave out what stands before the contents list and the legend the customer prescribes. Fictional (Kestrel)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docx  # noqa: E402
import techedit as T  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


LEGEND = ("This proposal includes data that shall not be disclosed outside the Government and shall not be duplicated, used, or "
          "disclosed, in whole or in part, for any purpose other than to evaluate this proposal.")
LONG = "The Kestrel relay is flown by our team and it is checked every day at the station " + "and then again " * 6 + "by the crew."


def make(*paras):
    d = docx.Document()
    for t, *st in paras:
        p = d.add_paragraph(style=st[0] if st else None)
        for k, line in enumerate(t.split("\n")):
            if k:
                p.add_run().add_break()
            p.add_run(line)
    f = os.path.join(tempfile.mkdtemp(), "Kestrel.docx")
    d.save(f)
    return [(x["rule"], x["hit"][:40]) for x in T.review(f)]


COVER = "Kestrel Orbital, Inc.\nProposal in response to KES-26-R-0001\nKestrel Relay Services\nVolume I Technical\nAuthor copy of the technical volume\nfor the first review\nby the whole team in the office\nand then for the second one that is held\nin the big room by the lake"
r = make((COVER,), (LEGEND,), ("The relay is 6 m wide to recieve.",), ("Table of Contents",), ("Approach", "Heading 1"), (LONG,), ("We shall fly it.",))
check("The cover's lines are not one long sentence", not any(a == "long_sentence" and "Orbital" in b for a, b in r), r)
check("The legend is not a wording find", not any("This proposal" in b or b in ("be duplicated", "be disclosed", "in whole") for _a, b in r), r)
check("Two lines are not read as one word", not any(b in ("volumefor", "reviewby") for _a, b in r), r)
check("A misspelled word on the cover is still found", any(a == "spelling" for a, _b in r), r)
check("The text after the contents is checked as before", any(a == "long_sentence" for a, _b in r) and any(a == "shall" for a, _b in r), r)
r = make((LONG,), ("Approach", "Heading 1"), ("We shall fly it.",))
check("With no contents list, what comes first is text and is checked", any(a == "long_sentence" for a, _b in r), r)
r = make(("Approach", "Heading 1"), (LEGEND,), (LONG.replace(" and then again", "\nand then again", 1),))
check("The legend is left alone wherever it stands", not any(b in ("be duplicated", "in whole") for _a, b in r), r)
r = make(("Approach", "Heading 1"), (LONG,), ("Contents",), ("We shall fly it.",))
check("A line that says Contents after the first heading makes no cover of the text before it", any(a == "long_sentence" for a, _b in r), r)

print("test_techcover43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
