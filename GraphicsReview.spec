# -*- mode: python ; coding: utf-8 -*-
# Graphics Review (GR1, open item 162), built by build.ps1 -App review (AH_APP=review). A second program from
# Stationkeeper's code, like Stationkeeper Training, but slim: graphicsreview_main.py, its skqt modules (gr*.py),
# grmodel.py, grjoin.py, grnum.py, grstore.py, skreviewfile.py (reads GR1's first .skreview files) and the shared network guard
# (netguard.py), on Qt Core, Gui, Widgets and Svg (SVG pictures). No engine (app_gui), no reader (Tesseract, docTR),
# no Word engine, no PDF, Excel or picture packages. Its own spec because it shares no payload with
# Stationkeeper.spec; the lean and network rules below are the same as Stationkeeper's.
import os
import re

_src = open('app_gui.py', encoding='utf-8').read()
VERSION = re.search(r'^APP_VERSION = "([0-9.]+)"', _src, re.M).group(1)   # it carries Stationkeeper's version
_parts = [int(x) for x in VERSION.split('.')] + [0, 0, 0, 0]
os.makedirs('build/review', exist_ok=True)
with open('build/review/review_version.txt', 'w', encoding='ascii') as _f:
    _f.write(VERSION)
with open('build/review/version_info_review.txt', 'w', encoding='utf-8') as _f:     # Windows file properties
    _f.write(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={tuple(_parts[:4])}, prodvers={tuple(_parts[:4])}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Nicholas Michalenko'),
      StringStruct('FileDescription', 'Graphics Review - mark up graphics, talk each mark through, decide on each version'),
      StringStruct('FileVersion', '{VERSION}'),
      StringStruct('InternalName', 'GraphicsReview'),
      StringStruct('LegalCopyright', 'Copyright 2026 Nicholas Michalenko'),
      StringStruct('OriginalFilename', 'GraphicsReview.exe'),
      StringStruct('ProductName', 'Graphics Review'),
      StringStruct('ProductVersion', '{VERSION}'),
      StringStruct('Comments', 'Runs fully offline. Makes no network connections.')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""")

# Everything of Stationkeeper's that the review program must never carry (tests/test_graphicsreview_slim.py proves the
# source does not import them; these keep PyInstaller from pulling any of them in by a stray hook).
EXCLUDES = ['app_gui', 'diag', 'secure', 'workmode', 'datahome', 'walknotes', 'issuelog', 'imgops', 'equations',
            'skqt.mainwin', 'skqt.modes', 'skqt.pointat', 'skqt.adaptive', 'skqt.nowheel', 'skqt.palette',
            'pypdfium2', 'pypdfium2_raw', 'numpy', 'PIL', 'openpyxl', 'onnxruntime', 'rapidfuzz', 'pptx', 'docx', 'lxml',
            'cv2', 'skia', 'rapidocr_onnxruntime', 'pymupdf', 'fitz', 'matplotlib', 'scipy', 'pandas', 'IPython',
            'pytest', 'tkinter', '_tkinter', 'customtkinter', 'PIL.ImageTk', 'ssl', '_ssl', '_hashlib', 'asyncio',
            'multiprocessing', 'psutil', 'yaml', 'defusedxml', 'sqlite3', 'xmlrpc',
            'PySide6.QtNetwork', 'PySide6.QtQml', 'PySide6.QtQuick', 'PySide6.QtPdf',
            'PySide6.QtMultimedia', 'PySide6.QtWebEngineCore', 'PySide6.QtOpenGL']
_QT_IMAGE_KEEP = {'qjpeg.dll', 'qgif.dll', 'qwebp.dll', 'qtiff.dll', 'qsvg.dll', 'qico.dll'}
# PNG and BMP are built into Qt; JPEG, GIF, WebP, TIFF and SVG for pictures ("This needs to support all images", his
# words 2026-12-14 23:46 MT); ICO for the window icon. SVG needs Qt6Svg (no network code).


def _keep(entry):
    """Stationkeeper's lean rules (Stationkeeper.spec _keep_qt / _lean): no Qt networking, TLS, OpenGL fallback,
    translations or extra plugins; only the Windows platform plugin and the picture formats above."""
    dest = entry[0].replace('/', '\\').lower()
    if 'qt6network' in dest or 'qtnetwork' in dest or '\\plugins\\tls' in dest or '\\plugins\\networkinformation' in dest:
        return False
    if '\\' not in dest and dest == 'libcrypto-3.dll':
        return False
    if dest.startswith('pyside6\\'):
        rest = dest[len('pyside6\\'):]
        if rest in ('opengl32sw.dll', 'qt6pdf.dll', 'qt6qml.dll', 'qt6quick.dll') or rest.startswith('translations\\'):
            return False
        if rest.startswith(('plugins\\generic\\', 'plugins\\styles\\', 'plugins\\iconengines\\', 'plugins\\tls\\')):
            return False
        if rest.startswith('plugins\\platforms\\') and rest != 'plugins\\platforms\\qwindows.dll':
            return False
        if rest.startswith('plugins\\imageformats\\') and rest.split('\\')[-1] not in _QT_IMAGE_KEEP:
            return False
    return True


a = Analysis(
    ['graphicsreview_main.py'],
    pathex=[],
    binaries=[],
    datas=[('build/review/review_version.txt', '.'), ('assets/scanner.ico', 'assets'), ('assets/drop_arrow.png', 'assets'),
           ('README.txt', 'docs'), ('OVERVIEW.md', 'docs'), ('SECURITY.md', 'docs')]
          + [('assets/brand/' + f, 'assets/brand') for f in (sorted(os.listdir('assets/brand'))
             if os.path.isdir('assets/brand') else []) if f.startswith('logo_') and f.lower().endswith('.png')],   # 4.202.0: every look's file; branding keeps three logos
    hiddenimports=['skqt.grwin', 'skqt.grcanvas', 'skqt.grfiles', 'skqt.grthreads', 'skqt.grdialogs', 'skqt.grstyle', 'skqt.gredition', 'skqt.grcompare', 'skqt.grpacks', 'skqt.grtyped', 'skqt.grsendback',
                   'skqt.logoplate', 'skqt.grsize', 'skqt.winfit', 'skqt.motion', 'skqt.titlecase', 'techheads', 'grmodel', 'grjoin', 'grnum', 'grstore', 'grhere', 'skreviewfile', 'netguard', 'PySide6.QtSvg'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
    optimize=0,
)
a.datas = [e for e in a.datas if _keep(e)]
a.binaries = [e for e in a.binaries if _keep(e)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GraphicsReview',
    icon='assets/scanner.ico',
    version='build/review/version_info_review.txt',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,                  # UPX-packed DLLs trip corporate EDR/AV
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='GraphicsReview',
)
