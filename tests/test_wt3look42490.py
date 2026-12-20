"""4.249.0 (WT3 of claude/stationkeeper-acronyms-direction.md, design 3 and 7), without screens: the card's suggestions
against the effort list only (other capitals, one letter off, two swapped; three letters or more), their words, and the
picture look-alike rule (c, o, p, s, v, w, x, z). Invented terms."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acrlook as LK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


listed = ["PoP", "CDRL", "KQDR", "LEOps", "SDS"]
check("other capitals first", LK.suggest("POP", listed) == ["PoP"] and LK.suggest("Leops", listed) == ["LEOps"])
check("two letters swapped", LK.suggest("CDLR", listed) == ["CDRL"] and LK.suggest("KDQR", listed) == ["KQDR"])
check("one letter off: changed, more or less", LK.suggest("CDRK", listed) == ["CDRL"] and LK.suggest("CDRLL", listed) == ["CDRL"]
      and LK.suggest("KQD", listed) == ["KQDR"] and LK.suggest("KQDRR", listed) == ["KQDR"])
check("a term on the list gets none; short or far ones neither", LK.suggest("CDRL", listed) == [] and LK.suggest("SD", listed) == []
      and LK.suggest("ZZZZ", listed) == [])
check("a plural is never a misspelling of its singular (code review): CDRLs, SOWs, Kestrel CDRLes", LK.suggest("CDRLs", ["CDRL"]) == []
      and LK.suggest("CDRL", ["CDRLs"]) == [] and LK.suggest("SOWes", ["SOW"]) == [] and LK.suggest("CDRK", ["CDRL"]) == ["CDRL"])
check("never against a lower-case word on the list", LK.suggest("ANDE", ["and", "ande"]) == [])
check("the words", LK.label("POP", "PoP") == "Wrong letter case of PoP?" and LK.label("CDLR", "CDRL") == "Misspelling of CDRL?")
check("look-alike letters: POP for PoP (p), SOW for SoW (o), not LEOPS for LEOps (p, s) ... all look-alike",
      LK.lookalike("POP", "PoP") and LK.lookalike("SOW", "SoW") and LK.lookalike("LEOPS", "LEOps"))
check("a letter that looks different is not: DoD for DOD (o is look-alike) yes, CdRL for CDRL (d) no",
      LK.lookalike("DOD", "DoD") and not LK.lookalike("CdRL", "CDRL") and not LK.lookalike("CDLR", "CDRL"))
check("the words for a picture", LK.may_read("POP", "PoP") == "May read as POP: check the picture")
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
