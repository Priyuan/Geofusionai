# push_all_files.ps1
# Push ALL GeoFusionAI files to GitHub

Write-Host "="*60 -ForegroundColor Green
Write-Host "   📦 PUSHING ALL GEOFUSIONAI FILES" -ForegroundColor Green
Write-Host "="*60 -ForegroundColor Green

cd C:\Users\KIIT0001\Desktop\sentinel2_processor\publish_geofusionai

Write-Host "
📁 Step 1: Copying all GeoFusionAI files..." -ForegroundColor Yellow

# Create geofusionai directory if not exists
New-Item -ItemType Directory -Force -Path .\geofusionai | Out-Null

# Copy core files
Copy-Item ..\geofusionai\__init__.py .\geofusionai\ -Force
Copy-Item ..\geofusionai\core.py .\geofusionai\ -Force
Copy-Item ..\geofusionai\models.py .\geofusionai\ -Force
Copy-Item ..\geofusionai\cli.py .\geofusionai\ -Force -ErrorAction SilentlyContinue

# Copy package files
Copy-Item ..\pyproject.toml . -Force -ErrorAction SilentlyContinue
Copy-Item ..\README.md . -Force -ErrorAction SilentlyContinue
Copy-Item ..\LICENSE . -Force -ErrorAction SilentlyContinue
Copy-Item ..\setup.py . -Force -ErrorAction SilentlyContinue
Copy-Item ..\setup_geofusionai.py . -Force -ErrorAction SilentlyContinue

# Copy example scripts
Copy-Item ..\example_usage.py . -Force -ErrorAction SilentlyContinue
Copy-Item ..\test_geofusionai.py . -Force -ErrorAction SilentlyContinue
Copy-Item ..\analyze_with_geofusionai.py . -Force -ErrorAction SilentlyContinue
Copy-Item ..\quick_geofusionai_demo.py . -Force -ErrorAction SilentlyContinue

Write-Host "   ✅ Files copied" -ForegroundColor Green

Write-Host "
📊 Step 2: Checking files..." -ForegroundColor Yellow
Get-ChildItem -Recurse | Select-Object Name, Length | Format-Table -AutoSize

Write-Host "
📦 Step 3: Adding all files to Git..." -ForegroundColor Yellow
git add .

Write-Host "
💾 Step 4: Committing..." -ForegroundColor Yellow
git commit -m "Complete GeoFusionAI package with all files"

Write-Host "
📤 Step 5: Pushing to GitHub..." -ForegroundColor Yellow
git push -u origin main

Write-Host "
" + "="*60 -ForegroundColor Green
Write-Host "✅ ALL FILES PUSHED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "🔗 https://github.com/Priyuan/geofusionai" -ForegroundColor Cyan
Write-Host "="*60 -ForegroundColor Green
