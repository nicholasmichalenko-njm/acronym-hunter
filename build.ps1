# Builds the app ONCE and makes the package:
#   Stationkeeper_US_<version>.zip Stationkeeper: scans, saves corrections -> GitHub Release (generic data only)
#   Stationkeeper_US_Training_<version>.zip  Stationkeeper Training (-App training): imports corrections, trains the reader,
#                                  exports Knowledge Packs. 4.161.0 (TR1): built only when the admin asks, kept on his
#                                  PCs; never on the GitHub release (the reader trainer is admin only)
#   internal_builds\Stationkeeper_Internal_<pack>.zip     -> approved SharePoint ONLY (when -KnowledgePack is given)
# Training features can be switched off for a distribution in base\config\app_settings.json (allow_training).
#
# Data boundary: the GitHub packages are built from base\ ONLY, never from the working database or config\.
# A leak check refuses to finish if anything outside the approved file list, or any model file, would ship.
#
#   powershell -ExecutionPolicy Bypass -File .\build.ps1
#   powershell -ExecutionPolicy Bypass -File .\build.ps1 -KnowledgePack "S:\Approved\AcronymHunter_Knowledge_2026.11.03-1400.zip"
#
# Editions:
#   -Edition us      (default) Tesseract OCR: HP origin, Google-developed, Google-trained English model. CPU training built in.
#                    Plus docTR (Mindee, Apache 2.0) on ONNX Runtime (Microsoft) as a second text finder and reader.
#                    Needs vendor\tesseract once: tools\build_tesseract.ps1 (built from source with no network library).
#   -Edition legacy  RapidOCR + PaddleOCR (Baidu) models on ONNX Runtime, the v1.5.x engine: Stationkeeper_Legacy.zip.
#   -Classic         US edition without docTR: Tesseract is the only reader (for reviewers who want no neural text finder).
#                    On request only: routine releases ship Stationkeeper_US.zip only (4.161.0; with Stationkeeper_US_Training.zip from 2.15.0 to 4.160.0).
#   -App training    Stationkeeper Training instead of Stationkeeper (same code, its own program and package).
#   -App review      GR1: Graphics Review, the slim program for marking up graphics (tools\build_review.ps1,
#                    GraphicsReview.spec): Graphics_Review_Authors_<version>.zip. Its own checks; nothing else is built.
#   -Scif            2.97.0: the SCIF build, Stationkeeper_US_SCIF.zip. SCIF-ready from its first start: no logs, no
#                    training data, no bug reports or support files, and it seals its program and data folders so it
#                    cannot be switched back (secure.py). Stationkeeper only (never Training); no update pack of its own.
param([string]$KnowledgePack = "", [ValidateSet('us', 'legacy')][string]$Edition = 'us', [switch]$Classic,
      [ValidateSet('user', 'training', 'review')][string]$App = 'user', [switch]$Scif)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($App -eq 'review') {                       # GR1: Graphics Review shares no payload with Stationkeeper
    if ($Scif -or $Classic -or $KnowledgePack -or $Edition -ne 'us') { throw "Graphics Review is built on its own (no -Scif, -Classic, -KnowledgePack or -Edition)." }
    $env:AH_APP = 'review'
    & (Join-Path $PSScriptRoot 'tools\build_review.ps1')
    return
}

$env:AH_EDITION = $Edition
$prefix = if ($Edition -eq 'us') { 'Stationkeeper_US' } else { 'Stationkeeper_Legacy' }
$env:AH_CLASSIC = if ($Classic) { '1' } else { '' }
if ($Classic) { $prefix = 'Stationkeeper_US_Classic' }
$env:AH_APP = $App
$exeName = if ($App -eq 'training') { 'StationkeeperTraining' } else { 'Stationkeeper' }
# 2.74.0: Stationkeeper.exe (StationkeeperTraining.exe) is the Qt window. 2.75.0: the classic window no longer ships.
$qtExe = $exeName
$qtTest = if ($App -eq 'training') { 'qt_training_selftest.txt' } else { 'qt_selftest.txt' }
if ($App -eq 'training') { $prefix = "${prefix}_Training" }
if ($Scif) {
    if ($App -ne 'user' -or $Edition -ne 'us' -or $Classic) { throw "The SCIF build is Stationkeeper, US edition, only." }
    $prefix = 'Stationkeeper_US_SCIF'
}

