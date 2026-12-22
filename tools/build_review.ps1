# Builds Graphics Review (GR1, open item 162): build.ps1 -App review runs this. The package, published on the same
# GitHub release as Stationkeeper (his words 2026-12-15 00:00 MT):
#   Graphics_Review_Authors_<version>.zip    GraphicsReview.exe and About Graphics Review\ (README, OVERVIEW, SECURITY,
#                                     CHECKSUM), opening to a Graphics_Review_Authors_<version> folder
#   Graphics_Review_Authors_<version>_SBOM.cdx.json, Graphics_Review_SHA256.txt
# Named for the Author edition from 4.289.0 (Nicholas 2026-12-22: "Rename the graphics zip"); Graphics_Review_<version>
# before. The checksum file keeps its name: it is only committed, never on the release, and the PC's scripts name it.
# It carries Stationkeeper's version and has no update pack yet (a new zip each time). The checks are Stationkeeper's:
# it uploads, marks up, packs and reopens a review (its self test), nothing ships but the program and its three documents, no engine, reader,
# model or working data, no Qt networking, the core check, the network audit, Defender, and the release guard.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$exeName = 'GraphicsReview'
$about = 'About Graphics Review'
$ver = (Select-String -Path app_gui.py -Pattern '^APP_VERSION = "([0-9.]+)"').Matches[0].Groups[1].Value
$prefix = 'Graphics_Review_Authors'

& .\venv\Scripts\pyinstaller.exe --noconfirm --clean GraphicsReview.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed. See output above." }
$out = "dist\$exeName"
New-Item -ItemType Directory -Force "$out\$about" | Out-Null
Copy-Item README.txt, OVERVIEW.md, SECURITY.md "$out\$about" -Force

