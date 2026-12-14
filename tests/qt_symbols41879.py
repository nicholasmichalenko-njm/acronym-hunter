"""4.187.9: any letter can be made subscript or superscript (his words, 2026-12-14 14:07 MT: "I need to be able to sub or
super items myself. I need a sub b and it's not available"), and the symbols are bigger ("The menu for symbols and subs
needs to be bigger text"). A letter with no Unicode subscript or superscript is written _b or ^q (_{bc} for several)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QLineEdit

from skqt import symbols as SY

ok = []


def check(name, cond, info=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name, "" if cond else info)


C = SY.converted
check("sub b: written _b", C("b", "sub") == "_b", C("b", "sub"))
check("sub of several without a form: _{bc}", C("bc", "sub") == "_{bc}", C("bc", "sub"))
check("sub keeps the Unicode form where there is one", C("2", "sub") == "₂" and C("2b", "sub") == "₂_b", C("2b", "sub"))
check("sup q: written ^q", C("q", "sup") == "^q", C("q", "sup"))
check("sup with a form stays Unicode", C("2", "sup") == "²")
check("normal undoes _b, _{bc}, ^q and the Unicode forms", C("X_b", "normal") == "Xb" and C("X_{bc}", "normal") == "Xbc"
      and C("^q₂", "normal") == "q2", (C("X_b", "normal"), C("X_{bc}", "normal"), C("^q₂", "normal")))
check("a letter already marked is not marked twice", C("_b", "sub") == "_b", C("_b", "sub"))
app = QApplication([])
e = QLineEdit("Xb"); e.setSelection(1, 1)
SY.convert("sub", e)
check("the box: X then sub b", e.text() == "X_b", e.text())
p = SY.SymbolPicker()
f = p.buttons[0][1].font() if p.buttons else None
check("the picker's symbols are bigger (20 pt)", f is not None and f.pointSize() >= 20, f and f.pointSize())
check("the picker's tabs and buttons are bigger text", p.tabs.font().pointSize() >= 12, p.tabs.font().pointSize())
_r, bs = SY.tools(QLineEdit())
check("Subscript and Superscript beside a box are bigger text", all(bs[k].font().pointSize() >= 12 for k in ("sub", "sup", "symbols")),
      [bs[k].font().pointSize() for k in bs])
print(f"QT SYMBOLS 41879 {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
