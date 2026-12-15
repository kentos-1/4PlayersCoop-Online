# CoopOnline · запуск через PowerShell

| Кто запускает | Первый раз | В следующий раз |
| --- | --- | --- |
| Хост (P1) | 1 → 2 → 3А | 2 → 3А |
| Гость (P2–P4) | 1 → 2 → 3Б | 2 → 3Б |

У каждого должны быть Windows x64, своя GTA VI `1.0.2.1` и рабочая Vodka (тестовая версия `0.7.5`). Сначала проверьте обычный запуск и сделайте резервную копию сохранений. Закройте игру и CoopEasy. Python, Git и права администратора не нужны.

Откройте **Windows PowerShell** через «Пуск». Копируйте каждый блок целиком по очереди. Если появилась красная ошибка, остановитесь. Команды `host` и `join` принимает **CoopOnline.exe**, а не графический CoopEasy.

## 1. Установить один раз на каждом ПК

[Скачайте CoopOnline.zip](https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopOnline.zip) через браузер. Не распаковывайте. Репозиторий приватный: если GitHub показывает 404, войдите в аккаунт с доступом или попросите хоста передать сам ZIP.

При запросе пути вставьте полный путь к **файлу**, не папке. В проводнике можно использовать «Копировать как путь». Если PowerShell спрашивает о нескольких строках, вставляйте пути только после появления соответствующего запроса.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $dir = "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1"
  if (Test-Path $dir) { throw 'Папка уже существует. Для повторного запуска перейдите к шагу 2.' }
  $zip = (Read-Host 'Путь к CoopOnline.zip').Trim().Trim('"')
  $vodka = (Read-Host 'Путь к исходному vodka.exe').Trim().Trim('"')
  $game = (Read-Host 'Путь к game_scarlett_master.exe').Trim().Trim('"')
  if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne 'C8B628F8306F2F199EEFA17F9D639AA87E185CFB1DA6F336B22774A0C94D8567') { throw 'Проверьте версию архива CoopOnline.zip' }
  if (!(Test-Path -LiteralPath $vodka -PathType Leaf) -or (Split-Path $vodka -Leaf) -ne 'vodka.exe') { throw 'Нужен vodka.exe' }
  if (!(Test-Path -LiteralPath $game -PathType Leaf) -or (Split-Path $game -Leaf) -ne 'game_scarlett_master.exe') { throw 'Проверьте путь к игре' }
  $src = Split-Path $vodka
  $tmp = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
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
  New-Item -ItemType Directory -Path (Split-Path $dir) -Force | Out-Null
  Move-Item -LiteralPath "$tmp\app" -Destination $dir
  & "$dir\CoopOnline\CoopOnline.exe" --help
}
```

Появился список команд с `host` и `join` — клиент запускается. Оригинальная папка Vodka не меняется. Папка `data`, если она есть рядом с `vodka.exe`, копируется один раз. Сохранения из других мест не переносятся автоматически.

## 2. Запустить игру на каждом ПК

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $dir = "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1"
  $game = Get-Content "$dir\game.txt" -Encoding UTF8 -TotalCount 1
  $env:LARP_GAME_DIR = Split-Path $game
  $env:LARP_DATA_DIR = "$dir\data"
  $env:LARP_CACHE_DIR = "$dir\cache"
  Start-Process -FilePath "$dir\runner\vodka.exe" -WorkingDirectory "$dir\runner" -ArgumentList ('run --execute --console series-s --unimplemented zero "{0}"' -f $game)
}
```

Дождитесь загрузки игры, войдите в сюжетный режим, выйдите пешком на улицу и закройте меню. Вернитесь в PowerShell через **Alt + Tab**. Теперь выполните **только один** блок ниже.

## 3А. Только хост — создать комнату

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $dir = "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1"
  $cf = "$dir\cloudflared.exe"
  if (!(Test-Path $cf)) {
    Invoke-WebRequest 'https://github.com/cloudflare/cloudflared/releases/download/2026.12.0/cloudflared-windows-amd64.exe' -UseBasicParsing -OutFile $cf
  }
  if ((Get-FileHash $cf).Hash -ne 'd0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba') { throw 'Ошибка SHA-256 cloudflared' }
  $env:Path = "$dir;$env:Path"
  & "$dir\CoopOnline\CoopOnline.exe" host
}
```

Дождитесь строки `wss://…trycloudflare.com/#…`. Скопируйте её целиком, включая код после `#`, и отправьте гостям лично. Не закрывайте PowerShell. Туннель временный, Cloudflare может видеть трафик. VPN и проброс портов не нужны.

## 3Б. Только гость — подключиться

```powershell
& "$env:LOCALAPPDATA\4PlayersCoop\ConsoleAlpha1\CoopOnline\CoopOnline.exe" join
```

Когда появится **«Приглашение или адрес wss://»**, вставьте ссылку от хоста без кавычек и нажмите **Enter**. Ссылку не вводят как отдельную команду и не открывают в браузере. Если клиент отдельно спрашивает код, проверьте часть после `#`.

## Проверка и выход

Оставьте PowerShell открытым. Когда оба передают позицию, хост встаёт на ровной открытой площадке, гость нажимает **F6** в игре. Проверьте, видит ли каждый движение другого, а не только метку. Alpha 1 передаёт только позицию и направление пешком. Работа между разными ПК и видимость моделей ещё не подтверждены.

- **Переподключиться:** нажмите `Ctrl+C` в PowerShell и повторите 3А или 3Б, если игра уже запущена. При остановке хоста все гости отключаются. Для новой комнаты нужна новая ссылка.
- **Завершить:** нажмите `Ctrl+C`, затем отдельно закройте игру.
- **Нет связи с игрой:** проверьте `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1\runner\vise.log` и [значения статусов](README.md#что-проверять).
