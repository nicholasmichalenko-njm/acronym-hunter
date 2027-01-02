"""Building a window with the application's style sheet out of the way (design.sheet_aside; its own file from 4.383.0).
Nothing leaves the PC."""


class sheet_aside:
    """4.59.4 (Nicholas 2026-11-23 14:24, the open stability items): build a window with the application's style sheet
    set aside, and put the sheet back once, at the end. With the sheet on, Qt worked the whole sheet out again for every
    part each time a part was put inside another (about 3,300 times for the main window), which was most of the start."""

    def __init__(self, app):
        self.app, self.sheet = app, ""

    def __enter__(self):
        self.sheet = self.app.styleSheet()
        if self.sheet:
            self.app.setStyleSheet("")
        self._waits(False)
        return self

    def __exit__(self, *_a):
        if self.sheet:
            self.app.setStyleSheet(self.sheet)
        self._waits(True)
        return False

    def _waits(self, on):
        style = getattr(self.app, "_sk_style", None)           # 4.383.0 (D46): motion._Waits
        if style is not None:
            style.waits(on)
