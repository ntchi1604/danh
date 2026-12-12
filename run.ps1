$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonExe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv venv .venv
    } else {
        python -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw 'Không tạo được môi trường Python.' }
}
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install --python $pythonExe -r requirements.txt
} else {
    & $pythonExe -m pip install -r requirements.txt
}
if ($LASTEXITCODE -ne 0) { throw 'Không cài được dependencies.' }
& $pythonExe scripts\setup_local.py
if ($LASTEXITCODE -ne 0) { throw 'Không tạo được cấu hình.' }
Write-Host 'Mở http://127.0.0.1:8000 và đăng nhập bằng APP_API_KEY trong .env.'
& $pythonExe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
