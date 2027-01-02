"""The signs on drawings that docTR's reader has no letters for (4.373.0, PR-3 of open item 304).

docTR's alphabet stops at 126 characters: it reads a plus-minus as + and a diameter sign as 0 or nothing. A small second
top (two LSTM layers and an output layer, 4 MB) reads the same picture features docTR's reader already works out, with
the signs added to the alphabet. tools/teach_symbols.py makes it, on made-up words drawn with open fonts. docTR's own
reader is unchanged and still reads every word; a word of this one is used only when it holds one of SIGNS, and it takes
the place of a word only where the rest of that word agrees (so no word read today is lost).

It belongs to one docTR reader, named by its SHA-256: a reader taught in the trainer works features out its own way, and
is used without it. In every edition, SCIF too.

with_output(model, name) -> the ONNX file's bytes with one more output (the file on disk is not changed)
load(folder, reader_sha, threads) -> Head or None      Head.read(features) -> [(word, confidence)]
place(readings, signs) -> the readings [(box, text, confidence, how)] with the signs put in
Rules only (No AI: a reader of pictures); nothing leaves the PC."""
import hashlib, json, os, re, sys

import numpy as np

import diag

INFO = "doctr_symbols.json"
SIGNS = "±ΔδηµΩθσ≤≥≈Øφ·²³×√→↓λπ"
LINE = 0.8                                       # how sure a word with a sign must be to take the place of one that agrees
ADDED = 0.9                                      # ... and to be added where no word agrees: specks came out as a sign at 0.80 to 0.83
INSTEAD = {"±": "+", "Δ": "A", "δ": "6o", "η": "n", "µ": "uup", "Ω": "OQ0", "θ": "O0e8", "σ": "o0", "≤": "<=s", "≥": ">=2", "≈": "~=",
           "Ø": "O0@o", "φ": "o0@", "·": ".-*", "²": "2", "³": "3", "×": "xX", "√": "vV/", "→": ">-", "↓": "|IVvY", "λ": "Ax", "π": "nm"}


def with_output(model, name):
    """An ONNX model is a list of fields, and fields may be added at its end: one more graph output (field 12) of a name."""
    def field(no, data):
        n, out = len(data), bytearray([no << 3 | 2])
        while n > 127:
            out.append(n & 127 | 128); n >>= 7
        out.append(n)
        return bytes(out) + data
    tensor = field(2, field(1, b"\x08\x01"))                                    # its type: numbers, of any shape
    return model + field(7, field(12, field(1, name.encode()) + tensor))


class Head:
    def __init__(self, raw, info, threads):
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = threads or 1; so.log_severity_level = 3
        self.s = ort.InferenceSession(raw, so, providers=["CPUExecutionProvider"])
        self.vocab, self.feature = info["vocab"], info["feature"]

    def read(self, features):
        """features (32, n, 512) as docTR's reader hands them to its own LSTM."""
        logits = self.s.run(None, {"features": features.transpose(1, 0, 2)})[0].astype(np.float32)
        e = np.exp(logits - logits.max(axis=-1, keepdims=True))
        conf, blank, out = (e / e.sum(axis=-1, keepdims=True)).max(axis=-1).min(axis=1), len(self.vocab), []
        for seq, cf in zip(logits.argmax(axis=-1), conf):
            chars, was = [], None
            for k in seq.tolist():
                if k != was and k != blank:
                    chars.append(self.vocab[k])
                was = k
            out.append(("".join(chars), float(cf)))
        return out


def _folders(first=None):
    """Where the file may be: beside the reader in use, in the program's own docTR folder (a finder taught in the trainer keeps
    our reader), or in the source."""
    base = os.path.dirname(os.path.abspath(__file__))
    return [d for d in (first, os.path.join(getattr(sys, "_MEIPASS", base), "doctr"), os.path.join(base, "assets", "reader"))
            if d and os.path.isfile(os.path.join(d, INFO))]


def signature():
    """What the kept readings of pictures depend on here: this reader, and how pictures are read since 4.373.0."""
    import app_gui as A
    for d in _folders(A.DOCTR_DIR):
        with open(os.path.join(d, INFO), "rb") as f:
            return "4.373 " + hashlib.sha256(f.read()).hexdigest()[:12]
    return "4.373"


