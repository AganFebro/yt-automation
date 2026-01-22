# Combined launcher script for YouTube Automation
# Starts: Log Server, n8n, and WebUI dev server

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  YouTube Automation - Combined Launcher" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Set environment variables
$env:NODE_FUNCTION_ALLOW_EXTERNAL="*"
$env:NODE_FUNCTION_ALLOW_BUILTIN="*"
# Increase task runner timeout for long video generation (30 min = 1800 seconds)
$env:N8N_RUNNERS_TASK_TIMEOUT="1800"

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Load secrets from .env.local if exists
$envLocalPath = Join-Path $scriptDir ".env.local"
if (Test-Path $envLocalPath) {
    Get-Content $envLocalPath | ForEach-Object {
        if ($_ -match '^([^#=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            Set-Item -Path "env:$name" -Value $value
        }
    }
    Write-Host "[OK] Loaded secrets from .env.local" -ForegroundColor Green
} else {
    Write-Host "[!] Warning: .env.local not found. Copy .env.example to .env.local" -ForegroundColor Yellow
}

# Fall back to reading from individual files if env vars not set
if (-not $env:WHISK_COOKIE) {
    $cookieFile = Join-Path $scriptDir ".whisk_cookie"
    if (Test-Path $cookieFile) {
        $env:COOKIE = (Get-Content $cookieFile -Raw).Trim()
    }
} else {
    $env:COOKIE = $env:WHISK_COOKIE
}

if (-not $env:ELEVENLABS_API_KEY) {
    $keyFile = Join-Path $scriptDir ".elevenlabs_key"
    if (Test-Path $keyFile) {
        $env:ELEVENLABS_API_KEY = (Get-Content $keyFile -Raw).Trim()
    }
}

# 1. Start Log Server (minimized)
Write-Host "[1/3] Starting Log Server..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "$scriptDir\scripts\log_server.py" -WindowStyle Minimized
Start-Sleep -Seconds 1

# 2. Start WebUI dev server in new window
Write-Host "[2/3] Starting WebUI (npm run dev)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$scriptDir\webui'; npm run dev" -WindowStyle Normal
Start-Sleep -Seconds 2

# 3. Start n8n (in current window)
Write-Host "[3/3] Starting n8n..." -ForegroundColor Yellow
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  All services starting!" -ForegroundColor Green
Write-Host "  - Log Server: Running (minimized)" -ForegroundColor Gray
Write-Host "  - WebUI: http://localhost:5173" -ForegroundColor Gray
Write-Host "  - n8n:   http://localhost:5678" -ForegroundColor Gray
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

# Start n8n in current window
npx n8n
