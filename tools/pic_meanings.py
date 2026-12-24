"""How often a meaning read from a picture is the right one (4.351.0, SM-B, open item 273): picmeaning.of, measured.

Draws made-up diagrams (no real program, customer or company): each document has pictures of boxes, arrows and headings
whose labels are some of its terms' meanings, the meanings of other terms, and plain labels. The reader reads them, a
meaning is looked for as the app does it, and each proposal is right when it is the meaning the document gives the term.
Terms whose meaning is not drawn are looked for too: anything proposed for them is wrong.

python tools/pic_meanings.py out.json [--docs N] [--workers N] [--save folder]     No network."""
import io, json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
import acrpropose as SM
import app_gui as A
import picmeaning as PM

MEANINGS = """Attitude Control System|Acceptance Test Procedure|Assembly Integration and Test|Battery Charge Regulator|Command and Data Handling
Central Processing Unit|Concept of Operations|Critical Design Review|Configuration Control Board|Contract Data Requirements List|Data Item Description
Data Distribution Unit|Deployable Solar Array|Digital Signal Processor|Direct Current Converter|Electrical Power Subsystem|Electromagnetic Interference Filter
Engineering Change Proposal|Environmental Control Unit|Failure Review Board|Fault Detection and Isolation|Flight Dynamics Facility|Flight Readiness Review
Flight Software Library|Front End Processor|Functional Configuration Audit|Ground Support Equipment|Guidance Navigation and Control|Ground Control Station
High Gain Antenna|Hardware in the Loop|Health and Status Monitor|Inertial Measurement Unit|Integrated Master Plan|Integrated Master Schedule
Interface Control Document|Independent Verification and Validation|Integrated Product Team|Image Processing Pipeline|Launch and Early Orbit Phase
Line Replaceable Unit|Low Noise Amplifier|Launch Vehicle Adapter|Mass Memory Unit|Mission Assurance Plan|Mission Operations Center|Master Test Plan
Multi Layer Insulation|Network Operations Center|On Board Computer|Operational Readiness Review|Orbit Determination Service|Payload Data Recorder
Preliminary Design Review|Power Distribution Unit|Physical Configuration Audit|Payload Interface Module|Power Conditioning Module|Quality Assurance Plan
Reaction Control System|Reaction Wheel Assembly|Risk Management Plan|Remote Terminal Unit|System Requirements Review|Software Development Plan
Solid State Recorder|Statement of Work|Star Tracker Assembly|Systems Engineering Management Plan|Solar Array Drive|System Test Bed|Telemetry Tracking and Command
Test Readiness Review|Thermal Control Subsystem|Traveling Wave Tube|Time Division Multiplexer|Uninterruptible Power Supply|User Interface Panel
Verification Control Document|Vehicle Management Computer|Vibration Test Fixture|Work Breakdown Structure|Wide Field Camera|Antenna Pointing Mechanism
Automated Test Equipment|Bus Interface Unit|Crew Display Panel|Cost Account Manager|Data Quality Monitor|Emergency Stop Relay|Fiber Optic Gyro
Global Position Receiver|Heat Exchanger Loop|Incident Response Plan|Joint Test Team|Key Management Facility|Logistics Support Analysis|Modular Payload Rack
Navigation Filter Module|Optical Relay Terminal|Program Management Review|Radio Frequency Combiner|Safety Review Panel|Task Order Manager|Vendor Data Package
Pressure Drop Ratio|Program Data Repository|Critical Data Relay|Contract Deliverables Register|Mission Object Catalog|Ground Station Emulator|Integrated Circuit Driver""".replace("\n", "|").split("|")
PLAIN = """Start|End|Input|Output|Primary|Backup|Sensors|Heaters|Solar Panels|Battery|Star Camera|Main Bus|Customer Review|Release to Production|Lessons Learned
Weekly Status|Program Manager|Chief Engineer|Deputy Director|Quality Lead|Contracts|Subcontractor|Supplier Portal|Kickoff Meeting|Draft Report|Final Report
Requirements Baseline|Design Freeze|Test Campaign|Ship to Launch Site|Data Archive|User Requests|Daily Schedule|Command Uplink|Science Data Downlink
Spacecraft|Ground Segment|Launch Segment|Payload Deck|Propulsion Tank|Thruster Valves|Pressure Sensor|Fuel Line|Heat Pipes|Radiator Panel|Optical Bench
Detector Array|Focal Plane|Telescope Door|Calibration Lamp|Motor Driver|Gimbal Assembly|Harness|Connector Panel|Separation Ring|Umbilical|Clean Room
Vacuum Chamber|Shaker Table|Mass Properties|Load Cell|Data Entry Screen|Help Desk|Training Records|Security Office|Visitor Control|Shipping and Receiving
Parts Storage|Incoming Inspection|Work Instructions|Tool Crib|Assembly Line|Final Inspection|Corrective Action|Root Cause|Risk Register|Change Request
Approve|Reject|Notify Team|Update Plan|Collect Data|Analyze Results|Write Report|Review Findings|Close Action|Phase A Study|Phase B Design
Software Build|Code Review|Unit Tests|Nightly Regression|Deploy to Test|Operations Staff|Shift Handover|Alarm Panel|Event Log|Trend Plots|Backup Generator
Cooling Water|Air Handler|Fire Suppression|Door Access|Video Wall|Voice Loops|Radio Link|Antenna Field|Weather Station|Timing Source|File Server|Print Room""".replace("\n", "|").split("|")
SMALL = {"of", "and", "the", "in", "to", "for"}
FONTS = [os.path.join(d, f) for d, _s, fs in os.walk("/usr/share/fonts/truetype" if os.name != "nt" else r"C:\Windows\Fonts") for f in fs
         if f.lower() in ("dejavusans.ttf", "dejavusans-bold.ttf", "liberationsans-regular.ttf", "liberationsans-bold.ttf", "liberationsansnarrow-regular.ttf",
                          "arial.ttf", "arialbd.ttf", "calibri.ttf", "segoeui.ttf", "arialn.ttf")]


