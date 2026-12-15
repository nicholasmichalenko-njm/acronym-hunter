"""GR1: Stationkeeper Review is a slim program (Qt and the shared network guard only) and offline from its first line.
Starting it loads none of the engine (app_gui), no PDF, OCR, Word, Excel or picture packages, and the network guard is
the same one Stationkeeper uses (netguard.py): an outward connection, a name lookup and urlopen are refused."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


PROBE = r"""
import os, sys, socket, urllib.request
sys.path.insert(0, os.getcwd())
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import skreview_main
from skqt import skrwin
heavy = sorted(m for m in ("app_gui", "pypdfium2", "numpy", "PIL", "openpyxl", "onnxruntime", "docx", "pptx", "rapidfuzz",
                           "diag", "secure", "imgops", "walknotes", "skqt.pointat", "skqt.modes", "skqt.mainwin") if m in sys.modules)
print("HEAVY", ",".join(heavy))
try:
    socket.create_connection(("192.0.2.1", 80), timeout=1); print("CONNECT open")
except OSError as e:
    print("CONNECT", "refused" if "Offline" in str(e) else "other " + type(e).__name__)
try:
    socket.getaddrinfo("example.com", 80); print("DNS open")
except OSError as e:
    print("DNS", "refused" if "Offline" in str(e) else "other")
try:
    urllib.request.urlopen("http://192.0.2.1/"); print("URL open")
except Exception as e:
    print("URL", "refused" if "Offline" in str(e) else "other")
import netguard
print("SAME", socket.socket.connect is netguard.guarded_connect)
"""
p = subprocess.run([sys.executable, "-c", PROBE], cwd=ROOT, capture_output=True, text=True, timeout=120)
out = dict(line.split(" ", 1) if " " in line else (line, "") for line in p.stdout.splitlines())
check("Stationkeeper Review starts its code without error", p.returncode == 0, p.stderr[-800:])
check("it loads none of the engine or the heavy packages", out.get("HEAVY", "x") == "", out.get("HEAVY"))
check("an outward connection is refused", out.get("CONNECT") == "refused", out)
check("a name lookup is refused", out.get("DNS") == "refused", out)
check("urlopen is refused", out.get("URL") == "refused", out)
check("the guard is netguard's", out.get("SAME") == "True", out)

ENGINE = r"""
import os, sys, socket
sys.path.insert(0, os.getcwd())
import app_gui, netguard
print("SAME", socket.socket.connect is netguard.guarded_connect and socket.getaddrinfo is netguard.guarded_getaddrinfo)
"""
q = subprocess.run([sys.executable, "-c", ENGINE], cwd=ROOT, capture_output=True, text=True, timeout=300,
                   env=dict(os.environ, AH_TEST="1", QT_QPA_PLATFORM="offscreen"))
check("Stationkeeper's engine installs the same guard", "SAME True" in q.stdout, (q.stdout + q.stderr)[-800:])

n = sum(checks)
print(f"REVIEW SLIM {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
