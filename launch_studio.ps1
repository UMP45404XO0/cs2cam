<#
.SYNOPSIS
    Launch CS2 INSIGHT Studio (cs2cam WebUI) on Windows with automatic runtime detection & setup.
.DESCRIPTION
    Prefers bundled portable Python (runtime\python\python.exe) for zero-install launch on
    brand-new Windows PCs, skips Microsoft Store WindowsApps python.exe stubs (exit 9009),
    auto-checks/installs missing dependencies via scripts\bootstrap_studio.py, and starts the
    local WebUI server (strictly R18 read-only with respect to Steam/CS2).
#>
param(
    [string]$Demo = "",
    [int]$Port = 8765,
    [switch]$Native,
    [switch]$NoBrowser,
    [switch]$Help
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONNOUSERSITE = "1"
$root = $PSScriptRoot
Set-Location $root

$argsList = @()
if ($Help) {
    $argsList += "--help"
} else {
    if ($Demo -ne "") { $argsList += $Demo }
    $argsList += @("--port", "$Port")
    if ($Native) { $argsList += "--native" }
    if ($NoBrowser) { $argsList += "--no-browser" }
}

function Test-ValidPython311([string]$Candidate) {
    if (-not $Candidate -or -not (Test-Path $Candidate)) { return $false }
    if ($Candidate -match '\\WindowsApps\\') { return $false }
    try {
        & $Candidate -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

$pyExe = $null
$bundledPy = Join-Path $root "runtime\python\python.exe"
$venvPy = Join-Path $root ".venv\Scripts\python.exe"
$bundledUv = Join-Path $root "runtime\uv\uv.exe"

if (Test-ValidPython311 $bundledPy) {
    $pyExe = $bundledPy
} elseif (Test-ValidPython311 $venvPy) {
    $pyExe = $venvPy
} elseif (Test-Path $bundledUv) {
    Write-Host "[ENV] 检测到内置 uv，正在自动准备 Python 环境与依赖..."
    & $bundledUv sync --extra mesh --extra style
    if (Test-ValidPython311 $venvPy) { $pyExe = $venvPy }
}

if (-not $pyExe) {
    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmd) {
        & $uvCmd.Source run cs2cam-studio @argsList
        if ($LASTEXITCODE -eq 0) { exit 0 }
        Write-Host "[SETUP] 正在通过 uv 自动同步依赖..."
        & $uvCmd.Source sync --extra mesh --extra style
        if ($LASTEXITCODE -eq 0) {
            & $uvCmd.Source run cs2cam-studio @argsList
            exit $LASTEXITCODE
        }
    }
}

if (-not $pyExe) {
    foreach ($cmd in (Get-Command python -All -ErrorAction SilentlyContinue)) {
        if (Test-ValidPython311 $cmd.Source) {
            $pyExe = $cmd.Source
            break
        }
    }
}

if (-not $pyExe) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            $cand = (& $pyLauncher.Source -3 -c "import sys; print(sys.executable)" 2>$null).Trim()
            if (Test-ValidPython311 $cand) { $pyExe = $cand }
        } catch {}
    }
}

if (-not $pyExe) {
    Write-Error "未检测到可用的 Python 3.11+ 或内置运行时（已跳过 WindowsApps 空壳 stub）。请使用完整便携包 cs2cam-*-win64-portable.zip，或安装 Python 3.11+ / uv。"
    exit 1
}

$srcDir = Join-Path $root "src"
if ($env:PYTHONPATH) {
    $env:PYTHONPATH = "$srcDir;$env:PYTHONPATH"
} else {
    $env:PYTHONPATH = $srcDir
}

$bootstrap = Join-Path $root "scripts\bootstrap_studio.py"
if (Test-Path $bootstrap) {
    & $pyExe $bootstrap --root $root
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "环境检测/自动安装失败（退出码 $LASTEXITCODE）。"
        exit $LASTEXITCODE
    }
}

& $pyExe -m cs2cam.webui @argsList
$exitCode = $LASTEXITCODE
if ($exitCode -ne 0) {
    Write-Warning "CS2 INSIGHT Studio exited with code $exitCode."
    exit $exitCode
}
