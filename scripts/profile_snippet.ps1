# --- Paste into $PROFILE (notepad $PROFILE) so it loads in every PowerShell session ---
# --- Dan vao $PROFILE (notepad $PROFILE) de nap moi lan mo PowerShell ---
#
# One-time setup / Cai dat mot lan (replace values with your real keys / thay bang key that):
#   [Environment]::SetEnvironmentVariable("GEMINI_KEY_MAIN",   "YOUR_MAIN_KEY",   "User")
#   [Environment]::SetEnvironmentVariable("GEMINI_KEY_BACKUP", "YOUR_BACKUP_KEY", "User")
# Then close and reopen PowerShell. / Sau do dong va mo lai PowerShell.

function use-gemini-main {
    if (-not $env:GEMINI_KEY_MAIN) {
        Write-Host "GEMINI_KEY_MAIN is not set / chua duoc set trong bien moi truong!" -ForegroundColor Red
        return
    }
    $env:GOOGLE_GENERATIVE_AI_API_KEY = $env:GEMINI_KEY_MAIN
    Write-Host "Switched to MAIN key / Da chuyen sang key MAIN" -ForegroundColor Green
}

function use-gemini-backup {
    if (-not $env:GEMINI_KEY_BACKUP) {
        Write-Host "GEMINI_KEY_BACKUP is not set / chua duoc set trong bien moi truong!" -ForegroundColor Red
        return
    }
    $env:GOOGLE_GENERATIVE_AI_API_KEY = $env:GEMINI_KEY_BACKUP
    Write-Host "Switched to BACKUP key / Da chuyen sang key BACKUP" -ForegroundColor Yellow
}

function show-gemini-key {
    if ($env:GOOGLE_GENERATIVE_AI_API_KEY) {
        $k = $env:GOOGLE_GENERATIVE_AI_API_KEY
        $masked = $k.Substring([Math]::Max(0, $k.Length - 6))
        Write-Host "Current key ends with / Key hien tai ket thuc bang: ...$masked"
    } else {
        Write-Host "No key set / Chua co key nao duoc set." -ForegroundColor Red
    }
}

# Keep your own `function opencode { ... }` here if you use OpenCode.
# Giu ham `opencode` cua ban o day neu ban dung OpenCode.
