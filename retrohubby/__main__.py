"""Start RetroHubby: local server + host screen in the browser.

Hub contract: --settings opens the host screen with settings shown,
--language en|pl switches (and saves) the interface language.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import webbrowser

from . import APP_NAME, __version__
from .room import Room
from .server import WEB, Server, addresses
from .settings import Settings, folder
from . import updates

REQUIRED = ['host.html', 'phone.html', 'app.css', 'host.css', 'phone.css', 'common.js', 'host.js', 'phone.js', 'i18n.json',
            'qr.js', 'icon.svg', 'world.json', 'fonts/SpaceGrotesk-Regular.ttf', 'fonts/Silkscreen-Regular.ttf']


def self_test():
    for name in REQUIRED:
        assert (WEB / name).stat().st_size > 0, name
    texts = json.loads((WEB / 'i18n.json').read_text('utf-8'))
    assert set(texts['en']) == set(texts['pl'])
    from .games import GAMES
    from .content import load
    for game in GAMES.values():
        assert (WEB / 'games' / (game.id + '.js')).stat().st_size > 0, game.id
        assert 'desc_' + game.id in texts['en'], game.id
        if game.content:
            assert load(game.content), game.content
    say(APP_NAME, __version__, 'OK')


def say(*parts):
    if sys.stdout:   # a windowed build on Windows has no console
        print(*parts)


def running_instance():
    """If RetroHubby already runs, return its host URL instead of starting twice."""
    try:
        info = json.loads((folder() / 'instance.json').read_text('utf-8'))
        with urllib.request.urlopen('http://127.0.0.1:%d/ping' % info['port'], timeout=1) as r:
            if r.read() == b'RetroHubby':
                return info['url']
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def host_url(port: int, token: str, settings: bool) -> str:
    return 'http://127.0.0.1:%d/host#token=%s%s' % (port, token, '&settings=1' if settings else '')


def main(argv=None):
    parser = argparse.ArgumentParser(prog=APP_NAME)
    parser.add_argument('--language', choices=('en', 'pl'))
    parser.add_argument('--settings', action='store_true')
    parser.add_argument('--ip', help='LAN address to show in the QR code')
    parser.add_argument('--port', type=int, default=None)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--version', action='version', version=__version__)
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()

    settings = Settings()
    if args.language:
        settings.update({'lang': args.language})

    existing = running_instance()
    if existing:
        webbrowser.open(existing + ('&settings=1' if args.settings else ''))
        return

    room = Room(settings)
    server = Server(room, **({'port': args.port} if args.port is not None else {})).start()
    found = [args.ip] if args.ip else addresses()
    room.addresses = found
    if found:
        room.url = 'http://%s:%d/' % (found[0], server.port)
    else:
        room.notice = 'no_network'
    url = host_url(server.port, room.host_token, False)
    if updates.auto_check_allowed():
        room.check_updates(manual=False, delay=3)
    try:
        info = folder() / 'instance.json'
        info.parent.mkdir(parents=True, exist_ok=True)
        info.write_text(json.dumps({'port': server.port, 'url': url}), 'utf-8')
    except OSError:
        pass
    say('%s %s · host %s · phones %s' % (APP_NAME, __version__, url.split('#')[0], room.url or '-'))
    if not args.no_browser:
        room.clock.later(180, room.quit_if_alone)   # the host screen never opened
        webbrowser.open(host_url(server.port, room.host_token, args.settings))
    try:
        while not room.closed.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        room.close()
        server.stop()
        try:
            (folder() / 'instance.json').unlink()
        except OSError:
            pass


if __name__ == '__main__':
    sys.exit(main())
