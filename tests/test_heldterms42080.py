"""PT-A (4.208.0): a term on the effort list holds its pieces everywhere in the effort (his words 2026-12-16 10:53 MT:
"In the example of Eb/N0, this is a single unit of measurement. The app detects just the N0 but I don't have a way of
saying this is part of Eb/N0 and any subsequent search needs to know this. only if N0 appears alone can it then become a
candidate."). Fictional content (the Kestrel program); generic engineering units."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrheld as H
import acrparts as AP
import acrdrafts as AD
import acrfix as AF
import effort as E

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as f:
    f.write("Term,Definition,Category,Action\nN0,Noise power spectral density,Unit,Include\n"
            "KGS,Kestrel Ground Station,Acronym,Include\ndB,decibel,Unit,Include\n")


class _L:
    def __init__(self, rows):
        self.rows = rows


class _S:
    def __init__(self, rows, forms=None):
        self.effort = _L(rows)
        self.forms = forms or {}
        self.results, self.parts, self.last_scan = {}, {}, None

    def save(self):
        pass


def row(kind="Unit", status=E.IN, alts=""):
    return {"Type": kind, "Status": status, "Definition": "", "Alt forms": alts}


def read(text, s, label="Kestrel_Tech.docx (section 'x', para 1-1)", out=None):
    H.use(s)
    out = {} if out is None else out
    A.match_chunks(out, [(label, text)] if isinstance(text, str) else text, A.build_matcher())
    return out


TEXT = "The KGS link holds Eb/N0 at 9 dB. Later the N0 of the receiver is set."
s = _S({"Eb/N0": row()})
got = read(TEXT, s)
check("a term on the effort list is found by its letters: Eb/N0", got.get("Eb/N0", {}).get("count") == 1, got.keys())
check("... as a find of its row's type (Unit)", got.get("Eb/N0", {}).get("category") == "Unit (Candidate)", got.get("Eb/N0"))
check("N0 inside Eb/N0 is not a find of N0; N0 written alone still is (one find)", got.get("N0", {}).get("count") == 1, got.get("N0"))
only = read("The link holds Eb/N0 at 9 dB.", s)
check("with N0 only inside Eb/N0, N0 is not found at all", "N0" not in only and "Eb/N0" in only, sorted(only))
plain = read("The link holds Eb/N0 at 9 dB.", None)
check("with no effort open (today's reading): N0 is found inside Eb/N0", "N0" in plain and "Eb/N0" not in plain, sorted(plain))
other = read("The link holds Eb/N0 at 9 dB.", _S({"Eb/N0": row(status=E.NOT)}))
check("Not a term on the list: nothing held, N0 inside it is found again", "N0" in other and "Eb/N0" not in other, sorted(other))
both = read("Eb/N0 and C/N0 are both kept above 9 dB.", _S({"Eb/N0": row(), "C/N0": row()}))
check("C/N0 holds its N0 too: both found, N0 not", both.get("Eb/N0", {}).get("count") == 1 and both.get("C/N0", {}).get("count") == 1
      and "N0" not in both, sorted(both))
alt = read("Some authors write Eb/No for it.", _S({"Eb/N0": row(alts="Eb/No")}))
check("another writing of the term on its row (Eb/No) is held too", alt.get("Eb/No", {}).get("count") == 1, sorted(alt))
case = read("The link holds EB/N0 at 9 dB.", s)
check("matched as written, letter case included: EB/N0 is not Eb/N0 (N0 found there)", "Eb/N0" not in case and "N0" in case, sorted(case))
same = read(TEXT, _S({"KGS": row("Acronym")}))
base = read(TEXT, None)
check("a term with no pieces (KGS) changes nothing in the read", {k: v.get("count") for k, v in same.items()}
      == {k: v.get("count") for k, v in base.items()}, (sorted(same), sorted(base)))
check("a term in the database and on the list is still known from the database (in_db)",
      read("Eb/N0 here.", _S({"N0": row()})).get("N0", {}).get("in_db") is True)

# every page, every file, every later draft: two files, two pages
labels = [("Kestrel_Tech.docx (section 'x', para 1-1)", "Eb/N0 is 9 dB."),
          ("Kestrel_Tech_Draft2.docx (section 'x', para 4-1)", "We keep Eb/N0 high."),
          ("Kestrel_Customer.pdf (p.7)", "Eb/N0 shall exceed 9 dB.")]
many = read(labels, s)
check("held on every page and file, the customer's text and a later draft too", many.get("Eb/N0", {}).get("count") == 3
      and len(many["Eb/N0"]["locations"]) == 3 and "N0" not in many, many.get("Eb/N0"))

# first use: N0 inside Eb/N0 is not N0's first use
fu = read([("Kestrel_Tech.docx (section 'x', para 1-1)", "Eb/N0 is 9 dB."),
           ("Kestrel_Tech.docx (section 'x', para 2-1)", "Eb/N0 and the noise power spectral density (N0) are set.")], s)
u = (fu.get("N0", {}).get("first_use") or {}).get("Kestrel_Tech.docx") or {}
check("first use of N0 is where N0 stands alone, spelled out, not inside Eb/N0", u.get("defined") is True
      and "para 2-1" in u.get("loc", ""), u)

# the draft checks: a use of N0 inside Eb/N0 is not a use
H.use(s)
check("a draft's uses of N0 leave out Eb/N0", AD._uses("N0", "Eb/N0 and N0 and N0s") == [10, 17], AD._uses("N0", "Eb/N0 and N0 and N0s"))
check("... and Word's first-use check the same", [m.start() for m in AF._term_rx("N0").finditer("Eb/N0, N0")] == [7])
check("... the front piece too (Eb in Eb/N0)", AD._uses("Eb", "Eb/N0 then Eb") == [11], AD._uses("Eb", "Eb/N0 then Eb"))
H.use(None)
check("with no effort open the draft checks count as before", AD._uses("N0", "Eb/N0 and N0") == [3, 10])

# what holds: pieces only
check("holds: a slash, a hyphen, a space, a digit before a letter", all(H.holds(t) for t in ("Eb/N0", "OC-N", "Wi Fi", "3QRX"))
      and not any(H.holds(t) for t in ("KGS", "DoD", "N0", "dB")))

# the old place ties widen: a part tied by place whose whole is on the list is not moved by place any more
s2 = _S({"Eb/N0": row()})
page = "Kestrel_Tech.docx p.3"
s2.results = {"N0": {"count": 1, "locations": [page + " (para 2)"], "status": "Needs Review"},
              "Eb/N0": {"count": 1, "locations": [page + " (para 1)"]}}
s2.parts = {"N0": {"whole": "Eb/N0", "places": [AP.place(page)]}}
AP.apply_parts(s2, after_read=True)
check("a place tie whose whole is on the list: N0 alone on that page stays N0's own", s2.results["N0"].get("part_of") is None
      and s2.results["N0"]["count"] == 1, s2.results["N0"])
s3 = _S({})
s3.results = {"N0": {"count": 1, "locations": [page]}, "Eb/N0": {"count": 1, "locations": [page]}}
s3.parts = {"N0": {"whole": "Eb/N0", "places": [AP.place(page)]}}
AP.apply_parts(s3, after_read=True)
check("... a whole not on the list keeps working by place, as before", s3.results["N0"].get("part_of") == "Eb/N0", s3.results["N0"])

s7 = _S({"Eb/N0": row()})
s7.results = {"N0": {"count": 1, "locations": [page + " (para 2)"]}, "Eb/N0": {"count": 1, "locations": [page + " (para 1)"]}}
s7.parts = {"N0": {"whole": "Eb/N0", "places": [AP.place(page)]}}
AP.apply_parts(s7)
check("... before a read (Add selected's tie here) the place tie still moves at once", s7.results["N0"].get("part_of") == "Eb/N0",
      s7.results["N0"])

# Add selected as a term: the pieces move at once, from the text the last read kept
s4 = _S({"Eb/N0": row()})
L1, L2, L3 = "Kestrel_Tech.docx (p.1)", "Kestrel_Tech.docx (p.2)", "Kestrel_Tech.docx (p.3)"
s4.last_scan = {"cache": {"x": {"chunks": [[L1, "Eb/N0 is 9 dB"], [L2, "keep Eb/N0 and N0"], [L3, "N0 alone"]]}}}
s4.results = {"N0": {"count": 3, "locations": [L1, L2, L3]}, "Eb/N0": {"count": 0, "locations": [L1], "manual": True}}
moved = H.hold_now(s4, "Eb/N0")
check("added from a highlight: N0's finds inside Eb/N0 move to it at once", moved == {"N0": 2}
      and s4.results["N0"]["count"] == 1 and s4.results["N0"]["locations"] == [L2, L3], (moved, s4.results["N0"]))
check("... Eb/N0 gets the places it is written, and its count", s4.results["Eb/N0"]["locations"] == [L1, L2] and s4.results["Eb/N0"]["count"] == 2,
      s4.results["Eb/N0"])
s5 = _S({"Eb/N0": row()})
s5.last_scan = {"cache": {"x": {"chunks": [[L1, "Eb/N0 is 9 dB"]]}}}
s5.results = {"N0": {"count": 1, "locations": [L1]}, "Eb/N0": {"count": 0, "locations": [L1]}}
H.hold_now(s5, "Eb/N0")
check("... a piece with no find left alone is part of the whole", s5.results["N0"].get("part_of") == "Eb/N0"
      and s5.results["N0"]["status"] == "Part of Eb/N0", s5.results["N0"])
s6 = _S({"Eb/N0": row()})
s6.results = {"N0": {"count": 1, "locations": [L1]}}
check("... with no text kept (the app restarted) nothing moves now; the next read holds it", H.hold_now(s6, "Eb/N0") == {}
      and s6.results["N0"]["count"] == 1)

s7 = _S({"QVRA": row("Acronym"), "Eb/N0": row()}, forms={"QVRA-8": "QVRA"})
H.use(s7)
check("a form tied to a term (QVRA-8 of QVRA) is a use of that term, not a hold on it",
      H.outside("QVRA", "QVRA-8 and QVRA-15 then QVRA") == [0, 11, 24] and H.outside("N0", "Eb/N0 and N0") == [10],
      (H.outside("QVRA", "QVRA-8 and QVRA-15 then QVRA"), H.outside("N0", "Eb/N0 and N0")))

H.use(None)
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
