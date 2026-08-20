# Complete Git Push Script for GeoFusionAI

Write-Host "🚀 Publishing GeoFusionAI to GitHub" -ForegroundColor Green
Write-Host "="*50 -ForegroundColor Green

cd C:\Users\KIIT0001\Desktop\sentinel2_processor\publish_geofusionai

# Initialize git if not already
if (!(Test-Path ".git")) {
    Write-Host "📁 Initializing Git repository..." -ForegroundColor Yellow
    git init
}

# Rename branch from master to main
Write-Host "🔄 Renaming branch to main..." -ForegroundColor Yellow
git branch -m master main 2>

# Add all files
Write-Host "📦 Adding files..." -ForegroundColor Yellow
git add .

# Commit
Write-Host "💾 Committing files..." -ForegroundColor Yellow
git commit -m "Initial commit: GeoFusionAI v1.0.0"

# Add remote (if not exists)
Write-Host "🔗 Setting remote origin..." -ForegroundColor Yellow
git remote add origin https://github.com/Priyuan/geofusionai.git 2>

# Pull first (in case there are files on GitHub)
Write-Host "📥 Pulling latest changes..." -ForegroundColor Yellow
git pull origin main --allow-unrelated-histories 2>

# Push to GitHub
Write-Host "📤 Pushing to GitHub..." -ForegroundColor Yellow
git push -u origin main

Write-Host "✅ Successfully published to GitHub!" -ForegroundColor Green
Write-Host "🔗 https://github.com/Priyuan/geofusionai" -ForegroundColor Cyan
