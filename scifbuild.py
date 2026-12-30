"""What the SCIF build leaves out (4.256.0; SR3 of claude/stationkeeper-scif-ready-direction.md, open item 118; his
choice "A. Keep the SCIF download, fix gaps", 2026-12-07 13:01 MT). With build.ps1 -Scif, Stationkeeper.spec leaves these
modules out of the package: the code that only logs, keeps training data or keeps notes about the app. The app runs
without them: a module that stays imports one only inside a function, after has() (tests/test_scifleftout42560.py
checks it), and the built SCIF program's self test reports any it can still find (report), which fails the build.

Not left out, because the rest of the app needs them, and they are already off in SCIF-ready (secure.ACTIVE): diag (the
content-free logs: every write is refused), supportfile (the safe start and What's new; Help hides Create a support file and refuses it, helpcenter.support_blocked),
efftrain and corrections (the reading code saves no training sample in SCIF-ready). Standard library only."""
import importlib.util

LEFT_OUT = (
    "issuelog", "walknotes", "skqt.notethis", "skqt.notethread", "skqt.walkview",   # Note this, Walk notes, the issue log
    "diagwatch",                                                                     # Qt's messages, kept in the logs
    "trainpack", "trainerlink", "skqt.trainingwin", "skqt.trainerpage", "trainercheck", "practicewords",  # Send training data, the trainer
    "trainlib", "trainsession", "skqt.trainlibpage", "skqt.trainsessview", "skqt.trainsend",   # TL1-TL3: the Training library
    "skqt.fixshareview",                                                             # TL4: fixes to share, in the trainer
)
_found = {}


def has(name):
    """True when the module is in this program (always, except in the SCIF build for the names above)."""
    if name not in _found:
        try:
            _found[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            _found[name] = False
    return _found[name]


def report():
    """For the SCIF build's self test: 'left out: all N', or which are still found."""
    still = [m for m in LEFT_OUT if has(m)]
    return f"left out: all {len(LEFT_OUT)}" if not still else "left out: FAILED, still found: " + ", ".join(still)
