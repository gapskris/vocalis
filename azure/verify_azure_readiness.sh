#!/bin/bash

# Vocalis Azure Pre-flight Readiness Script
# This script verifies that your workspace is 100% ready for the push to Azure.

echo "🔍 Starting Final Pre-flight Audit..."
ERRORS=0

# 1. Check for core config files
files=(
  "docker-compose.cloud.yml"
  ".env.prod"
  "Caddyfile"
  "azure/azure_deploy_prep.ps1"
)

for file in "${files[@]}"; do
  if [ -f "$file" ]; then
    echo "  ✅ Found $file"
  else
    echo "  ❌ MISSING: $file"
    ERRORS=$((ERRORS+1))
  fi
done

# 2. Check for service Dockerfiles
services=(
  "services/bff/Dockerfile"
  "services/llm-router/Dockerfile"
  "services/rag_service/Dockerfile"
  "apps/admin-console/Dockerfile"
  "apps/frontend-user/Dockerfile"
)

for dockerfile in "${services[@]}"; do
  if [ -f "$dockerfile" ]; then
    echo "  ✅ Found $dockerfile"
  else
    echo "  ❌ MISSING Dockerfile for: $dockerfile"
    ERRORS=$((ERRORS+1))
  fi
done

# 3. Verify .env.prod contains production defaults
if grep -q "ENVIRONMENT=production" ".env.prod"; then
    echo "  ✅ .env.prod is in Production mode"
else
    echo "  ❌ WARNING: .env.prod is NOT set to production!"
fi

if [ $ERRORS -eq 0 ]; then
  echo -e "\n✨ SUCCESS: Your workspace is ready for Azure! You can now run the prep script."
else
  echo -e "\n⚠️ FAILED: Please fix the $ERRORS missing items before deploying."
fi
