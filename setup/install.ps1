# Установка окружения для модуля «Анализ данных».
# Запускается из install.bat (двойной щелчок в корне папки). Повторный запуск безопасен.
param([switch]$NoGit, [switch]$NoVSCode, [switch]$NoKernel)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($t, $c = 'Gray') { Write-Host $t -ForegroundColor $c }
function Ok($t)   { Say "  [OK] $t" Green }
function Warn($t) { Say "  [!]  $t" Yellow }
function Bad($t)  { Say "  [X]  $t" Red }
function Has($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

Say ''
Say '=== Установка: модуль «Анализ данных» ===' Cyan
Say "Папка проекта: $Root"
if ($Root -match '[^\x00-\x7F]') {
    Warn 'В пути к папке есть русские буквы. Обычно это работает, но если будут ошибки — перенесите папку, например, в C:\DA'
}

# ---------------------------------------------------------------- 1. Python
Say ''
Say '1/5  Python (нужна версия 3.11–3.13, лучше 3.12)' Cyan

function Find-Python {
    $launchers = @('py', "$env:LOCALAPPDATA\Programs\Python\Launcher\py.exe", "$env:WINDIR\py.exe")
    foreach ($l in $launchers) {
        if (-not ((Has $l) -or (Test-Path $l))) { continue }
        foreach ($v in @('3.12', '3.13', '3.11')) {
            try {
                $exe = & $l "-$v" -c "import sys; print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $exe) { return ($exe | Select-Object -First 1).Trim() }
            } catch {}
        }
    }
    $paths = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:ProgramFiles\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:ProgramFiles\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:ProgramFiles\Python311\python.exe"
    )
    foreach ($p in $paths) { if (Test-Path $p) { return $p } }
    return $null
}

$py = Find-Python
if (-not $py) {
    Warn 'Подходящий Python не найден — устанавливаю Python 3.12 (это займёт пару минут)...'
    if (Has 'winget') {
        winget install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements
    } else {
        $url = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe'
        $tmp = Join-Path $env:TEMP 'python-3.12.10-amd64.exe'
        Say "  Скачиваю $url"
        try {
            Invoke-WebRequest $url -OutFile $tmp -UseBasicParsing
            Start-Process $tmp -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=1', 'Include_test=0' -Wait
        } catch { Bad "Не удалось скачать Python: $($_.Exception.Message)" }
    }
    $py = Find-Python
}
if (-not $py) {
    Bad 'Python так и не найден. Установите вручную: python.org → Downloads → Python 3.12 (галочка «Add python.exe to PATH»), затем запустите install.bat ещё раз.'
    exit 1
}
Ok "Python: $py"

# ---------------------------------------------------------------- 2. Виртуальное окружение
Say ''
Say '2/5  Виртуальное окружение .venv (отдельная «коробка» с библиотеками для этого проекта)' Cyan
$venv = Join-Path $Root '.venv'
$vpy = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path $vpy)) {
    & $py -m venv $venv
}
if (-not (Test-Path $vpy)) { Bad 'Не получилось создать .venv'; exit 1 }
Ok '.venv готово'

# ---------------------------------------------------------------- 3. Библиотеки
Say ''
Say '3/5  Библиотеки: pandas, plotly, matplotlib, scikit-learn, Jupyter... (первый раз — 2–5 минут)' Cyan
& $vpy -m pip install --upgrade pip --quiet --disable-pip-version-check
& $vpy -m pip install -r (Join-Path $Root 'requirements.txt') --disable-pip-version-check
if ($LASTEXITCODE -ne 0) {
    Bad 'pip не смог установить библиотеки. Проверьте интернет и запустите install.bat ещё раз.'
    exit 1
}
if (-not $NoKernel) { & $vpy -m ipykernel install --user --name data-analysis --display-name 'Python (data-analysis .venv)' | Out-Null }
Ok 'Библиотеки установлены'

# ---------------------------------------------------------------- 4. Git
Say ''
Say '4/5  Git (сохранение работы в облако GitHub)' Cyan
if (Has 'git') {
    Ok (git --version)
} elseif ($NoGit) {
    Warn 'Git пропущен (-NoGit)'
} elseif (Has 'winget') {
    Warn 'Git не найден — устанавливаю...'
    winget install --id Git.Git -e --silent --accept-package-agreements --accept-source-agreements
    Warn 'Git установлен. Перезапустите VS Code, чтобы он его увидел.'
} else {
    Warn 'Git не найден. Установите: https://git-scm.com/download/win (все настройки по умолчанию).'
}

# ---------------------------------------------------------------- 5. VS Code
Say ''
Say '5/5  VS Code: расширения Python и Jupyter' Cyan
$code = $null
if (Has 'code') { $code = 'code' }
elseif (Test-Path "$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd") { $code = "$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd" }
elseif (Test-Path "$env:ProgramFiles\Microsoft VS Code\bin\code.cmd") { $code = "$env:ProgramFiles\Microsoft VS Code\bin\code.cmd" }
if ($NoVSCode) {
    Warn 'VS Code пропущен (-NoVSCode)'
} elseif ($code) {
    & $code --install-extension ms-python.python --force | Out-Null
    & $code --install-extension ms-toolsai.jupyter --force | Out-Null
    Ok 'Расширения Python и Jupyter установлены'
} else {
    Warn 'VS Code не найден. Установите с code.visualstudio.com, затем расширения Python и Jupyter (или запустите install.bat ещё раз).'
}

# ---------------------------------------------------------------- Проверка
Say ''
Say '=== Проверка ===' Cyan
& $vpy (Join-Path $Root 'setup\check_env.py')
Say ''
Say 'Дальше: откройте ЭТУ ПАПКУ в VS Code (File → Open Folder), откройте lessons\L1_... .ipynb и выберите ядро .venv.' Cyan
