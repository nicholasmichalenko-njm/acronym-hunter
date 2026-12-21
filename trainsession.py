"""Correction sessions (TL2, 4.273.0; reader training direction, "Training library in Stationkeeper", his card 3 of
2026-12-21 09:05 MT, "Both, unsure lines first"): a session takes pictures from files dropped in (pictures, PDFs, Word,
PowerPoint and Excel files) and/or from one or several efforts on this PC, has both readers read them, and shows the
lines least sure first. Each line is confirmed, fixed, marked Not text or skipped; each answer saves one sample, as the
fixes made on the Acronyms page do (efftrain), in the effort it came from or, for a dropped file, in the Training
library's own folder with the sensitivity it was given.

Least sure (Claude's call on the direction page): the lowest reading confidence first; a line Tesseract and docTR read
differently counts as unsure, and a line only docTR found comes before both. A session is kept in session.json in the
Training library folder (its line pictures beside it) after every answer, so it can stop at any time and pick up where
it left off; ending it deletes its pictures. Dropped files are asked their sensitivity once per drop: not set or above
CUI, nothing is read; a file marked above CUI, or a picture whose words are, is left out. Never in SCIF-ready (the SCIF
build leaves this module out). Rules only (No AI); nothing leaves the PC."""
import datetime, hashlib, io, os, re, shutil, zipfile

import efftrain as ET
import trainlib as TL

FILE = "session.json"
PICS = "session_lines"
FORMAT = 1
IMAGES = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif")
OFFICE = (".docx", ".pptx", ".xlsx")
TAKES = IMAGES + (".pdf",) + OFFICE
ANSWERS = ("confirmed", "fixed", "not text", "skipped")
MIN_SIDE = 6                       # a line picture smaller than this is not worth a look
PAGE_TEXT = 40                     # a PDF page with this many typed letters is read as text, not as a picture
DPI = 300


def _norm(t):
    return re.sub(r"[^0-9a-z&]", "", str(t or "").lower())


# ------------------------------------------------------------------ the pictures in a file
def pictures(path):
    """[(where, PIL image)]: the file itself when it is a picture; a PDF's pages that have no typed text (scanned), and
    the pictures on its typed pages; the pictures inside a Word, PowerPoint or Excel file."""
    from PIL import Image
    ext = os.path.splitext(path)[1].lower()
    name = os.path.basename(path)
    out = []
    if ext in IMAGES:
        try:
            with Image.open(path) as im:
                out.append((name, im.convert("RGB")))
        except (OSError, ValueError):
            pass
    elif ext == ".pdf":
        out += _pdf_pictures(path, name)
    elif ext in OFFICE:
        try:
            with zipfile.ZipFile(path) as z:
                for m in z.namelist():
                    if "/media/" in m and os.path.splitext(m)[1].lower() in IMAGES:
                        try:
                            with Image.open(io.BytesIO(z.read(m))) as im:
                                out.append((f"{name} ({os.path.basename(m)})", im.convert("RGB")))
                        except (OSError, ValueError, zipfile.BadZipFile):
                            continue
        except (OSError, zipfile.BadZipFile):
            pass
    return [(w, im) for w, im in out if min(im.size) >= 16]


def _pdf_pictures(path, name):
    out = []
    try:
        import pypdfium2 as pdfium
        import pypdfium2.raw as raw
        pdf = pdfium.PdfDocument(path)
    except Exception:
        return out
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            try:
                text = page.get_textpage().get_text_range() or ""
            except Exception:
                text = ""
            if len(text.strip()) < PAGE_TEXT:
                out.append((f"{name} (p.{i + 1})", page.render(scale=DPI / 72.0).to_pil().convert("RGB")))
                continue
            try:
                objs = list(page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=5))
            except Exception:
                objs = []
            for k, o in enumerate(objs):
                try:
                    out.append((f"{name} (p.{i + 1}, picture {k + 1})", o.get_bitmap(render=True).to_pil().convert("RGB")))
                except Exception:
                    continue
    finally:
        try:
            pdf.close()
        except Exception:
            pass
    return out


