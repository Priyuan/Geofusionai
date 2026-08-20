# fix_push.ps1
# Fix the push rejection

Write-Host "="*60 -ForegroundColor Green
Write-Host "   🔧 FIXING GIT PUSH REJECTION" -ForegroundColor Green
Write-Host "="*60 -ForegroundColor Green

cd C:\Users\KIIT0001\Desktop\sentinel2_processor

Write-Host "
📥 Step 1: Pulling remote changes..." -ForegroundColor Yellow
git pull origin main --allow-unrelated-histories --no-edit

Write-Host "
📦 Step 2: Adding any new files..." -ForegroundColor Yellow
git add .

Write-Host "
💾 Step 3: Committing merge..." -ForegroundColor Yellow
git commit -m "Merge remote changes with local files"

Write-Host "
📤 Step 4: Pushing to GitHub..." -ForegroundColor Yellow
git push -u origin main

Write-Host "
" + "="*60 -ForegroundColor Green
Write-Host "✅ FIXED!" -ForegroundColor Green
Write-Host "🔗 https://github.com/Priyuan/Geofusionai" -ForegroundColor Cyan
Write-Host "="*60 -ForegroundColor Green
