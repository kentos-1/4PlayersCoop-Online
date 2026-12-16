"""Windows game companion. Only validated poses cross the local shared page."""
import argparse
import asyncio
import ctypes as ct
from ctypes import wintypes as wt
from contextlib import contextmanager, ExitStack
import mmap
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import sys

import deps
import relay
import smoke
import transport

NAME = r'Local\4PlayersCoop.v1'
PAGE = struct.Struct('<QQIIII4f16f')
k32 = ct.WinDLL('kernel32', use_last_error=True)
k32.GetTickCount64.restype = ct.c_uint64
k32.CreateMutexW.argtypes = [ct.c_void_p, wt.BOOL, wt.LPCWSTR]
k32.CreateMutexW.restype = wt.HANDLE
k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
k32.WaitForSingleObject.restype = wt.DWORD
k32.CloseHandle.argtypes = k32.ReleaseMutex.argtypes = [wt.HANDLE]


class Game:
    def __init__(self, name=None):
        self.name = name or NAME
        self.state = None
        self.stack = ExitStack()

    def mutex(self, suffix):
        handle = k32.CreateMutexW(None, False, self.name + suffix)
        if not handle:
            raise ct.WinError(ct.get_last_error())
        self.stack.callback(k32.CloseHandle, handle)
        return handle

    @contextmanager
    def locked(self):
        if k32.WaitForSingleObject(self.lock, 50) not in (0, 128):
            raise RuntimeError('Мод не отвечает: локальный канал занят')
        try:
            yield
        finally:
            k32.ReleaseMutex(self.lock)

    def __enter__(self):
        try:
            owner = self.mutex('.owner')
            if k32.WaitForSingleObject(owner, 0) not in (0, 128):
                raise RuntimeError('Уже открыто другое окно Online')
            self.stack.callback(k32.ReleaseMutex, owner)
            self.lock = self.mutex('.lock')
            self.page = self.stack.enter_context(mmap.mmap(-1, PAGE.size, tagname=self.name))
            self.reset()
            self.stack.callback(self.reset)
            return self
        except BaseException:
            self.stack.close()
            raise

    def reset(self):
        with self.locked():
            self.page[:] = bytes(PAGE.size)

    def __exit__(self, *exc):
        self.stack.close()

    def sample(self):
        with self.locked():
            game, _, ready, _, _, _, *data = PAGE.unpack(self.page)
        if game and ready and 0 <= k32.GetTickCount64() - game <= 1000:
            return data[:4]
        return None

    def publish(self, slot, poses):
        mask = sum(1 << i for i, p in enumerate(poses) if p is not None)
        flat = [v for pose in poses for v in (pose or (0, 0, 0, 0))]
        with self.locked():
            game, _, ready, _, _, rendered, *data = PAGE.unpack(self.page)
            now = k32.GetTickCount64()
            PAGE.pack_into(self.page, 0, game, now, ready, slot, mask, rendered, *data[:4], *flat)
        state = ('ожидание плагина' if not game or now - game > 1000 else
                 'в игре' if ready else 'ожидание свободного режима пешком')
        summary = (slot, mask, rendered if state == 'в игре' else 0, state)
        if self.state != summary:
            self.state = summary
            names = lambda bits: ', '.join(f'P{i+1}' for i in range(4) if bits & (1 << i)) or '—'
            print(f'Вы P{slot+1}: {state}. Передают позицию: {names(mask)}. Рядом: {names(summary[2])}.', flush=True)