function Test-PublicPackage([string]$dir) {
    # 1. Only these files may sit outside _internal
    # 2.90.0: the program, its read-me folder and nothing else (no data, no config: the app makes those in Stationkeeper Data)
    $allowed = @("$exeName.exe", 'About Stationkeeper\README.txt', 'About Stationkeeper\OVERVIEW.md', 'About Stationkeeper\SECURITY.md',
                 'About Stationkeeper\CHECKSUM.txt')
    $root = (Resolve-Path $dir).Path
    $files = Get-ChildItem $root -Recurse -File -Force | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
    $outside = $files | Where-Object { $_ -notlike '_internal\*' }
    $extra = $outside | Where-Object { $allowed -notcontains $_ }
    if ($extra) { throw "LEAK CHECK FAILED: unexpected file(s) in public package: $($extra -join ', ')" }
    # 2. The read-me files are this project's own, byte for byte (in the program and in About Stationkeeper)
    foreach ($f in 'README.txt', 'OVERVIEW.md', 'SECURITY.md') {
        foreach ($c in "_internal\docs\$f", "About Stationkeeper\$f") {
            if ((Get-FileHash "$root\$c").Hash -ne (Get-FileHash $f).Hash) { throw "LEAK CHECK FAILED: $c differs from $f" }
        }
    }
    if (Test-Path "$root\config") { throw "LEAK CHECK FAILED: a config folder in the public package" }
    # 3. No model files except the public ones bundled with RapidOCR; no working data anywhere
    if ($Edition -eq 'us') {
        # US edition: no Chinese-origin OCR code or models; Google's public English model; and only the two docTR
        # models this project exported from Mindee's weights, byte for byte as recorded in vendor\doctr\doctr_models.json,
        # and the small symbol reader this project taught itself (assets\reader)
        $foreign = $files | Where-Object { $_ -match 'rapidocr|paddle|pyclipper|shapely|\\cv2\\|opencv' }   # 3.47.0: no OpenCV
        if ($foreign) { throw "ORIGIN CHECK FAILED: legacy OCR files in the US edition: $($foreign -join ', ')" }
        $onnx = @($files | Where-Object { $_ -like '*.onnx' } | Sort-Object)
        $want = if ($Classic) { @() } else { @('_internal\doctr\doctr_det.onnx', '_internal\doctr\doctr_reco.onnx', '_internal\doctr\doctr_symbols.onnx') }
        if (($onnx -join ',') -ne ($want -join ',')) { throw "LEAK CHECK FAILED: unexpected ONNX model file(s): $($onnx -join ', ')" }
        $dinfo = Get-Content "vendor\doctr\doctr_models.json" -Raw | ConvertFrom-Json
        foreach ($m in $(if ($Classic) { @() } else { @('doctr_det', 'doctr_reco') })) {
            $h = (Get-FileHash "$root\_internal\doctr\$m.onnx").Hash
            if ($h -ne $dinfo.models.$m.onnx_sha256) { throw "ORIGIN CHECK FAILED: $m.onnx is not the file this project exported (SHA-256 mismatch)" }
        }
        if (-not $Classic) {   # 4.373.0: the signs on drawings, taught on made-up words by tools\teach_symbols.py
            $sinfo = Get-Content "assets\reader\doctr_symbols.json" -Raw | ConvertFrom-Json
            $h = (Get-FileHash "$root\_internal\doctr\doctr_symbols.onnx").Hash
            if ($h -ne $sinfo.onnx_sha256) { throw "ORIGIN CHECK FAILED: doctr_symbols.onnx is not the file this project taught (SHA-256 mismatch)" }
            if ($dinfo.models.doctr_reco.onnx_sha256 -ne $sinfo.for_reader_sha256) { throw "BUILD CHECK FAILED: doctr_symbols.onnx belongs to another docTR reader; run tools\teach_symbols.py" }
        }
        $tdata = $files | Where-Object { $_ -like '*.traineddata' }
        if (($tdata -join ',') -ne '_internal\tesseract\tessdata\eng.traineddata') { throw "LEAK CHECK FAILED: unexpected model file(s): $($tdata -join ', ')" }
        $engHash = (Get-FileHash "$root\_internal\tesseract\tessdata\eng.traineddata").Hash
        if ($engHash -ne '8280AED0782FE27257A68EA10FE7EF324CA0F8D85BD2FD145D1C2B560BCB66BA') { throw "LEAK CHECK FAILED: eng.traineddata is not Google's tessdata_best file" }
        if (-not (Test-Path "$root\_internal\tesseract\tesseract.exe")) { throw "BUILD CHECK FAILED: Tesseract engine missing" }
        # 2.15.0: training belongs to Stationkeeper Training. The user app ships no training tools and no training code.
        $tools = @($files | Where-Object { $_ -match '\\(lstmtraining|lstmeval|combine_tessdata)\.exe$' })
        if ($App -eq 'user' -and $tools) { throw "SPLIT CHECK FAILED: training tools in Stationkeeper: $($tools -join ', ')" }
        if ($App -eq 'training' -and $tools.Count -ne 3) { throw "BUILD CHECK FAILED: Stationkeeper Training needs lstmtraining, lstmeval and combine_tessdata" }
        if (-not (Select-String -Path "$root\_internal\tesseract\SOURCE.txt" -Pattern 'DISABLE_CURL=ON' -Quiet)) { throw "BUILD CHECK FAILED: vendor\tesseract is not the no-network source build (run tools\build_tesseract.ps1)" }
    } else {
        $models = $files | Where-Object { $_ -like '*.onnx' -and $_ -notlike '_internal\rapidocr_onnxruntime\models\*' }
        if ($models) { throw "LEAK CHECK FAILED: model file(s) outside the public RapidOCR models: $($models -join ', ')" }
    }
    $bad = $files | Where-Object { $_ -match 'ocr_ignore|knowledge|training_data|\.ahproj|_local_sandbox|\\logs\\|samples\.csv|labels\.txt' }
    if ($bad) { throw "LEAK CHECK FAILED: working data in public package: $($bad -join ', ')" }
    # Nicholas 2026-12-14: the Production Datum and any acronym list never ship, in any form
    $bad = $files | Where-Object { $_ -match '\.skgs$|\.skdata$|\.skteam$|\.sklib$|global_standards\.json|global_notice\.json|datum_values\.json|Production Datum|Global Standards|Stationkeeper Data|\\Efforts\\|acronym[^\\]*\.(csv|xlsx|xls|xlsm|docx|doc|json|txt|zip)$|custom_dictionaries|production_standards|production_parts|template_library' }
    if ($bad) { throw "LEAK CHECK FAILED: working data in public package: $($bad -join ', ')" }
    "Leak check passed: $dir ($($files.Count) files, data identical to base\)"
}

