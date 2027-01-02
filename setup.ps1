# AI Short Generator - one-shot setup (Windows PowerShell 5.1+)
# Usage: powershell -ExecutionPolicy Bypass -File setup.ps1
# "Continue": in PowerShell 5.1, "Stop" turns any stderr line of a native exe into a fatal error.
# Native failures are checked explicitly with $LASTEXITCODE instead.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host "[X] $msg" -ForegroundColor Red; exit 1 }
function Ok($msg)   { Write-Host "[OK] $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "[!] $msg" -ForegroundColor Yellow }

# 1. Python 3.10 - 3.12 (Kokoro does not support 3.13+)
Step "Python 3.10-3.12"
$py = $null
foreach ($v in "3.12", "3.11", "3.10") {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py "-$v" -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $py = @("py", "-$v"); break }
    }
}
if (-not $py -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $ver = & python -c "import sys; print('%d.%d' % sys.version_info[:2])"
    if ($ver -in "3.10", "3.11", "3.12") { $py = @("python") }
}
if (-not $py) { Fail "Python 3.10-3.12 not found. Install it: winget install Python.Python.3.12" }
Ok ("Using " + ($py -join " "))

# 2. FFmpeg
Step "FFmpeg"
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) { Ok "ffmpeg found" }
else { Warn "ffmpeg not in PATH. Install it: winget install Gyan.FFmpeg, then restart your terminal / VS Code." }

# 3. GPU
Step "GPU"
$cuda = [bool](Get-Command nvidia-smi -ErrorAction SilentlyContinue)
if ($cuda) { Ok (& nvidia-smi --query-gpu=name,driver_version --format=csv,noheader) }
else { Warn "No NVIDIA GPU detected: CPU mode (slower voice generation)." }

# 4. Virtual environment
Step "Virtual environment (.venv)"
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$recreate = -not (Test-Path $venvPy)
if (-not $recreate) {
    $vv = & $venvPy -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -ne 0 -or $vv -notin "3.10", "3.11", "3.12") { $recreate = $true }
}
if ($recreate) {
    if (Test-Path .venv) { Remove-Item -Recurse -Force .venv }
    $exe = $py[0]; $args0 = @($py | Select-Object -Skip 1) + @("-m", "venv", ".venv")
    & $exe @args0
    if ($LASTEXITCODE -ne 0) { Fail "Could not create .venv" }
}
& $venvPy -m pip install --upgrade pip --quiet
Ok ".venv ready"

# 5. PyTorch (CUDA build if NVIDIA GPU) + project dependencies
Step "PyTorch"
$torchIndex = if ($cuda) { "https://download.pytorch.org/whl/cu128" } else { "https://download.pytorch.org/whl/cpu" }
& $venvPy -m pip install torch --index-url $torchIndex --quiet
if ($LASTEXITCODE -ne 0) { Fail "PyTorch install failed (index: $torchIndex)" }

Step "Project dependencies (requirements.txt)"
& $venvPy -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { Fail "pip install -r requirements.txt failed" }

Step "Chatterbox voice engine (requirements-chatterbox.txt)"
# --no-deps: chatterbox-tts pins an old torch/numpy and pulls optional extras (one is GPL)
& $venvPy -m pip install --no-deps chatterbox-tts==0.1.7 --quiet
if ($LASTEXITCODE -ne 0) { Fail "chatterbox-tts install failed" }
& $venvPy -m pip install -r requirements-chatterbox.txt --quiet
if ($LASTEXITCODE -ne 0) { Fail "pip install -r requirements-chatterbox.txt failed" }

Step "Animations: Manim (requirements-longform.txt)"
& $venvPy -m pip install -r requirements-longform.txt --quiet
if ($LASTEXITCODE -ne 0) { Warn "Manim install failed: long videos and animated scenes will not work, plain Shorts will." }
if (Get-ChildItem "$env:ProgramFiles\Blender Foundation" -Filter blender.exe -Recurse -ErrorAction SilentlyContinue) { Ok "Blender found" }
else { Warn "Blender not found (optional, 3D scenes only): winget install --id BlenderFoundation.Blender.LTS.4.5 --exact" }
if (Test-Path "cache\hyperframes\node_modules\hyperframes") { Ok "HyperFrames found" }
else { Warn "HyperFrames not installed (optional, html scenes only): .venv\Scripts\python.exe -m src.html_clips --install" }

if ($cuda) {
    $ok = & $venvPy -c "import torch; print(torch.cuda.is_available())" 2>$null
    if ($ok -ne "True") {
        Warn "A dependency replaced the CUDA build of PyTorch, reinstalling it..."
        & $venvPy -m pip install torch --index-url $torchIndex --force-reinstall --no-deps --quiet
    }
    $ok = & $venvPy -c "import torch; print(torch.cuda.is_available())" 2>$null
    if ($ok -eq "True") { Ok "PyTorch CUDA available" } else { Warn "PyTorch installed but CUDA unavailable: CPU mode" }
}

# 6. Folders
Step "Folders"
foreach ($d in "topics", "plans", "weeks", "channel", "assets\music", "assets\fonts", "cache\images", "output\shorts", "output\longform", "output\tests") {
    New-Item -ItemType Directory -Force $d | Out-Null
}
if (-not (Test-Path "topics\backlog.md")) { Copy-Item "topics\backlog.example.md" "topics\backlog.md" }
Ok "Folders ready (topics\backlog.md created from the example if missing)"

if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env"; Warn "Optional: add your free Pexels / Pixabay keys to .env (NASA needs none)" }

# 7. Voice test
Step "Voice test (Kokoro, downloads the model on first run)"
$test = @"
import json, warnings; warnings.filterwarnings('ignore')
from src.voice import synth
cfg = json.load(open('config.json', encoding='utf-8-sig'))
cfg['tts'] = 'kokoro'
d, w = synth('Voice test. Everything is ready.', cfg, 'output/tests/test_voice.wav')
print('%.1f s, %d words timed' % (d, len(w)))
"@
& $venvPy -c $test
if ($LASTEXITCODE -ne 0) { Fail "Voice test failed. If the error mentions espeak, install espeak-ng (winget search espeak)." }
Ok "Voice test written to output\tests\test_voice.wav"

Write-Host "`nSetup complete. Try:" -ForegroundColor Green
Write-Host "  .venv\Scripts\python.exe make_short.py weeks\example\01-pathfinder.json"
