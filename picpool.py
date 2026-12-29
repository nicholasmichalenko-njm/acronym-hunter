"""Pictures read several at a time (4.119.0; his words 2026-12-05: a large document with images, "fast and seemless").

The scan used to read the pictures of a file one after another. Tesseract runs as its own program (one thread each,
inside the no-network sandbox), so several can run at once. Before a Word, PowerPoint or Excel file is read, every
picture its reader will look at is read here, several at a time, and its text lands in app_gui's picture cache; the
reader then finds each text ready and works as before, in the same order, with the same labels and results. A PDF's
pictures are handed in page by page while the pages are read and collected at the end.

A picture read before with the same reader is not read again: its text is kept with the effort (pictext), so the next
draft of a volume reads only its new or changed pictures. docTR, where installed, reads one picture at a time (a lock
in app_gui); Tesseract's passes run side by side.

workers()                    how many pictures are read at once (AH_PICTURE_WORKERS sets it; else the PC's cores less
                             one, at most 6)
signature() / reset()        the reader's signature, worked out once per scan
kept(key) / keep(key, text)  the text kept with the effort for a picture (key: sha1 of its bytes)
Reader(say)                  .submit(image_bytes) -> key; .finish() waits for all; .close()
prefetch_office(path, ext, say, prefix)    reads a Word, PowerPoint or Excel file's pictures ahead of its reader
Rules only (No AI); nothing leaves the PC."""
import gc, hashlib, os, posixpath, re, zipfile
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

import diag
import pictext

_SIG = [None]
_STATS = {"read": 0, "kept": 0}              # pictures read and pictures taken from what was kept, this scan


def workers():
    env = os.environ.get("AH_PICTURE_WORKERS", "")
    if env.isdigit():
        return max(1, int(env))
    return max(1, min(6, (os.cpu_count() or 2) - 1))


def signature():
    if _SIG[0] is None:
        import app_gui as A
        try:
            _SIG[0] = A.ocr_signature()
        except Exception:                    # noqa: BLE001  no signature: nothing is kept or reused
            diag.swallowed()
            _SIG[0] = ""
    return _SIG[0]


def reset():
    """A new scan, or the reader changed: work the signature out again."""
    _SIG[0] = None
    _STATS.update(read=0, kept=0)


def stats():
    return dict(_STATS)


def kept(key):
    sig = signature()
    got = pictext.get(key, sig) if sig else None
    if got is not None and pictext.poor(key):    # 4.373.0 (PR-2): kept, and still to check by eye
        __import__("app_gui")._POOR[key] = True
    return got


def keep(key, text):
    sig = signature()
    if sig:
        pictext.put(key, sig, text, key in __import__("app_gui")._POOR)


def _read_one(image_bytes):
    """One picture, on a worker thread: (text, readings or None, picture key for the preview or '')."""
    import app_gui as A
    import picreadings as PR
    if PR.active():                          # as read_image_bytes: the readings only when kept for the preview
        text, readings = A._ocr_detail(image_bytes)
        return text, readings, PR.key_of_bytes(image_bytes)
    return A._ocr_raw(image_bytes), None, ""