# 2.97.0: the SCIF build carries buildvariant.SCIF = True; the file goes back to False whatever happens
$variant = "SCIF = False      # 2.97.0: True only in the SCIF build (build.ps1 -Scif writes it); logging and training are left out"
if ($Scif) { Set-Content -Encoding ascii buildvariant.py ($variant -replace '^SCIF = False', 'SCIF = True ') }
# 3.47.0: compile this project's picture steps (native\imgcore.c) with the MSYS2 UCRT64 GCC that builds Tesseract.
# Plain C, no network or file code; linked only against Windows' C runtime. The DLL is rebuilt every build from source.
$gcc = @("$env:USERPROFILE\ah_toolchain\msys64\ucrt64\bin\gcc.exe") + @((Get-Command gcc.exe -ErrorAction SilentlyContinue).Source) |
       Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $gcc) { throw "BUILD CHECK FAILED: GCC not found to compile native\imgcore.c (run tools\build_tesseract.ps1 once for the toolchain)" }
New-Item -ItemType Directory -Force vendor\imgcore | Out-Null
$env:PATH = (Split-Path $gcc) + ';' + $env:PATH
& $gcc -O3 -ffp-contract=off -fno-fast-math -static-libgcc -s -shared "-Wl,--no-insert-timestamp" -o vendor\imgcore\imgcore.dll native\imgcore.c
if ($LASTEXITCODE -ne 0) { throw "BUILD CHECK FAILED: native\imgcore.c did not compile" }
"imgcore built: $((Get-FileHash vendor\imgcore\imgcore.dll).Hash)"
try {
    & .\venv\Scripts\pyinstaller.exe --noconfirm --clean Stationkeeper.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed. See output above." }
} finally {
    if ($Scif) { Set-Content -Encoding ascii buildvariant.py $variant }
}

