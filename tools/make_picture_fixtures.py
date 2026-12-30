"""Fictional pictures for tools/picscore.py (test_samples/pictures/): one per type the reader has to manage, drawn here with
open fonts, and key.json with the words in each. The Kestrel set; no project content. Run once; the pictures are committed,
so every PC scores the same ones:   python tools/make_picture_fixtures.py"""
import json, os, random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_samples", "pictures")
F = "/usr/share/fonts/truetype/"
SANS, BOLD, SERIF, MONO = (F + p for p in ("liberation/LiberationSans-Regular.ttf", "liberation/LiberationSans-Bold.ttf", "dejavu/DejaVuSerif.ttf",
                                           "dejavu/DejaVuSansMono.ttf"))
DEJA = F + "dejavu/DejaVuSans.ttf"
NOTES = ("NOTES:", "1. MATERIAL: ALUMINUM 7075 PLATE", "2. BREAK ALL SHARP EDGES 0.015 MAX", "3. TORQUE FASTENERS TO 12 N·m", "4. SURFACE FINISH 63 UNLESS NOTED",
         "5. INSPECT PER KQP-1042 REV C", "6. MARK PART NUMBER KP-2207-3A")


def f(path, size):
    return ImageFont.truetype(path, size)


def drawing():
    im = Image.new("RGB", (2200, 1500), "white"); d = ImageDraw.Draw(im); said = []

    def put(x, y, text, font=DEJA, size=30):
        d.text((x, y), text, font=f(font, size), fill="black"); said.append(text)
    d.rectangle((30, 30, 2169, 1469), outline="black", width=4)
    d.rectangle((300, 300, 1200, 850), outline="black", width=4)
    for x, y, r in ((450, 450, 60), (1050, 450, 60), (750, 600, 110)):
        d.ellipse((x - r, y - r, x + r, y + r), outline="black", width=3); d.line((x - r - 25, y, x + r + 25, y), fill="black"); d.line((x, y - r - 25, x, y + r + 25), fill="black")
    d.line((300, 230, 1200, 230), fill="black", width=2); d.line((300, 210, 300, 290), fill="black", width=2); d.line((1200, 210, 1200, 290), fill="black", width=2)
    put(640, 180, "9.500 ±0.010"); put(1260, 420, "2X Ø 0.375 ±0.005 THRU"); put(1260, 580, "Ø 1.250 +0.002"); put(330, 880, "SURFACE A FLATNESS 0.002")
    put(1260, 700, "GAP ≤ 12 µm"); put(330, 940, "HEAT LOAD 45 W/m²"); put(330, 1000, "SHUNT 100 Ω"); put(1260, 780, "ANGLE 30° TYP")
    d.line((1050, 390, 1255, 440), fill="black", width=2); d.line((860, 600, 1255, 600), fill="black", width=2)
    for i, t in enumerate(NOTES):
        put(1260, 900 + 42 * i, t, SANS, 28)
    d.rectangle((1240, 1240, 2169, 1469), outline="black", width=3); d.line((1240, 1330, 2169, 1330), fill="black", width=2)
    put(1260, 1255, "KESTREL LATCH BRACKET, LOWER", BOLD, 40); put(1260, 1345, "DWG KD-40117", SANS, 34); put(1650, 1345, "SCALE 1:2", SANS, 34)
    put(1900, 1345, "SHEET 1 OF 3", SANS, 34); put(1260, 1400, "CAGE 0K7X1", SANS, 30); put(1650, 1400, "DRAWN BY KDL TEAM", SANS, 30)
    return im, said


def diagram(dark=False):
    bg, fg = ("#14233c", "white") if dark else ("white", "black")
    im = Image.new("RGB", (1500, 850), bg); d = ImageDraw.Draw(im); said = []
    d.text((60, 30), "Kestrel Avionics Block Diagram", font=f(BOLD, 40), fill=fg); said.append("Kestrel Avionics Block Diagram")
    names = ("OBC", "C&DH", "EPS / PCDU", "GN&C", "RCS Drivers", "TT&C", "S-band XPDR", "Payload Interface Unit", "Thermal Control")
    for i, t in enumerate(names):
        x, y = 70 + 480 * (i % 3), 150 + 220 * (i // 3)
        d.rounded_rectangle((x, y, x + 370, y + 130), 14, outline=fg, width=3); d.text((x + 24, y + 26), t, font=f(SANS, 30), fill=fg)
        sub = f"28 V, {12 + 7 * i} W"; d.text((x + 24, y + 74), sub, font=f(SANS, 24), fill=fg); said += [t, sub]
        if i % 3 < 2:
            d.line((x + 370, y + 65, x + 480, y + 65), fill=fg, width=3)
    return im, said


def table():
    im = Image.new("RGB", (1500, 620), "white"); d = ImageDraw.Draw(im); said = []
    rows = (("Req ID", "Parameter", "Threshold", "Objective"), ("KSR-3.2.1", "Pressurized cargo", "≥ 3,000 kg", "3,800 kg"), ("KSR-3.2.2", "Return mass", "1,500 kg", "2,200 kg"),
            ("KSR-3.2.3", "Loiter time", "≥ 45 days", "90 days"), ("KSR-3.2.4", "Pointing error", "≤ 0.5°", "0.2°"), ("KSR-3.2.5", "Data rate", "25 Mbps", "50 Mbps"),
            ("KSR-3.2.6", "Leak rate", "0.02 kg/day", "0.01 kg/day"))
    for r, row in enumerate(rows):
        for c, t in enumerate(row):
            x, y = 30 + 360 * c, 25 + 80 * r
            d.rectangle((x, y, x + 360, y + 80), outline="black", width=2); d.text((x + 18, y + 24), t, font=f(BOLD if not r else DEJA, 27), fill="black"); said.append(t)
    return im, said


def main():
    os.makedirs(OUT, exist_ok=True)
    key, r = {}, random.Random(5)
    dr, words = drawing()

    def save(name, kind, im, said, **kw):
        im.save(os.path.join(OUT, name), **kw); key[name] = {"type": kind, "words": said}
    save("drawing.png", "Drawing", dr, words, optimize=True)
    save("drawing_sideways.png", "Drawing on its side", dr.rotate(90, expand=True), words, optimize=True)
    save("drawing_low.png", "Drawing, low resolution", dr.resize((1100, 750), Image.LANCZOS), words, optimize=True)
    big = dr.resize((3300, 2250), Image.LANCZOS)
    save("drawing_large_sideways.png", "Large drawing on its side", big.rotate(-90, expand=True).convert("L"), words, optimize=True)
    sc = dr.convert("L").rotate(1.2, fillcolor=250, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(.8))
    px = sc.load()
    for _ in range(9000):
        px[r.randrange(sc.width), r.randrange(sc.height)] = r.randint(0, 120)
    save("drawing_scanned.jpg", "Scanned drawing", sc, words, quality=70)
    save("diagram.png", "Diagram", *diagram(), optimize=True)
    save("diagram_dark.png", "Light on dark", *diagram(True), optimize=True)
    save("table.png", "Table", *table(), optimize=True)
    with open(os.path.join(OUT, "key.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(key, fh, ensure_ascii=False, indent=1); fh.write("\n")


if __name__ == "__main__":
    main()
