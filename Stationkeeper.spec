# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_all

# Edition (set by build.ps1 -Edition):
#   us      Tesseract OCR (HP origin, Google-developed, Google-trained English model) plus docTR (Mindee, Apache 2.0) on
#           ONNX Runtime (Microsoft, MIT), models exported by this project. No RapidOCR or PaddleOCR.
#   legacy  RapidOCR + PaddleOCR PP-OCRv4 models on ONNX Runtime (v1.5.x engine).
US = os.environ.get('AH_EDITION', 'us') == 'us'
# App (set by build.ps1 -App, 2.15.0):
#   user      Stationkeeper: scans and saves corrections. No Trainer, no Improve Reading, no Tesseract training tools.
#   training  Stationkeeper Training: imports corrections packs, trains and tests the reader, exports Knowledge Packs.
TRAINING = os.environ.get('AH_APP', 'user') == 'training'
# 4.256.0 (SR3 of claude/stationkeeper-scif-ready-direction.md): the SCIF build (build.ps1 -Scif writes SCIF = True into
# buildvariant.py) leaves out the code that only logs, keeps training data or keeps notes about the app (scifbuild.py).
# The built program's self test reports any it can still find, and the build's SCIF check fails on it.
import ast, re
_SCIF = bool(re.match(r'\s*SCIF\s*=\s*True', open('buildvariant.py', encoding='ascii').read()))
_scif_src = open('scifbuild.py', encoding='utf-8').read()
_scif_out = list(ast.literal_eval(re.search(r'LEFT_OUT = (\(.*?\))\n', _scif_src, re.S).group(1))) if _SCIF else []

datas = []
binaries = []
hiddenimports = []
for _pkg in ['pypdfium2', 'pypdfium2_raw', 'rapidfuzz', 'openpyxl', 'onnxruntime', 'pptx'] + ([] if US else ['rapidocr_onnxruntime']):
    tmp_ret = collect_all(_pkg)
    datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
# ONNX Runtime ships model-conversion scripts (onnxruntime\transformers: GPT-2, Llama, Whisper...). The app never uses
# them, and Core must hold no language-model tooling (tools\check_core.py), so their files are left out too.
_ort_tools = ('onnxruntime/transformers', 'onnxruntime/quantization', 'onnxruntime/tools')
datas = [d for d in datas if not d[1].replace('\\', '/').startswith(_ort_tools)]
hiddenimports = [h for h in hiddenimports if not h.startswith(('onnxruntime.transformers', 'onnxruntime.quantization', 'onnxruntime.tools'))]
# 3.47.0: imgcore, this project's own compiled picture steps (native\imgcore.c), built by build.ps1 into vendor\imgcore.
# It replaces OpenCV in US editions; the legacy edition keeps OpenCV for RapidOCR.
if not os.path.isfile('vendor/imgcore/imgcore.dll'):
    raise SystemExit('vendor\\imgcore\\imgcore.dll missing: build.ps1 compiles native\\imgcore.c first')
binaries += [('vendor/imgcore/imgcore.dll', '.')]
datas += [('effortdata/effort-data.schema.json', 'effortdata')]   # 4.9.0: the effort data's JSON Schema, app data (not a document)
if US:
    # Tesseract engine + 3 training tools + their DLLs + Google's eng.traineddata, fetched by tools\fetch_tesseract.ps1
    if not os.path.isfile('vendor/tesseract/tesseract.exe'):
        raise SystemExit('vendor\\tesseract missing: run tools\\fetch_tesseract.ps1 first')
    if TRAINING:
        datas += [('vendor/tesseract', 'tesseract')]
        hiddenimports += ['tess_train', 'sandbox']
    else:   # the user app ships the engine only: the training tools stay in Stationkeeper Training
        _tools = ('lstmtraining.exe', 'lstmeval.exe', 'combine_tessdata.exe', 'unicharset_extractor.exe', 'merge_unicharsets.exe',
                  'combine_lang_model.exe')
        for _root, _dirs, _files in os.walk('vendor/tesseract'):
            if 'langdata' in os.path.relpath(_root, 'vendor/tesseract').split(os.sep):
                continue                              # 2.55.0: the character-set table is for training only
            for _f in _files:
                if _f.lower() not in _tools and not _f.lower().startswith('libicu'):   # ICU: only the training tools load it
                    _rel = os.path.relpath(_root, 'vendor/tesseract')
                    datas += [(os.path.join(_root, _f), 'tesseract' if _rel == '.' else os.path.join('tesseract', _rel))]
        hiddenimports += ['sandbox']
    # docTR text finder + reader (2.1.0): two ONNX models exported by this project from Mindee's weights
    if os.environ.get('AH_CLASSIC') != '1':      # Classic build: Tesseract only, no docTR
        if not os.path.isfile('vendor/doctr/doctr_models.json'):
            raise SystemExit('vendor\\doctr missing: export the docTR models first (see vendor\\doctr\\SOURCE.txt)')
        datas += [('vendor/doctr', 'doctr')]
        datas += [('assets/reader/doctr_symbols.onnx', 'doctr'), ('assets/reader/doctr_symbols.json', 'doctr')]   # 4.373.0: tools/teach_symbols.py
        hiddenimports += ['doctr_engine', 'symbolread', 'picturn']
