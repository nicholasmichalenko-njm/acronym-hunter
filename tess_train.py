"""CPU-only fine-tuning of Tesseract's reader on the Trainer's saved text-line samples (US edition).

Everything runs on this PC with the engine's own tools (tesseract.exe, lstmtraining.exe, combine_tessdata.exe,
lstmeval.exe from the app's _internal\\tesseract folder). No GPU, no Python ML libraries, no network.

  samples   training_data\\labels.txt (images/x.png <TAB> correct text), written by "Save as text"
  base      Google's eng.traineddata (tessdata_best, float, the only kind Tesseract can fine-tune)
  output    training_data\\model\\acronym.traineddata, loaded with Scanner > Knowledge > Load Trained Models
"""
import os, re, csv, json, time, shutil, hashlib, datetime, subprocess
import numpy as np
import imgops as IO

_NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MIN_SAMPLES = 20          # below this, training is refused (it would only memorize a handful of lines)
# 2.55.0: the characters the reader learns beyond Google's English set, so equation pictures read without a math add-on
MATH_CHARS = ("αβγδεζηθικλμνξοπρστυφχψωΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩϑϕϵ"
              "−×·÷±∓√∑∏∫∂∇≈≤≥≠≡∝∞′″°µΩÅ‰"
              "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ")
ADD_TOOLS = ("unicharset_extractor.exe", "merge_unicharsets.exe", "combine_lang_model.exe")


def read_unicharset(path):
    """The characters in a Tesseract unicharset file."""
    out = set()
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for l in lines[1:]:
        if l.strip():
            out.add(l.split(" ", 1)[0])
    return out


def new_characters(known, texts, extra=MATH_CHARS):
    """Characters in the corrected lines (and the math set) that the reader does not know yet."""
    want = set(extra)
    for t in texts:
        want |= {c for c in t if not c.isspace()}
    return sorted(c for c in want if c not in known)


def extend_traineddata(run, tess_dir, work, base, chars, texts):
    """A traineddata whose character set is Google's plus chars, built with the engine's own tools (no network).
    Returns its path, or None when the tools or the data table are not in this copy (training then keeps Google's set)."""
    langdata = os.path.join(tess_dir, "langdata")
    if not all(os.path.isfile(os.path.join(tess_dir, t)) for t in ADD_TOOLS) or \
            not os.path.isfile(os.path.join(langdata, "radical-stroke.txt")):
        return None
    txt = os.path.join(work, "chars.txt")
    with open(txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(chars) + "\n" + "\n".join(texts) + "\n")
    new_u, merged = os.path.join(work, "added.unicharset"), os.path.join(work, "merged.unicharset")
    code, log = run([os.path.join(tess_dir, "unicharset_extractor.exe"), "--output_unicharset", new_u, "--norm_mode", "1", txt])
    if code != 0 or not os.path.isfile(new_u):
        return None
    code, log = run([os.path.join(tess_dir, "merge_unicharsets.exe"), os.path.join(work, "eng.lstm-unicharset"), new_u, merged])
    if code != 0 or not os.path.isfile(merged):
        return None
    out = os.path.join(work, "lang")
    os.makedirs(os.path.join(out, "eng"), exist_ok=True)      # the tool writes into it but does not make it
    script = os.path.join(work, "langdata")                    # the table with plain line ends (a CR breaks its reader)
    os.makedirs(script, exist_ok=True)
    with open(os.path.join(langdata, "radical-stroke.txt"), "rb") as f:
        table = f.read().replace(b"\r\n", b"\n")
    with open(os.path.join(script, "radical-stroke.txt"), "wb") as f:
        f.write(table)
    code, log = run([os.path.join(tess_dir, "combine_lang_model.exe"), "--input_unicharset", merged, "--script_dir", script,
                     "--output_dir", out, "--lang", "eng"])
    td = os.path.join(out, "eng", "eng.traineddata")
    return td if code == 0 and os.path.isfile(td) else None
