Set-Location $PSScriptRoot
Write-Host "Starting Shabber's Job & Freelance Agent on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