# US edition also leaves out standard-library and helper modules the app never uses that link Windows networking:
# ssl (TLS), asyncio (_overlapped), multiprocessing, psutil. Checked by tools\network_audit.py at build time.
_edition_excludes = (['rapidocr_onnxruntime', 'pyclipper', 'shapely', 'yaml', 'six', 'tqdm', 'colorama', 'cv2',
                      'ssl', '_ssl', 'asyncio', 'multiprocessing', 'psutil'] if US else [])


# Drop hidden imports for submodules excluded below (avoids noisy "not found" errors in the log)
_skip = ('onnxruntime.transformers', 'onnxruntime.quantization', 'onnxruntime.tools', 'pymupdf.layout')
hiddenimports = [h for h in hiddenimports if not h.startswith(_skip)]
hiddenimports += ['defusedxml', 'defusedxml.ElementTree']  # openpyxl uses it only if importable
hiddenimports += ['pictures', 'corrections']   # pictures; corrections (2.15.0)
# 3.14.0: the classic tkinter window is gone; the engine modules it shared are named here so the Qt build finds them.
hiddenimports += ['equations', 'diag', 'effort', 'custdefs', 'volcheck', 'compliance', 'docxw', 'complearn', 'placelearn', 'cwords',
                  'workspace', 'setupdoc', 'master_db', 'keywords', 'offerings', 'acrrules', 'qacheck', 'trainpack']
if TRAINING:
    hiddenimports += ['trainerkit', 'practicewords']   # the Trainer's rules and Improve Reading: Stationkeeper Training only
