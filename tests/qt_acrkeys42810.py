"""4.281.0 offscreen: no key on the acronym tool until one is set, and no hover names a key that does nothing. His words,
2026-12-21: "I also noticed that in the hover text, it mentions some keys to do things more quickly, but when I attempted
those, they don't work. I think I need to remove the key text in the hovers and just verify that assigning hotkeys to some
actions is still available in the settings. I don't want them assigned by default, and I just don't want the text in the
hover to confuse people if they're not assigned. Right now, I tried hitting X, for instance, on one of the actions."
Found: X was made on the page view only, so it did nothing once a click in the term list beside the page had the focus.
Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_Card_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and test the KTVX-8 link under the HZ27 plan."),
    ("2. DELIVERY", "The ZQPM unit ships with one KTVX-8 cable.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
from skqt import decidecard as DD, acrmargin as MG
from skqt import acrdecide


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar) and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


import re
import keys as K
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget, QApplication as QA
from skqt import acrkeys as AK
import warnings

s.results["ZQPM"].update(client_definitions=["Kestrel Quarter Plan Monitor"], client_sources=["Kestrel Acronym List.xlsx"],
                         in_db=True, definitions=["Kestrel Quick Power Module"])
show("SCOPE")
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    w.activateWindow(); QA.setActiveWindow(w)
pressed = []
real_press = acrdecide.press
acrdecide.press = lambda op_, f_, kind, *a, **k: pressed.append(kind)
# a key named in words: "(X)", "(key X)", "Key: X", "Keys: 1 to 4", "press its number", "(Enter)" after a word
NAMED = re.compile(r"(?<!Likely Ordinary Words )\((key )?([A-Z0-9]|Enter|Esc|F\d{1,2})\)|(?<!Color )\bKeys?: |press (its|a) (number|key)|\b[A-Z0-9] = ")   # 4.291.0 (PN-A): the Color Key is a part, not a key; 4.365.0 (OG-A): the group's count is a count


def words_shown(root):
    out = []
    for x in [root] + root.findChildren(QWidget):
        try:
            tx = x.text() if callable(getattr(x, "text", None)) else ""
        except Exception:                                # noqa: BLE001  a widget whose text() wants arguments
            tx = ""
        out += [t for t in (x.toolTip(), tx) if t]
    return out


def pick_card():
    b = pick("ZQPM"); MG.place(op); app.processEvents()
    activate()
    return b


def activate():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        w.activateWindow(); QA.setActiveWindow(w); app.processEvents()
    QTest.qWaitForWindowActive(w, 500)


b = pick_card()
named = [t for t in words_shown(b) if NAMED.search(str(t))]
check("no hover or words on the card name a key while none is set", not named, named)
named = [t for t in words_shown(ap) if NAMED.search(str(t))]
check("... nor anywhere on the Acronyms page", not named, named[:6])
letters = sorted({sc.key().toString() for sc in ap.findChildren(QShortcut) if sc.key().toString()
                  and sc.key().toString() not in ("Return", "Enter", "Esc") and "Ctrl+" not in sc.key().toString()})
check("no letter or number key on the Acronyms page by default (Enter and Esc stay, as in Windows)", not letters, letters)

b.main.setFocus(); app.processEvents()
check("(the card has the focus)", QA.focusWidget() is b.main, type(QA.focusWidget()).__name__)
QTest.keyClick(b.main, Qt.Key_X); app.processEvents()
check("X does nothing by default", not pressed, pressed)

rows = {n: (wh, k) for n, wh, _t, k, _c in K.rows()}
acr = [n for n in rows if n.startswith(K.ACR)]
check("Settings > Keyboard shortcuts lists the acronym tool's actions, on Acronyms, each with no key",
      len(acr) >= 15 and all(rows[n] == (K.ACRONYMS, "") for n in acr)
      and {"acr:not", "acr:add", "acr:review", "acr:fix", "acr:meaning1"} <= set(acr), [(n, rows[n]) for n in acr][:4])
sp = w.settings_page
kc = sp.keys_card
kc.fill()
shown = [kc.t.item(r, 0).text() for r in range(kc.t.rowCount()) if kc.t.item(r, 1).text() == K.ACRONYMS]
check("... and the Settings list shows them", "Not a term: This effort (Not text on a doubtful reading)" in shown
      and "Tag: Author Review" in shown, shown[:5])
check("a key alone may be set for an acronym action (it never acts while typing)", K.set_key("acr:not", "X")[0] == "set"
      and K.key("acr:not") == "X")
check("... and it is made on the page at once", any(sc.key().toString() == "X" for sc in ap.acr_keys))

b = pick_card()
r0 = next(r for r in range(ap.table.rowCount()) if ap.terms[r] == "ZQPM")
QTest.mouseClick(ap.table.viewport(), Qt.LeftButton, Qt.NoModifier, ap.table.visualItemRect(ap.table.item(r0, 0)).center())
app.processEvents()
activate()                                               # offscreen, opening the card leaves no window active
ap.table.setFocus(); app.processEvents()
check("(the term list beside the page has the focus)", QA.focusWidget() is ap.table, type(QA.focusWidget()).__name__)
QTest.keyClick(ap.table, Qt.Key_X); app.processEvents()
check("once set, X marks Not a term with the focus in the list beside the page (it did nothing there before)",
      pressed == ["not"], pressed)
pressed.clear()
b = pick_card()
b.main.setFocus(); app.processEvents()
QTest.keyClick(b.main, Qt.Key_X); app.processEvents()
check("... and with the focus on the card", pressed == ["not"], pressed)
pressed.clear()
b = pick_card()
b.typed.setFocus(); app.processEvents()
QTest.keyClick(b.typed, Qt.Key_X); app.processEvents()
check("... but never while typing in a box (the X is typed)", not pressed and "x" in b.typed.text().casefold(), (pressed, b.typed.text()))
b = pick_card()
eff = b.why.get("effort") if hasattr(b, "why") else None
check("the hover of This effort names the key once it is set", eff is not None and eff.toolTip().endswith("Key: X."),
      eff.toolTip() if eff is not None else None)
K.clear("acr:not"); app.processEvents()
b = pick_card()
check("... and names none once it is cleared", not b.why["effort"].toolTip().endswith("Key: X."), b.why["effort"].toolTip())
check("a key with Ctrl is allowed too", K.set_key("acr:review", "Ctrl+Shift+R")[0] == "set")
b = pick_card()
check("... and named on Author review's hover", b.b_later.toolTip().endswith("Key: Ctrl+Shift+R."), b.b_later.toolTip())
K.reset()
acrdecide.press = real_press

# the words in the code: no key named in the acronym tool's hovers and labels
import ast
src = [os.path.join(os.path.dirname(HERE), "skqt", f) for f in os.listdir(os.path.join(os.path.dirname(HERE), "skqt"))
       if f.startswith(("acr", "decidecard", "notwhy", "draftacr", "firstuse", "addparts", "effortlist"))]
bad = []
for p in src:
    tree = ast.parse(open(p, encoding="utf-8").read())
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and NAMED.search(n.value):
            bad.append(f"{os.path.basename(p)}:{n.lineno} {n.value[:60]!r}")
check(f"no words in the acronym tool's code name a key ({len(src)} files)", len(src) > 30 and not bad, bad[:8])
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
