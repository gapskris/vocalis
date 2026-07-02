# Vocalis Azure Deployment Preparation Script
# This script tags and pushes local Docker images to your Azure Container Registry (ACR).

Param(
    [string]$AcrLoginServer = "vocalisprod2024.azurecr.io",
    [string]$Tag = "latest"
)

$ErrorActionPreference = "Stop"

$services = @(
    @{ Name = "vocalis-bff"; Path = "./services/bff" },
    @{ Name = "vocalis-llm-router"; Path = "./services/llm-router" },
    @{ Name = "vocalis-rag"; Path = "./services/rag_service" },
    @{ Name = "vocalis-admin"; Path = "./apps/admin-console" },
    @{ Name = "vocalis-user-app"; Path = "./apps/frontend-user" }
)

Write-Host "🚀 Starting Azure Image Prep for $AcrLoginServer..." -ForegroundColor Cyan

# 1. Login check
Write-Host "🔑 Checking ACR Login..."
docker login $AcrLoginServer

foreach ($service in $services) {
    $serviceName = $service.Name
    $servicePath = $service.Path
    $targetImage = "${AcrLoginServer}/${serviceName}:${Tag}"

    Write-Host "`n📦 Processing $serviceName..." -ForegroundColor Yellow
    
    # Build
    if (Test-Path $servicePath) {
        Write-Host "  Building image..."
        docker build -t $serviceName $servicePath
        
        # Tag
        Write-Host "  Tagging as $targetImage..."
        docker tag $serviceName $targetImage
        
        # Push
        Write-Host "  Pushing to ACR..."
        docker push $targetImage
        
        Write-Host "  ✅ Done!" -ForegroundColor Green
    }
    else {
        Write-Warning "  ⚠️ Path not found: $servicePath. Skipping..."
    }
}

Write-Host "`n✨ All images pushed successfully to $AcrLoginServer" -ForegroundColor Green
Write-Host "You can now SSH into your Azure VM and run: docker compose -f docker-compose.cloud.yml up -d"