hiddenimports += ['effortbook', 'effortbookfile', 'skqt.effortbookview']   # 4.177.0: the effort's workbook
hiddenimports += ['effortbooktabs']   # 4.182.0: its Tasks, Meetings, Topics and Notes tabs
hiddenimports += ['effortbookacr', 'skqt.acrcustui']   # 4.183.0: its Acronyms, Decisions and Customer list tabs
hiddenimports += ['effortbookov']   # 4.187.0: its Customer, Customer people, Team, Data calls, Customer Q&A, Deliverables and Wall of Truth tabs
hiddenimports += ['matrixlive', 'outlinelive', 'skqt.matrixliveview']   # 4.185.0, 4.186.0: the matrix workbook and its Outline tab, read live
hiddenimports += ['globalsets', 'setvalues', 'skqt.setplace', 'skqt.tplsetspage', 'skqt.setvaluesview', 'skqt.setformatpage', 'settemplate', 'skqt.settplview']   # 4.332.0 to 4.335.0: template sets
hiddenimports += ['skqt.fieldnames', 'skqt.gotopages', 'skqt.namewrap', 'whatsnew3']   # 4.357.0: clearer screens
hiddenimports += ['symbolread', 'picturn', 'poorpics', 'skqt.poorline']         # 4.373.0: picture reading
hiddenimports += ['skqt.flow']                                                   # 4.364.0: rows that wrap
hiddenimports += ['startplace', 'skqt.docfolderpick', 'skqt.addplan', 'skqt.addlines', 'skqt.startfiles', 'skqt.ownplaces', 'skqt.splitbutton']   # 4.376.0: an effort from its files
hiddenimports += ['ourcopy', 'skqt.returnit']   # 4.377.0: a customer's file that is also our deliverable
hiddenimports += ['draftnames', 'skqt.booksend', 'skqt.shredpages']         # 4.375.0: drafts' names, styles sent to the workbook, large files
hiddenimports += ['skqt.partvalues']                                             # 4.363.0: one Quick Parts page
hiddenimports += ['custqaset', 'qaread', 'qaanswers', 'sendto', 'skqt.custqaline', 'skqt.custqaanswers', 'skqt.shredanswers', 'qachanges', 'skqt.custqamarks']   # 4.320.0 to 4.322.0: customer questions and answers
hiddenimports += ['sktags', 'sectiontags', 'sectionaccept', 'skqt.sectionrows']   # 4.353.0: Stationkeeper's hidden tags
hiddenimports += ['prodengine.pe.pagenum', 'pagenums', 'pagecheck', 'skqt.pagenumspage']   # 4.349.0: Page Numbers
hiddenimports += ['programback']   # 4.329.1: acronym work left behind by a dropped program document
hiddenimports += ['owntypes']      # 4.337.0: the person's own document types
hiddenimports += ['skqt.movedoc', 'skqt.docversionask', 'skqt.docdetails']   # 4.338.0: reached by __import__ from a document's right-click
hiddenimports += ['docchoice', 'skqt.docpicker', 'skqt.picsfromdocs']   # 4.338.0: Select a Document
hiddenimports += ['filerule', 'amendforms', 'pdfword', 'finalpdf', 'skqt.pdfbeside']   # 4.361.0: Submit and volumes, the PDF against its Word file
hiddenimports += ['skqt.acrviewkeep']   # 4.187.7: reached by __import__ (Keep my zoom and place)
hiddenimports += ['skia']   # Google Skia (BSD-3): draws SVG pictures for OCR
hiddenimports += ['skqt.keyspage', 'skqt.acrtopline', 'skqt.skipui', 'keys', 'skqt.qadrawer', 'skqt.readerview', 'readerfolder', 'skqt.reshredbar', 'skqt.effortvaluesview', 'skqt.shredpick', 'skqt.shredgoesto', 'skqt.shredformat', 'skqt.shrednotyet', 'skqt.boxes', 'skqt.nameroom', 'skqt.onebutton', 'skqt.acrkey', 'skqt.shredhow', 'howsubmit', 'skqt.editedoffer', 'editednext', 'skqt.offerline', 'skqt.duedialog', 'duedate', 'tablelimits', 'subvols', 'custlistoffer', 'skqt.acrlistoffer', 'skqt.numberline', 'numberoffer', 'filecheck', 'nextstep', 'newestdraft', 'skqt.nextline', 'skqt.draftfollow', 'skqt.loosecheck', 'counted', 'saydate', 'skqt.matrixformat', 'skqt.rulesdates', 'reshred',
                  'shredtypes', 'drawholes', 'inkwords', 'acrjoined', 'labelref', 'acrtextdef', 'acrphrase', 'picsure', 'acrpropose', 'picmeaning', 'skqt.viewcache', 'skqt.suggestmeanings', 'effortset', 'skqt.acrpick', 'skqt.matrixsave', 'scansay', 'skqt.fixtext', 'matrixhistory', 'newversion', 'skqt.matrixplace', 'skqt.structpass', 'structmark', 'skqt.comppass', 'compmark', 'skqt.delivpass', 'delivmark', 'custstruct', 'skqt.custtree', 'skqt.headlines', 'ideas', 'ideanotes', 'skqt.noteheading', 'custinfo', 'skqt.custinfopage', 'skqt.outlinepage', 'skqt.typechips', 'skqt.shredfocus', 'effortdata', 'skqt.watchauto', 'skqt.docgroups', 'skqt.graphicspage', 'skqt.makechecked', 'skqt.shredband', 'skqt.shredselbar', 'skqt.shredprogress', 'ocrjoin', 'skqt.overviewpage', 'skqt.effortpages', 'skqt.undoline', 'skqt.namedtplpage', 'skqt.globalview', 'skqt.globalpage', 'skqt.effortsetview', 'skqt.styleedit', 'skqt.styleversions', 'stylehistory', 'skqt.programsview', 'homes', 'skqt.homeask', 'skqt.reftext', 'skqt.redlinechoose', 'skqt.noeffort', 'skqt.backuppage', 'skqt.docclean', 'skqt.emptyview', 'skqt.setuporderview', 'skqt.setuppreviewview', 'skqt.assignview', 'skqt.shredmenu', 'picpool', 'pictext', 'pdfread', 'skqt.acrdbcheck', 'skqt.shredgoes', 'goeswith', 'skqt.shredlinks', 'skqt.acrlate', 'skqt.meanwins', 'skqt.meanpick', 'skqt.acrtypeui', 'skqt.acrseekui', 'skqt.acruses', 'acrseek', 'skqt.picback', 'skqt.efforttag', 'skqt.adddocs', 'skqt.draftreader', 'skqt.acrtabcount', 'skqt.putback', 'skqt.effortreuse', 'exclusionlists', 'docfinder', 'skqt.docfinderout', 'acrcustuse', 'acrdbs', 'skqt.settingsdbs', 'docnumbers', 'ocrcase', 'skqt.inappreview', 'skqt.gredition', 'skqt.inappcheck', 'picacrcheck', 'picsize', 'skqt.partnames', 'skqt.redlinemarkpage', 'acrordinary', 'skqt.acrordinaryui', 'outsidematrix', 'outsideplan', 'outsidelater', 'skqt.outsidematrixview', 'incoming', 'skqt.incomingwin', 'draftlost', 'putback', 'oldpics', 'grnum', 'peoplenames']   # 4.1.0, 4.2.0: reached only through __import__ (tests/test_hidden_imports.py)
