# Script to start n8n with necessary permissions for local automation

# Allow Code nodes to import 'child_process' to run Python scripts
$env:NODE_FUNCTION_ALLOW_EXTERNAL="*"
$env:NODE_FUNCTION_ALLOW_BUILTIN="*"
# Increase task runner timeout for long video generation (30 min = 1800 seconds)
$env:N8N_RUNNERS_TASK_TIMEOUT="1800"

# Load secrets from .env.local if exists
$envLocalPath = Join-Path $PSScriptRoot ".env.local"
if (Test-Path $envLocalPath) {
    Get-Content $envLocalPath | ForEach-Object {
        if ($_ -match '^([^#=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            Set-Item -Path "env:$name" -Value $value
        }
    }
    Write-Host "Loaded secrets from .env.local" -ForegroundColor Green
} else {
    Write-Host "Warning: .env.local not found. Copy .env.example to .env.local and fill in your keys." -ForegroundColor Yellow
}

# Fall back to reading from individual files if env vars not set
if (-not $env:WHISK_COOKIE) {
    $cookieFile = Join-Path $PSScriptRoot ".whisk_cookie"
    if (Test-Path $cookieFile) {
        $env:COOKIE = (Get-Content $cookieFile -Raw).Trim()
    }
} else {
    $env:COOKIE = $env:WHISK_COOKIE
}

if (-not $env:ELEVENLABS_API_KEY) {
    $keyFile = Join-Path $PSScriptRoot ".elevenlabs_key"
    if (Test-Path $keyFile) {
        $env:ELEVENLABS_API_KEY = (Get-Content $keyFile -Raw).Trim()
    }
}

# Log the setup
Write-Host "Starting n8n with unrestricted access for local automation..."
Write-Host "External Modules: $env:NODE_FUNCTION_ALLOW_EXTERNAL"

# Start Log Server
Write-Host "Starting Log Server..."
Start-Process -FilePath "python" -ArgumentList "scripts/log_server.py" -WindowStyle Minimized

# Start n8n
npx n8n