GOOD_SAMPLES = 300        # below this, the report says to keep collecting

def _tool(tess_dir, name):
    path = os.path.join(tess_dir, name)
    if not os.path.isfile(path):
        raise RuntimeError(f"{name} is missing from {tess_dir}. Use the Stationkeeper_US_Training package.")
    return path

def _plain_runner(cmd, timeout=None):
    r = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=_NOWIN)
    return r.returncode, r.stdout, r.stderr

def read_samples(train_dir):
    """[(abs image path, text)] from labels.txt, skipping missing images and empty or 'not text' labels."""
    labels = os.path.join(train_dir, "labels.txt")
    out = []
    try:                                       # lines the training team rejected are not taught (2.15.0)
        rej = set(json.load(open(os.path.join(train_dir, "review.json"), encoding="utf-8")).get("rejected", []))
    except (OSError, ValueError):
        rej = set()
    if os.path.exists(labels):
        for line in open(labels, encoding="utf-8").read().splitlines():
            if "\t" not in line:
                continue
            rel, text = line.split("\t", 1)
            text = text.strip()
            path = os.path.join(train_dir, rel.replace("/", os.sep))
            if text and text != "(not text)" and rel not in rej and os.path.isfile(path):
                out.append((path, text))
    return out

def _prepare_line(src, dst, min_h=40):
    """Grayscale, white border, small lines enlarged so Tesseract sees strokes at a normal size."""
    img = IO.imread(src, "gray")
    if img is None:
        return None
    if np.median(img) < 110:                    # 4.373.0: light letters on dark: turned over, as Tesseract does when it reads
        img = 255 - img                         # (the training tools do not, so such a line taught nothing: 0% before and after)
    if img.shape[0] < min_h:
        f = min_h / img.shape[0]
        img = IO.resize(img, fx=f, fy=f, cubic=True)
    img = IO.border(img, 8, 255)
    IO.imwrite_png(dst, img)
    return img.shape[1], img.shape[0]

def _box_text(text, w, h):
    """Line-level box file (Tesseract 'WordStr' format): the whole image is one line of known text."""
    return f"WordStr 0 0 {w} {h} 0 #{text}\n\t {w} 0 {w + 1} {h} 0\n"

def _bcer(output):
    m = re.findall(r"BCER (?:eval|train)=([\d.]+)", output)
    return float(m[-1]) if m else None

def _bwer(output):
    m = re.findall(r"BWER (?:eval|train)=([\d.]+)", output)
    return float(m[-1]) if m else None

def _misreads(output):
    """{correct text: what the reader produced} for the held-out lines it got wrong (lstmeval prints only those)."""
    out, truth = {}, None
    for line in output.splitlines():
        if line.startswith("Truth:"):
            truth = line[6:].strip()
        elif line.startswith("OCR") and ":" in line and truth is not None:
            out[truth] = line.split(":", 1)[1].strip()
            truth = None
    return out

def _pct(err):
    return None if err is None else max(0.0, 100.0 - err)

