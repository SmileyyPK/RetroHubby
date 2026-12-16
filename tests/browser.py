"""End-to-end run in Chromium: a host screen and three phones play a full Reflex Rush.

python -m tests.browser   (needs: pip install playwright && python -m playwright install chromium)
Screenshots go to build/shots/.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

import tests  # temporary HOME

# Keep using the browsers installed in the real home folder.
_cache = {'darwin': 'Library/Caches/ms-playwright', 'win32': 'AppData/Local/ms-playwright'}
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(tests.REAL_HOME / _cache.get(sys.platform, '.cache/ms-playwright')))
from playwright.sync_api import sync_playwright

from retrohubby.room import Room
from retrohubby.server import Server
from retrohubby.settings import Settings

SHOTS = Path(__file__).resolve().parents[1] / 'build' / 'shots'
PHONE = {'viewport': {'width': 390, 'height': 780}, 'device_scale_factor': 2, 'has_touch': True, 'is_mobile': True}
NAMES = ['Mia', 'Leo', 'Zoe']
DOODLES = [[(30, 30), (130, 130)], [(80, 20), (80, 140)], [(20, 80), (140, 80), (80, 20)]]


def tap(zone):
    """The round may end between finding the zone and tapping it; that is fine."""
    try:
        zone.click(timeout=400, force=True)
    except Exception as err:  # noqa: BLE001
        if 'detached' not in str(err) and 'Timeout' not in str(err):
            raise


def play_again(room, host, phones, lang):
    for page in phones:
        page.click('text=' + ('Play again' if lang == 'en' else 'Zagraj jeszcze raz'))
    host.wait_for_selector('.lobby')
    assert room.phase == 'lobby'


def start_game(room, host, title):
    host.click('.gamecard:has-text("%s")' % title)
    host.wait_for_selector('.gamecard.on:has-text("%s")' % title)
    host.click('.start')
    deadline = time.time() + 5
    while room.phase != 'game' and time.time() < deadline:
        time.sleep(.05)
    assert room.phase == 'game', title


def finish(room, host, shot, name):
    assert room.phase == 'results', '%s did not finish: %s' % (name, room.phase)
    host.wait_for_selector('.podium')
    time.sleep(.5)
    shot(host, 'host-%s-results' % name)


def play_ballpark(room, host, phones, shot):
    start_game(room, host, 'Ballpark')
    seen, deadline = set(), time.time() + 150
    while room.phase == 'game' and time.time() < deadline:
        with room.lock:
            g = room.game
            key = '%d-%s' % (g.round, g.step)
            answer = g.q['a']
        if g.step == 'answer':
            for i, page in enumerate(phones):
                field = page.locator('#bpInput')
                if field.count():
                    if key not in seen:
                        seen.add(key)
                        page.wait_for_timeout(150)
                        shot(page, 'phone-ballpark-answer')
                    field.fill(str(round(answer * (1 + .1 * i) + i)))
                    tap(page.locator('.askform button'))
        elif g.step == 'bet':
            if key not in seen:
                seen.add(key)
                time.sleep(.3)
                shot(host, 'host-ballpark-bet')
                shot(phones[0], 'phone-ballpark-bet')
            for i, page in enumerate(phones):
                choices = page.locator('.choice')
                if choices.count():
                    tap(choices.nth(i % choices.count()))
        elif g.step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(.4)
            shot(host, 'host-ballpark-reveal')
            shot(phones[0], 'phone-ballpark-reveal')
        time.sleep(.1)
    finish(room, host, shot, 'ballpark')
    assert any(row['score'] for row in room.final), room.final


ANSWERS = ['Pierogi with extra butter', 'Cold pizza for breakfast', 'Tacos, every single day']


def play_whosaid(room, host, phones, shot):
    start_game(room, host, 'Who Said It?')
    seen, deadline = set(), time.time() + 150
    while room.phase == 'game' and time.time() < deadline:
        with room.lock:
            g = room.game
            key = '%d-%s-%d' % (g.round, g.step, g.item)
        if g.step == 'write':
            for i, page in enumerate(phones):
                field = page.locator('#wsInput')
                if field.count():
                    if i == 0 and key not in seen:
                        seen.add(key)
                        shot(page, 'phone-whosaid-write')
                    field.fill(ANSWERS[i])
                    tap(page.locator('.askform button'))
        elif g.step == 'guess':
            if key not in seen:
                seen.add(key)
                time.sleep(.3)
                shot(host, 'host-whosaid-guess')
            for i, page in enumerate(phones):
                choices = page.locator('.choice')
                if choices.count():
                    if i == 1:
                        shot(page, 'phone-whosaid-guess')
                    tap(choices.nth(0))
        elif g.step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(.4)
            shot(host, 'host-whosaid-reveal')
            shot(phones[0], 'phone-whosaid-reveal')
        time.sleep(.1)
    finish(room, host, shot, 'whosaid')


def play_panic(room, host, phones, shot):
    start_game(room, host, 'PanicRoom')
    seen, deadline = set(), time.time() + 120
    while room.phase == 'game' and time.time() < deadline:
        with room.lock:
            g = room.game
            step, rnd, answer, strikes = g.step, g.round, g.answer, g.strikes
            wrong = next(i for i in range(len(g.panel['buttons'])) if i != answer)
        key = '%d-%s' % (rnd, step)
        if step == 'play':
            buttons = phones[1].locator('.pgrid .pbtn')
            if buttons.count():
                if key not in seen:
                    seen.add(key)
                    time.sleep(.3)
                    shot(host, 'host-panic-play')
                    shot(phones[0], 'phone-panic-rules')
                if rnd == 0 and strikes == 0:
                    tap(phones[2].locator('.pgrid .pbtn').nth(wrong))       # one strike, then the right one
                    time.sleep(.3)
                tap(buttons.nth(answer))
        elif step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(.4)
            shot(host, 'host-panic-reveal')
            shot(phones[0], 'phone-panic-reveal')
        time.sleep(.1)
    finish(room, host, shot, 'panic')
    assert room.game.solved == room.game.rounds, room.game.solved


def draw(page, k):
    box = page.locator('.sketchpad').bounding_box()
    points = DOODLES[k % len(DOODLES)]
    page.mouse.move(box['x'] + points[0][0] * box['width'] / 160, box['y'] + points[0][1] * box['height'] / 160)
    page.mouse.down()
    for x, y in points[1:]:
        page.mouse.move(box['x'] + x * box['width'] / 160, box['y'] + y * box['height'] / 160, steps=6)
    page.mouse.up()


def play_sketch(room, host, phones, shot):
    start_game(room, host, 'Sketch Relay')
    seen, deadline = set(), time.time() + 150
    while room.phase == 'game' and time.time() < deadline:
        with room.lock:
            g = room.game
            step, key = g.step, '%d-%s-%d-%d' % (g.round, g.step, g.s, getattr(g, 'shown', -1))
            right = {pid: g.chains[g.chain_of(pid)]['prompt'] for pid in g.order} if step == 'guess' else {}
        if step == 'draw':
            for i, page in enumerate(phones):
                if page.locator('.sketchpad').count():
                    draw(page, i)
                    if i == 0 and key not in seen:
                        seen.add(key)
                        shot(page, 'phone-sketch-draw')
                    tap(page.locator('.sketchphone .btn.primary'))
        elif step == 'guess':
            for i, page in enumerate(phones):
                field = page.locator('#skInput')
                if field.count():
                    if i == 0 and key not in seen:
                        seen.add(key)
                        shot(host, 'host-sketch-guess')
                        shot(page, 'phone-sketch-guess')
                    pid = next(p.id for p in room.players.values() if p.name == NAMES[i])
                    field.fill(right[pid]['en'] if i == 0 else 'a blob')
                    tap(page.locator('.askform button'))
        elif step == 'show' and key not in seen:
            seen.add(key)
            time.sleep(1.8)
            shot(host, 'host-sketch-show-%d' % (len([k for k in seen if 'show' in k])))
        time.sleep(.1)
    finish(room, host, shot, 'sketch')
    assert sum(room.game.score.values()) > 0


def main(lang='en'):
    SHOTS.mkdir(parents=True, exist_ok=True)
    settings = Settings(Path(tempfile.mkdtemp()) / 's.json')
    settings.update({'rounds': 5, 'lang': lang, 'sound': False})
    room = Room(settings)
    server = Server(room, port=0, bind='127.0.0.1').start()
    base = 'http://127.0.0.1:%d/' % server.port
    room.url = base
    room.addresses = ['127.0.0.1']
    shot = lambda page, name: page.screenshot(path=str(SHOTS / ('%s-%s.png' % (lang, name))))
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        host = browser.new_page(viewport={'width': 1600, 'height': 900})
        errors = []
        host.on('pageerror', lambda e: errors.append(str(e)))
        host.goto(base + 'host#token=' + room.host_token)
        host.wait_for_selector('canvas.qr')
        phones = []
        for name, doodle in zip(NAMES, DOODLES):
            page = browser.new_context(**PHONE).new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base + '?room=' + room.code)
            page.wait_for_selector('canvas.pad')
            page.fill('input.namein', name)
            box = page.locator('canvas.pad').bounding_box()
            page.mouse.move(box['x'] + doodle[0][0] * box['width'] / 160, box['y'] + doodle[0][1] * box['height'] / 160)
            page.mouse.down()
            for x, y in doodle[1:]:
                page.mouse.move(box['x'] + x * box['width'] / 160, box['y'] + y * box['height'] / 160, steps=8)
            page.mouse.up()
            if not phones:
                shot(page, 'phone-join')
            page.click('button[type=submit]')
            page.wait_for_selector('.readybtn')
            phones.append(page)
        shot(phones[0], 'phone-lobby')
        for page in phones[:2]:
            page.click('.readybtn')
        host.wait_for_function('document.querySelectorAll(".slot.ready").length === 2')
        assert host.locator('.start').is_enabled()
        phones[2].click('.readybtn')
        host.wait_for_function('document.querySelectorAll(".slot.ready").length === 3')
        time.sleep(.3)
        shot(host, 'host-lobby')
        host.click('.start')

        seen, deadline = set(), time.time() + 120
        while room.phase != 'results' and time.time() < deadline:
            g = room.game
            step, kind = (g.step, g.kind) if g else ('', '')
            key = '%s-%s' % (kind, step)
            if step in ('intro', 'reveal', 'go', 'fake') and key not in seen:
                seen.add(key)
                time.sleep(.25)
                shot(host, 'host-' + key)
                if step in ('go', 'reveal', 'intro'):
                    shot(phones[0], 'phone-' + key)
            if step == 'go':
                for i, page in enumerate(phones):
                    zone = page.locator('section.zone.go')
                    if not zone.count():
                        continue
                    if kind == 'mash':
                        for _ in range(8 + 4 * i):
                            tap(zone)
                    elif kind == 'seven':
                        time.sleep(1.5 if i == 0 else .4)
                        tap(zone)
                    else:
                        time.sleep(.05 * i)
                        tap(zone)
            time.sleep(.05)
        assert room.phase == 'results', 'game did not finish: %s' % room.phase
        host.wait_for_selector('.podium')
        time.sleep(.6)
        shot(host, 'host-results')
        phones[0].wait_for_selector('.place')
        shot(phones[0], 'phone-results')
        scores = [row['score'] for row in room.final]
        assert scores == sorted(scores, reverse=True) and scores[0] > 0, scores
        assert all(p.avatar for p in room.players.values()), 'avatars missing'

        # A phone that reloads comes back as the same player with its score.
        before = {p.name: p.evening for p in room.players.values()}
        phones[1].reload()
        phones[1].wait_for_selector('.me')
        assert {p.name: p.evening for p in room.players.values()} == before
        assert len(room.players) == 3

        play_again(room, host, phones, lang)
        room.settings.update({'rounds': 3})
        play_ballpark(room, host, phones, shot)
        play_again(room, host, phones, lang)
        play_whosaid(room, host, phones, shot)
        play_again(room, host, phones, lang)
        play_panic(room, host, phones, shot)
        play_again(room, host, phones, lang)
        play_sketch(room, host, phones, shot)
        play_again(room, host, phones, lang)
        assert not errors, errors
        browser.close()
    room.close()
    server.stop()
    print('browser test OK (%s) · shots in %s' % (lang, SHOTS))


if __name__ == '__main__':
    for code in (sys.argv[1:] or ['en', 'pl']):
        main(code)