async def quick_host(game, prefix='', *, executable=None, on_link=None, save_bundle=None):
    executable = executable or shutil.which('cloudflared.exe')
    if not executable:
        base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local'))) / '4PlayersCoop' / 'ConsoleAlpha1'
        base.mkdir(parents=True, exist_ok=True)
        executable = str(deps.cloudflare(base))
    async with relay.listen(0, limit=1, save_bundle=save_bundle) as server:
        port = server.sockets[0].getsockname()[1]
        code = asyncio.get_running_loop().create_future()

        def status(line):
            if line.startswith('Invitation: '):
                code.set_result(line.split()[-1])

        # Reserve the only room before exposing the relay, never the game or desktop.
        host = asyncio.create_task(transport.run(f'ws://127.0.0.1:{port}/', None,
                                                  game.sample, game.publish, status))
        tunnel = None
        try:
            await asyncio.wait([code, host], return_when=asyncio.FIRST_COMPLETED)
            if host.done():
                return await host
            tunnel = await asyncio.create_subprocess_exec(
                executable, 'tunnel', '--url', f'http://127.0.0.1:{port}',
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                **({'creationflags': 0x08000000} if on_link else {}))

            async def monitor():
                published = False
                async with asyncio.timeout(45) as deadline:
                    async for line in tunnel.stdout:
                        match = re.search(rb'https://([a-z0-9-]+\.trycloudflare\.com)\b', line)
                        if match and not published:
                            deadline.reschedule(None)
                            published = True
                            link = f'{prefix}wss://{match[1].decode()}/#{code.result()}'
                            if on_link:
                                on_link(link)
                            else:
                                print('Приглашение для друзей (отправьте лично):', flush=True)
                                print(link, flush=True)
                raise ConnectionError('Туннель Cloudflare закрылся')

            watcher = asyncio.create_task(monitor())
            try:
                await asyncio.wait([host, watcher], return_when=asyncio.FIRST_COMPLETED)
                await (host if host.done() else watcher)
            finally:
                watcher.cancel()
                await asyncio.gather(watcher, return_exceptions=True)
        finally:
            if tunnel and tunnel.returncode is None:
                tunnel.terminate()
                await tunnel.communicate()
            host.cancel()
            await asyncio.gather(host, return_exceptions=True)


TEST_PREFIX = 'TEST '


class TestHost:
    def __init__(self):
        self.counter = 0
        self.confirmed = {}

    def sample(self):
        self.counter = self.counter % 10000 + 1
        return [self.counter, -10, 2, -.25]

    def publish(self, slot, poses):
        for i, pose in enumerate(poses[1:], 1):
            if pose and pose[2:] == [6, 1.5] and self.confirmed.get(i) != pose[:2]:
                self.confirmed[i] = pose[:2]
                print(f'PASS: P{i+1} подтвердил пять обменов с P1.', flush=True)


async def test_host(url):
    game = TestHost()
    if not url:
        return await quick_host(game, TEST_PREFIX)

    def status(line):
        if line.startswith('Invitation: '):
            print(f'{TEST_PREFIX}{url}#{line.split()[-1]}', flush=True)

    await transport.run(url, None, game.sample, game.publish, status)


async def test_guest(link):
    if not link.startswith(TEST_PREFIX) or '#' not in link:
        raise ValueError('Нужно специальное приглашение TEST из режима проверки связи')
    url, code = link[len(TEST_PREFIX):].split('#', 1)
    token = [secrets.randbelow(15000), secrets.randbelow(15000)]
    now = asyncio.get_running_loop().time
    times = []
    done = asyncio.Event()
    started = previous = None
    testing = False

    def sample():
        nonlocal started
        if not testing:
            return None
        if started is None:
            started = now()
        step = len(times) + 1
        return [*token, step, step * .25]

    def publish(slot, poses):
        nonlocal started, previous, testing
        host = poses[0]
        if not host or host[1:] != [-10, 2, -.25] or previous == host[0]:
            return
        testing = True
        if started is None or poses[slot] != sample():
            return
        previous = host[0]
        if len(times) == 5:
            done.set()
            return
        times.append(round((now() - started) * 1000))
        started = None

    runner = asyncio.create_task(transport.run(url, code, sample, publish, print))
    waiter = asyncio.create_task(done.wait())
    try:
        await asyncio.wait([runner, waiter], timeout=30, return_when=asyncio.FIRST_COMPLETED)
        if runner.done():
            await runner
        if not done.is_set():
            raise TimeoutError('Нет подтверждения за 30 с. Проверьте режим хоста и связь.')
    finally:
        runner.cancel()
        waiter.cancel()
        await asyncio.gather(runner, waiter, return_exceptions=True)
    print(f'PASS: 5 обменов через P1. Медиана до возврата снимка: {sorted(times)[2]} мс.')


