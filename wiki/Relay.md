# Свой ретранслятор

[English](en/Relay.md) · [На главную](Home.md) · [Для разработчиков](Developer-Guide.md) · [online/RELAY.md](../online/RELAY.md)

Это вариант с собственным сервером. Для быстрой комнаты через Cloudflare отдельный сервер не нужен. Все четыре ПК подключаются к одному адресу `wss://`. Порты у игроков открывать не нужно.

## Проверка на одном ПК

Нужен Python 3.11 или новее. Из корня репозитория:

```powershell
py -3 -m venv probe/build/relay-venv
$py = '.\probe\build\relay-venv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt
& $py -m unittest discover -s online -p test_transport.py -v
& $py online/relay.py
```

Сервер запустится на `ws://127.0.0.1:8765/`. Остановка — `Ctrl+C`. Незашифрованный `ws://` разрешён только на loopback для тестов.

Для другого порта:

```powershell
& $py online/relay.py --port 8766
```

## Сервер в интернете

1. Направьте A-запись домена на сервер. Разрешите входящие TCP 80 и 443 для Caddy. Порт 8765 наружу не открывайте.
2. Установите Caddy 2, Python 3.11+ и `venv`.
3. Скопируйте `relay.py`, `transport.py` и `requirements.txt` в `/opt/4players/online/`.
4. Создайте окружение:

```sh
cd /opt/4players
python3 -m venv probe/build/relay-venv
probe/build/relay-venv/bin/python -m pip install -r online/requirements.txt
```

5. Создайте `/etc/systemd/system/4players-relay.service`:

```ini
[Unit]
Description=4PlayersCoop room relay
After=network.target

[Service]
DynamicUser=yes
WorkingDirectory=/opt/4players
ExecStart=/opt/4players/probe/build/relay-venv/bin/python -B online/relay.py
Restart=on-failure
RestartSec=3
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
```

6. Запустите службу:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now 4players-relay
sudo systemctl status 4players-relay
```

7. Добавьте домен в `/etc/caddy/Caddyfile`:

```caddyfile
relay.example.org {
    reverse_proxy 127.0.0.1:8765
}
```

8. Примените конфигурацию:

```sh
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl enable --now caddy
sudo systemctl reload caddy
```

## Проверка сервера

Из папки клиента в PowerShell:

```powershell
.\CoopOnline.exe check --url wss://relay.example.org/
```

Команда создаёт отдельную комнату, подключает четыре клиента с одного ПК, сверяет позиции и углы, проверяет выход P4 и закрывает комнату. `PASS` подтверждает обмен с сервером только из этой сети.

## Запуск игры через свой сервер

Хост:

```powershell
.\CoopOnline.exe host --url wss://relay.example.org/
```

Строка `Invitation:` содержит случайный код из 22 символов. Передайте его друзьям лично.

Гость:

```powershell
.\CoopOnline.exe join --url wss://relay.example.org/
```

Введите код приглашения с учётом регистра.

## Конфиденциальность и лимиты

- Код приглашения даёт доступ любому, кто его знает. Не публикуйте его.
- Сервер не записывает коды и позиции в журнал.
- WSS шифрует соединения до Caddy, но это не сквозное шифрование между игроками.
- Нет проверки личности и авторизации создания комнат.
- После 0,6 с без обновлений позиция скрывается. При 4 с без сообщений соединение закрывается.
- При выходе хоста комната удаляется и гости отключаются.
- Комнаты хранятся в памяти одного процесса, до 128 комнат.
- Перезапуск сервера или Caddy разрывает сеансы.