$out = "dist\$exeName"
# 2.90.0: no data or config ships (the app makes the master database and its settings in Stationkeeper Data on first
# start). The read-me files are in _internal\docs (update packs carry them) and in About Stationkeeper for people to read.
New-Item -ItemType Directory -Force "$out\About Stationkeeper" | Out-Null
Copy-Item README.txt, OVERVIEW.md, SECURITY.md "$out\About Stationkeeper" -Force
# 2.59.0: the Qt edition starts (window shown and closed at once; no effort opened)
if (Test-Path "$out\$qtExe.exe") {
    if ($Scif) {                                    # never the build PC's own data folder: the SCIF build seals it
        $scifData = "_local_sandbox\scif_selftest_data"
        Remove-Item -Recurse -Force $scifData -ErrorAction SilentlyContinue
        New-Item -ItemType Directory -Force $scifData | Out-Null
        $env:SK_DATA_DIR = (Resolve-Path $scifData).Path
    }
    try {
        # 3.0.1: the SCIF build also reads a real sample file, so the check below proves --selftest with files keeps no
        # logs and no file names or terms in SCIF-ready
        $stArgs = if ($Scif) { @('--selftest', (Resolve-Path 'test_samples\Kestrel_Design_Note.docx').Path) } else { @('--selftest') }
        $q = Start-Process -FilePath "$out\$qtExe.exe" -ArgumentList $stArgs -Wait -PassThru
    } finally {
        if ($Scif) { Remove-Item Env:SK_DATA_DIR -ErrorAction SilentlyContinue }
    }
    $qt = Get-Content "$out\_local_sandbox\$qtTest" -ErrorAction SilentlyContinue
    if ($q.ExitCode -ne 0 -or -not ($qt -match 'PASS')) { throw "QT SELFTEST FAILED: $qtExe.exe did not start (exit $($q.ExitCode)): $qt" }
    # 4.373.0 (PR-3): every edition with docTR reads the signs on drawings, SCIF too
    if ($App -eq 'user' -and $Edition -eq 'us' -and -not $Classic -and -not ($qt -match 'signs: read')) { throw "BUILD CHECK FAILED: the built program does not load the reader of signs: $qt" }
    "Qt selftest: $qtExe.exe starts ($qt)"
    if ($Scif) {
        # 2.97.0: the SCIF build started SCIF-ready, sealed both folders, and wrote no logs, training data or bug reports
        if (-not ($qt -match 'SCIF-ready')) { throw "SCIF CHECK FAILED: the SCIF build did not start SCIF-ready: $qt" }
        # 4.256.0 (SR3): the code that only logs, keeps training data or keeps notes about the app is not in the package
        if (-not ($qt -match 'left out: all')) { throw "SCIF CHECK FAILED: the SCIF build still holds code it leaves out (scifbuild.py): $qt" }
        if (-not (Test-Path "$out\SCIF-READY.seal") -or -not (Test-Path "$scifData\SCIF-READY.seal")) { throw "SCIF CHECK FAILED: the seal was not written" }
        $kept = @('logs', 'training_data', 'feedback') | ForEach-Object { "$out\$_", "$scifData\$_" } | Where-Object { Test-Path $_ }
        if ($kept) { throw "SCIF CHECK FAILED: the SCIF build wrote $($kept -join ', ')" }
        $st = Get-Content "$out\_local_sandbox\selftest.txt" -Raw -ErrorAction SilentlyContinue
        if (-not ($st -match 'SELFTEST OK') -or $st -match 'Kestrel|RESULTS:|Reading Word') { throw "SCIF CHECK FAILED: the self test report is missing or holds content: $st" }
        Remove-Item -Force "$out\_local_sandbox\selftest.txt" -ErrorAction SilentlyContinue
        "SCIF check: started SCIF-ready, left out the logging, notes and training code, sealed its program and data folders, read a sample file, wrote no logs, training data or bug reports, and kept no file names or terms"
        Remove-Item -Force "$out\SCIF-READY.seal"          # each install seals itself on its first start
        Remove-Item -Recurse -Force $scifData -ErrorAction SilentlyContinue
    }
}
Remove-Item -Recurse -Force "$out\_local_sandbox", "$out\logs" -ErrorAction SilentlyContinue
# 3.14.1: lean check: nothing ships that the program does not use (Stationkeeper.spec leaves these out).
# 3.14.2: nor any demo content or Guide pictures (assets\sample, assets\help).
$unused = @('_internal\libcrypto-3.dll', '_internal\_hashlib.pyd', '_internal\_tkinter.pyd', '_internal\tcl86t.dll', '_internal\_tcl_data',
            '_internal\customtkinter', '_internal\libleptonica-6.dll', '_internal\PySide6\opengl32sw.dll', '_internal\PySide6\translations',
            '_internal\PySide6\Qt6Svg.dll', '_internal\PySide6\plugins\generic', '_internal\PySide6\plugins\styles',
            '_internal\PySide6\plugins\iconengines', '_internal\PySide6\plugins\platforms\qdirect2d.dll',
            '_internal\assets\sample', '_internal\assets\help', '_internal\docx') |
          Where-Object { Test-Path (Join-Path $out $_) }