# 1. It uploads a picture, draws a mark, posts a reply, decides, exports a Review Pack and opens it in a second folder,
#    with the engine never loaded.
New-Item -ItemType Directory -Force _local_sandbox | Out-Null
$report = (Join-Path (Resolve-Path _local_sandbox).Path 'review_selftest.txt')
Remove-Item $report -ErrorAction SilentlyContinue
$home_ = Join-Path (Resolve-Path _local_sandbox).Path 'review_selftest_home'
$env:SK_REVIEW_HOME = $home_
try {
    $q = Start-Process -FilePath "$out\$exeName.exe" -ArgumentList '--selftest', "`"$report`"" -Wait -PassThru
} finally {
    Remove-Item Env:SK_REVIEW_HOME -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $home_ -ErrorAction SilentlyContinue
}
$st = Get-Content $report -ErrorAction SilentlyContinue
if ($q.ExitCode -ne 0 -or -not ($st -match 'PASS') -or -not ($st -match 'engine not loaded')) { throw "REVIEW SELFTEST FAILED: $exeName.exe (exit $($q.ExitCode)): $st" }
"Review selftest: $st"
foreach ($d in '_local_sandbox', 'logs') { if (Test-Path "$out\$d") { throw "REVIEW CHECK FAILED: the program wrote $d in its own folder" } }

# 2. Nothing ships but the program and its documents; no engine, reader, model, Qt networking or working data.
$root = (Resolve-Path $out).Path
$files = Get-ChildItem $root -Recurse -File -Force | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
$allowed = @("$exeName.exe", "$about\README.txt", "$about\OVERVIEW.md", "$about\SECURITY.md", "$about\CHECKSUM.txt")
$extra = $files | Where-Object { $_ -notlike '_internal\*' } | Where-Object { $allowed -notcontains $_ }
if ($extra) { throw "LEAK CHECK FAILED: unexpected file(s) in the Review package: $($extra -join ', ')" }
foreach ($f in 'README.txt', 'OVERVIEW.md', 'SECURITY.md') {
    foreach ($c in "_internal\docs\$f", "$about\$f") {
        if ((Get-FileHash "$root\$c").Hash -ne (Get-FileHash $f).Hash) { throw "LEAK CHECK FAILED: $c differs from $f" }
    }
}
$heavy = $files | Where-Object { $_ -match '\.onnx$|\.traineddata$|\\tesseract\\|\\doctr\\|pypdfium|pdfium|numpy|\\PIL\\|openpyxl|onnxruntime|imgcore|\\cv2\\|skia|rapidfuzz|\\lxml\\|app_gui|Qt6Network|qtnetwork|\\plugins\\tls\\|libcrypto|libssl|_ssl\.pyd|_hashlib|opengl32sw|\\translations\\|Qt6Pdf|Qt6Qml|Qt6Quick' }
if ($heavy) { throw "SLIM CHECK FAILED: Stationkeeper's engine or packages in the Review package: $($heavy -join ', ')" }
$bad = $files | Where-Object { $_ -match 'ocr_ignore|knowledge|training_data|\.ahproj|_local_sandbox|\\logs\\|samples\.csv|labels\.txt|\.skreview$|\.skrpack$|review\.json$' }
if ($bad) { throw "LEAK CHECK FAILED: working data in the Review package: $($bad -join ', ')" }
$bad = $files | Where-Object { $_ -match '\.skgs$|\.skdata$|\.skteam$|\.sklib$|global_standards\.json|global_notice\.json|datum_values\.json|Production Datum|Global Standards|Stationkeeper Data|\\Efforts\\|acronym[^\\]*\.(csv|xlsx|xls|xlsm|docx|doc|json|txt|zip)$|custom_dictionaries|production_standards|production_parts|template_library' }
if ($bad) { throw "LEAK CHECK FAILED: working data in the Review package: $($bad -join ', ')" }
"Leak and slim checks passed: $out ($($files.Count) files, Qt and the network guard only)"
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# 3. Defender, the core check and the network audit, as for Stationkeeper.
$mp = Join-Path $env:ProgramFiles 'Windows Defender\MpCmdRun.exe'
if (Test-Path $mp) {
    & $mp -Scan -ScanType 3 -File $root -DisableRemediation | Out-Null
    if ($LASTEXITCODE -eq 0) { "Defender scan: no threats found" }
    else { throw "Defender flagged the Review build (exit $LASTEXITCODE). Do not share it. Check Windows Security > Protection history." }
} else { "Defender command-line scanner not found; scan skipped." }
& .\venv\Scripts\python.exe tools\check_core.py $out
if ($LASTEXITCODE -ne 0) { throw "CORE CHECK FAILED. See the list above." }
& .\venv\Scripts\python.exe tools\network_audit.py $out
if ($LASTEXITCODE -ne 0) { throw "NETWORK AUDIT FAILED. See the list above." }

# 4. Checksum, SBOM, the zip (named and opening to a folder with the version), the release guard.
$exeHash = (Get-FileHash "$out\$exeName.exe" -Algorithm SHA256).Hash
"$exeName.exe  SHA256  $exeHash" | Out-File -Encoding ascii "$out\$about\CHECKSUM.txt"
foreach ($p in 'Graphics_Review', $prefix) {     # the name before 4.289.0 too
    Get-ChildItem -Path . -Filter "${p}_*" -File | Where-Object { $_.Name -match "^${p}_\d+\.\d+\.\d+(\.zip|_SBOM\.cdx\.json)$" } | Remove-Item
}
& .\venv\Scripts\python.exe tools\make_sbom.py $out "${prefix}_${ver}_SBOM.cdx.json" 'Review'
if ($LASTEXITCODE -ne 0) { throw "SBOM generation failed. See the output above." }
$named = "dist\${prefix}_$ver"
Remove-Item -Recurse -Force $named -ErrorAction SilentlyContinue
Rename-Item $out (Split-Path $named -Leaf)
$zip = "${prefix}_$ver.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path $named -DestinationPath $zip -CompressionLevel Optimal
& .\venv\Scripts\python.exe tools\release_guard.py $zip
if ($LASTEXITCODE -ne 0) { throw "RELEASE GUARD FAILED: $zip holds a Production Datum or acronym file. See the output above." }
$zipHash = (Get-FileHash $zip -Algorithm SHA256).Hash
@("$zip  SHA256  $zipHash", "$exeName.exe  SHA256  $exeHash", "Built $(Get-Date -Format 'yyyy-MM-dd HH:mm')") |
    Out-File -Encoding ascii 'Graphics_Review_SHA256.txt'
Remove-Item -Recurse -Force dist -ErrorAction SilentlyContinue
"Done: $zip (Graphics Review $ver)"
"Zip SHA256: $zipHash"
