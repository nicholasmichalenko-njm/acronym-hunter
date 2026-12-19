"""4.240.0 (LF1, the look and feel direction, his cards 2026-12-18 20:09 MT "B. Blue and signal"): pages and cards on a
neutral ground (charcoal in dark, near-white in light); the menu stays navy in both; blue marks where you are; orange
(go) marks what to do next and is the main button; type in a clear ramp (page title, section, body, caption). Every
text pair still reads (4.5:1), orange marks reach 3:1 on their ground, and Graphics Review draws from the same tokens."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
from PySide6.QtWidgets import QApplication
from skqt import design as D

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


def rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def neutral(h, most=18):
    """A gray: its red, green and blue within a few steps of each other (a cool gray, not navy: navy #0F1E33 is 36 apart)."""
    c = rgb(h)
    return max(c) - min(c) <= most


for name, t in (("dark", D.DARK), ("light", D.LIGHT)):
    check(f"{name}: the page ground, cards and lines are neutral, not navy",
          all(neutral(t[k]) for k in ("bg", "surface", "surface2", "border", "border_soft", "head_soft", "page")),
          {k: t[k] for k in ("bg", "surface", "surface2", "border", "border_soft", "head_soft", "page")})
    check(f"{name}: the menu stays navy", t["rail"] == "#0F1E33" and not neutral(t["rail"]))
    check(f"{name}: the go color is orange, with dark text on it (4.5:1)", t["go"] == "#F08C00"
          and D.contrast(t["go_fg"], t["go"]) >= 4.5 and D.contrast(t["go_fg"], t["go_hover"]) >= 4.5)
    check(f"{name}: a small orange mark reaches 3:1 on the page and on a card",
          D.contrast(t["go_mark"], t["bg"]) >= 3 and D.contrast(t["go_mark"], t["surface"]) >= 3,
          (round(D.contrast(t["go_mark"], t["bg"]), 2), round(D.contrast(t["go_mark"], t["surface"]), 2)))
    check(f"{name}: the menu's orange dot reaches 3:1 on the navy and on the selected item",
          D.contrast(t["rail_go"], t["rail"]) >= 3 and D.contrast(t["rail_go"], t["rail_sel_bg"]) >= 3)
    check(f"{name}: blue is still the selection and link color", t["accent"] in ("#5B9BEB", "#1F5FAD")
          and D.contrast(t["accent"], t["surface"]) >= 4.5 and D.contrast(t["accent"], t["bg"]) >= 4.5)
    s = D.qss(t)
    prim = s.split('QPushButton[kind="primary"] {')[1].split("}")[0]
    check(f"{name}: the main button is orange with dark text", t["go"] in prim and t["go_fg"] in prim, prim)
    dis = s.split('QPushButton[kind="primary"]:disabled {')[1].split("}")[0] if 'kind="primary"]:disabled' in s else ""
    check(f"{name}: a main button that cannot be used is not orange", dis and t["go"] not in dis, dis)
    orange = [r.split("{")[0].strip() for r in s.split("}") if t["go"] in r or t["go_hover"] in r or t["go_mark"] in r]
    check(f"{name}: nothing in the style is orange but the main button and the next-step marks",
          orange and all('kind="primary"' in sel or "go" in sel.lower() for sel in orange), orange)

check("the type ramp: page title 22 pt bold, section 12, body 10, caption 9",
      D.TYPE["display"] == 22 and D.TYPE["title"] == 12 and D.TYPE["body"] == 10 and D.TYPE["small"] == 9, D.TYPE)
disp = D.qss(D.DARK).split('QLabel[role="display"] {')[1].split("}")[0]
check("... the page title is bold (700)", "font-weight: 700" in disp, disp)
check("a font is chosen: Segoe UI Variable where the PC has it, else Segoe UI",
      D.pick_font(["Arial", "Segoe UI Variable Text", "Segoe UI"]) == "Segoe UI Variable Text"
      and D.pick_font(["Arial", "Segoe UI"]) == "Segoe UI" and D.pick_font([]) == "Segoe UI")

app = QApplication([])
for theme in ("light", "dark"):
    os.environ["SK_THEME"] = theme
    D.apply(app)
    b = D.button("Add documents", "primary"); b.show(); app.processEvents()
    check(f"{theme}: a main button builds", b.isVisible() and b.property("kind") == "primary")
    b.close()

src = open(os.path.join(os.path.dirname(HERE), "skqt", "pathmap.py"), encoding="utf-8").read()
check("Overview: the step you are on is outlined in orange", "2px solid {t['go_mark']}" in src)
src = open(os.path.join(os.path.dirname(HERE), "skqt", "navrail.py"), encoding="utf-8").read()
check("the menu: a step waiting on you is marked in orange", '"now": t["rail_go"]' in src)
from skqt import grstyle as G
check("Graphics Review: the plus is the same orange", G.ORANGE.upper() == D.DARK["go"])
check("Graphics Review: its page and panels are the same charcoal", G.PAGE == D.DARK["bg"] and neutral(G.PAGE))
check("Graphics Review: its Files panel stays the navy menu", G.NAVY == D.DARK["rail"])
n = sum(checks)
print(f"QT LOOKFEEL4240 PASS ({n}/{len(checks)})" if n == len(checks) else f"QT LOOKFEEL4240 FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
