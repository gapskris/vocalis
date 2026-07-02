$pythonPath = (Get-Item "$PSScriptRoot\..\..\.vocalis_agentic\Scripts\python.exe").FullName
$env:TF_ENABLE_ONEDNN_OPTS = "0"
$env:TF_CPP_MIN_LOG_LEVEL = "3"
Write-Host "🚀 Starting RAG Service (8106)..." -ForegroundColor Green
& $pythonPath -m uvicorn main:app --host 0.0.0.0 --port 8106 --reload
