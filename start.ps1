$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & "$PSScriptRoot\.venv\Scripts\python.exe" "$PSScriptRoot\main.py" @args
    if ($LASTEXITCODE -ne 0) { throw "IncidentAI exited with code $LASTEXITCODE" }
} finally { Pop-Location }
