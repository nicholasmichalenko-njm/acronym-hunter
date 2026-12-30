"""Practice words for the reader, drawn from his own lists (4.373.0, PR-4 of open item 304; his pick 2026-12-29 15:23 MT,
"Symbols in the app, terms in trainer"). The trainer only: left out of the SCIF edition (scifbuild.LEFT_OUT).

He ticks which lists make practice words: acronyms, units and symbols, part number patterns (KP-1042 gives KP-7315). Each
is drawn on this PC with its own fonts, in short lines as a drawing or a table has them, in six kinds of picture. The
corrected lines and the practice lines are taught together (tess_train). A tenth of the terms are held back and drawn
only for the check, so each kind of picture has a score on terms the reader was never taught. The pictures are deleted
when the teaching ends; nothing is written elsewhere and nothing leaves the PC.

words_of(rows, lines) -> {"acronyms": [...], "units": [...], "parts": [...]}   (rows: acrdbs.raw_rows())
picked(words, keys) -> only the ticked lists that hold something
make(folder, words, n, per_type, seed, fonts) -> ([(picture, text)] to teach, {type: [(picture, text)]} held back)
Rules only (No AI)."""
import glob, os, random, re, zlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

LISTS = (("acronyms", "Acronyms and abbreviations"), ("units", "Units and symbols"), ("parts", "Part number patterns"))
TYPES = (("clean", "Clean"), ("low", "Low resolution"), ("dark", "Light on dark"), ("small", "Small print"), ("tilted", "Tilted"),
         ("signs", "Symbols"))
SIGNS = "±≤≥≈×°µΩΔ²³"
PLAIN = ("PANEL", "BRACKET", "NOTE", "TYP", "MAX", "MIN", "Rev", "Sheet", "Table", "Figure", "Interface", "to", "and", "per", "with", "Test")
FACES = r"(arial|arialbd|arialn|calibri|calibrib|cambria|consola|cour|segoeui|tahoma|times|timesbd|verdana|" \
        r"DejaVuSans|DejaVuSerif|LiberationSans-Regular|LiberationSans-Bold|LiberationSerif-Regular|LiberationMono-Regular)\.tt[fc]$"
_PART = re.compile(r"(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*$")


def _part(w):
    return len(w) >= 4 and sum(c.isdigit() for c in w) >= 2 and bool(_PART.match(w))


def words_of(rows, lines=()):
    import units as U
    out = {"acronyms": set(), "units": set(), "parts": set()}
    for r in rows:
        t = " ".join(str(r.get("Term") or "").split())
        cat = str(r.get("Category") or "").strip()
        if not t or len(t) > 24 or str(r.get("Action") or "Include").strip().capitalize() != "Include":
            continue
        out["units" if U.is_unit(cat) or cat.casefold().startswith("symbol") else "parts" if _part(t) else "acronyms"].add(t)
    for ln in lines:
        out["parts"] |= {w for w in (x.strip("()[],.;:") for x in str(ln).split()) if _part(w)}
    return {k: sorted(v) for k, v in out.items()}


def picked(words, keys):
    return {k: words[k] for k, _t in LISTS if k in keys and words.get(k)}


def shaped(r, part):
    """Another number of the same pattern: the letters stay, each digit changes."""
    return re.sub(r"\d", lambda _m: str(r.randint(0, 9)), part)


def faces():
    got = [p for d in (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"), "/usr/share/fonts")
           for p in glob.glob(os.path.join(d, "**", "*.tt[fc]"), recursive=True)]
    return sorted(p for p in got if re.search(r"(^|[\\/])" + FACES, p, re.I))


def _shows(font, text, _none={}):
    """False when the font has no picture for one of the letters (it would draw an empty box)."""
    key = (font.path, font.size)
    if key not in _none:
        _none[key] = bytes(font.getmask("\uffff"))
    return all(c == " " or bytes(font.getmask(c)) != _none[key] for c in text)


def _held(word):
    return zlib.crc32(word.encode("utf-8")) % 10 == 0


def _line(r, words, signs=False):
    """One to four items as a label, a note or a table cell has them."""
    out = []
    for _ in range(r.randint(1, 3)):
        k = r.choice([k for k in words if words[k]])
        w = r.choice(words[k])
        out.append(shaped(r, w) if k == "parts" else f"{r.randint(1, 999)} {w}" if k == "units" and r.random() < .7 else w)
        if r.random() < .5:
            out.append(r.choice(PLAIN))
    if signs:
        num = f"{r.randint(0, 9)}.{r.randint(0, 999):03d}"
        out.insert(r.randint(0, len(out)), r.choice(["±" + num, "≤ " + num, "≥ " + num, f"{r.randint(1, 180)}°", f"{r.randint(1, 90)} µm",
                                                     f"{r.randint(1, 90)} Ω", "ΔV", "W/m²", "kg/m³", f"{r.randint(1, 9)} × {r.randint(1, 9)}"]))
    return " ".join(out)


def _draw(r, text, kind, fonts):
    small = kind == "small"
    for path in r.sample(fonts, len(fonts)):
        try:
            fo = ImageFont.truetype(path, r.randint(13, 16) if small else r.randint(26, 44))
        except OSError:
            continue
        if _shows(fo, text):
            break
    else:
        return None
    x0, y0, x1, y1 = fo.getbbox(text)
    pad = max(4, fo.size // 4)
    bg, fg = (r.randint(10, 70), r.randint(215, 255)) if kind == "dark" else (r.randint(235, 255), r.randint(0, 60))
    im = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), bg)
    ImageDraw.Draw(im).text((pad - x0, pad - y0), text, font=fo, fill=fg)
    if kind == "low":
        w, h = im.size
        f = r.uniform(.3, .45)
        im = im.resize((max(8, int(w * f)), max(8, int(h * f))), Image.BILINEAR).resize((w, h), Image.BILINEAR)
    elif kind == "tilted":
        im = im.rotate(r.choice([-1, 1]) * r.uniform(.8, 2.0), expand=True, fillcolor=bg, resample=Image.BICUBIC)
    elif r.random() < .3:
        im = im.filter(ImageFilter.GaussianBlur(r.uniform(.3, .7)))
    return im


def make(folder, words, n=400, per_type=40, seed=1, fonts=None):
    fonts = faces() if fonts is None else fonts
    words = {k: list(v) for k, v in words.items() if v}
    if not fonts or not words:
        return [], {}
    back = {k: [w for w in v if _held(w)] if k != "parts" else v for k, v in words.items()}       # a pattern's numbers are new each time
    back = {k: v or words[k][:1] for k, v in back.items()}
    teach = {k: [w for w in v if k == "parts" or w not in back[k]] or v for k, v in words.items()}
    os.makedirs(folder, exist_ok=True)
    r, kinds = random.Random(seed), [k for k, _t in TYPES]

    def lines(src, kind, count, name):
        got, tries = [], 0
        while len(got) < count and tries < 20 * count + 20:
            tries += 1
            k = kind or r.choice(kinds)
            text = _line(r, src, k == "signs")
            im = _draw(r, text, k, fonts)
            if im is not None:
                p = os.path.join(folder, f"{name}{len(got):05d}.png")
                im.save(p); got.append((p, text))
        return got
    return lines(teach, None, n, "t"), {k: lines(back, k, per_type, f"c_{k}_") for k in kinds}
