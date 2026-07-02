$pythonPath = (Get-Item "$PSScriptRoot\..\..\.vocalis_agentic\Scripts\python.exe").FullName
$env:PORT = 8108
Write-Host "🚀 Starting TTS Service (8108)..." -ForegroundColor Green
& $pythonPath main.py
