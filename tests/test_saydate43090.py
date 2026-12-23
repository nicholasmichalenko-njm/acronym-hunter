"""4.309.0: a day reads one way on screen, Jan 16 (Jan 16, 2025 for another year), and no page shows 2026-01-16."""
import datetime, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import saydate as SD
T = datetime.date(2026, 12, 22)
checks = []
def check(name, ok, info=""):
    checks.append(bool(ok)); print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" {info}"))

check("this year's day", SD.day("2026-01-16", T) == "Jan 16", SD.day("2026-01-16", T))
check("a time gives its day", SD.day("2026-01-16T14:05:09", T) == "Jan 16")
check("another year is said", SD.day("2025-01-16", T) == "Jan 16, 2025")
check("morning", SD.moment("2026-01-16T09:05", T) == "Jan 16, 9:05 a.m.", SD.moment("2026-01-16T09:05", T))
check("afternoon, written with a space", SD.moment("2026-01-16 14:05", T) == "Jan 16, 2:05 p.m.")
check("noon and midnight", SD.moment("2026-01-16 12:00", T).endswith("12:00 p.m.") and SD.moment("2026-01-16 00:10", T).endswith("12:10 a.m."))
check("a day with no time is a day", SD.moment("2026-01-16", T) == "Jan 16")
check("nothing, and words, come back as they are", SD.day("") == "" and SD.day(None) == "" and SD.day("earlier") == "earlier")

check("days inside a saved line", SD.words("Task added: Draft 1.1 (owner K. Park, due 2026-12-20)", T).endswith("due Dec 20)"))
check("a number that is not a day stays", SD.words("NOIA-26-R-0042, 2026-99-99", T) == "NOIA-26-R-0042, 2026-99-99")
check("a file's name keeps its own date", all(SD.words(x, T) == x for x in ("Read Draft 2026-12-20.docx", "SOW_2026-12-20.pdf",
      "2026-12-20-notes.txt", "rev-2026-12-20")), [SD.words(x, T) for x in ("Read Draft 2026-12-20.docx", "2026-12-20-notes.txt")])
check("a time with a zone or a fraction leaves no tail", [SD.words("at 2026-12-20T09:05:00" + x + ", done", T) for x in ("Z", ".123", ".5Z", "-07:00")]
      == ["at Dec 20, 9:05 a.m., done"] * 4, [SD.words("at 2026-12-20T09:05:00" + x + ", done", T) for x in ("Z", ".123", ".5Z", "-07:00")])
check("a day that ends a sentence is still read", SD.words("due 2026-12-20.", T) == "due Dec 20.", SD.words("due 2026-12-20.", T))

# a cut date put straight in what a page says
CUT = re.compile(r"""\{[^{}]*(?:at|when|added|made|date|exported|until|arrived_on|created)['"](?:, *['"]{2})?[\])]+\)?\[:1[06]\][^{}]*\}|strftime\(['"]%Y-%m-%d %H:%M['"]\) if""")
found = []
for f in sorted(os.listdir(os.path.join(ROOT, "skqt"))):
    if f.endswith(".py"):
        for i, line in enumerate(open(os.path.join(ROOT, "skqt", f), encoding="utf-8"), 1):
            if CUT.search(line) and "saydate" not in line and "when_text(" not in line:
                found.append(f"skqt/{f}:{i} {line.strip()[:110]}")
check("no page puts a cut 2026-01-16 in its words", not found, "\n  " + "\n  ".join(found))
print("SAYDATE 43090", "OK" if all(checks) else "FAIL", f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
