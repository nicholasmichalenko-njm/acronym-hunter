"""4.356.0 (error E30): the window that asks before unsaved work is left ends "Then press Try Again.", so each reason says
first what to do."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import savetrouble as ST
checks = []
DO = ("Put", "Free", "Turn", "Close", "Look")
for k in ("gone", "full", "refused", "open", "other"):
    last = ST.reason(k, "C:/Kestrel").rstrip(".").split(". ")[-1]
    ok = last.startswith(DO); checks.append(ok)
    print("PASS" if ok else "FAIL", k, "ends with a step:", last)
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
