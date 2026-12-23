"""The effort's counts as plain numbers (navsteps.facts, made; 3.96.0). The six steps and "Your next step" this file tested gave
way to the board Where things stand in 4.302.0 (test_standboard43020, qt_standcard43020). Fictional."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import navsteps as NS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class M:
    history = [["2026-11-09 10:00", "x", "(setup)", "setup made: 2 file(s)"]]


check("the setup counts as made once Make the setup wrote it", NS.made(M) and not NS.made(type("E", (), {"history": []})) and not NS.made(None))
f = NS.facts(None)
check("no effort: nothing to read", f["docs"] == 0 and f["reqs"] is None and f["compare"] == 0 and f["reshred"] == 0)
check("the six steps are gone; one thing says where the effort stands", not any(hasattr(NS, n) for n in ("steps", "next_step", "bar", "menu_badge")))

print(f"NAV 400 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
