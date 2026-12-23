"""4.306.1 (open item D39): the watch for a window that stops answering never reads another thread's stack while that
thread runs. Python's own watchdog did, and it ended the program when a start took more than five seconds. The watch's
thread now reads the stacks while it holds Python's lock, so no thread moves under it."""
import json, os, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
os.environ["AH_TEST"] = "1"
import diag, diagwatch as DW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---------------------------------------------------------------- a busy window, read many times
BUSY = '''
import marshal, os, sys, threading, time
sys.path.insert(0, sys.argv[1])
import diag, diagwatch as DW
diag.OFF = False
diag.LOG_DIR = sys.argv[2]
DW.HANG = 0.00005
blob = marshal.dumps(compile("def g(n):\\n return n if n < 1 else g(n - 1)\\ng(6)\\n", "x", "exec"))
def busy():
    while True:
        exec(marshal.loads(blob), {})
sys.setswitchinterval(0.0001)
threading.Thread(target=busy, daemon=True).start()
DW.start()
t = time.time()
while time.time() - t < 6:
    time.sleep(0.0004); DW.beat()
print("still running", flush=True)
os._exit(0)
'''
tmp = tempfile.mkdtemp()
env = dict(os.environ, PYTHONMALLOC="malloc", MALLOC_PERTURB_="165")     # memory given back is not left readable
runs = [subprocess.Popen([sys.executable, "-c", BUSY, ROOT, tempfile.mkdtemp()], env=env, stdout=subprocess.PIPE, text=True) for _ in range(2)]
ends = [(p.communicate(timeout=120)[0].strip(), p.returncode) for p in runs]
check("a busy program read again and again keeps running", ends == [("still running", 0)] * 2, ends)

# ---------------------------------------------------------------- what is written while the window is away
logs = os.path.join(tmp, "logs")
diag.OFF = False
diag.setup(logs, "4.306.1")
raw = os.path.join(logs, "hang_raw.txt")


def hangs():
    p = os.path.join(logs, "events.jsonl")
    ev = [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.isfile(p) else []
    return [e for e in ev if e["area"] == "hang"]


old, DW.HANG = DW.HANG, 0.3
before = threading.active_count()
check("the watch starts", DW.start())


def a_long_job():
    end = time.monotonic() + 0.9
    while time.monotonic() < end:
        pass


a_long_job()                                      # busy in Python, as a slow start is
size = os.path.getsize(raw)
check("where the window was is written while it is still away", size > 0)
time.sleep(0.5)
check("... once for one freeze", os.path.getsize(raw) == size)
DW.beat()
h = hangs()
check("the next beat records it, with the job it was in and how long", len(h) == 1 and h[0]["seconds"] >= 1
      and any(f.startswith("test_hangwatch43061.py:") and f.endswith(":a_long_job") for f in h[0]["where"]), h)
check("... and never the watch's own thread", not any("diagwatch.py" in f for f in h[0]["where"]), h)
time.sleep(0.7); DW.beat()
check("a second freeze is a second record", len(hangs()) == 2, len(hangs()))
DW.stop(); time.sleep(0.1)
check("stopped: the thread is gone and so is the empty file", threading.active_count() == before and not os.path.exists(raw),
      (threading.active_count(), before))
check("it can start again", DW.start()); DW.stop()
DW.HANG = old

# a program on its way out has no thread left to tell of: nothing is written, so the next start records nothing
every = tuple(sys._current_frames())
check("no thread to tell of is nothing to write", DW.places(skip=every) == "", repr(DW.places(skip=every)))
n = len(hangs())
END = '''
import sys, time
sys.path.insert(0, sys.argv[1])
import diag, diagwatch as DW
diag.OFF = False; diag.LOG_DIR = sys.argv[2]; DW.HANG = 0.05
real = DW.places
DW.places = lambda skip=(): real(skip=tuple(sys._current_frames()))
DW.start(); time.sleep(0.4)
'''
subprocess.run([sys.executable, "-c", END, ROOT, logs], timeout=60)
DW.start(); DW.stop()
check("... and the next start has no empty record", len(hangs()) == n, hangs()[n:])

# a program that never answered again: its next start records it
with open(raw, "w", encoding="utf-8") as f:
    f.write(DW.places())
n = len(hangs())
DW.start(); DW.stop()
check("a freeze the last run never came back from is recorded at the next start", len(hangs()) == n + 1 and hangs()[-1]["type"] == "found at start"
      and any(x.startswith("test_hangwatch43061.py:") for x in hangs()[-1]["where"]), hangs()[-1:])
diag.shutdown()
print(f"HANGWATCH 43061 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
