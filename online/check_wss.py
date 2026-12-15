"""Loopback TLS integration check with four real Windows IPC peers, no game."""
import argparse
import asyncio
from contextlib import ExitStack
import os
from pathlib import Path
import secrets
import shutil
import ssl
import subprocess
import tempfile
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from websockets.asyncio.server import serve
import client
import relay
import transport


async def exercise(url, peer):
    token = secrets.token_hex(8)
    code = None
    tasks, processes, games = [], [], []

    def status(text):
        nonlocal code
        if text.startswith('Invitation: '):
            code = text.split()[-1]

    async def until(predicate):
        while not predicate():
            for task in tasks:
                if task.done():
                    await task
                    raise RuntimeError('Client ended early')
            for proc in processes:
                if proc.returncode is not None:
                    raise RuntimeError(f'Bridge ended early: {proc.returncode}')
            await asyncio.sleep(.02)

    with ExitStack() as stack:
        try:
            async with asyncio.timeout(12):
                for i in range(4):
                    game = stack.enter_context(client.Game(r'Local\4PlayersCoop.test.' + token + str(i)))
                    games.append(game)
                    processes.append(await asyncio.create_subprocess_exec(peer, token, str(i)))
                    tasks.append(asyncio.create_task(transport.run(url, code, game.sample, game.publish, status)))
                    await until(lambda: game.state and game.state[0] == i and code)
                await until(lambda: all(g.state[:3] == (i, 15, 15 ^ (1 << i)) for i, g in enumerate(games)))
                tasks[3].cancel()
                await asyncio.gather(tasks[3], return_exceptions=True)
                results = await asyncio.gather(*(proc.wait() for proc in processes))
                if any(results):
                    raise RuntimeError(f'Bridge exit codes: {results}')
                for task in tasks[:3]:
                    if task.done():
                        await task
                        raise RuntimeError('Unexpected disconnect')
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for proc in processes:
                if proc.returncode is None:
                    proc.terminate()
                await proc.wait()


async def check_quick_room(context):
    # Replace the external tunnel binary with a private TLS terminator. Keep
    # the real quick_host, its one-room server and all four network clients.
    origin = None
    pipe = asyncio.StreamReader()
    invitation = asyncio.get_running_loop().create_future()
    positions = [[i, i + 1, 5, .25 * i] for i in range(4)]
    frames, tasks = {}, []

    async def forward(reader, writer):
        while chunk := await reader.read(8192):
            await asyncio.sleep(.035)
            writer.write(chunk)
            await writer.drain()

    async def proxy(reader, writer):
        upstream, out = await asyncio.open_connection('127.0.0.1', origin)
        pumps = [asyncio.create_task(forward(reader, out)), asyncio.create_task(forward(upstream, writer))]
        try:
            await asyncio.wait(pumps, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in pumps:
                task.cancel()
            await asyncio.gather(*pumps, return_exceptions=True)
            out.close()
            writer.close()
            await asyncio.gather(out.wait_closed(), writer.wait_closed(), return_exceptions=True)

    async def launch(*args, **kwargs):
        nonlocal origin
        target = urlsplit(args[args.index('--url') + 1])
        if target.hostname != '127.0.0.1' or not target.port:
            raise RuntimeError('Expected private relay')
        origin = target.port
        pipe.feed_data(b'https://private-test.trycloudflare.com\n')
        return AsyncMock(stdout=pipe, returncode=0)

    def output(line, **kwargs):
        if line.startswith('wss://'):
            invitation.set_result(urlsplit(line))

    class Host:
        sample = staticmethod(lambda: positions[0])
        publish = staticmethod(frames.__setitem__)

    async def until(predicate):
        while not predicate():
            for task in tasks:
                if task.done():
                    await task
                    raise RuntimeError('Early disconnect in quick room')
            await asyncio.sleep(.02)

    async with await asyncio.start_server(proxy, '127.0.0.1', 0, ssl=context) as server:
        port = server.sockets[0].getsockname()[1]
        with patch.object(client.shutil, 'which', return_value='cloudflared.exe'), \
             patch.object(asyncio, 'create_subprocess_exec', launch), patch.object(client, 'print', output, create=True):
            try:
                async with asyncio.timeout(15):
                    tasks.append(asyncio.create_task(client.quick_host(Host())))
                    await until(invitation.done)
                    link = invitation.result()
                    if link.hostname != 'private-test.trycloudflare.com' or not link.fragment:
                        raise RuntimeError('Invalid quick invitation')
                    url = link._replace(netloc=f'127.0.0.1:{port}', fragment='').geturl()
                    for i in range(1, 4):
                        tasks.append(asyncio.create_task(transport.run(url, link.fragment,
                            lambda slot=i: positions[slot], frames.__setitem__, lambda _: None)))
                        await until(lambda: i in frames)
                    await until(lambda: all(frames[i] == positions for i in range(4)))
                    positions = [[10+i, -i, 6, -.25*i] for i in range(4)]
                    await until(lambda: all(frames[i] == positions for i in range(4)))
                    pipe.feed_eof()
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    if not all(isinstance(e, ConnectionError) for e in results) or any(map(any, frames.values())):
                        raise RuntimeError(f'Quick room cleanup failed: {results}')
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    print('PASS: quick room, 3 WSS guests via local delayed TLS proxy, tunnel shutdown')


async def check_game(peer):
    # Same plugin tick as the ASI, but only the simulated VISE host owns this page.
    proc = await asyncio.create_subprocess_exec(Path(peer).with_name('vise_regression.exe'), 'smoke')
    try:
        with client.Game(r'Local\4PlayersCoop.test.' + str(proc.pid)) as game:
            await client.smoke.check(game, timeout=16, guests=3, hold=2)
            if await asyncio.wait_for(proc.wait(), 2):
                raise RuntimeError('VISE test host did not remove replicas in order')
    finally:
        if proc.returncode is None:
            proc.terminate()
        await proc.wait()


async def main(peer, openssl):
    await check_game(peer)
    with tempfile.TemporaryDirectory() as tmp:
        cert, key = Path(tmp, 'server.pem'), Path(tmp, 'key.pem')
        subprocess.run([openssl, 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1',
                        '-noenc', '-days', '1', '-subj', '/CN=localhost', '-addext', 'subjectAltName=IP:127.0.0.1',
                        '-addext', 'basicConstraints=critical,CA:FALSE', '-out', cert, '-keyout', key], check=True)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        async with serve(relay.Relay(1), '127.0.0.1', 0, ssl=context, origins=[None], **transport.OPTIONS) as server:
            port = server.sockets[0].getsockname()[1]
            with patch.dict(os.environ, SSL_CERT_FILE=str(cert)):
                await check_quick_room(context)
                await client.check_server(f'wss://127.0.0.1:{port}/')
                await exercise(f'wss://127.0.0.1:{port}/', peer)
    print('PASS: 4 C++ peers, 4 validated TLS connections, 12 remote poses, guest disconnect')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--peer', default='probe/build/net/Release/bridge_peer.exe')
    parser.add_argument('--openssl', default=shutil.which('openssl') or r'C:\Program Files\Git\usr\bin\openssl.exe')
    args = parser.parse_args()
    asyncio.run(main(args.peer, args.openssl))
