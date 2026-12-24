"""GR1: Graphics Review builds as its own slim program. build.ps1 -App review hands over to tools/build_review.ps1,
which builds GraphicsReview.spec and runs Stationkeeper's checks on it (its self test, the leak and slim checks, the
core check, the network audit, Defender, the release guard). The spec names every module of the program and leaves out
the engine and the heavy packages. With SK_TEST_REVIEW_BUILD=1 the program is also built here with PyInstaller (in a
temporary folder) and its self test run, as the PC build does."""
import ast, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


build = open(os.path.join(ROOT, "build.ps1"), encoding="utf-8").read()
check("build.ps1 takes -App review and hands over to tools\\build_review.ps1",
      "ValidateSet('user', 'training', 'review')" in build and "tools\\build_review.ps1" in build)
br = open(os.path.join(ROOT, "tools", "build_review.ps1"), encoding="utf-8").read()
for what, pat in (("its self test", "--selftest"), ("the network audit", "network_audit.py"), ("the core check", "check_core.py"),
                  ("the release guard", "release_guard.py"), ("Defender", "MpCmdRun"), ("the leak check", "LEAK CHECK FAILED"),
                  ("the slim check", "SLIM CHECK FAILED"), ("the versioned zip", '$zip = "${prefix}_$ver.zip"')):
    check(f"build_review.ps1 runs {what}", pat in br)
# His words 2026-12-22: "change the zip name for the author tools to include the word Authors or lite", then
# "Rename the graphics zip"
prefix = re.search(r"^\$prefix = '([^']+)'", br, re.M)
check("the zip, its folder and its SBOM say Authors", prefix and prefix.group(1) == "Graphics_Review_Authors", prefix and prefix.group(1))
check("the checksum file keeps the name the release scripts commit", "Out-File -Encoding ascii 'Graphics_Review_SHA256.txt'" in br)
check("a build clears the zips and SBOMs under the old name too", "'Graphics_Review', $prefix" in br)
readme = open(os.path.join(ROOT, "README.txt"), encoding="utf-8").read()
check("the README names the zip as it ships", "Graphics_Review_Authors_<version>.zip" in readme and "Graphics_Review_<version>.zip" not in readme)
spec = open(os.path.join(ROOT, "GraphicsReview.spec"), encoding="utf-8").read()
tree = ast.parse(spec)
hidden = excludes = None
for n in ast.walk(tree):
    if isinstance(n, ast.keyword) and n.arg == "hiddenimports":
        hidden = ast.literal_eval(n.value)
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "EXCLUDES":
        excludes = ast.literal_eval(n.value)
mods = {"skqt." + f[:-3] for f in os.listdir(os.path.join(ROOT, "skqt"))
        if f.startswith("gr") and f.endswith(".py") and f != "graphicspage.py"}
check("the spec names every module of the program", hidden and mods | {"grmodel", "grjoin", "grstore", "skreviewfile", "netguard"}
      <= set(hidden), (mods, hidden))
check("the spec starts graphicsreview_main.py", "['graphicsreview_main.py']" in spec)
check("the spec keeps every picture kind's reader", all(k in spec for k in ("qjpeg", "qgif", "qwebp", "qtiff", "qsvg")))
check("the spec leaves out the engine and the heavy packages", excludes and {"app_gui", "pypdfium2", "numpy", "PIL", "openpyxl",
      "onnxruntime", "PySide6.QtNetwork", "ssl"} <= set(excludes), excludes)
check("the spec has no Qt networking or TLS", "qt6network" in spec and "plugins\\\\tls" in spec)

if os.environ.get("SK_TEST_REVIEW_BUILD") == "1":
    tmp = tempfile.mkdtemp()
    pyi = shutil.which("pyinstaller") or os.path.join(os.path.dirname(sys.executable), "pyinstaller")
    p = subprocess.run([pyi, "--noconfirm", "--clean", "--distpath", os.path.join(tmp, "dist"), "--workpath",
                        os.path.join(tmp, "work"), "GraphicsReview.spec"], cwd=ROOT, capture_output=True, text=True, timeout=900)
    check("PyInstaller builds it", p.returncode == 0, p.stderr[-1500:])
    exe = os.path.join(tmp, "dist", "GraphicsReview", "GraphicsReview" + (".exe" if os.name == "nt" else ""))
    rep = os.path.join(tmp, "selftest.txt")
    q = subprocess.run([exe, "--selftest", rep], capture_output=True, text=True, timeout=120,
                       # the slim Windows program carries only the windows platform
                       env=dict(os.environ, QT_QPA_PLATFORM="windows" if os.name == "nt" else "offscreen", SK_REVIEW_HOME=os.path.join(tmp, "home")))
    got = open(rep, encoding="utf-8").read() if os.path.isfile(rep) else q.stderr[-800:]
    check("the built program passes its self test without the engine", q.returncode == 0 and "PASS" in got and "engine not loaded" in got, got)
    inside = [os.path.relpath(os.path.join(d, f), tmp) for d, _ds, fs in os.walk(os.path.join(tmp, "dist")) for f in fs]
    check("no file of the engine or its readers was built in", not [f for f in inside if re.search(r"tesseract|doctr|\.onnx|pdfium|numpy|onnxruntime|openpyxl|QtNetwork|Qt6Network", f, re.I)],
          [f for f in inside if re.search(r"tesseract|doctr|\.onnx|pdfium|numpy|onnxruntime|openpyxl|QtNetwork|Qt6Network", f, re.I)][:8])
    shutil.rmtree(tmp, ignore_errors=True)
else:
    print("SKIP: the PyInstaller build (set SK_TEST_REVIEW_BUILD=1; the PC build runs it through build.ps1 -App review)")

n = sum(checks)
print(f"REVIEW BUILD {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
