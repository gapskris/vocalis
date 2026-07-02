$env:TF_ENABLE_ONEDNN_OPTS = "0"
$env:TF_CPP_MIN_LOG_LEVEL = "3"
$pythonPath = (Get-Item "$PSScriptRoot\..\..\\.vocalis_agentic\Scripts\python.exe").FullName

Write-Host "🚀 Starting Celery Worker (RAG Ingestion Queue)..." -ForegroundColor Cyan
Write-Host "   Connected to Redis at redis://localhost:6379/0" -ForegroundColor DarkGray
Write-Host "   Worker pool: solo (Windows-compatible)" -ForegroundColor DarkGray

& $pythonPath -m celery -A worker worker --loglevel=info --pool=solo
