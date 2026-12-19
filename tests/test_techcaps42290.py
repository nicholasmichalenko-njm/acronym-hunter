"""4.229.0 (TE3 of claude/stationkeeper-technical-editing-direction.md): Copy Review's capitals check and the Keep
Together places, the same rules as Stationkeeper Macros 1.43.0 (Fix Capitals, Keep Together). His answers of 2026-12-18:
Q5 "Capitalized when numbered" (Section L.4 keeps its capital; "the Section" is lower case), Q2 "Non-breaking spaces and
capitals". A capitals finding added to the style sheet becomes a proper noun. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import techcaps as TC, techedit as T

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def para(i, text, heading=False, table=False, style=""):
    return {"i": i, "text": text, "style": style, "heading": heading, "table": table, "outline": 0 if heading else None}


paras = [para(0, "Program Overview", heading=True),
         para(1, "The Kestrel team met. Our Program will grow in Section L.4 and the Section below."),
         para(2, "The Night Watch Office said the Schedule is late. NASA helps."),
         para(3, "We sell the Widget. We ship the Widget. We fix the Widget."),
         para(4, "Send the Report now."),
         para(5, "See the Budget line.", table=True),
         para(6, "Figure 3. The Antenna on the mast", style="Caption"),
         para(7, "Results: Values rose. (a) Items follow. I think the Plan of Record holds; Zxqv is new.")]
words = T.word_list()
caps = TC.capitals(paras, proper={"Kestrel"}, acronyms={"NASA": "x"}, words=words)
check("the rule finds Program, the Section, Schedule and Report, as Fix Capitals does in Word",
      [c[3] for c in caps] == ["Program", "Section", "Schedule", "Report"], caps)
check("a numbered part with its number keeps its capital; without it, it is flagged as a part", [c[4] for c in caps] == [False, True, False, False])
check("not a heading, a table, a caption, a proper noun, an acronym, a name of several capitals, a word after a colon or a list "
      "mark, I, a word the draft always capitalizes, or a word that is not an ordinary word",
      not {c[3] for c in caps} & {"Overview", "Budget", "Antenna", "Kestrel", "NASA", "Night", "Watch", "Office", "Widget", "Values",
                                  "Items", "Plan", "Record", "Zxqv", "I"})
caps2 = TC.capitals(paras + [para(8, "the widget is small")], proper={"Kestrel"}, words=words)
check("a word also written in lower case loses the always-capitalized pass", "Widget" in [c[3] for c in caps2])
check("sentence first: after . ! ? : and a list mark, and at the start", TC.sentence_first("") and TC.sentence_first("Done. ")
      and TC.sentence_first("Note: ") and TC.sentence_first("(a) ") and TC.sentence_first("\u2022 ") and not TC.sentence_first("the "))

kp = TC.keep_places([para(0, "The Kestrel Survey Plan gives 10 kg and 5 MHz in Section L.4, Figure 3 and Table 2 of Vol. II."),
                     para(1, "E. B. White wrote (a) items . . . and C2/ISR links the Night Watch desk.")],
                    [{"text": "Kestrel Survey Plan", "kind": "Document name"}, {"text": "C2/ISR", "kind": "Acronym"},
                     {"text": "Night Watch", "kind": "Term"}])
check("Keep Together places in eight groups, as the macro finds them (12 places)",
      {g: len(v) for g, v in kp.items()} == {"Numbers and units": 2, "Initials": 1, "Enumerators": 1, "Ellipses": 1, "Numbered parts": 4,
                                             "Acronyms with a space or slash": 1, "Document names": 1, "Keep together list": 1},
      {g: [x[3] for x in v] for g, v in kp.items()})
check("a place already kept together (a non-breaking space) is not listed",
      TC.keep_places([para(0, "It weighs 10\u00a0kg.")]) == {})

src = (paras, {"tracked": 0, "comments": 0, "hidden": 0})
found = T.review(src, "full", {"terms": {}, "off": [], "skips": [], "words": [], "proper": ["Kestrel"], "keep": [{"text": "Night Watch", "kind": "Term"}]},
                 {"acronyms": {"NASA": "National Aero"}})
cf = [f for f in found if f["rule"] == "capitals"]
check("Copy Review: the capitals findings are Checks in Chicago style with the lower-case fix",
      [(f["hit"], f["fix"], f["level"], f["group"]) for f in cf][:2] == [("Program", "program", "Check", "Chicago style"), ("Section", "section", "Check", "Chicago style")], cf)
check("... a part's finding says it keeps its capital only with its number", "only with its number" in cf[1]["why"])
kf = [f for f in found if f["rule"] == "keep_together"]
check("Copy Review: one Keep together Check per group, pointing to Word",
      len(kf) == len({f["why"].split(":")[0] for f in kf}) and all("Keep Together in Word" in f["fix"] for f in kf)
      and any(f["why"].startswith("Keep together list: 1 place") for f in kf)
      and any(f["why"].startswith("Numbered parts: 2 place") for f in kf), kf)
off = T.review(src, "full", {"off": ["capitals", "keep_together"], "proper": ["Kestrel"]}, {})
check("the style sheet turns either rule off", not [f for f in off if f["rule"] in ("capitals", "keep_together")])
check("both rules are on the rules list the macros read", {"capitals", "keep_together"} <= {r["id"] for r in T.rules()})

# Copy Review's Add to the style sheet: a capitals finding becomes a proper noun
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import techsheet as TS


class _WS:
    def __init__(self):
        self.d = {}

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = v


try:
    from skqt import techeditpage as TP
    page = TP.TechEditPage.__new__(TP.TechEditPage)
    host = type("H", (), {})()
    host.ws = _WS()
    page.host = host
    page.found = list(cf)
    page.fill = lambda: None
    page.sheet = lambda: TS.sheet(host.ws)
    page.save_sheet = lambda s: TS.save(host.ws, s)
    s = page.to_sheet([cf[2]])
    check("Add as a proper noun: the word goes on the style sheet's proper nouns and its findings leave the list",
          "Schedule" in s["proper"] and not [f for f in page.found if f["hit"] == "Schedule"], s.get("proper"))
except Exception as e:  # noqa: BLE001
    check("Add as a proper noun from Copy Review", False, repr(e))

print(f"TECHCAPS 42290 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
