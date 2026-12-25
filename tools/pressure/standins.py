"""Away from Windows only: what the PC has and the cloud has not, stood in for so the pages can be drawn and read.

- Word, Excel and PowerPoint making the PDF copy of a file: LibreOffice. Its pages can break a line or two away from
  Word's, so a page number from it is never scored closer than one page.
- The shipped reader's Tesseract: the system's Tesseract of the same major version, with the app's own language files
  where the repository holds them. docTR's second reading is not there, so a picture's score here is a floor.

On Windows nothing is replaced. The report names what ran on a stand-in."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading

USED = []
_one = threading.Lock()                          # LibreOffice opens one copy of itself for each profile


def before(run):
    """Before the app loads: the reader's folder."""
    if sys.platform.startswith("win") or os.environ.get("AH_TESSERACT_DIR"):
        return
    exe = shutil.which("tesseract")
    if not exe:
        return
    d = os.path.join(run, "tesseract")
    os.makedirs(d, exist_ok=True)
    link = os.path.join(d, "tesseract.exe")
    if not os.path.lexists(link):
        os.symlink(exe, link)
    data = next((p for p in ("/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tessdata") if os.path.isdir(p)), None)
    if data and not os.path.lexists(os.path.join(d, "tessdata")):
        shutil.copytree(data, os.path.join(d, "tessdata"))
    os.environ["AH_TESSERACT_DIR"] = d
    USED.append("Tesseract from the system, no docTR")


def after():
    """Once the app's modules can be imported: the page copies."""
    if sys.platform.startswith("win") or not shutil.which("soffice"):
        return
    import office_pdf as OP

    def run(_cmd, env, timeout, stop=None, **_k):
        said = b""
        for pair in env["SK_LIST"].split("\n"):
            if stop is not None and stop():
                return OP._STOPPED
            src, out = pair.split("\t")
            with _one, tempfile.TemporaryDirectory() as t:
                p = subprocess.run(["soffice", "-env:UserInstallation=file://" + t + "/profile", "--headless", "--convert-to",
                                    "pdf", "--outdir", t, src], capture_output=True, timeout=timeout)
                made = [f for f in os.listdir(t) if f.lower().endswith(".pdf")]
                if made:
                    shutil.move(os.path.join(t, made[0]), out)
                else:
                    said += p.stderr[-300:] + b"\n"
        return said
    OP._run = run
    OP.available = lambda: True
    USED.append("LibreOffice for Word, Excel and PowerPoint page copies")