def term(m):
    return "".join(w[0] for w in m.split() if w not in SMALL).upper()


def wrap(d, text, font, wide):
    out, line = [], ""
    for w in text.split():
        if line and d.textlength(f"{line} {w}", font=font) > wide:
            out.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    return out + [line]


def draw(rng, labels):
    """One diagram: a grid of boxes, some joined by arrows, in the sizes and colors diagrams are made with."""
    cols = rng.choice((4, 5, 6)); rows = -(-len(labels) // cols)
    bw, bh, gx, gy = rng.choice((170, 200, 230)), rng.choice((70, 84)), rng.choice((14, 30, 60)), rng.choice((14, 30, 50))
    im = Image.new("RGB", (cols * (bw + gx) + gx, rows * (bh + gy) + gy + 50), "white"); d = ImageDraw.Draw(im)
    path, size = rng.choice(sorted(FONTS)), rng.choice((13, 15, 17, 20)); font = ImageFont.truetype(path, size)
    fill, ink = rng.choice((("white", "black"), ("#dbe7f5", "black"), ("#1f4e79", "white"), ("#e2efda", "#222222"), ("#f4b183", "black"), ("#595959", "white")))
    framed, caps = rng.random() < 0.85, rng.random() < 0.12
    d.text((gx, 12), rng.choice(("Kestrel Overview", "Kestrel Block Diagram", "Kestrel Process Flow")), fill="black", font=ImageFont.truetype(path, 24))
    for k, label in enumerate(labels):
        x, y = gx + (k % cols) * (bw + gx), 50 + gy + (k // cols) * (bh + gy)
        d.rectangle((x, y, x + bw, y + bh), fill=fill if framed else None, outline="black" if framed else None, width=2)
        lines = wrap(d, label.upper() if caps else label, font, bw - 16); high = int(size * 1.25)
        for i, t in enumerate(lines):
            d.text((x + (bw - d.textlength(t, font=font)) / 2, y + (bh - high * len(lines)) / 2 + i * high), t, fill=ink if framed else "black", font=font)
        if gx > 20 and k % cols < cols - 1 and k + 1 < len(labels) and rng.random() < 0.6:
            d.line((x + bw, y + bh / 2, x + bw + gx, y + bh / 2), fill="black", width=2)
    b = io.BytesIO()
    if rng.random() < 0.25:
        im.save(b, format="JPEG", quality=rng.choice((50, 75)))
    else:
        im.save(b, format="PNG")
    return b.getvalue()


def document(n):
    """(the terms with the meaning each has here, those drawn, the pictures)."""
    rng = random.Random(1000 + n)
    byterm = {}
    for m in rng.sample(MEANINGS, len(MEANINGS)):
        byterm.setdefault(term(m), m)
    terms = dict(rng.sample(sorted(x for x in byterm.items() if len(x[0]) > 2), 40))
    drawn = set(rng.sample(sorted(terms), 16))
    others = [m for m in MEANINGS if term(m) not in terms or m != terms[term(m)]]
    labels = [terms[t] for t in sorted(drawn)] + rng.sample(others, 14) + rng.sample(PLAIN, 45)
    rng.shuffle(labels)
    return terms, drawn, [draw(rng, labels[i:i + 15]) for i in range(0, len(labels), 15)]


def count(docs, find):
    right = wrong = missed = 0; bad = []
    for terms, drawn, reads in docs:
        got = {}
        for r in reads:
            for t, ms in find(r, {t: [] for t in terms}).items():      # none of them on his lists
                got.setdefault(t, {}).update({SM.norm(m): m for m in ms})
        for t, ms in got.items():
            for key, m in ms.items():
                ok = t in drawn and key == SM.norm(terms[t])
                right += ok; wrong += not ok
                if not ok:
                    bad.append((t, m, terms[t] if t in drawn else "not drawn"))
        missed += sum(1 for t in drawn if SM.norm(terms[t]) not in got.get(t, {}))
    return right, wrong, missed, bad


def main():
    arg = lambda k, v: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else v     # noqa: E731
    t0, made = time.time(), [document(n) for n in range(arg("--docs", 40))]
    if "--save" in sys.argv:
        out = sys.argv[sys.argv.index("--save") + 1]; os.makedirs(out, exist_ok=True)
        for n, (_t, _d, pics) in enumerate(made[:3]):
            for k, p in enumerate(pics):
                with open(os.path.join(out, f"doc{n}_{k}" + (".png" if p[1:4] == b"PNG" else ".jpg")), "wb") as f:
                    f.write(p)
    with ThreadPoolExecutor(arg("--workers", 4)) as pool:
        reads = list(pool.map(lambda p: A._ocr_detail(p)[1], [p for _t, _d, pics in made for p in pics]))
    it = iter(reads); docs = [(t, d, [next(it) for _p in pics]) for t, d, pics in made]
    print(f"{A.OCR_BACKEND}: {len(docs)} documents, {len(reads)} pictures, {sum(len(d) for _t, d, _r in docs)} meanings drawn, {time.time() - t0:.0f} s")
    ways = {"every line joined": lambda r, ts: {t: [x["definition"] for x in v] for t, v in PM.of([((0, 0, 1, 1), " ".join(x[1] for x in r), 1.0, "")], ts).items()},
            "each line by itself": lambda r, ts: _merge([PM.of([x], ts, 0) for x in r]),
            "labels": lambda r, ts: {t: [x["definition"] for x in v] for t, v in PM.of(r, ts, 0).items()},
            "labels, sure (the app)": lambda r, ts: {t: [x["definition"] for x in v] for t, v in PM.of(r, ts).items()},
            "whole label only, sure": lambda r, ts: {t: ms for t, v in PM.of(r, ts).items() if (ms := [x["definition"] for x in v if SM.norm(x["definition"]) == SM.norm(x["label"])])}}
    res = {}
    for name, find in ways.items():
        right, wrong, missed, bad = res[name] = count(docs, find)
        print(f"  {name:26} right {right:4d}   wrong {wrong:4d}   missed {missed:4d}   {100 * right / max(1, right + wrong):.0f}% of its proposals are right")
    for b in res["labels, sure (the app)"][3][:60]:
        print("   wrong", *b, sep=" | ")
    json.dump({"reader": A.OCR_BACKEND, "version": A.APP_VERSION, "ways": {k: {"right": v[0], "wrong": v[1], "missed": v[2], "bad": v[3]} for k, v in res.items()},
               "reads": [[t, sorted(d), r] for t, d, r in docs]}, open(sys.argv[1], "w", encoding="utf-8"), indent=1)


def _merge(parts):
    out = {}
    for p in parts:
        for t, v in p.items():
            out.setdefault(t, []).extend(x["definition"] for x in v)
    return out


if __name__ == "__main__":
    main()
