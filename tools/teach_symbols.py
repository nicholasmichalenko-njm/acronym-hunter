"""Makes the symbol reader (4.373.0, PR-3; claude/stationkeeper-reimagined-direction.md, "Picture reading and training").

docTR's reader cannot write a plus-minus, diameter, delta, micro or ohm sign: its alphabet has none. This teaches a small
second top (LSTM and output layers, about 4 MB) that reads the same picture features docTR's reader already works out,
with those signs added to the alphabet. docTR's own reader is not changed and still reads every other word.

Taught on words this script makes up and draws with open fonts: random numbers, units, part-number patterns, and words of
the public SCOWL list in assets/spelling_words.txt. No project content, no term list, nothing from any effort.

Not part of the app. Run on a machine with PyTorch (a separate environment; torch, onnx, onnxruntime, pillow, fonttools):
    python tools/teach_symbols.py --reader <folder with doctr_reco.onnx and doctr_models.json> [--words 90000] [--minutes 8]
Writes assets/reader/doctr_symbols.onnx and doctr_symbols.json (alphabet, scores, fonts, SHA-256, and which docTR reader
it belongs to). Same seed, same words; the figures it prints are for fonts it was not taught."""
import argparse, glob, hashlib, json, math, os, random, re, sys, time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "assets", "reader")
SIGNS = "±ΔδηµΩθσ≤≥≈Øφ·²³×√→↓λπ"                 # what the app takes from this reader (symbolread.SIGNS)
LOOKALIKES = "–—•™−"                              # taught so that they are not taken for a sign; never used by the app
DRAWN_AS = {"Ø": "Ø∅⌀", "Δ": "Δ∆", "µ": "µμ", "Ω": "ΩΩ"}      # one label, the characters it is drawn with
TAUGHT = r"DejaVu(Sans|Serif)|Liberation|Carlito|Caladea|JetBrainsMono-(Regular|Bold|Medium|Italic)|Loma"
KEPT_BACK = r"FreeSerif|FreeSans|/Inter-(Regular|Bold|Medium|Italic)"       # fonts it never sees: the honest score
FEATURE = "/decoder/Transpose_output_0"          # docTR reader: what its LSTM is given, (32, N, 512)
AB = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_COVER, _FONTS, _WORDS = {}, {}, []