$unused += Get-ChildItem "$out\_internal\PIL" -Filter '_avif*' -ErrorAction SilentlyContinue | ForEach-Object { $_.Name }
if ($unused) { throw "LEAN CHECK FAILED: unused parts would ship: $($unused -join ', ')" }
"Lean check: no OpenSSL, Tcl/Tk, OpenGL fallback, Qt translations or SVG, extra Qt plugins, AVIF, duplicate Tesseract DLLs, demo content or Guide pictures"
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Microsoft Defender scan of the finished app (report only, nothing is deleted)
$mp = Join-Path $env:ProgramFiles 'Windows Defender\MpCmdRun.exe'
if (Test-Path $mp) {
    & $mp -Scan -ScanType 3 -File (Resolve-Path $out).Path -DisableRemediation | Out-Null
    if ($LASTEXITCODE -eq 0) { "Defender scan: no threats found" }
    else { throw "Defender flagged the build (exit $LASTEXITCODE). Do not share it. Check Windows Security > Protection history." }
} else { "Defender command-line scanner not found; scan skipped." }

# Core check: no generative AI runtime or model weights in Core (those ship only as separate add-ons).
& .\venv\Scripts\python.exe tools\check_core.py $out
if ($LASTEXITCODE -ne 0) { throw "CORE CHECK FAILED. See the list above." }

# Logging check: every log message is fixed text from our code, never data (file names, terms, document text).
& .\venv\Scripts\python.exe tools\check_diag.py
if ($LASTEXITCODE -ne 0) { throw "LOGGING CHECK FAILED. See the list above." }

# Network audit: every program file must be on the reviewed list of files allowed to link Windows networking APIs.
# Tesseract files may link none (built without libcurl). Fails the build on anything new.
& .\venv\Scripts\python.exe tools\network_audit.py $out
if ($LASTEXITCODE -ne 0) { throw "NETWORK AUDIT FAILED. See the list above." }

