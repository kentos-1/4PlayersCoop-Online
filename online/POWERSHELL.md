# CoopOnline · один блок на игрока

**[Я хост](#хост) · [Я гость](#гость)** — откройте Windows PowerShell, нажмите кнопку копирования у своего блока, вставьте его целиком и нажмите Enter. Ничего в коде менять не нужно. В следующий раз используйте тот же блок.

На каждом ПК нужны Windows x64, своя GTA VI `1.0.2.1` и установленная рабочая Vodka (целевая версия `0.7.2`, проверка в игре ещё требуется). Эти блоки используют опубликованный консольный клиент Alpha 1; новую кнопку запуска игры и проверку версии EXE используйте в новой сборке CoopEasy. Если блок уже установил другую Vodka, он продолжит использовать старую копию в `runner`; для выбора 0.7.2 используйте CoopEasy. Закройте обычную игру и CoopEasy, сделайте копию сохранений. Python, Git и отдельные команды установки не нужны.

**Первый запуск:** войдите в GitHub в браузере по умолчанию. Блок откроет загрузку приватного архива и подождёт до 45 секунд. Если загрузки сохраняются в другом месте, выберите ZIP в открывшемся окне. Нет доступа? Попросите хоста передать `CoopOnline.zip` из [релиза](https://github.com/kentos-1/4PlayersCoop-Online/releases/tag/v0.1.0-online-alpha.1) и положите его в `%USERPROFILE%\Downloads` до запуска. Распаковывать не надо.

Если пути не определились, выберите исходный `vodka.exe` и `game_scarlett_master.exe` в диалогах. Мод ставится в `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1`. Папка `data` из Vodka копируется один раз, обратной синхронизации нет.

## Хост

Скопируйте **только этот блок**. Он установит клиент, скачает cloudflared, запустит Vodka и создаст комнату. Скопируйте из PowerShell всю строку `wss://…trycloudflare.com/#…` и отправьте друзьям лично. Не закрывайте окно. Cloudflare может видеть трафик комнаты.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  $dir = "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1"
  $client = "$dir\CoopOnline\CoopOnline.exe"
  if (Get-Process CoopOnline,CoopEasy -ErrorAction SilentlyContinue) { throw 'Сначала закройте другой клиент Coop.' }
  function Pick($name, $paths) {
    foreach ($path in $paths) {
      if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
    }
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = "Выберите $name"
    $dlg.Filter = "$name|$name"
    if ($dlg.ShowDialog() -ne 'OK') { throw "Не выбран $name" }
    return $dlg.FileName
  }
  $desktop = [Environment]::GetFolderPath('Desktop')
  if (!(Test-Path -LiteralPath $dir)) {
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    $zip = "$downloads\CoopOnline.zip"
    $sha = 'C8B628F8306F2F199EEFA17F9D639AA87E185CFB1DA6F336B22774A0C94D8567'
    function ValidZip { (Test-Path -LiteralPath $zip -PathType Leaf) -and ((Get-FileHash -LiteralPath $zip).Hash -eq $sha) }
    if (!(ValidZip)) {
      Write-Host 'Скачиваю CoopOnline.zip через браузер. Нужен доступ к приватному репозиторию.'
      Start-Process 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopOnline.zip'
      $until = (Get-Date).AddSeconds(45)
      while ((Get-Date) -lt $until) {
        Start-Sleep -Milliseconds 750
        try { if (ValidZip) { break } } catch [System.IO.IOException] { continue }
      }
      if (!(ValidZip)) { $zip = Pick 'CoopOnline.zip' @() }
      if (!(ValidZip)) { throw 'Неверная контрольная сумма CoopOnline.zip. Нужен архив Alpha 1.' }
    }
    $candidates = @("$env:LOCALAPPDATA\VODKA\vodka.exe", "$desktop\Vodka\vodka.exe")
    $vodka = Pick 'vodka.exe' $candidates
    $game = Pick 'game_scarlett_master.exe' @("$desktop\americas\game_scarlett_master.exe")
    Write-Host 'Устанавливаю VISE и мод в отдельную папку...'
    New-Item -ItemType Directory -Path (Split-Path $dir) -Force | Out-Null
    $src = Split-Path $vodka
    $tmp = Join-Path (Split-Path $dir) ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $bundle = 'VISE-Runner-Bundle-0.6.0-windows-x64'
    Invoke-WebRequest "https://github.com/letilav0/VISE/releases/download/v0.6.0/$bundle.zip" -UseBasicParsing -OutFile "$tmp\vise.zip"
    if ((Get-FileHash "$tmp\vise.zip").Hash -ne 'b4ca6e45c62f8eab523cbfc78bdc386831e7e908ee271f745964c14f002515ae') { throw 'Ошибка SHA-256 VISE' }
    Expand-Archive -LiteralPath "$tmp\vise.zip" -DestinationPath $tmp
    Expand-Archive -LiteralPath $zip -DestinationPath "$tmp\app"
    $run = "$tmp\app\runner"
    New-Item -ItemType Directory -Path "$run\plugins", "$tmp\app\cache" | Out-Null
    foreach ($name in 'vodka.exe','SDL3.dll','bindings.ini','D3D12','shader-replace','dlss','streamline') {
      if (Test-Path -LiteralPath "$src\$name") { Copy-Item -LiteralPath "$src\$name" -Destination $run -Recurse }
    }
    foreach ($name in 'xinput1_4.dll','vise_core.dll','vise.ini','profiles','licenses') {
      Copy-Item -LiteralPath "$tmp\$bundle\$name" -Destination $run -Recurse
    }
    Copy-Item "$tmp\app\CoopOnline\plugins\coop_online.asi" "$run\plugins"
    if (Test-Path -LiteralPath "$src\data" -PathType Container) {
      Copy-Item -LiteralPath "$src\data" -Destination "$tmp\app\data" -Recurse
    } else { New-Item -ItemType Directory -Path "$tmp\app\data" | Out-Null }
    Set-Content "$tmp\app\game.txt" -Value $game -Encoding UTF8
    Move-Item -LiteralPath "$tmp\app" -Destination $dir
  }
  foreach ($file in $client, "$dir\runner\vodka.exe", "$dir\runner\plugins\coop_online.asi", "$dir\game.txt") {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Установка неполная: нет $file" }
  }
  $game = Get-Content -LiteralPath "$dir\game.txt" -Encoding UTF8 -TotalCount 1
  if (!(Test-Path -LiteralPath $game -PathType Leaf)) {
    $game = Pick 'game_scarlett_master.exe' @()
    Set-Content -LiteralPath "$dir\game.txt" -Value $game -Encoding UTF8
  }
  $running = @(Get-Process vodka -ErrorAction SilentlyContinue)
  if ($running.Count -and !($running.Path -contains "$dir\runner\vodka.exe")) { throw 'Сначала закройте обычную Vodka.' }
  $cf = "$dir\cloudflared.exe"
  if (!(Test-Path $cf)) {
    Invoke-WebRequest 'https://github.com/cloudflare/cloudflared/releases/download/2026.12.0/cloudflared-windows-amd64.exe' -UseBasicParsing -OutFile $cf
  }
  if ((Get-FileHash $cf).Hash -ne 'd0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba') { throw 'Ошибка SHA-256 cloudflared' }
  $saved = $env:Path, $env:LARP_GAME_DIR, $env:LARP_DATA_DIR, $env:LARP_CACHE_DIR
  try {
    if (!$running.Count) {
      $env:LARP_GAME_DIR = Split-Path $game
      $env:LARP_DATA_DIR = "$dir\data"
      $env:LARP_CACHE_DIR = "$dir\cache"
      Start-Process -FilePath "$dir\runner\vodka.exe" -WorkingDirectory "$dir\runner" -ArgumentList ('run --execute --console series-s --unimplemented zero "{0}"' -f $game)
    }
    $env:Path = "$dir;$env:Path"
    & $client host
  } finally {
    $env:Path, $env:LARP_GAME_DIR, $env:LARP_DATA_DIR, $env:LARP_CACHE_DIR = $saved
  }
}
```

## Гость

Скопируйте **только этот блок**. Он установит клиент и запустит Vodka. Когда появится «Приглашение или адрес wss://», вставьте ссылку от хоста целиком (включая `#` и код) и нажмите Enter. Не вставляйте её как команду PowerShell.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  $dir = "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1"
  $client = "$dir\CoopOnline\CoopOnline.exe"
  if (Get-Process CoopOnline,CoopEasy -ErrorAction SilentlyContinue) { throw 'Сначала закройте другой клиент Coop.' }
  function Pick($name, $paths) {
    foreach ($path in $paths) {
      if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
    }
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = "Выберите $name"
    $dlg.Filter = "$name|$name"
    if ($dlg.ShowDialog() -ne 'OK') { throw "Не выбран $name" }
    return $dlg.FileName
  }
  $desktop = [Environment]::GetFolderPath('Desktop')
  if (!(Test-Path -LiteralPath $dir)) {
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    $zip = "$downloads\CoopOnline.zip"
    $sha = 'C8B628F8306F2F199EEFA17F9D639AA87E185CFB1DA6F336B22774A0C94D8567'
    function ValidZip { (Test-Path -LiteralPath $zip -PathType Leaf) -and ((Get-FileHash -LiteralPath $zip).Hash -eq $sha) }
    if (!(ValidZip)) {
      Write-Host 'Скачиваю CoopOnline.zip через браузер. Нужен доступ к приватному репозиторию.'
      Start-Process 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopOnline.zip'
      $until = (Get-Date).AddSeconds(45)
      while ((Get-Date) -lt $until) {
        Start-Sleep -Milliseconds 750
        try { if (ValidZip) { break } } catch [System.IO.IOException] { continue }
      }
      if (!(ValidZip)) { $zip = Pick 'CoopOnline.zip' @() }
      if (!(ValidZip)) { throw 'Неверная контрольная сумма CoopOnline.zip. Нужен архив Alpha 1.' }
    }
    $candidates = @("$env:LOCALAPPDATA\VODKA\vodka.exe", "$desktop\Vodka\vodka.exe")
    $vodka = Pick 'vodka.exe' $candidates
    $game = Pick 'game_scarlett_master.exe' @("$desktop\americas\game_scarlett_master.exe")
    Write-Host 'Устанавливаю VISE и мод в отдельную папку...'
    New-Item -ItemType Directory -Path (Split-Path $dir) -Force | Out-Null
    $src = Split-Path $vodka
    $tmp = Join-Path (Split-Path $dir) ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $bundle = 'VISE-Runner-Bundle-0.6.0-windows-x64'
    Invoke-WebRequest "https://github.com/letilav0/VISE/releases/download/v0.6.0/$bundle.zip" -UseBasicParsing -OutFile "$tmp\vise.zip"
    if ((Get-FileHash "$tmp\vise.zip").Hash -ne 'b4ca6e45c62f8eab523cbfc78bdc386831e7e908ee271f745964c14f002515ae') { throw 'Ошибка SHA-256 VISE' }
    Expand-Archive -LiteralPath "$tmp\vise.zip" -DestinationPath $tmp
    Expand-Archive -LiteralPath $zip -DestinationPath "$tmp\app"
    $run = "$tmp\app\runner"
    New-Item -ItemType Directory -Path "$run\plugins", "$tmp\app\cache" | Out-Null
    foreach ($name in 'vodka.exe','SDL3.dll','bindings.ini','D3D12','shader-replace','dlss','streamline') {
      if (Test-Path -LiteralPath "$src\$name") { Copy-Item -LiteralPath "$src\$name" -Destination $run -Recurse }
    }
    foreach ($name in 'xinput1_4.dll','vise_core.dll','vise.ini','profiles','licenses') {
      Copy-Item -LiteralPath "$tmp\$bundle\$name" -Destination $run -Recurse
    }
    Copy-Item "$tmp\app\CoopOnline\plugins\coop_online.asi" "$run\plugins"
    if (Test-Path -LiteralPath "$src\data" -PathType Container) {
      Copy-Item -LiteralPath "$src\data" -Destination "$tmp\app\data" -Recurse
    } else { New-Item -ItemType Directory -Path "$tmp\app\data" | Out-Null }
    Set-Content "$tmp\app\game.txt" -Value $game -Encoding UTF8
    Move-Item -LiteralPath "$tmp\app" -Destination $dir
  }
  foreach ($file in $client, "$dir\runner\vodka.exe", "$dir\runner\plugins\coop_online.asi", "$dir\game.txt") {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Установка неполная: нет $file" }
  }
  $game = Get-Content -LiteralPath "$dir\game.txt" -Encoding UTF8 -TotalCount 1
  if (!(Test-Path -LiteralPath $game -PathType Leaf)) {
    $game = Pick 'game_scarlett_master.exe' @()
    Set-Content -LiteralPath "$dir\game.txt" -Value $game -Encoding UTF8
  }
  $running = @(Get-Process vodka -ErrorAction SilentlyContinue)
  if ($running.Count -and !($running.Path -contains "$dir\runner\vodka.exe")) { throw 'Сначала закройте обычную Vodka.' }
  $saved = $env:Path, $env:LARP_GAME_DIR, $env:LARP_DATA_DIR, $env:LARP_CACHE_DIR
  try {
    if (!$running.Count) {
      $env:LARP_GAME_DIR = Split-Path $game
      $env:LARP_DATA_DIR = "$dir\data"
      $env:LARP_CACHE_DIR = "$dir\cache"
      Start-Process -FilePath "$dir\runner\vodka.exe" -WorkingDirectory "$dir\runner" -ArgumentList ('run --execute --console series-s --unimplemented zero "{0}"' -f $game)
    }
    & $client join
  } finally {
    $env:Path, $env:LARP_GAME_DIR, $env:LARP_DATA_DIR, $env:LARP_CACHE_DIR = $saved
  }
}
```

## После запуска

Оставьте PowerShell открытым. Загрузите сюжетный режим, выйдите пешком на улицу и закройте меню. Когда оба передают позицию, хост встаёт на ровной открытой площадке, гость нажимает **F6** в игре. Проверьте, видит ли каждый движение другого, а не только метку.

- **Переподключение:** нажмите `Ctrl+C` и повторите свой блок. Если запущена та же копия Vodka, она продолжит работать. После перезапуска комнаты нужна новая ссылка.
- **Выход:** нажмите `Ctrl+C`, затем закройте игру отдельно. При выходе хоста отключаются все гости.
- **Нет связи с игрой:** проверьте `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1\runner\vise.log` и [значения статусов](README.md#что-проверять).

Alpha 1 передаёт только позицию и направление пешком, не миссии и мир. Работа между разными ПК и видимость моделей ещё не подтверждены.
