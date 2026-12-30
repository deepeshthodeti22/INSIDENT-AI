param([ValidatePattern('^[A-Za-z0-9_-]+$')][string]$Name = 'IncidentAI')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & '.\.venv\Scripts\python.exe' verify_environment.py
    if ($LASTEXITCODE -ne 0) { throw 'Dependency import checks failed.' }
    & '.\.venv\Scripts\python.exe' -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed; build stopped.' }
    & '.\.venv\Scripts\python.exe' -m PyInstaller --noconfirm --clean --onedir --windowed --name $Name --icon 'app/assets/incidentai-panda.ico' --add-data 'app/assets;app/assets' --add-data 'app/styles.qss;app' --add-data 'examples;examples' --collect-data genai_prices --copy-metadata pydantic-ai-slim --copy-metadata pydantic-graph --hidden-import sklearn.utils._cython_blas --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick main.py
    if ($LASTEXITCODE -ne 0) { throw 'EXE build failed.' }
    $destination = Join-Path 'dist' $Name
    Copy-Item -LiteralPath '.env.example','README.md','LICENSE','THIRD_PARTY_LICENSES.md' -Destination $destination
    Copy-Item -LiteralPath 'third_party_licenses' -Destination $destination -Recurse -Force
    Copy-Item -LiteralPath 'docs','examples' -Destination $destination -Recurse -Force
    Write-Host "Built $destination\$Name.exe. Distribute the entire directory. Build does not launch the executable."
} finally { Pop-Location }
