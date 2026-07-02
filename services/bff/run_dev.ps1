$pythonPath = (Get-Item "$PSScriptRoot\..\..\.vocalis_agentic\Scripts\python.exe").FullName
Write-Host "🔄 Running Database Migrations..." -ForegroundColor Cyan
& $pythonPath -m alembic upgrade head
Write-Host "🚀 Starting BFF Server (8103)..." -ForegroundColor Green
& $pythonPath -m uvicorn main:app --host 0.0.0.0 --port 8103 --reload
