# Установка

[English](en/Installation.md) · [На главную](Home.md) · [Быстрый старт](Quick-Start.md) · [Решение проблем](Troubleshooting.md)

## Что устанавливается

На каждом ПК нужны собственная игра GTA VI `1.0.2.1` и Vodka `0.7.2`. Новая сборка `CoopEasy.exe` сама скачивает и устанавливает VISE `0.6.0`, плагин `coop_online.asi` и `cloudflared`. Исходную папку Vodka она не изменяет.

Игра и Vodka в комплект не входят. Python, Git и VISE вручную ставить не нужно.

## Способ 1 — CoopEasy.exe

Скачайте `CoopEasy.exe` из раздела **Assets** релиза:

```powershell
Invoke-WebRequest 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe' -OutFile "$env:USERPROFILE\Downloads\CoopEasy.exe"
Start-Process "$env:USERPROFILE\Downloads\CoopEasy.exe"
```

Не скачивайте архив **Source code** вместо EXE.

### Что делает лаунчер

- Проверяет выбранные файлы игры и Vodka.
- Если в сборке нет VISE или плагина, скачивает VISE Runner `0.6.0` и `CoopOnline.zip`, проверяет SHA-256 и кладёт файлы в `%LOCALAPPDATA%\4PlayersCoop\Easy\runtime`.
- Создаёт отдельную копию Vodka в `%LOCALAPPDATA%\4PlayersCoop\Easy\vodka-<хэш>-<хэш>`.
- Копирует туда VISE, лицензию и `plugins/coop_online.asi`.
- Запускает игру через эту копию Vodka.
- При первом запуске хоста скачивает `cloudflared` с GitHub и проверяет SHA-256.

### Где лежат файлы

| Путь | Что там |
| --- | --- |
| `%LOCALAPPDATA%\4PlayersCoop\Easy` | Служебная папка CoopEasy |
| `...\Easy\paths.json` | Сохранённые пути к игре и Vodka |
| `...\Easy\ui.json` | Выбранный язык интерфейса (новая сборка) |
| `...\Easy\vodka.log` | Журнал запуска Vodka |
| `...\Easy\host-profiles\<id>\data` | Профиль сохранений хоста (новая сборка) |
| `...\Easy\guest-profiles\<id>\data` | Профиль сохранений гостя (новая сборка) |
| `...\Easy\runtime` | Автоматически установленные VISE и плагин (если их нет в сборке) |
| `...\Easy\vodka-<хэш>-<хэш>` | Отдельная копия Vodka с VISE и модом |

### Обновление и удаление

- Для обновления закройте игру и лаунчер, замените `CoopEasy.exe` новой версией.
- Для удаления закройте игру и лаунчер и удалите папку `%LOCALAPPDATA%\4PlayersCoop\Easy`. Перед удалением сохраните нужные профили сохранений.
- Исходную Vodka и её сохранения лаунчер не удаляет.

## Способ 2 — один блок PowerShell

Блоки для хоста и гостя лежат в [online/POWERSHELL.md](../online/POWERSHELL.md). Каждый блок:

- скачивает `CoopOnline.zip` из релиза Alpha 1 (нужен доступ к приватному репозиторию);
- проверяет SHA-256 архива и VISE;
- ставит VISE и мод в `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1`;
- копирует `data` из Vodka один раз;
- запускает Vodka и консольный клиент.

Если блок уже установил другую версию Vodka, он продолжит использовать старую копию в `runner`. Для выбора Vodka `0.7.2` используйте `CoopEasy`.

## Способ 3 — ручная установка CoopOnline

1. Скачайте `CoopOnline.zip` из [релиза Alpha 1](https://github.com/kentos-1/4PlayersCoop-Online/releases/tag/v0.1.0-online-alpha.1) или соберите его из исходников.
2. Распакуйте архив целиком. Папка `_internal` должна остаться рядом с `CoopOnline.exe`.
3. Подготовьте отдельную копию Vodka с [VISE 0.6.0](https://github.com/letilav0/VISE/releases).
4. Скопируйте **только** `plugins/coop_online.asi` в папку `plugins` рядом с `vodka.exe`.
5. Запустите эту копию Vodka с игрой. В `vise.log` должна быть строка `loaded plugin 'coop_online.asi'`.
6. Запустите `CoopOnline.exe` и оставьте окно открытым.

Не включайте одновременно второй сетевой плагин.

## Резервная копия сохранений

Перед первым запуском скопируйте папку сохранений Vodka в надёжное место. Обычно это `dataDir\7952987A\saves` внутри папки Vodka или `%LOCALAPPDATA%\larp\data\7952987A\saves`. Точный путь смотрите в настройках Vodka.

Подробнее о профилях: [Сохранения и профили](Saves-and-Profiles.md).