def train(tess_dir, train_dir, out_dir, progress=lambda msg, frac=None: None, cancel=None, iterations=None, runner=None,
          current_model=None, practice=(), checks=None, titles=None):
    """Fine-tune and write out_dir\\acronym.traineddata. Returns a report dict. Raises on failure.
    progress(message, fraction 0-1 or None) reports each stage. current_model is the reader in use now (Google's
    model, or the last trained one): the new reader is compared with it on the same held-out lines.
    runner(cmd, timeout) -> (exit code, stdout, stderr) runs each Tesseract tool; the app passes one that uses the
    no-network sandbox. 4.373.0 (PR-4): practice [(picture, text)] are drawn lines taught with the corrected ones; checks
    {type: [(picture, text)]} are drawn lines never taught, scored by type before and after (titles: {type: its name});
    the new reader is better only when no type got worse. Every file the tools touch is inside tess_dir (read) and out_dir (read/write)."""
    raw = runner or _plain_runner
    def _run(cmd, timeout=600):
        code, out, err = raw(cmd, timeout=timeout)
        return code, (out + err).decode("utf-8", "replace")
    def check():
        if cancel is not None and cancel.is_set():
            raise RuntimeError("Stopped. The reader was not changed.")
    tess = _tool(tess_dir, "tesseract.exe"); lstmtraining = _tool(tess_dir, "lstmtraining.exe")
    combine = _tool(tess_dir, "combine_tessdata.exe"); lstmeval = _tool(tess_dir, "lstmeval.exe")
    tessdata = os.path.join(tess_dir, "tessdata"); base = os.path.join(tessdata, "eng.traineddata")
    current = current_model if current_model and os.path.isfile(current_model) else base
    samples = read_samples(train_dir)
    if len(samples) < MIN_SAMPLES:
        raise RuntimeError(f"{len(samples)} corrected lines saved. Improving the reader needs at least {MIN_SAMPLES} "
                           f"(about {GOOD_SAMPLES}+ for a dependable gain).")
    work = os.path.join(out_dir, "work")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    lstmf, skipped, own, kind_of = [], 0, len(samples), {}
    every = [(p, t, "") for p, t in samples] + [(p, t, "+") for p, t in practice] + [(p, t, k) for k, v in (checks or {}).items() for p, t in v]
    for i, (src, text, kind) in enumerate(every, 1):
        check()
        stem = os.path.join(work, f"s{i:05d}")
        size = _prepare_line(src, stem + ".png")
        if size is None:
            skipped += not kind; continue
        with open(stem + ".box", "w", encoding="utf-8", newline="\n") as f:
            f.write(_box_text(text, *size))
        code, log = _run([tess, stem + ".png", stem, "--psm", "13", "--tessdata-dir", tessdata, "-l", "eng", "lstm.train"])
        if code == 0 and os.path.isfile(stem + ".lstmf"):
            lstmf.append((stem + ".lstmf", text)); kind_of[stem + ".lstmf"] = kind
        else:
            skipped += not kind
        if i % 5 == 0 or i == len(every):
            progress(f"Step 1 of 4: preparing {'your corrected lines' if len(every) == own else 'your corrected lines and the practice words'} "
                     f"({i} of {len(every)})", 0.25 * i / len(every))
    good = sum(not k for k in kind_of.values())
    if good < MIN_SAMPLES:
        raise RuntimeError(f"Only {good} lines could be prepared ({skipped} could not be used).")
    # Stable split: the same line always lands in the same set (10% held out to check the result)
    train_l, eval_l = [], []
    typed = {k: [p for p, _t in lstmf if kind_of[p] == k] for k in (checks or {})}
    for path, text in lstmf:
        if kind_of[path]:
            if kind_of[path] == "+":
                train_l.append(path)
            continue
        (eval_l if int(hashlib.sha1(text.encode()).hexdigest(), 16) % 10 == 0 else train_l).append(path)
    if not eval_l:
        eval_l.append(train_l.pop())
    text_of = dict(lstmf)
    check()
    code, log = _run([combine, "-e", base, os.path.join(work, "eng.lstm")])
    if code != 0:
        raise RuntimeError("Could not unpack the base model:\n" + log[-500:])
    # 2.55.0: Greek letters, math and unit signs the corrected lines (and the math set) need are added to the reader
    added, traineddata = [], base
    _run([combine, "-e", base, os.path.join(work, "eng.lstm-unicharset")])
    known_base = read_unicharset(os.path.join(work, "eng.lstm-unicharset"))
    known_new = known_base
    if known_base:
        added = new_characters(known_base, [t for _p, t in lstmf])
        if added:
            progress(f"Step 2 of 4: adding {len(added)} characters the reader does not know yet (Greek, math and unit signs)", 0.26)
            td = extend_traineddata(_run, tess_dir, work, base, added, [t for _p, t in lstmf])
            if td:
                traineddata = td
                known_new = read_unicharset(os.path.join(work, "merged.unicharset")) or known_base
            else:
                added = []
    known_cur = known_base
    if current != base:
        _run([combine, "-e", current, os.path.join(work, "cur.lstm-unicharset")])
        known_cur = read_unicharset(os.path.join(work, "cur.lstm-unicharset")) or known_base
    # A line with a character a model cannot write would stall Tesseract's tools: each list holds only lines the
    # model in question can write (the new reader for teaching, both readers for the before-and-after check).
    fits = lambda p, k: not k or all(c.isspace() or c in k for c in text_of.get(p, ""))
    dropped = [p for p in train_l + eval_l if not kind_of[p] and not fits(p, known_new)]
    typed = {k: [p for p in v if fits(p, known_new) and fits(p, known_cur)] for k, v in typed.items()}      # the same lines before and after
    train_l = [p for p in train_l if fits(p, known_new)]
    eval_l = [p for p in eval_l if fits(p, known_new)]
    if not eval_l and train_l:
        eval_l.append(train_l.pop())
    if len(train_l) < 1 or not eval_l:
        raise RuntimeError("No corrected line can be taught: their characters are not in the reader's set.")
    skipped += len(dropped)
    check_l = [p for p in eval_l if fits(p, known_cur)]                       # the same lines before and after
    eval_math = [p for p in eval_l if any(c in MATH_CHARS for c in text_of.get(p, ""))]   # Symbols and equations
    math_cur = [p for p in eval_math if fits(p, known_cur)]
    for name, rows in (("list.train", train_l), ("list.eval", eval_l), ("list.check", check_l),
                       ("list.eval_math", eval_math), ("list.math_cur", math_cur), *((f"list.type_{k}", v) for k, v in typed.items())):
        with open(os.path.join(work, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("".join(r + "\n" for r in rows))
    check()
    progress(f"Step 2 of 4: measuring the current reader on {len(check_l)} lines it will not learn from", 0.28)
    ev = lambda model, lst: _run([lstmeval, "--model", model, "--eval_listfile", os.path.join(work, lst)])[1]
    before_log = ev(current, "list.check") if check_l else ""
    math_before = ev(current, "list.math_cur") if math_cur else ""
    type_before = {k: _pct(_bwer(ev(current, f"list.type_{k}"))) for k, v in typed.items() if v}
    check()
    iters = int(iterations or min(3000, max(400, 4 * len(train_l))))
    est = max(20, int(iters * 0.05 + len(train_l) * 0.02))
    progress(f"Step 3 of 4: teaching the reader ({len(train_l)} lines, about {max(1, round(est / 60))} min on this PC)", 0.30)
    cmd = [lstmtraining, "--model_output", os.path.join(work, "acr"), "--continue_from", os.path.join(work, "eng.lstm"),
           "--traineddata", traineddata] + (["--old_traineddata", base] if traineddata != base else []) + ["--train_listfile", os.path.join(work, "list.train"),
           "--eval_listfile", os.path.join(work, "list.eval"), "--max_iterations", str(iters), "--target_error_rate", "0.005"]
    t0 = time.time()
    code, log = _run(cmd, timeout=6 * 3600)
    ckpt = os.path.join(work, "acr_checkpoint")
    if not os.path.isfile(ckpt):
        raise RuntimeError("Training produced no checkpoint:\n" + "\n".join(log.splitlines()[-15:]))
    os.makedirs(out_dir, exist_ok=True)
    model = os.path.join(out_dir, "acronym.traineddata")
    code, log = _run([lstmtraining, "--stop_training", "--continue_from", ckpt, "--traineddata", traineddata, "--model_output", model])
    if code != 0 or not os.path.isfile(model):
        raise RuntimeError("Could not write the trained model:\n" + log[-500:])
    progress("Step 4 of 4: measuring the new reader on the same held-out lines", 0.95)
    after_log = ev(model, "list.check") if check_l else ev(model, "list.eval")
    math_after = ev(model, "list.eval_math") if eval_math else ""
    types = [{"type": (titles or {}).get(k, k), "before": b, "after": _pct(_bwer(ev(model, f"list.type_{k}"))), "lines": len(typed[k])}
             for k, b in type_before.items()]
    before_bad, after_bad = _misreads(before_log), _misreads(after_log)
    fixed = [(t, before_bad[t]) for t in before_bad if t not in after_bad][:6]
    broke = [(t, after_bad[t]) for t in after_bad if t not in before_bad][:6]
    b_c, a_c, b_w, a_w = _bcer(before_log), _bcer(after_log), _bwer(before_log), _bwer(after_log)
    report = {"date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "samples": len(samples), "prepared": good, "practice_lines": sum(kind_of[p] == "+" for p in train_l),
              "skipped": skipped, "train_lines": len(train_l), "check_lines": len(check_l or eval_l), "steps": iters,
              "seconds": int(time.time() - t0), "char_error_before_pct": b_c, "char_error_after_pct": a_c,
              "words_correct_before_pct": _pct(b_w), "words_correct_after_pct": _pct(a_w),
              "chars_correct_before_pct": _pct(b_c), "chars_correct_after_pct": _pct(a_c),
              "compared_with": "your previous trained reader" if current != base else "Google's English reader",
              "fixed_examples": fixed, "new_mistakes": broke, "model": model, "added_characters": "".join(added),
              "symbol_lines": len(eval_math),
              "symbols_correct_before_pct": _pct(_bcer(math_before)) if eval_math else None,
              "symbols_correct_after_pct": _pct(_bcer(math_after)) if eval_math else None}
    # with no line both readers can write (all new characters), the new reader must stand on its own: 90%+ right
    report["better"] = a_c is not None and (a_c <= b_c if b_c is not None else a_c <= 10.0)
    if types and check_l:
        types.insert(0, {"type": "Your corrected lines", "before": _pct(b_w), "after": _pct(a_w), "lines": len(check_l)})
    report["types"] = types
    report["worse"] = [t["type"] for t in types if t["before"] is not None and (t["after"] is None or t["after"] < t["before"])]
    report["better"] = report["better"] and not report["worse"]
    with open(os.path.join(out_dir, "training_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    if not os.environ.get("AH_KEEP_TRAIN_WORK"):
        shutil.rmtree(work, ignore_errors=True)   # the prepared line images are copies of document crops
    progress("Done", 1.0)
    return report

def describe(r):
    fmt = lambda v: "n/a" if v is None else f"{v:.0f}%"
    lines = [f"Words read correctly: {fmt(r.get('words_correct_before_pct'))} before, {fmt(r.get('words_correct_after_pct'))} after "
             f"(on {r['check_lines']} of your lines the reader did not learn from; before = {r.get('compared_with', 'current reader')}).",
             f"Characters read correctly: {fmt(r.get('chars_correct_before_pct'))} before, {fmt(r.get('chars_correct_after_pct'))} after."]
    if r.get("types"):
        lines.append(f"By type of picture, words read correctly ({r['practice_lines']} practice lines were taught, none of these):")
        lines += [f"  {t['type']}: {fmt(t['before'])} before, {fmt(t['after'])} after" + (" (worse)" if t["type"] in r["worse"] else "") for t in r["types"]]
    if r.get("added_characters"):
        lines.append(f"New characters the reader learned: {r['added_characters']}")
    if r.get("skipped"):
        lines.append(f"{r['skipped']} saved lines could not be used.")
    if r["samples"] < GOOD_SAMPLES:
        lines.append(f"Based on {r['samples']} saved lines. About {GOOD_SAMPLES}+ makes the result dependable.")
    return "\n".join(lines)