hiddenimports += ['matrixover', 'overanswers', 'overrows', 'overnew', 'xlsxrows', 'wordrows', 'outsideword', 'skqt.overdoc', 'skqt.overpage', 'skqt.overnewview']   # 4.370.0: a matrix laid over the solicitation
hiddenimports += ['rulenew', 'skqt.rulesnew', 'skqt.rulesfit']   # 4.371.0: Global rule changes on an effort
hiddenimports += ['skqt.globalnotice', 'skqt.settingsbackview', 'skqt.settingsfit', 'skqt.yourname', 'effortnumber', 'settingsback', 'myname']   # 4.378.0
datas += [('assets/scanner.ico', 'assets'), ('assets/trainer.ico', 'assets'), ('assets/scanner_256.png', 'assets'), ('assets/drop_arrow.png', 'assets')]   # window/taskbar icons; the menu's Stationkeeper mark (2.88.0)
if os.path.isdir('assets/brand'):              # 3.0.3: the company logos built into the program (logo_01.png...)
    datas += [('assets/brand', 'assets/brand')]
datas += [('assets/common_words.txt', 'assets')]   # SCOWL common words: sentence-end words are not abbreviations
datas += [('assets/spelling_words.txt', 'assets')]   # 3.54.0: SCOWL words for Technical Edit's spelling check
datas += [('assets/person_names.txt', 'assets')]      # 4.365.0: U.S. Census names, for Decide's Likely Ordinary Words
datas += [('README.txt', 'docs'), ('OVERVIEW.md', 'docs'), ('SECURITY.md', 'docs')]   # 2.90.0: the read-me files live in the program; the app keeps About Stationkeeper filled from them

