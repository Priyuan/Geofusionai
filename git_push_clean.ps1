# git_push_clean.ps1
# Clean Git Push Script for GeoFusionAI

Write-Host "🚀 Publishing GeoFusionAI to GitHub" -ForegroundColor Green
Write-Host "="*50 -ForegroundColor Green

cd C:\Users\KIIT0001\Desktop\sentinel2_processor\publish_geofusionai

# Initialize git if not already
if (!(Test-Path ".git")) {
    Write-Host "📁 Initializing Git repository..." -ForegroundColor Yellow
    git init
}

# Rename branch from master to main if needed
Write-Host "🔄 Checking branch name..." -ForegroundColor Yellow
 = git branch --show-current
if ( -eq "master") {
    git branch -m master main
    Write-Host "   ✅ Renamed master to main" -ForegroundColor Green
} else {
    Write-Host "   ℹ️  Current branch: " -ForegroundColor Cyan
}

# Add all files
Write-Host "📦 Adding files..." -ForegroundColor Yellow
git add .
Write-Host "   ✅ Files added" -ForegroundColor Green

# Commit
Write-Host "💾 Committing files..." -ForegroundColor Yellow
git commit -m "Initial commit: GeoFusionAI v1.0.0"
Write-Host "   ✅ Committed" -ForegroundColor Green

# Remove existing remote if any
Write-Host "🔗 Setting remote origin..." -ForegroundColor Yellow
git remote remove origin 2>
git remote add origin https://github.com/Priyuan/geofusionai.git
Write-Host "   ✅ Remote set" -ForegroundColor Green

# Push to GitHub
Write-Host "📤 Pushing to GitHub..." -ForegroundColor Yellow
git push -u origin main

Write-Host "✅ Successfully published to GitHub!" -ForegroundColor Green
Write-Host "🔗 https://github.com/Priyuan/geofusionai" -ForegroundColor Cyan
