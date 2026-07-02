$pythonPath = (Get-Item "$PSScriptRoot\..\..\.vocalis_agentic\Scripts\python.exe").FullName
Write-Host "🚀 Starting LLM Router (8105)..." -ForegroundColor Green
& $pythonPath -m uvicorn main:app --host 0.0.0.0 --port 8105 --reload