def fonts(pattern):
    got = [p for d in ("/usr/share/fonts", "/usr/local/share/fonts", os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"))
           for p in glob.glob(os.path.join(d, "**", "*.[to]tf"), recursive=True)]
    return sorted(p for p in got if re.search(pattern, p.replace("\\", "/")))


def covers(path, text):
    if path not in _COVER:
        from fontTools.ttLib import TTFont
        _COVER[path] = set(TTFont(path, fontNumber=0).getBestCmap())
    return all(ord(c) in _COVER[path] for c in text)


def words():
    if not _WORDS:
        with open(os.path.join(ROOT, "assets", "spelling_words.txt"), encoding="utf-8") as f:
            _WORDS.extend(w for w in (ln.strip() for ln in f) if 2 <= len(w) <= 13 and w.isascii() and w.isalpha())
    return _WORDS


def made_up(r):
    """One made-up word, as a drawing, a table or an equation would have it."""
    n = lambda a, b: str(r.randint(a, b))
    num = lambda: r.choice([n(0, 99), n(0, 9) + "." + n(0, 999).zfill(r.choice([2, 3])), "." + n(1, 999).zfill(r.choice([2, 3])),
                            n(1, 9) + "," + n(0, 999).zfill(3), n(0, 999), n(0, 99) + "." + n(0, 9)])
    end = lambda: r.choice(["", "", "", "", ".", ",", ")", ";"])
    word = lambda: (lambda w: r.choice([w, w, w.upper(), w.capitalize()]))(r.choice(words()))
    k = r.random()
    if k < .13: return "±" + num() + r.choice(["", "", "", '"', "°", "%", "%.", "mm", "V"]) + end()
    if k < .21: return r.choice(["Ø", "Ø" + num(), "Ø" + num() + r.choice(["±" + num(), '"', "", ""])])
    if k < .27: return r.choice("↓→") + r.choice(["", num()])
    if k < .34: return r.choice("≤≥≈") + r.choice(["", "", num(), num() + "%"]) + end()
    if k < .39: return r.choice("·×√") if r.random() < .5 else num() + "×" + num()
    if k < .49:
        g = r.choice("ΔδηµΩθσφλπΔ")
        return r.choice([g, g, g + r.choice(["V", "T", "P", "x", "v", "t", "p", "=" + num(), end()]), "(" + g, g + ")"])
    if k < .57:
        return r.choice(["N·m", "kg·m²", "W/m²", "m/s²", "kN·m", "cm³", "m³", "m²", "cm²", "ft·lb", "W/m²·K", "g/cm³", "km²", "mm²", "kg/m³",
                         "W/m²)", "µm", "µs", "µF", "kΩ", "MΩ", "Ω", "µV", "µg", num() + "µm", num() + "Ω", num() + "µs", num() + "kΩ"]) + end()
    if k < .63:                                      # near misses, written without a sign
        return r.choice(["+" + num(), "+/-" + num(), "O" + num(), "0", "O", "o", "u", "um", "m2", "W/m2", "m3", "x", "X", ">", "<", ">=", "<=",
                         "=", "~", "n", "A", "V", "v", "-", "I", "l", "1", ".", ":", "|", "N-m", "N.m", "4X", "2X", "B", "Q", "\u00b0", num() + "\u00b0"])
    if k < .69: return num() + r.choice(["", "%", '"', "V", "W", "kg", "mm", "MPa", "Hz"]) + end()
    if k < .72: return r.choice("–—•−") + r.choice(["", num()])
    if k < .73: return word() + "™"
    if k < .82:
        return "".join(r.choice(AB) for _ in range(r.randint(2, 5))) + r.choice(["-", "/", "."]) + n(0, 99999) + \
            r.choice(["", "-" + n(0, 99), r.choice(AB)]) + end()
    if k < .88: return "".join(r.choice(AB) for _ in range(r.randint(2, 6))) + end()
    return word() + r.choice(["", "", ":", ".", ",", ")"])


def draw(r, label, path):
    """The word drawn as the finder would cut it out: uneven margins, a bit of a neighbor or a line, blur, noise, low resolution."""
    text = "".join(r.choice(DRAWN_AS[c]) if c in DRAWN_AS else c for c in label)
    if not covers(path, text):
        text = label
        if not covers(path, text):
            return None
    s = r.randint(16, 52)
    if (path, s) not in _FONTS:
        _FONTS[path, s] = ImageFont.truetype(path, s)
    fo = _FONTS[path, s]
    x0, y0, x1, y1 = fo.getbbox(text)
    if x1 - x0 < 1 or y1 - y0 < 1:
        return None
    asc, desc = fo.getmetrics()
    if r.random() < .6:                              # margins by the ink (as the finder's box) or by the line
        t, b = y0 - r.uniform(.05, .35) * s, y1 + r.uniform(.05, .35) * s
    else:
        t, b = -r.uniform(0, .1) * s, asc + desc * r.uniform(.3, 1)
    lft, rgt = r.uniform(.02, .35) * s, r.uniform(.02, .35) * s
    bg, fg = r.randint(205, 255), r.randint(0, 110)
    if r.random() < .1:
        bg, fg = r.randint(0, 80), r.randint(190, 255)
    w, h = max(6, int(x1 - x0 + lft + rgt)), max(6, int(b - t))
    im = Image.new("L", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.text((lft - x0, -t), text, font=fo, fill=fg)
    if r.random() < .15:                             # a rule or a dimension line running past
        if r.random() < .5:
            y = r.choice([r.randint(0, max(1, h // 12)), h - 1 - r.randint(0, max(1, h // 12))]); d.line((0, y, w, y), fill=fg, width=r.randint(1, 2))
        else:
            x = r.choice([0, w - 1]); d.line((x, 0, x, h), fill=fg, width=r.randint(1, 2))
    if r.random() < .3:
        im = im.rotate(r.uniform(-2.5, 2.5), fillcolor=bg, resample=Image.BILINEAR)
    if r.random() < .5:                              # 75 to 150 dpi
        q = r.uniform(.25, .8)
        im = im.resize((max(4, int(w * q)), max(6, int(h * q))), Image.BILINEAR)
        if r.random() < .5:
            im = im.resize((w, h), Image.BILINEAR)
    if r.random() < .25:
        im = im.filter(ImageFilter.GaussianBlur(r.uniform(.3, 1.1)))
    a = np.asarray(im, np.float32)
    if r.random() < .5:
        a = a + np.random.default_rng(r.getrandbits(32)).normal(0, r.uniform(1, 14), a.shape)
    return np.repeat(np.clip(a, 0, 255).astype(np.uint8)[:, :, None], 3, 2)


def _some(job):
    """n drawn words ready for the reader: (uint8 crops 32x128x3 as doctr_engine prepares them, labels)."""
    seed, n, paths, new_only = job
    import doctr_engine as DE
    r = random.Random(seed)
    eng = DE.DocTREngine.__new__(DE.DocTREngine)
    eng.reco_mean, eng.reco_std = np.zeros(3, np.float32), np.full(3, 1 / 255.0, np.float32)     # raw 0-255 out of _prep_crop
    X, Y = [], []
    while len(X) < n:
        w = made_up(r)
        c = draw(r, w, r.choice(paths))
        if c is not None:
            X.append(eng._prep_crop(c).round().clip(0, 255).astype(np.uint8)); Y.append(w)
    return np.stack(X), Y


def make(seed, n, paths, workers):
    jobs = [(seed * 100003 + i, 500, paths, False) for i in range(math.ceil(n / 500))]
    X, Y = [], []
    with ProcessPoolExecutor(workers) as ex:
        for x, y in ex.map(_some, jobs):
            X.append(x); Y += y
    return np.concatenate(X), Y


class Features:
    """docTR's reader, asked for what its LSTM is given (the file itself is not changed)."""

    def __init__(self, folder, threads):
        import onnxruntime as ort
        import symbolread as SR
        info = json.load(open(os.path.join(folder, "doctr_models.json"), encoding="utf-8"))["models"]["doctr_reco"]
        with open(os.path.join(folder, info["onnx"]), "rb") as f:
            raw = f.read()
        self.sha = hashlib.sha256(raw).hexdigest().upper()
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.log_severity_level = 3
        self.s = ort.InferenceSession(SR.with_output(raw, FEATURE), so, providers=["CPUExecutionProvider"])
        self.vocab = info["vocab"]
        self.mean, self.std = (np.array(info[k], np.float32)[None, :, None, None] for k in ("mean", "std"))

    def __call__(self, X):
        out = []
        for i in range(0, len(X), 128):
            x = (X[i:i + 128].astype(np.float32) / 255.0 - self.mean) / self.std
            out.append(self.s.run([FEATURE], {self.s.get_inputs()[0].name: x})[0].transpose(1, 0, 2).astype(np.float16))
        return np.concatenate(out)


def top(vocab, old, onnx_path):
    """The LSTM and output layers with docTR's own weights to start from, and room for the new signs."""
    import onnx, torch
    from onnx import numpy_helper
    W = {t.name: numpy_helper.to_array(t) for t in onnx.load(onnx_path).graph.initializer}
    lstm = [n for n in onnx.load(onnx_path).graph.node if n.op_type == "LSTM"]

    class Top(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = torch.nn.LSTM(512, 128, 2, batch_first=True, bidirectional=True)
            self.linear = torch.nn.Linear(256, len(vocab) + 1)

        def forward(self, x):
            return self.linear(self.lstm(x)[0])
    m = Top()
    sd = m.state_dict()
    order = lambda a: np.concatenate([a[0:128], a[256:384], a[384:512], a[128:256]])          # ONNX i,o,f,c -> PyTorch i,f,c,o
    for layer, node in enumerate(lstm):
        w, r_, b = (W[node.input[k]] for k in (1, 2, 3))
        for d, tail in enumerate(("", "_reverse")):
            sd[f"lstm.weight_ih_l{layer}{tail}"] = torch.tensor(order(w[d]))
            sd[f"lstm.weight_hh_l{layer}{tail}"] = torch.tensor(order(r_[d]))
            sd[f"lstm.bias_ih_l{layer}{tail}"] = torch.tensor(order(b[d][:512]))
            sd[f"lstm.bias_hh_l{layer}{tail}"] = torch.tensor(order(b[d][512:]))
    mat = next(v for k, v in W.items() if v.shape == (256, len(old) + 1)); bias = W["linear.bias"]
    n = len(old)
    lw, lb = sd["linear.weight"] * .1, sd["linear.bias"].clone()
    lw[:n] = torch.tensor(mat.T[:n]); lw[-1] = torch.tensor(mat.T[-1])                          # the blank is last
    lb[:n] = torch.tensor(bias[:n]); lb[n:-1] = float(bias[:n].mean()) - 1; lb[-1] = float(bias[-1])
    sd["linear.weight"], sd["linear.bias"] = lw, lb
    m.load_state_dict(sd)
    return m


def read(logits, vocab):
    out = []
    for s in logits.argmax(-1):
        t, was = [], None
        for k in s.tolist():
            if k != was and k < len(vocab):
                t.append(vocab[k])
            was = k
        out.append("".join(t))
    return out


def score(m, F, Y, vocab):
    import torch
    got = []
    m.eval()
    with torch.no_grad():
        for i in range(0, len(Y), 512):
            got += read(m(torch.tensor(F[i:i + 512].astype(np.float32))).numpy(), vocab)
    m.train()
    has = lambda w: any(c in SIGNS for c in w)
    sy = [(g, y) for g, y in zip(got, Y) if has(y)]
    no = [(g, y) for g, y in zip(got, Y) if not has(y)]
    return {"sign_words": len(sy), "sign_words_right": sum(g == y for g, y in sy), "other_words": len(no),
            "other_words_right": sum(g == y for g, y in no), "sign_seen_where_none": sum(has(g) for g, _y in no)}


def main():
    import onnx, torch
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", required=True); ap.add_argument("--words", type=int, default=90000)
    ap.add_argument("--minutes", type=float, default=8); ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    torch.manual_seed(1); np.random.seed(1); torch.set_num_threads(a.threads)
    F = Features(a.reader, a.threads)
    vocab = F.vocab + "".join(c for c in SIGNS + LOOKALIKES if c not in F.vocab)
    taught, back = fonts(TAUGHT), fonts(KEPT_BACK)
    print(f"{len(taught)} fonts to teach with, {len(back)} kept back; alphabet {len(F.vocab)} -> {len(vocab)}", flush=True)
    t0 = time.time()
    tests = {}
    for name, seed, fs in (("taught fonts", 7, taught), ("fonts it never saw", 8, back)):
        x, y = make(seed, 2000, fs, a.threads); tests[name] = (F(x), y)
    X, Y = make(1, a.words, taught, a.threads)
    print(f"{len(Y)} words drawn, {time.time() - t0:.0f} s", flush=True)
    feats = F(X); del X
    print(f"features ready, {time.time() - t0:.0f} s", flush=True)
    m = top(vocab, F.vocab, os.path.join(a.reader, "doctr_reco.onnx"))
    for k, (f, y) in tests.items():
        print("before,", k, score(m, f, y, vocab), flush=True)
    code = {c: i for i, c in enumerate(vocab)}
    ctc = torch.nn.CTCLoss(blank=len(vocab), zero_infinity=True)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-4)
    lim, t1, i, said = a.minutes * 60, time.time(), 0, 0
    rng = np.random.default_rng(1)
    while time.time() - t1 < lim:
        done = (time.time() - t1) / lim
        for g in opt.param_groups:
            g["lr"] = 1.5e-3 * min(1, i / 50 + .05) * (.02 + .98 * .5 * (1 + math.cos(math.pi * done)))
        ix = rng.integers(0, len(Y), 192)
        x = torch.tensor(feats[ix].astype(np.float32))
        x = x + torch.randn_like(x) * .02
        lp = m(x).log_softmax(-1).transpose(0, 1)
        lab = [Y[j] for j in ix]
        loss = ctc(lp, torch.tensor([code[c] for w in lab for c in w]), torch.full((len(lab),), lp.shape[0]), torch.tensor([len(w) for w in lab]))
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 5); opt.step(); i += 1
        if time.time() - t1 > said * 60:
            said += 1
            print(i, "steps, loss", round(loss.item(), 3), score(m, *tests["fonts it never saw"], vocab), flush=True)
    m.eval()
    scores = {k: score(m, f, y, vocab) for k, (f, y) in tests.items()}
    print("after", scores, flush=True)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "doctr_symbols.onnx")
    torch.onnx.export(m, torch.rand(2, 32, 512), path, input_names=["features"], output_names=["logits"], opset_version=17,
                      dynamic_axes={"features": {0: "n"}, "logits": {0: "n"}}, dynamo=False)
    onnx.checker.check_model(path)
    info = {"made_by": "tools/teach_symbols.py (this project)", "for_reader_sha256": F.sha, "feature": FEATURE, "vocab": vocab, "signs": SIGNS,
            "onnx": "doctr_symbols.onnx", "onnx_sha256": hashlib.sha256(open(path, "rb").read()).hexdigest().upper(),
            "words": len(Y), "steps": i, "scores": scores, "torch": torch.__version__,
            "fonts": sorted({os.path.basename(p) for p in taught})}
    with open(os.path.join(a.out, "doctr_symbols.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, ensure_ascii=False, indent=1); f.write("\n")
    print("wrote", path, os.path.getsize(path) // 1024, "KB", flush=True)


if __name__ == "__main__":
    main()