class Reader:
    """Reads pictures several at a time into app_gui's picture cache."""

    def __init__(self, say=None, label="Reading pictures"):
        import app_gui as A
        self.A, self.say, self.label = A, say, label
        self.pool, self.futs, self.got, self.n, self.done = None, {}, set(), 0, 0
        self.most = workers()
        self.failed = set()                   # 4.122.0: the pictures whose read failed (Could not read, AC4)

    def _known(self, key):
        A = self.A
        if key in A._OCR_CACHE:
            return True
        got = kept(key)
        if got is not None:
            A._OCR_CACHE[key] = got
            _STATS["kept"] += 1
            return True
        return False

    def submit(self, image_bytes):
        key = hashlib.sha1(image_bytes).hexdigest()
        if key in self.futs or self._known(key) or getattr(self.A._typed_only, "kept", False):   # 4.297.0: kept words only
            return key
        if self.pool is None:
            self.gc_was = gc.isenabled()          # as bgwork: no cycle collection on a worker thread (window objects)
            if self.gc_was:
                gc.collect()
                gc.disable()
            self.pool = ThreadPoolExecutor(max_workers=self.most, thread_name_prefix="picture")
        self.futs[key] = self.pool.submit(_read_one, image_bytes)
        self.n += 1
        while sum(1 for f in self.futs.values() if not f.done()) > 3 * self.most:   # hold few pictures in memory
            self._wait_some()
        return key

    def _collect(self, key, fut):
        A = self.A
        try:
            text, readings, pkey = fut.result()
        except A.ScanCancelled:
            raise
        except Exception as e:                # the same as a picture read on its own
            A.log_error("OCR failed on one image")
            A.note_skip("OCR engine", f"OCR failed, so text inside images was not read: {type(e).__name__}: {e}. "
                                      "Details are in the logs folder.")
            A._OCR_CACHE[key] = ""
            self.failed.add(key)
            self._counted()
            return                            # a failed read is not kept: the next check tries the picture again
        A._OCR_CACHE[key] = text
        if readings is not None:
            import picreadings as PR
            A._OCR_READINGS[key] = readings
            PR.put(pkey, readings)
        keep(key, text)
        self._counted()

    def _counted(self):
        _STATS["read"] += 1
        self.done += 1
        if self.say is not None:
            self.say(f"{self.label}, {self.done}/{self.n}...")

    def _wait_some(self):
        self.A.check_cancel()
        pending = [f for f in self.futs.values() if not f.done()]
        if pending:
            wait(pending, timeout=0.25, return_when=FIRST_COMPLETED)
        for key, fut in list(self.futs.items()):
            if fut.done() and key not in self.got:
                self.got.add(key)
                self._collect(key, fut)

    def finish(self):
        """Waits for every picture handed in (the bar moves with each one). Raises ScanCancelled when stopped."""
        try:
            while len(self.got) < len(self.futs):
                self._wait_some()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.pool = None
            if self.gc_was:
                gc.enable()
        pictext.flush()


# Parts each Office reader looks at for pictures (app_gui.extract_docx / extract_pptx / extract_xlsx).
_PARTS = {".docx": re.compile(r"^word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$"),
          ".pptx": re.compile(r"^ppt/(slides/slide|slideLayouts/slideLayout|slideMasters/slideMaster)\d+\.xml$"),
          ".xlsx": re.compile(r"^xl/drawings/drawing\d+\.xml$")}


def office_pictures(z, ext):
    """[(part, target)] for every stored raster picture the reader of this file will read, in file order. A picture
    with an SVG original beside it is left to the reader (the SVG's own text may stand in for it)."""
    import app_gui as A
    want = _PARTS.get(ext)
    if want is None:
        return []
    names = set(z.namelist())
    out, seen = [], set()
    for part in sorted(n for n in names if want.match(n)):
        try:
            root = A._xml(z, part)
        except Exception:                    # noqa: BLE001  the reader says so itself
            continue
        rels = A.zip_rels(z, part)
        rids = []
        for blip in root.iter(A._q("a", "blip")):
            if A._in_fallback(blip) or next(blip.iter("{%s}svgBlip" % A.NS_ASVG), None) is not None:
                continue
            rids.append(blip.get(A._q("r", "embed")))
        for img in root.iter(A._q("v", "imagedata")):
            if not A._in_fallback(img):
                rids.append(img.get(A._q("r", "id")))
        for rid in rids:
            if not rid or rid not in rels or rels[rid][2]:
                continue
            target = rels[rid][1]
            if target in seen or target not in names:
                continue
            if posixpath.splitext(target)[1].lower() not in A.IMAGE_EXTS:
                continue
            if z.getinfo(target).file_size > A.MAX_EMBEDDED_IMAGE_BYTES:
                continue
            seen.add(target)
            out.append((part, target))
    return out


def prefetch_office(path, ext, say, prefix):
    """Reads a Word, PowerPoint or Excel file's pictures several at a time, ahead of the file's reader."""
    import app_gui as A
    if ext not in _PARTS or getattr(A._typed_only, "on", False) or getattr(A._typed_only, "kept", False):
        return 0
    try:
        with zipfile.ZipFile(path) as z:
            targets = office_pictures(z, ext)
            if not targets:
                return 0
            r = Reader(say, f"{prefix} - Reading pictures")
            try:
                for _part, target in targets:
                    r.submit(z.read(target))
                r.finish()
            finally:
                r.close()
            return r.n
    except A.ScanCancelled:
        raise
    except Exception:                        # noqa: BLE001  the reader reads the file itself and says what failed
        diag.swallowed()
        return 0