def make_analysis(script, qt=True):
  return Analysis(
    [script],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=[h for h in hiddenimports + (['skqt', 'skqt.mainwin', 'skqt.findmeet', 'skqt.readpage', 'skqt.assign', 'skqt.design', 'skqt.structure', 'skqt.prove', 'structure_ops', 'skqt.matrixpage', 'skqt.setuppage', 'skqt.crosswalkpage', 'crosswalk', 'effortstate', 'skqt.homepage', 'skqt.dashpage', 'reviewpkt', 'skqt.recordpage', 'skqt.reviewpage', 'acrsession', 'skqt.acronympage', 'skqt.effortlistpage', 'docintake', 'skqt.custdocs', 'skqt.qapage', 'skqt.keywordspage', 'skqt.exportallpage', 'skqt.settingspage', 'outline_ops', 'structstart', 'capture', 'skqt.trainingwin', 'skqt.trainerpage', 'skqt.pkgimport', 'skqt.updates', 'updatepack', 'edsign', 'skqt.people', 'authorlist', 'skqt.safety', 'skqt.modes', 'lineage', 'workmode', 'datahome', 'effortcheck', 'supportfile', 'skqt.helpcenter', 'skqt.progress', 'skqt.librarypage', 'ctxdocs', 'skqt.ctxassign', 'changereview', 'skqt.changeview', 'skqt.nowheel', 'skqt.listspage', 'skqt.adaptive', 'skqt.whereview', 'delivboard', 'skqt.delivboardview', 'branding', 'effortcal', 'skqt.brandview', 'skqt.calview', 'teampack', 'skqt.teamview', 'effortfolders', 'unfiled', 'effortsummary', 'postsub', 'skqt.effortshome', 'skqt.unfiledview', 'skqt.postsubpage', 'tzones', 'readablejob', 'tqexport', 'skqt.stagesedit', 'process', 'skqt.processview', 'skqt.rolesview', 'doctypes', 'skqt.doctypeui', 'skqt.doctypesview', 'watch', 'skqt.watchview', 'folderplan', 'skqt.folderplanview', 'ocrpdf', 'sheetview', 'captures', 'skqt.captureview', 'sensitivity', 'secure', 'buildvariant', 'skqt.sensgate', 'custqa', 'skqt.custqapage', 'whatchanged', 'skqt.whatview', 'custfocus', 'amendinst', 'skqt.guide', 'skqt.starteffort', 'graphics', 'customdict', 'effortsched', 'sincelast', 'pagebudget', 'mywork', 'skqt.schedview', 'skqt.budgetview', 'skqt.myworkpage', 'themes', 'storyboard', 'skqt.storyboardpage', 'walloftruth', 'skqt.wallpage', 'pkgcheck', 'xrefcheck', 'draftcompare', 'skqt.checkspage', 'prodrules', 'prodcopy', 'prodfix', 'prodword', 'prodlearn', 'prodtemplate', 'issuelog', 'walknotes', 'skqt.notethis', 'skqt.walkview', 'prodparts', 'prodoffice', 'stagecolors', 'roleaccess', 'skqt.roleview', 'prodengine.pe.listnum', 'skqt.prodstdpage', 'skqt.prodfixpage', 'prodengine', 'prodengine.engine', 'prodengine.engine.pkg', 'prodengine.engine.guard', 'prodengine.engine.fingerprint', 'prodengine.engine.ordered', 'prodengine.engine.safewrite', 'prodengine.engine.ops', 'prodengine.engine.ops.word_ops', 'prodengine.engine.ops.merge', 'prodengine.pe', 'prodengine.pe.rules', 'prodengine.pe.tables', 'prodengine.pe.docmap', 'prodengine.pe.fixes', 'prodengine.pe.fixes2', 'prodengine.pe.sections', 'prodengine.pe.hf', 'prodengine.pe.lists', 'prodengine.pe.terms', 'prodengine.pe.fonts', 'compliance_read',
                                    'assign_ops', 'wordlists', 'wordsheets', 'macrocapture', 'skqt.macrotake', 'ruleguard', 'rulefacets', 'rulelimits', 'shortline', 'submithold', 'skqt.rulecells', 'skqt.rulesfilter', 'trainlib', 'trainsession', 'skqt.trainlibpage', 'skqt.trainsessview', 'skqt.trainsend', 'skqt.finishline', 'standboard', 'techword', 'pagecounts', 'skqt.standcard', 'jobpeople', 'skqt.whosejobs', 'skqt.schedule', 'skqt.viewswitch', 'skqt.custcard', 'skqt.factrow', 'onpurpose', 'skqt.purposebox'] if qt else []) if h not in _scif_out],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # pymupdf/__init__.py runs `try: import pymupdf.layout except ImportError`.
    # The layout add-on (pymupdf_layout / pymupdf4llm) is unused by this app and its
    # ONNX/YAML resources do not survive freezing -> FileNotFoundError at startup.
    # Excluding it turns that import into a clean ImportError that PyMuPDF swallows.
    excludes=['pymupdf', 'fitz', 'pymupdf.layout', 'pymupdf4llm', 'matplotlib', 'scipy', 'pandas',
              'IPython', 'jupyter', 'notebook', 'pytest',
              'onnxruntime.quantization', 'onnxruntime.transformers', 'onnxruntime.tools',
              ] + (['PySide6.QtNetwork'] if qt else ['PySide6', 'shiboken6']) + _edition_excludes   # Qt only in Stationkeeper (Qt), 2.59.0
             + ['tkinter', '_tkinter', 'customtkinter', 'darkdetect', 'PIL.ImageTk', 'PIL._tkinter_finder']   # 3.14.0: no classic window
             + ['docx']   # 3.42.0: python-docx is for the tests only; the program reads Word with its own reader
             + ['_hashlib', 'PIL._avif', 'PIL.AvifImagePlugin', 'PIL._imagingft']   # 3.14.1: OpenSSL (Python's own SHA and BLAKE2 serve
                                                                                    # every hash), AVIF pictures, FreeType text drawing
             + ([] if TRAINING else ['tess_train', 'trainerkit'])
             + _scif_out,                                 # 4.256.0 (SR3): only in the SCIF build
    noarchive=False,
    optimize=0,
  )