def effort_files(root):
    """The newest version of every document in an effort's Documents that the session can read pictures from."""
    import docversions as DV
    try:
        lib = DV.Library(os.path.join(root, "documents")).load()
    except Exception:
        return []
    out = []
    for d in lib.all:
        v = (d.get("versions") or [None])[-1]
        p = (v or {}).get("path", "")
        if p and os.path.splitext(p)[1].lower() in TAKES and os.path.isfile(p) and p not in out:
            out.append(p)
    return out


# ------------------------------------------------------------------ reading a picture
def _png(im):
    b = io.BytesIO()
    im.save(b, format="PNG")
    return b.getvalue()


def first_reader(im):
    """The scan's own reading of a picture: [(box, text, confidence 0-1, how)] (app_gui.scan_readings)."""
    import app_gui as A
    return A.scan_readings(_png(im))


def second_reader(im):
    """docTR's lines of the picture, [(box, text)], or None where docTR is off on this PC."""
    import app_gui as A
    import numpy as np
    if not A.doctr_active():
        return None
    try:
        lines = A.get_doctr().read(np.asarray(im.convert("RGB")))
    except Exception:
        return None
    out = []
    for ln in lines or []:
        xs = [p[0] for p in ln[0]]; ys = [p[1] for p in ln[0]]
        out.append(((min(xs), min(ys), max(xs), max(ys)), str(ln[1])))
    return out