async def check_server(url):
    """Use a new room and synthetic poses only, never the game channel."""
    tasks, frames = [], {}
    code = None
    poses = [[i, -i, 1.25, .25 * i] for i in range(4)]

    def status(text):
        nonlocal code
        if text.startswith('Invitation: '):
            code = text.split()[-1]

    async def until(predicate, stage):
        deadline = asyncio.get_running_loop().time() + 12
        while True:
            for task in tasks:
                if task.done():
                    await task
                    raise ConnectionError('Соединение прервано: ' + stage)
            if predicate():
                return
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError('Нет ответа: ' + stage)
            await asyncio.sleep(.02)

    try:
        for i in range(4):
            tasks.append(asyncio.create_task(transport.run(
                url, code, lambda slot=i: poses[slot], frames.__setitem__, status)))
            await until(lambda: code and i in frames, f'вход P{i+1}')
        await until(lambda: all(frames[i] == poses for i in range(4)), 'первый снимок')
        poses = [[i + 10, i, 2.5, -.5 * (i + 1)] for i in range(4)]
        await until(lambda: all(frames[i] == poses for i in range(4)), 'движение и поворот')
        guest = tasks.pop()
        guest.cancel()
        await asyncio.gather(guest, return_exceptions=True)
        poses[3] = None
        await until(lambda: all(frames[i] == poses for i in range(3)), 'выход P4')
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    print('PASS: P1–P4 обменялись тестовыми позициями и углами, P1–P3 видят выход P4.')


def main():
    parser = argparse.ArgumentParser(description='4PlayersCoop Online · Windows')
    parser.add_argument('mode', nargs='?', choices=['host', 'join', 'check', 'test-host', 'test-join', 'test-game'])
    parser.add_argument('--url', help='wss://адрес-ретранслятора/')
    args = parser.parse_args()
    mode = args.mode or {'1': 'host', '2': 'join', '3': 'relay', '4': 'test-host', '5': 'test-join', '6': 'test-game'}.get(input(
        '1 — создать комнату через публичный туннель Cloudflare\n'
        '2 — войти по приглашению\n3 — создать на своём WSS-сервере\n'
        '4 — проверить связь без игры: хост Cloudflare\n5 — проверить связь без игры: гость\n'
        '6 — проверить мод в игре с тремя локальными тестовыми гостями\n> ').strip())
    if not mode:
        parser.error('Выберите пункт от 1 до 6')
    if mode == 'test-game':
        if args.url:
            parser.error('Проверка игры работает только локально, без --url')
        print('Вернитесь в игру и оставайтесь пешком на открытой площадке. '
              'Проверьте движение трёх копий и их исчезновение. Остановка: Ctrl+C.', flush=True)
        with Game() as game:
            return asyncio.run(smoke.check(game, timeout=240, guests=3, hold=15))
    if mode == 'test-host':
        return asyncio.run(test_host(args.url))
    if mode == 'test-join':
        return asyncio.run(test_guest(input('Приглашение TEST: ').strip()))
    if mode == 'check':
        return asyncio.run(check_server(args.url or input('Адрес своего сервера wss://: ').strip()))
    with Game() as game:
        if mode == 'host' and not args.url:
            return asyncio.run(quick_host(game))
        url = args.url or input('Приглашение или адрес wss://: ').strip()
        invite = None
        if mode == 'join':
            url, _, invite = url.partition('#')
            invite = invite or input('Код приглашения: ').strip()
        asyncio.run(transport.run(url, invite, game.sample, game.publish, print))


if __name__ == '__main__':
    # A frozen client inherits the Windows code page when launched via pipes.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if stream is not None and not stream.isatty():
            stream.reconfigure(encoding='utf-8')
    try:
        main()
    except KeyboardInterrupt:
        pass
    except SystemExit as error:
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr, flush=True)
            raise SystemExit(1) from None
        raise
    except Exception as error:
        print(f'Подключение завершено: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from None
    finally:
        if len(sys.argv) == 1 and sys.stdin.isatty():
            try:
                input('Нажмите Enter для выхода…')
            except (EOFError, KeyboardInterrupt):
                pass