$exeHash = (Get-FileHash "$out\$exeName.exe" -Algorithm SHA256).Hash
"$exeName.exe  SHA256  $exeHash" | Out-File -Encoding ascii "$out\_internal\docs\CHECKSUM.txt"
Copy-Item "$out\_internal\docs\CHECKSUM.txt" "$out\About Stationkeeper\CHECKSUM.txt" -Force
$qtLine = $null
# 2.76.0: the list of this build's program files (update packs and Check program files compare against it)
$ver = (Select-String -Path app_gui.py -Pattern '^APP_VERSION = "([0-9.]+)"').Matches[0].Groups[1].Value
& .\venv\Scripts\python.exe tools\make_update.py --manifest $out --program $exeName --edition $Edition --version $ver
if ($LASTEXITCODE -ne 0) { throw "PROGRAM MANIFEST FAILED. See the output above." }
# 4.184.0 (ER4): the installed program marks _internal hidden at each start of its window. The build never starts the
# window, but a hidden folder would be left out of the zip, so the mark is taken off before the package is listed and zipped.
attrib -h "$out\_internal" | Out-Null
Test-PublicPackage $out
$updKey = '_local_sandbox\keys\update_signing_key.txt'
if ($Edition -eq 'us' -and -not $Classic -and -not $Scif) {
    if (-not (Test-Path $updKey)) { throw "UPDATE CHECK FAILED: the publisher's signing key is missing ($updKey)" }
    # 2.76.0: update packs end to end on the built program. A copy installs a signed pack (one changed document, and its
    # own exe replaced while it runs), starts, checks its files, undoes the update and starts again.
    $ut = "_local_sandbox\upd_$exeName"; $ub = "_local_sandbox\upd_${exeName}_next"; $um = "_local_sandbox\upd_${exeName}_manifests"
    Remove-Item -Recurse -Force $ut, $ub, $um, "$ut.skupdate" -ErrorAction SilentlyContinue
    Copy-Item $out $ut -Recurse; Copy-Item $out $ub -Recurse
    New-Item -ItemType Directory -Force $um | Out-Null
    Copy-Item "$out\_internal\program_manifest.json" "$um\$exeName-$ver.json"
    Add-Content "$ub\_internal\docs\README.txt" "UPDATE TEST LINE"
    & .\venv\Scripts\python.exe tools\make_update.py --manifest $ub --program $exeName --edition $Edition --version "$ver.1" | Out-Null
    & .\venv\Scripts\python.exe tools\make_update.py --pack $ub --key $updKey --out "$ut.skupdate" --always "$exeName.exe" --manifests $um --no-save
    if ($LASTEXITCODE -ne 0) { throw "UPDATE CHECK FAILED: the test pack was not made" }
    $pk = (Resolve-Path "$ut.skupdate").Path
    $steps = @(@('--apply-update', $pk), @('--selftest'), @('--check-program'), @('--undo-update'), @('--selftest'))
    foreach ($a in $steps) {
        $q = Start-Process -FilePath "$ut\$exeName.exe" -ArgumentList $a -Wait -PassThru
        if ($q.ExitCode -ne 0) { throw "UPDATE CHECK FAILED: $exeName.exe $($a[0]) exited $($q.ExitCode): $(Get-Content "$ut\logs\update.txt" -Raw -ErrorAction SilentlyContinue)" }
        if ($a[0] -eq '--apply-update' -and -not (Select-String -Path "$ut\_internal\docs\README.txt" -Pattern 'UPDATE TEST LINE' -Quiet)) { throw "UPDATE CHECK FAILED: the update did not change README.txt" }
        if ($a[0] -eq '--undo-update' -and (Select-String -Path "$ut\_internal\docs\README.txt" -Pattern 'UPDATE TEST LINE' -Quiet)) { throw "UPDATE CHECK FAILED: undo did not bring README.txt back" }
    }
    $ul = (Get-Content "$ut\logs\update.txt") -join ' | '
    if ($ul -notmatch 'UPDATE OK' -or $ul -notmatch 'CHECK OK' -or $ul -notmatch 'UNDO OK') { throw "UPDATE CHECK FAILED: $ul" }
    "Update check: $exeName.exe installed a signed pack while running, started, matched its files, undid it and started again ($ul)"
    Remove-Item -Recurse -Force $ut, $ub, $um, "$ut.skupdate" -ErrorAction SilentlyContinue
}
# Software Bill of Materials (CycloneDX): what ships, with versions, licenses and SHA-256 of every program and model file
$edLabel = if ($Classic) { 'US Classic (Tesseract only)' } elseif ($Edition -eq 'legacy') { 'Legacy' } else { 'US' }
if ($App -eq 'training') { $edLabel = "$edLabel Training" }
if ($Scif) { $edLabel = 'US SCIF' }
# 3.20.2: every file a release offers, and the folder inside the zip, carry the version: Stationkeeper_US_3.20.2.zip
# opens to a Stationkeeper_US_3.20.2 folder, so a download never leaves doubt about which version it is
Get-ChildItem -Path . -Filter "${prefix}_*.zip" -File | Where-Object { $_.Name -match "^$([regex]::Escape($prefix))_\d+\.\d+\.\d+\.zip$" } | Remove-Item
Get-ChildItem -Path . -Filter "${prefix}_*_SBOM.cdx.json" -File | Where-Object { $_.Name -match "^$([regex]::Escape($prefix))_\d+\.\d+\.\d+_SBOM" } | Remove-Item
& .\venv\Scripts\python.exe tools\make_sbom.py $out "${prefix}_${ver}_SBOM.cdx.json" $edLabel
if ($LASTEXITCODE -ne 0) { throw "SBOM generation failed. See the output above." }
$named = "dist\${prefix}_$ver"
Remove-Item -Recurse -Force $named -ErrorAction SilentlyContinue
Rename-Item $out (Split-Path $named -Leaf)
$out = $named
$zip = "${prefix}_$ver.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
attrib -h "$out\_internal" | Out-Null
if ((Get-Item "$out\_internal" -Force).Attributes -band [IO.FileAttributes]::Hidden) { throw "BUILD CHECK FAILED: _internal is hidden and would be left out of the zip" }
Compress-Archive -Path $out -DestinationPath $zip -CompressionLevel Optimal
& .\venv\Scripts\python.exe tools\release_guard.py $zip      # 2026-12-14: nothing of the Production Datum, no acronym list
if ($LASTEXITCODE -ne 0) { throw "RELEASE GUARD FAILED: $zip holds a Production Datum or acronym file. See the output above." }
$zipHash = (Get-FileHash $zip -Algorithm SHA256).Hash
$lines = @("$zip  SHA256  $zipHash",
           "$exeName.exe  SHA256  $exeHash") + $(if ($qtLine) { @($qtLine) } else { @() }) + @("Built $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
$stage = $out
# 2.76.0: the signed update pack for every copy from 2.76.0 on (none for the first release), and this release's manifest
# kept in tools\manifests for the next pack
if ($Edition -eq 'us' -and -not $Classic -and -not $Scif) {
    $upd = "${prefix}_Update_$ver.skupdate"
    Remove-Item $upd -ErrorAction SilentlyContinue
    & .\venv\Scripts\python.exe tools\make_update.py --pack $out --key $updKey --out $upd
    if ($LASTEXITCODE -ne 0) { throw "UPDATE PACK FAILED. See the output above." }
    if (Test-Path $upd) {
        & .\venv\Scripts\python.exe tools\release_guard.py $upd
        if ($LASTEXITCODE -ne 0) { throw "RELEASE GUARD FAILED: $upd holds a Production Datum or acronym file. See the output above." }
    }
    if (Test-Path $upd) { $lines = @($lines[0], "$upd  SHA256  $((Get-FileHash $upd -Algorithm SHA256).Hash)") + $lines[1..($lines.Count - 1)] }
}

# Package 3 (optional): internal build with a Knowledge Pack pre-installed. SharePoint ONLY.
if ($KnowledgePack -and $App -eq 'user') {
    if (-not (Test-Path $KnowledgePack)) { throw "Knowledge Pack not found: $KnowledgePack" }
    $istage = 'dist\internal\Stationkeeper'
    New-Item -ItemType Directory -Force (Split-Path $istage) | Out-Null
    Copy-Item $stage $istage -Recurse -Force
    $env:SK_DATA_DIR = (Resolve-Path $istage).Path     # 2.80.0: install into the package's own config, not a data folder beside it
    $p = Start-Process -FilePath "$istage\Stationkeeper.exe" -ArgumentList '--install-knowledge', "`"$((Resolve-Path $KnowledgePack).Path)`"" -Wait -PassThru
    Remove-Item Env:SK_DATA_DIR
    $log = Get-Content "$istage\logs\knowledge_install.txt" -Raw
    if ($log -notmatch 'INSTALL OK') { throw "Knowledge Pack install failed:`n$log" }
    Remove-Item -Recurse -Force "$istage\logs", "$istage\_local_sandbox", "$istage\config\knowledge_backups" -ErrorAction SilentlyContinue
    $packName = [IO.Path]::GetFileNameWithoutExtension($KnowledgePack) -replace '^(AcronymHunter|Stationkeeper)_Knowledge_', ''
    New-Item -ItemType Directory -Force internal_builds | Out-Null
    $izip = "internal_builds\Stationkeeper_Internal_$packName.zip"
    Remove-Item $izip -ErrorAction SilentlyContinue
    Compress-Archive -Path $istage -DestinationPath $izip -CompressionLevel Optimal
    "Internal build (SharePoint ONLY, never GitHub): $izip"
    "  " + ($log -split "`n" | Select-Object -First 5 | Out-String).Trim()
    "  SHA256 $((Get-FileHash $izip).Hash)" | Out-File -Encoding ascii "$izip.sha256.txt"
}

$lines | Out-File -Encoding ascii "${prefix}_SHA256.txt"
Remove-Item -Recurse -Force dist -ErrorAction SilentlyContinue
"Done: $zip (GitHub Release file, generic data only)"
"Zip SHA256: $zipHash"
