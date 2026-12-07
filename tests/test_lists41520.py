"""4.152.0 (LT1): lists by type (his words, 2026-12-07 10:44 MT: "I could have a list that holds all four or four lists,
one for each. Or any combination of items in any number of lists And still have those lists export in alphabetical
order no matter what they contain"). The effort's lists, the rule that every type is in a list, A to Z for every type,
one Word file per list and a List column in the workbook. Fictional Kestrel terms."""
import os, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrtypelists as AL
import app_gui as A
A.SETTINGS_FILE = os.path.join(tempfile.mkdtemp(), "settings.json")     # never this PC's own settings

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class WS:
    def __init__(self):
        self.d = {}

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = v


ws = WS()
check("an effort that set nothing sends out one list of all four", AL.lists(ws) == [{"name": AL.ALL_FOUR, "types": list(AL.TYPES)}])
check("two lists: acronyms and abbreviations; units and symbols", [x["types"] for x in AL.preset("two")] ==
      [["Acronym", "Abbreviation"], ["Unit", "Symbol"]])
check("four lists, one per type", [x["types"] for x in AL.preset("four")] == [[t] for t in AL.TYPES])
ok, why = AL.set_lists(ws, [{"name": "Acronyms", "types": ["Acronym", "Abbreviation"]}, {"name": "Units", "types": ["Unit"]}])
check("a type in no list is refused, and said", not ok and "Symbol is in no list" in why, why)
ok, why = AL.set_lists(ws, [{"name": "Everything", "types": list(AL.TYPES)}, {"name": "Units only", "types": ["Unit"]}])
check("a type may be in two lists (a combined list and a units list)", ok and len(AL.lists(ws)) == 2, why)
check("a list with no name or no type is refused", AL.problem([{"name": "", "types": ["Acronym"]}]) and
      AL.problem([{"name": "A", "types": list(AL.TYPES)}, {"name": "B", "types": []}]))
check("a name used twice is refused", AL.problem([{"name": "A", "types": list(AL.TYPES)}, {"name": "a", "types": ["Unit"]}]))
check("the last lists set are offered as a starting choice", any(k == "last" for k, _t in AL.presets())
      and AL.preset("last")[1]["name"] == "Units only")

rows = [{"Term": "Ω", "Definition": "ohm", "Type": "Symbol"}, {"Term": "°", "Definition": "degree", "Type": "Symbol"},
        {"Term": "dB", "Definition": "decibel", "Type": "Unit"}, {"Term": "TT&C", "Definition": "Telemetry, Tracking and Command", "Type": "Acronym"},
        {"Term": "approx.", "Definition": "approximately", "Type": "Abbreviation (Candidate)"},
        {"Term": "α", "Definition": "angle of attack", "Type": "Symbol"}, {"Term": "KSE", "Definition": "Kestrel Space Element", "Type": ""},
        {"Term": "e.g.", "Definition": "for example", "Type": "Abbreviation"}, {"Term": "±", "Definition": "plus or minus", "Type": "Symbol"}]
order = [r["Term"] for r in sorted(rows, key=lambda r: AL.sort_key(r["Term"], r["Definition"]))]
check("A to Z for every type: a symbol by its meaning's first word, a Greek letter by its name, periods ignored",
      order == ["α", "approx.", "dB", "°", "e.g.", "KSE", "Ω", "±", "TT&C"], order)
check("a term with no type is an Acronym; a candidate is its type", AL.type_of(rows[6]) == "Acronym" and AL.type_of(rows[4]) == "Abbreviation")
parts = AL.split(rows, AL.preset("two"))
check("each list holds its types, A to Z", [r["Term"] for r in parts[0][1]] == ["approx.", "e.g.", "KSE", "TT&C"]
      and [r["Term"] for r in parts[1][1]] == ["α", "dB", "°", "Ω", "±"], parts)
check("the List column names every list a term goes to", AL.names_of(rows[2], AL.lists(ws)) == "Everything; Units only")

# the export: one Word file per list, titled by its name; the workbook with a List column
import openpyxl, zipfile
import acrrules as R, effort as E
tmp = tempfile.mkdtemp()
L = E.EffortList(os.path.join(tmp, "Kestrel_Effort_List.xlsx"), "Kestrel")
for r in rows:
    L.add_or_update(r["Term"], Definition=r["Definition"], Status="In the list", Type=r["Type"])
ws2 = WS(); AL.set_lists(ws2, AL.preset("two"))
fake = types.SimpleNamespace(effort=L, efforts={"Kestrel": {}}, results={}, ws=ws2)
fake._list_rows = types.MethodType(R.AcronymRules._list_rows, fake)
made = R.AcronymRules.export_effort_lists(fake, folder=tmp, scope="whole") or []
docs = sorted(os.path.basename(m) for m in made if m.endswith(".docx"))
check("one Word file per list", len(docs) == 2 and any("Acronyms_and_Abbreviations" in d for d in docs)
      and any("Units_and_Symbols" in d for d in docs), docs)
units = next(m for m in made if "Units_and_Symbols" in m)
xml = zipfile.ZipFile(units).read("word/document.xml").decode("utf-8")
check("... titled by the list's name, its terms A to Z", "Units and Symbols: Kestrel" in xml and xml.index("decibel") < xml.index("degree")
      < xml.index("ohm") and "Kestrel Space Element" not in xml)
wb = openpyxl.load_workbook(next(m for m in made if m.endswith(".xlsx")))
heads = [c.value for c in wb.active[1]]
got = {r[0]: r[heads.index("List")] for r in wb.active.iter_rows(min_row=2, values_only=True)}
check("the workbook has a List column for each term", "List" in heads and got.get("dB") == "Units and Symbols"
      and got.get("KSE") == "Acronyms and Abbreviations", got)
ws3 = WS()
fake.ws = ws3
made = R.AcronymRules.export_effort_lists(fake, folder=tempfile.mkdtemp(), scope="whole") or []
check("with one list (as before), one Word file named as before", len([m for m in made if m.endswith(".docx")]) == 1
      and "_Acronym_List_" in os.path.basename(made[0]) and "Acronyms and Abbreviations: Kestrel" in zipfile.ZipFile(made[0]).read("word/document.xml").decode())

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