def load(folder, reader_sha, threads=None, folders=None):
    """The reader of signs made for this docTR reader, its file checked against its record; None without one."""
    for d in _folders(folder) if folders is None else folders:
        try:
            with open(os.path.join(d, INFO), encoding="utf-8") as f:
                info = json.load(f)
            with open(os.path.join(d, info["onnx"]), "rb") as f:
                raw = f.read()
            if info["for_reader_sha256"] == str(reader_sha).upper() and hashlib.sha256(raw).hexdigest().upper() == info["onnx_sha256"]:
                return Head(raw, info, threads)
        except Exception:  # noqa: BLE001  pictures are read without it, as before
            diag.swallowed()
    return None


def has(word):
    return any(c in SIGNS for c in word)


def _without(word):
    """A pattern for the same word as a reader with no signs writes it: +0.010 for ±0.010, W/m2 for W/m², 0.250 for Ø0.250."""
    return re.compile("".join(f"[{re.escape(c + INSTEAD[c] + LONE.get(c, ''))}]{{0,2}}" if c in SIGNS else re.escape(c) for c in word))


def said(reader_sha):
    """For the reader's own line in About and the self test."""
    return ", with its reader of signs" if load(None, reader_sha) is not None else ", without its reader of signs"


LONE = {"±": "£", "Ø": "©®", "≤": "≦", "≥": "≧"}     # 4.378.0 (D108, 1): what the first reader makes of a sign beside its number


def _stands_for(sign, token, before):
    """A piece of a line that is the sign read as something else: a mark that is no letter or number, or Q or O after a number
    ("100 Q" for 100 Ω)."""
    if sign == "Ω" and token in ("Q", "O"):
        return bool(re.fullmatch(r"[\d.,]+[kKM]?", before))
    return bool(token) and not any(c.isalnum() for c in token) and token not in ".-*" and set(token) <= set(INSTEAD.get(sign, "") + LONE.get(sign, ""))


def _core(word):
    return word.strip("()[]{}.,;:\"'")


def place(readings, signs):
    out = [list(r) for r in readings]
    for box, word, conf in signs:
        if conf < LINE or not has(word):
            continue
        core, found = _core(word), False
        alone = not any(c.isalnum() and c not in SIGNS for c in core)          # Ø by itself: nothing for a word to agree with
        rx, mid = _without(core), (box[0] + box[2]) / 2
        for r in out:
            (x0, y0, x1, y1), toks = r[0], r[1].split(" ")
            if min(y1, box[3]) - max(y0, box[1]) < .5 * min(y1 - y0, box[3] - box[1]) or not x0 - 2 <= mid <= x1 + 2:
                continue
            one, at, best = (x1 - x0) / max(1, len(r[1])), 0, None
            for i, t in enumerate(toks):
                c = _core(t)
                if c == core or not alone and rx.fullmatch(c) or alone and len(core) == 1 and _stands_for(core, t, _core(toks[i - 1]) if i else ""):
                    off = abs(x0 + one * (at + len(t) / 2) - mid)
                    if off <= max(box[2] - box[0], 4 * one) and (best is None or off < best[0]):
                        best = (off, i, t, c)
                at += len(t) + 1
            if best:
                _off, i, t, c = best
                toks[i] = t.replace(c, core, 1) if c else core
                if i and core[0] in SIGNS and not alone and _stands_for(core[0], toks[i - 1], ""):
                    del toks[i - 1]                                            # "© 1.250": the sign is in the word now
                r[1] = " ".join(toks); found = True
        if not found and (conf >= ADDED or core == "Ø"):                       # a diameter sign stands by itself on a drawing
            out.append([tuple(box), core, conf, "second reader"])
    return [tuple(r) for r in out]


_TOLERANCE = re.compile(r"(?<![\w$\u00a3\u20ac.,])(\d*\.\d{3,})(?: ?\+ ?\u00a3| ?\u00a3| \+?t(?= ?\d?\.))( ?)(?=0?\.\d)")


def tolerances(readings):
    """4.383.0 (D118 (2)): "1.250 \u00a30.01" or "1.250 t 0.01" is a size and its tolerance, so the sign between is \u00b1. Only after a
    number with three decimals or more, which no price has, and before one under 1. A plus alone stays: it can be meant."""
    return [(*r[:1], _TOLERANCE.sub("\\1 \u00b1\\2", r[1]), *r[2:]) for r in readings]
