# Vocalis Azure Pre-flight Readiness Script (Windows PowerShell Version)
# This script verifies that your workspace is 100% ready for the push to Azure.

Write-Host "--- Starting Final Pre-flight Audit ---" -ForegroundColor Cyan
$errorsFound = 0

# 1. Check for core config files
$coreFiles = @(
    "docker-compose.cloud.yml",
    ".env.prod",
    "Caddyfile",
    "azure/azure_deploy_prep.ps1"
)

Write-Host "`n--- Checking Configuration Files ---"
foreach ($f in $coreFiles) {
    if (Test-Path $f) {
        Write-Host "[OK] Found $f" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] MISSING: $f" -ForegroundColor Red
        $errorsFound++
    }
}

# 2. Check for service Dockerfiles
$dockerPaths = @(
    "services/bff/Dockerfile",
    "services/llm-router/Dockerfile",
    "services/rag_service/Dockerfile",
    "apps/admin-console/Dockerfile",
    "apps/frontend-user/Dockerfile"
)

Write-Host "`n--- Checking Dockerfiles ---"
foreach ($d in $dockerPaths) {
    if (Test-Path $d) {
        Write-Host "[OK] Found $d" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] MISSING Dockerfile for: $d" -ForegroundColor Red
        $errorsFound++
    }
}

# 3. Verify .env.prod contains production defaults
Write-Host "`n--- Verifying Environment Settings ---"
if (Test-Path ".env.prod") {
    $envTxt = Get-Content ".env.prod" -Raw
    if ($envTxt -match "ENVIRONMENT=production") {
        Write-Host "[OK] .env.prod is in Production mode" -ForegroundColor Green
    }
    else {
        Write-Host "[WARN] .env.prod is NOT set to production!" -ForegroundColor Yellow
    }

    if ($envTxt -match "EMBEDDING_PROVIDER=") {
        Write-Host "[OK] .env.prod has EMBEDDING_PROVIDER configured" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] MISSING: EMBEDDING_PROVIDER in .env.prod" -ForegroundColor Red
        $errorsFound++
    }
}

Write-Host ""
if ($errorsFound -eq 0) {
    Write-Host "SUCCESS: Your workspace is ready for Azure! You can now run the prep script." -ForegroundColor Green
}
else {
    Write-Host "FAILED: Please fix the missing items before deploying." -ForegroundColor Red
}
