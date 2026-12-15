"""One-PC, loopback-only integration check. Run without other Online clients."""
import argparse
import asyncio
import math
import time

import relay
import transport


async def check(game, timeout, guests=1, hold=3):
    code = None
    origin = None
    target = (1 << (guests + 1)) - 1
    snapshots = {}
    stage = 'host connection'
    began = time.monotonic()

    def status(text):
        nonlocal code
        if text.startswith('Invitation: '):
            code = text.split()[-1]

    def guest_pose(index):
        if not origin:
            return None
        x, y, z, h = origin
        t = time.monotonic() - began
        angle = (index - 1) * 2 * math.pi / guests
        radius = 4 + math.sin(t + index)
        return [x + radius * math.cos(angle), y + radius * math.sin(angle), z, h]

    def guest_frame(slot, poses):
        nonlocal origin, began
        if poses[0] and not origin:
            origin = poses[0]
            began = time.monotonic()
        snapshots[slot] = sum(1 << i for i, p in enumerate(poses) if p is not None)

    def synced(mask):
        return (game.state and game.state[:3] == (0, mask, mask ^ 1) and game.sample() is not None and
                all(snapshots.get(i) == mask for i in range(1, mask.bit_length())))

    async with relay.listen(0, limit=1) as server:
        url = f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/'
        tasks = [asyncio.create_task(transport.run(url, None, game.sample, game.publish, status))]
        try:
            async with asyncio.timeout(timeout):
                stable = None
                last_stage = None
                while True:
                    for task in tasks:
                        if task.done():
                            await task
                            raise RuntimeError('Disconnected early')
                    if code and len(tasks) <= guests and (len(tasks) == 1 or len(tasks)-1 in snapshots):
                        index = len(tasks)
                        tasks.append(asyncio.create_task(transport.run(
                            url, code, lambda i=index: guest_pose(i), guest_frame, status)))
                    if code:
                        stage = ('game position' if not origin or game.sample() is None else 'guest round trip' if
                                 any(snapshots.get(i) != target for i in range(1, guests+1)) else 'replica update')
                    if stage != last_stage:
                        last_stage = stage
                        print({'host connection': 'Запуск локальной комнаты',
                               'game position': 'Ожидание позиции от игрового плагина',
                               'guest round trip': 'Проверка обмена с тестовыми гостями',
                               'replica update': 'Ожидание отчётов об обновлении копий'}[stage], flush=True)
                    if synced(target):
                        if stable is None:
                            print(f'Все копии обновляются. Проверка в течение {hold:g} с.', flush=True)
                        stable = stable or time.monotonic()
                        if time.monotonic() - stable >= hold:
                            break
                    else:
                        stable = None
                    await asyncio.sleep(.05)
                for i in range(guests, 0, -1):
                    stage = f'P{i+1} disconnect cleanup'
                    print(f'Отключение P{i+1}', flush=True)
                    tasks[i].cancel()
                    await asyncio.gather(tasks[i], return_exceptions=True)
                    while not synced((1 << i) - 1):
                        await asyncio.sleep(.05)
                print(f'PASS: мод сообщил об обновлении копий ({guests}) и прекращении обновлений '
                      'после выхода гостей. Видимость проверьте в игре.', flush=True)
        except TimeoutError:
            state = game.state
            raise SystemExit(f'TIMEOUT after {timeout:g}s: {stage}; last state '
                             f'(slot, active mask, rendered mask, game) = {state}') from None
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)


if __name__ == '__main__':
    from client import Game
    parser = argparse.ArgumentParser()
    parser.add_argument('--timeout', type=float, default=180)
    parser.add_argument('--guests', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--hold', type=float, default=3, help='seconds of continuous replica reports')
    args = parser.parse_args()
    with Game() as game:
        asyncio.run(check(game, args.timeout, args.guests, args.hold))
