$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$DataDir = Join-Path $Root "data"
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

$DbPath = Join-Path $DataDir "condobase_backend_local.db"
$env:DATABASE_URL = "sqlite:///" + ($DbPath -replace "\\", "/")
$env:SECRET_KEY = "condobase-local-dev-secret-key-with-more-than-32-characters"
$env:ENVIRONMENT = "development"
$env:AUTO_CREATE_TABLES = "true"
$env:ENABLE_DEV_DEFAULT_ADMIN = "true"
$env:DEFAULT_ADMIN_EMAIL = "admin@condobase.demo"
$env:DEFAULT_ADMIN_PASSWORD = "abc@123"
$env:RATE_LIMIT_ENABLED = "false"

Write-Host "CondoBase API local em http://localhost:8000"
Write-Host "Admin inicial: admin@condobase.demo"
Write-Host "Senha inicial: abc@123"
Write-Host ""

Set-Location $BackendDir
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