# Only the Qt window ships: Stationkeeper.exe (skqt_main.py) and StationkeeperTraining.exe (skqt_training.py). 3.14.0: the
# classic tkinter window is retired and no longer in the source.
# Strip payload the app never uses: PyMuPDF layout models + C headers/libs, OpenCV video (FFmpeg) DLL.
def _keep(entry):
    dest = entry[0].replace('/', '\\').lower()
    return not (dest.startswith('pymupdf\\layout') or dest.startswith('pymupdf\\mupdf-devel')
                or 'opencv_videoio_ffmpeg' in dest
                or dest.startswith('onnxruntime\\datasets'))   # ONNX Runtime demo models: unused, and the leak check allows no stray .onnx
# No Qt network parts: QtNetwork and the plugins that need it (TLS back ends, network information) are left out.
# The app imports none of them; tools\network_audit.py would fail the build on Qt6Network.dll.
def _keep_qt(entry):
    dest = entry[0].replace('/', '\\').lower()
    return _keep(entry) and _lean(dest) and not ('qt6network' in dest or 'qtnetwork' in dest or '\\plugins\\tls' in dest
                                 or '\\plugins\\networkinformation' in dest)

# 3.14.1: nothing ships that the program does not use.
# Tesseract runs as its own program from tesseract\ with its DLLs beside it; PyInstaller also copies those DLLs to the
# top of _internal (it follows tesseract.exe's dependencies), where nothing loads them.
_TESS_DLLS = {f.lower() for f in os.listdir('vendor/tesseract') if f.lower().endswith('.dll')} if os.path.isdir('vendor/tesseract') else set()
# Qt: the window draws with the Windows platform plugin and the Fusion style, in English, with no OpenGL and no SVG.
# Pictures it opens: PNG and BMP (built in), JPEG, GIF, and the window's ICO icon.
_QT_IMAGE_KEEP = {'qjpeg.dll', 'qgif.dll', 'qico.dll'}
def _lean(dest):
    if '\\' not in dest and dest in _TESS_DLLS | {'libcrypto-3.dll'}:
        return False
    if dest.startswith('pyside6\\'):
        rest = dest[len('pyside6\\'):]
        if rest in ('opengl32sw.dll', 'qt6svg.dll') or rest.startswith('translations\\'):
            return False
        if rest.startswith(('plugins\\generic\\', 'plugins\\styles\\', 'plugins\\iconengines\\')):
            return False
        if rest.startswith('plugins\\platforms\\') and rest != 'plugins\\platforms\\qwindows.dll':
            return False
        if rest.startswith('plugins\\imageformats\\') and rest.split('\\')[-1] not in _QT_IMAGE_KEEP:
            return False
    return True

a = make_analysis('skqt_training.py' if TRAINING else 'skqt_main.py', qt=True)
a.datas = [e for e in a.datas if _keep_qt(e)]
a.binaries = [e for e in a.binaries if _keep_qt(e)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='StationkeeperTraining' if TRAINING else 'Stationkeeper',
    icon='assets/trainer.ico' if TRAINING else 'assets/scanner.ico',
    version='version_info_trainer.txt' if TRAINING else 'version_info.txt',  # Windows file properties (publisher, description, version)
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX-packed DLLs trip corporate EDR/AV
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
    name='StationkeeperTraining' if TRAINING else 'Stationkeeper',
)