def _overlap(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return w * h / max(1.0, (a[2] - a[0]) * (a[3] - a[1]))


def read_lines(im, read=None, second=None):
    """The lines of one picture, each {box, read, other, score}: score is how sure the readers are (0 least sure): the
    first reader's confidence, halved where docTR read the same place differently; a line only docTR found scores 0.
    read and second (tests): the readers."""
    read = first_reader if read is None else read
    second = second_reader if second is None else second
    out = []
    for box, text, conf, how in read(im) or []:
        text = " ".join(str(text or "").split())
        if not text:
            continue
        if how == "second reader":
            out.append({"box": tuple(box), "read": text, "other": text, "score": 0.0})
        else:
            out.append({"box": tuple(box), "read": text, "other": "", "score": float(conf)})
    two = second(im)
    if two:
        for ln in out:
            if ln["other"]:
                continue
            near = [t for b, t in two if _overlap(ln["box"], b) > 0.3 or _overlap(b, ln["box"]) > 0.3]
            said = " ".join(near)
            if near and _norm(said) != _norm(ln["read"]):
                ln["other"] = said
                ln["score"] = round(ln["score"] / 2, 4)
    return out


def _cut(im, box):
    w, h = im.size
    x0, y0, x1, y1 = [int(round(c)) for c in box]
    return im.crop((max(0, x0 - 4), max(0, y0 - 4), min(w, x1 + 4), min(h, y1 + 4))).copy()


# ------------------------------------------------------------------ a session
class Session:
    """One correction session, kept in the Training library folder of data_dir."""

    def __init__(self, data_dir):
        self.data_dir = data_dir
        self.folder = TL.loose_root(data_dir)
        self.lines = []
        self.sources = []
        self.made = ""
        self.left_out = []                # files not read: their sensitivity above CUI

    @property
    def path(self):
        return os.path.join(self.folder, FILE)

    def load(self):
        """The session kept on this PC, or False when there is none."""
        import workspace as W
        d = W.read_json(self.path, None)
        if not isinstance(d, dict) or not d.get("lines"):
            return False
        self.lines, self.sources, self.made = list(d["lines"]), list(d.get("sources", [])), d.get("made", "")
        return True

    def save(self):
        import workspace as W
        os.makedirs(self.folder, exist_ok=True)
        W.write_json(self.path, {"format": FORMAT, "made": self.made, "sources": self.sources, "lines": self.lines})

    def start(self, files=(), level=-1, efforts=(), read=None, second=None, step=None, stop=None):
        """Read the pictures of files (dropped in, with the sensitivity level they were given) and of efforts
        ([(name, samples folder)], already allowed by trainlib.sources); keep their lines least sure first. A file
        marked above CUI, or a picture whose words are, is left out. step(fraction, what) shows progress; stop() True
        ends the reading early (what was read is kept). Returns how many lines."""
        import sensitivity as S
        import secure
        if secure.ACTIVE:
            return 0
        self.end()
        self.made = datetime.datetime.now().isoformat(timespec="seconds")
        jobs = []
        if files:
            if not S.training_ok(level):
                return 0
            for p in files:
                try:
                    lv = max(level, S.of_document(p)["level"])
                except Exception:
                    lv = level
                if not S.training_ok(lv):
                    self.left_out.append(os.path.basename(p))
                    continue
                jobs.append((p, self.folder, lv))
            self.sources.append({"from": TL.LOOSE, "files": len(files), "level": S.name(level)})
        for name, root in efforts:
            fs = effort_files(root)
            jobs += [(p, root, None) for p in fs]
            self.sources.append({"from": name, "files": len(fs)})
        os.makedirs(os.path.join(self.folder, PICS), exist_ok=True)
        for k, (p, root, lv) in enumerate(jobs):
            if stop is not None and stop():
                break
            if step is not None:
                step(k / max(1, len(jobs)), os.path.basename(p))
            for where, im in pictures(p):
                got = read_lines(im, read, second)
                try:
                    if S.markings([g["read"] for g in got])[0] > S.TRAINING_MAX:
                        continue
                except Exception:
                    pass
                for g in got:
                    pic = _cut(im, g["box"])
                    if min(pic.size) < MIN_SIDE:
                        continue
                    key = hashlib.sha1(f"{root}|{where}|{g['box']}|{g['read']}".encode("utf-8")).hexdigest()[:12]
                    if any(x["key"] == key for x in self.lines):
                        continue
                    pic.save(os.path.join(self.folder, PICS, key + ".png"), format="PNG")
                    self.lines.append({"key": key, "root": root, "level": lv, "where": where, "read": g["read"],
                                       "other": g["other"], "score": g["score"], "answer": ""})
        self.lines.sort(key=lambda x: x["score"])
        if self.lines:
            self.save()
        if step is not None:
            step(1.0, "")
        return len(self.lines)

    def picture(self, line):
        return os.path.join(self.folder, PICS, line["key"] + ".png")

    def next(self):
        """The next line to answer, least sure first: an unanswered one, then the skipped ones again; None when done."""
        for want in ("", "skipped"):
            for x in self.lines:
                if x["answer"] == want and os.path.isfile(self.picture(x)):
                    return x
        return None

    def left(self):
        return sum(1 for x in self.lines if x["answer"] in ("", "skipped"))

    def done(self):
        return sum(1 for x in self.lines if x["answer"] in ("confirmed", "fixed", "not text"))

    def answer(self, key, how, text=""):
        """Confirm, fix (with text), Not text or Skip one line. The first three save one sample where the line came
        from; the session is kept after every answer. Returns the sample, True for a skip, or None."""
        from PIL import Image
        x = next((y for y in self.lines if y["key"] == key), None)
        if x is None or how not in ANSWERS:
            return None
        if x["root"] != self.folder and not os.path.isdir(x["root"]):
            return None                                  # its effort was removed since the session began
        if how == "skipped":
            x["answer"] = "skipped"
            self.save()
            return True
        text = " ".join(str(text or "").split())
        if how == "fixed" and not text:
            return None
        if how == "fixed" and text == x["read"]:
            how = "confirmed"
        kind = {"confirmed": "confirmed", "fixed": "misread", "not text": "not text"}[how]
        right = {"confirmed": x["read"], "fixed": text, "not text": ""}[how]
        try:
            with Image.open(self.picture(x)) as im:
                crop = im.convert("RGB")
        except (OSError, ValueError):
            return None
        extra = {"level": x["level"]} if x["root"] == self.folder else None
        got = ET.add_at(x["root"], kind, x["read"], right, [x["where"]], crop, extra)
        if got is not None:
            x["answer"] = how
            self.save()
        return got

    def end(self):
        """End the session: its line pictures and its file are deleted (the samples it saved stay)."""
        shutil.rmtree(os.path.join(self.folder, PICS), ignore_errors=True)
        try:
            os.remove(self.path)
        except OSError:
            pass
        self.lines, self.sources, self.left_out = [], [], []
