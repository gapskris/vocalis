$pythonPath = (Get-Item "$PSScriptRoot\..\..\.vocalis_agentic\Scripts\python.exe").FullName
$env:PORT = 8107
Write-Host "🚀 Starting STT Service (8107)..." -ForegroundColor Green
& $pythonPath main.py
