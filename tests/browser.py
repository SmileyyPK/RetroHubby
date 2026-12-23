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


def play_ballpark(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Ballpark')
    seen, deadline = set(), time.time() + 150
    while room.phase == 'game' and room.game.id == 'ballpark' and time.time() < deadline:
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
    if not marathon:
        finish(room, host, shot, 'ballpark')
        assert any(row['score'] for row in room.final), room.final


ANSWERS = ['Pierogi with extra butter', 'Cold pizza for breakfast', 'Tacos, every single day']


def play_whosaid(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Who Said It?')
    seen, deadline = set(), time.time() + 150
    while room.phase == 'game' and room.game.id == 'whosaid' and time.time() < deadline:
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
    if not marathon:
        finish(room, host, shot, 'whosaid')


def play_panic(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'PanicRoom')
    seen, deadline = set(), time.time() + 120
    game = room.game
    while room.phase == 'game' and room.game.id == 'panic' and time.time() < deadline:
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
    assert game.solved == game.rounds or marathon, game.solved
    if not marathon:
        finish(room, host, shot, 'panic')


def draw(page, k):
    box = page.locator('.sketchpad').bounding_box()
    points = DOODLES[k % len(DOODLES)]
    page.mouse.move(box['x'] + points[0][0] * box['width'] / 160, box['y'] + points[0][1] * box['height'] / 160)
    page.mouse.down()
    for x, y in points[1:]:
        page.mouse.move(box['x'] + x * box['width'] / 160, box['y'] + y * box['height'] / 160, steps=6)
    page.mouse.up()


def play_sketch(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Sketch Relay')
    seen, deadline = set(), time.time() + 150
    game = room.game
    while room.phase == 'game' and room.game.id == 'sketch' and time.time() < deadline:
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
    assert sum(game.score.values()) > 0
    if not marathon:
        finish(room, host, shot, 'sketch')


def play_reflex(room, host, phones, shot):
    """Already started (by the lobby's default card or by a marathon)."""
    deadline = time.time() + 5
    while room.phase != 'game' and time.time() < deadline:
        time.sleep(.05)
    seen, deadline = set(), time.time() + 120
    while room.phase == 'game' and room.game.id == 'reflex' and time.time() < deadline:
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


def play_oddone(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Odd One Out')
    game, seen, deadline = room.game, set(), time.time() + 150
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, key, odd = game.step, '%d-%s' % (game.round, game.step), game.odd
        if step == 'answer':
            for i, page in enumerate(phones):
                field = page.locator('#ooInput')
                if field.count():
                    if i == 0 and key not in seen:
                        seen.add(key)
                        shot(page, 'phone-oddone-answer')
                    field.fill(['About eight', 'Seven hours', 'Five, sadly'][i])
                    tap(page.locator('.askform button'))
        elif step == 'vote':
            if key not in seen:
                seen.add(key)
                time.sleep(.3)
                shot(host, 'host-oddone-vote')
            for i, page in enumerate(phones):
                choices = page.locator('.choice')
                if choices.count():
                    if 'phone-oddone-vote' not in seen:
                        seen.add('phone-oddone-vote')
                        shot(page, 'phone-oddone-vote')
                    names = [n for n in NAMES if n != NAMES[i]]
                    odd_name = room.players[odd].name
                    target = odd_name if odd_name in names else names[0]
                    tap(page.locator('.choice:has-text("%s")' % target))
        elif step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(.5)
            shot(host, 'host-oddone-reveal')
            shot(phones[0], 'phone-oddone-reveal')
        time.sleep(.1)
    if not marathon:
        finish(room, host, shot, 'oddone')
        assert any(row['score'] for row in room.final), room.final


def play_auction(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Junk Auction')
    game, seen, deadline = room.game, set(), time.time() + 200
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, key, bids, leader = game.step, '%d-%s' % (game.round, game.step), game.bids, game.leader
        if step == 'bid':
            if bids < 4:
                k = bids % len(phones)
                button = phones[k].locator('.raises button').nth(bids % 3)
                if button.count() and button.is_enabled():
                    tap(button)
            elif key not in seen:
                seen.add(key)
                time.sleep(.3)
                shot(host, 'host-auction-bid')
                shot(phones[0], 'phone-auction-bid')
        elif step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(.4)
            shot(host, 'host-auction-reveal')
        time.sleep(.15)
    if not marathon:
        finish(room, host, shot, 'auction')


def test_photo():
    """A photo-like test picture: a mug on a table."""
    from PIL import Image, ImageDraw
    path = SHOTS / 'zoom-test.jpg'
    if not path.exists():
        im = Image.new('RGB', (1200, 900), '#6b4f3a')
        d = ImageDraw.Draw(im)
        d.rectangle([0, 600, 1200, 900], fill='#3b2a20')
        d.rectangle([450, 300, 750, 700], fill='#e8e8e8', outline='#999', width=8)
        d.ellipse([700, 380, 860, 600], outline='#e8e8e8', width=40)
        d.ellipse([480, 280, 720, 330], fill='#4a2c1a')
        im.save(path, quality=90)
    return str(path)


def play_zoom(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Zoom Out')
    game, seen, deadline = room.game, set(), time.time() + 200
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, key, shooter = game.step, '%d-%s' % (game.round, game.step), game.photographer
        idx = next(i for i, n in enumerate(NAMES) if room.players[shooter].name == n)
        if step == 'shoot':
            page = phones[idx]
            if page.locator('#zoFile').count() and not page.locator('img.sketchimg').count():
                page.set_input_files('#zoFile', test_photo())
                page.wait_for_selector('img.sketchimg')
            if page.locator('#zoLabel').count() and page.locator('img.sketchimg').count():
                if key not in seen:
                    seen.add(key)
                    shot(page, 'phone-zoom-shoot')
                page.fill('#zoLabel', 'Coffee mug')
                tap(page.locator('.askform button'))
        elif step == 'zoom':
            if key not in seen:
                seen.add(key)
                time.sleep(2.5)
                shot(host, 'host-zoom-zoom')
            for i, page in enumerate(phones):
                field = page.locator('#zoGuess')
                if i != idx and field.count():
                    if 'phone-zoom-guess' not in seen:
                        seen.add('phone-zoom-guess')
                        field.fill('cup')
                        tap(page.locator('.askform button'))
                        page.wait_for_timeout(400)
                        shot(page, 'phone-zoom-guess')
                        page.wait_for_timeout(1500)
                    field = page.locator('#zoGuess')
                    if field.count():
                        field.fill('a coffee mug')
                        tap(page.locator('.askform button'))
        elif step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(1)
            shot(host, 'host-zoom-reveal')
        time.sleep(.15)
    assert sum(game.score.values()) > 0
    if not marathon:
        finish(room, host, shot, 'zoom')


def play_retrollion(room, host, phones, shot, marathon=False):
    if not marathon:
        start_game(room, host, 'Retrollion')
    game, seen, deadline = room.game, set(), time.time() + 200
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, key, cat = game.step, '%d-%s' % (game.round, game.step), game.category
        if step == 'answer':
            first = {}
            for en, pl, tier in cat['answers']:
                first.setdefault(tier, en.split('/')[0])
            wanted = [first[5], first[3], first[3]]          # Leo and Zoe say the same thing
            for i, page in enumerate(phones):
                field = page.locator('#rlInput')
                if field.count():
                    if i == 0 and 'refused' not in seen:
                        seen.add('refused')
                        field.fill('xyzzy')
                        tap(page.locator('.askform button'))
                        page.wait_for_selector('.err')
                        shot(page, 'phone-retrollion-refused')
                        shot(host, 'host-retrollion-answer')
                        field = page.locator('#rlInput')
                    field.fill(wanted[i])
                    tap(page.locator('.askform button'))
        elif step == 'reveal' and key not in seen:
            seen.add(key)
            time.sleep(1.8)
            shot(host, 'host-retrollion-reveal')
            shot(phones[0], 'phone-retrollion-reveal')
        time.sleep(.12)
    assert game.score[next(p.id for p in room.players.values() if p.name == NAMES[0])] > 0
    if not marathon:
        finish(room, host, shot, 'retrollion')


def press(page, want):
    """Fingers on exactly the wanted direction buttons (one pointer per button)."""
    page.evaluate("""want => document.querySelectorAll('.obkey[data-key]').forEach((el, i) => {
        const down = el.classList.contains('down'), should = want.includes(el.dataset.key);
        const at = {pointerId: 50 + i, bubbles: true, cancelable: true, pointerType: 'touch'};
        if (should && !down) el.dispatchEvent(new PointerEvent('pointerdown', at));
        if (!should && down) el.dispatchEvent(new PointerEvent('pointerup', at));
    })""", sorted(want))


def play_brush(room, host, phones, shot, marathon=False):
    from tests.test_brush import steer
    if not marathon:
        start_game(room, host, 'One Brush')
    seen, results, deadline, game = set(), [], time.time() + 240, room.game
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, rnd = game.step, game.round
            want = steer(game, phones)[0] if step == 'play' else set()
            cover = game.cover()
        key = '%d-%s' % (rnd, step)
        if step == 'play':
            for page in phones:
                press(page, want)
            if key not in seen and cover > .4:
                seen.add(key)
                shot(host, 'host-brush-play')
                shot(phones[0], 'phone-brush-play')
        elif key not in seen:
            seen.add(key)
            time.sleep(.5)
            shot(host, 'host-brush-' + step)
            shot(phones[0], 'phone-brush-' + step)
            if step == 'reveal':
                results.append(game.result)
        time.sleep(.02)
    print('brush:', [(r['percent'], r['cover'], r['neat'], r['left']) for r in results])
    assert len(results) == game.rounds and all(r['cover'] > 60 for r in results), results
    if not marathon:
        finish(room, host, shot, 'brush')


def play_beat(room, host, phones, shot, marathon=False):
    """Every phone taps its own notes at the right moment (by the server's clock)."""
    if not marathon:
        start_game(room, host, 'Beat Squad')
    seen, game, rows = set(), room.game, []
    deadline = time.time() + 240
    ids = [next(p.id for p in room.players.values() if p.name == n) for n in NAMES]
    tapped = set()
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, rnd, now = game.step, game.round, room.clock.now()
            pos = (now - game.start) / game.eighth
            due = [(i, pid, s) for i, pid in enumerate(ids) for s in game.notes[game.part[pid]]
                   if (rnd, pid, s) not in tapped and -.02 < now - (game.start + s * game.eighth) < .12] if step == 'play' else []
        for i, pid, s in due:
            tapped.add((rnd, pid, s))
            phones[i].evaluate("""() => { const el = document.querySelector('.btpad');
                if (el) el.dispatchEvent(new PointerEvent('pointerdown', {pointerId: 9, bubbles: true, cancelable: true})); }""")
        key = '%d-%s' % (rnd, step)
        if key not in seen and (step != 'play' or pos > 20):
            seen.add(key)
            if step != 'play':
                time.sleep(.5)
            shot(host, 'host-beat-' + step)
            shot(phones[0], 'phone-beat-' + step)
            if step == 'reveal':
                rows += [r['accuracy'] for r in game.rows]
        time.sleep(.004)
    print('beat accuracy:', rows, 'lag %.3f' % game.lag)
    assert len(rows) == 3 * game.rounds and sum(rows) / len(rows) > 50, rows
    if not marathon:
        finish(room, host, shot, 'beat')


def play_racer(room, host, phones, shot, marathon=False):
    """Slide a finger on every steering wheel, following the road."""
    from tests.test_last_games import wheel
    if not marathon:
        start_game(room, host, 'Tilt Racer')
    seen, game, rows = set(), room.game, []
    deadline = time.time() + 300
    ids = [next(p.id for p in room.players.values() if p.name == n) for n in NAMES]
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, rnd = game.step, game.round
            steer = [wheel(game, pid) for pid in ids]
            far = max(c.at for c in game.cars.values())
        if step == 'play':
            for page, value in zip(phones, steer):
                page.evaluate("""v => { const el = document.querySelector('.trzone'); if (!el) return;
                    const x = 195, at = {pointerId: 7, bubbles: true, cancelable: true};
                    el.dispatchEvent(new PointerEvent('pointerdown', {...at, clientX: x}));
                    el.dispatchEvent(new PointerEvent('pointermove', {...at, clientX: x + v * innerWidth * .28})); }""", value)
        key = '%d-%s' % (rnd, step)
        if key not in seen and (step != 'play' or far > 90):
            seen.add(key)
            time.sleep(.5 if step != 'play' else 0)
            shot(host, 'host-racer-' + step)
            shot(phones[0], 'phone-racer-' + step)
            if step == 'reveal':
                rows += [r['time'] for r in game.rows]
        time.sleep(.03)
    print('race times:', rows)
    assert len(rows) == 3 * game.rounds and all(rows), rows
    if not marathon:
        finish(room, host, shot, 'racer')


def play_pindrop(room, host, phones, shot, marathon=False):
    """Tap the middle of the map (its coordinates are known), zoom, drag, tap again, lock in."""
    if not marathon:
        start_game(room, host, 'Pin Drop')
    seen, game = set(), room.game
    deadline = time.time() + 150
    ids = [next(p.id for p in room.players.values() if p.name == n) for n in NAMES]
    while room.phase == 'game' and room.game is game and time.time() < deadline:
        with room.lock:
            step, rnd = game.step, game.round
        key = '%d-%s' % (rnd, step)
        if key not in seen:
            seen.add(key)
            time.sleep(.6)
            if step == 'answer':
                for i, page in enumerate(phones):
                    page.wait_for_selector('.pinpad')
                    box = page.locator('.pinpad').bounding_box()
                    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
                    page.mouse.click(x, y)
                    until(lambda: ids[i] in game.pins)
                    k = max(box['width'] / 360, box['height'] / 142)
                    lon, lat = game.pins[ids[i]]
                    assert abs(lon - 15) < 1 and abs(lat - (84 - box['height'] / 2 / k)) < 1, (lon, lat)
                    page.click('.pinzoom button:first-child')
                    page.mouse.move(x, y)
                    page.mouse.down()
                    page.mouse.move(x - 70 * i, y - 40, steps=5)
                    page.mouse.up()
                    assert game.pins[ids[i]] == [lon, lat], 'dragging must not move the pin'
                    page.mouse.click(x, y + 30 * i)
                    until(lambda: game.pins[ids[i]] != [lon, lat])
                    if i == 0:
                        shot(page, 'phone-pindrop-answer')
                        shot(host, 'host-pindrop-answer')
                    page.click('.pinphone .btn.primary')
            else:
                shot(host, 'host-pindrop-reveal')
                shot(phones[0], 'phone-pindrop-reveal')
        time.sleep(.05)
    assert all(s > 0 for s in game.score.values()), game.score
    if not marathon:
        finish(room, host, shot, 'pindrop')


PLAY = {'reflex': play_reflex, 'ballpark': play_ballpark, 'whosaid': play_whosaid, 'panic': play_panic,
        'sketch': play_sketch, 'oddone': play_oddone, 'auction': play_auction, 'zoom': play_zoom,
        'retrollion': play_retrollion, 'brush': play_brush, 'beat': play_beat, 'racer': play_racer, 'pindrop': play_pindrop}


def play_marathon(room, host, phones, shot, lang, late=None):
    host.click('.marathon')
    host.wait_for_selector('.marathon.on')
    marathon_picker(host, shot)
    shot(host, 'host-lobby-marathon')
    host.click('.start')
    played, deadline = [], time.time() + 1500
    while room.phase != 'results' and time.time() < deadline:
        if room.phase == 'game':
            gid = room.game.id
            played.append(gid)
            fn = PLAY[gid]
            fn(room, host, phones, shot) if gid == 'reflex' else fn(room, host, phones, shot, marathon=True)
        elif room.phase == 'between':
            host.wait_for_selector('.between')
            phones[0].wait_for_selector('h1.pixel.red')
            if len(played) == 1:
                time.sleep(.3)
                shot(host, 'host-marathon-between')
                shot(phones[0], 'phone-marathon-between')
                if late:
                    late()
            while room.phase == 'between':
                time.sleep(.1)
        else:
            time.sleep(.1)
    assert room.phase == 'results', room.phase
    assert played == list(PLAY), played
    host.wait_for_selector('.podium')
    assert host.locator('h1.pixel').first.inner_text().lower() == ('marathon results' if lang == 'en' else 'wyniki maratonu')
    time.sleep(.5)
    shot(host, 'host-marathon-results')
    for size in ({'width': 1280, 'height': 720}, {'width': 1600, 'height': 900}):      # every award is visible
        host.set_viewport_size(size)
        time.sleep(.3)
        box = host.locator('.awards.column').bounding_box()
        last = host.locator('.awards.column .award').last.bounding_box()
        assert last['y'] + last['height'] <= box['y'] + box['height'], (size, box, last)
    play_again(room, host, phones, lang)
    host.click('.marathon')       # back to single games for the next run
    host.wait_for_selector('.marathon:not(.on)')


def until(check, timeout=10):
    """Poll a condition in Python (wait_for_function with a string breaks the page's CSP)."""
    deadline = time.time() + timeout
    while not check():
        assert time.time() < deadline, 'condition not met'
        time.sleep(.05)


def rename(page, name):
    page.click('.edit')
    page.wait_for_selector('#nameEdit')
    page.fill('#nameEdit', name)
    page.click('.profile button[type=submit]')
    page.wait_for_selector('.readybtn')


def edit_profile(room, host, phones, shot):
    """Change the nickname in the lobby, a taken one is refused, then back."""
    page = phones[2]
    page.click('.edit')
    page.wait_for_selector('#nameEdit')
    shot(page, 'phone-edit-profile')
    page.fill('#nameEdit', NAMES[0].upper())
    page.click('.profile button[type=submit]')
    page.wait_for_selector('.profile .err')
    page.click('.profile .leave')
    rename(page, 'Zoey')
    host.wait_for_selector('.slot b:has-text("Zoey")')
    assert any(p.name == 'Zoey' for p in room.players.values())
    rename(page, NAMES[2])
    host.wait_for_selector('.slot b:has-text("%s")' % NAMES[2])


def marathon_picker(host, shot):
    """Random 3 picks three games with order badges; All games brings every game back."""
    host.click('.mrandom')
    until(lambda: host.locator('.gamecard .order').count() == 3)
    shot(host, 'host-lobby-marathon-random')
    host.click('.mall')
    until(lambda: host.locator('.gamecard .order').count() == host.locator('.gamecard').count())


def latecomer(room, browser, base, shot, lang):
    """A phone joining during a marathon sees the game and rules, and may join from the next game."""
    page = browser.new_context(**PHONE).new_page()
    page.goto(base + '?room=' + room.code)
    page.wait_for_selector('canvas.pad')
    page.fill('input.namein', 'Max')
    page.click('button[type=submit]')
    page.wait_for_selector('.watch, section.lobby')
    page.wait_for_selector('.howto')
    join = page.locator('.btn.primary.big')
    join.click()
    page.wait_for_selector('p.ok')
    time.sleep(.3)
    shot(page, 'phone-latecomer')
    page.click('text=' + ('Just watch' if lang == 'en' else 'Tylko oglądam'))
    page.wait_for_selector('.btn.primary.big')
    pid = next(p.id for p in room.players.values() if p.name == 'Max')
    page.close()
    deadline = time.time() + 5
    while room.players[pid].connected and time.time() < deadline:
        time.sleep(.05)
    with room.lock:
        room.remove(pid, 'left')
        room.push()


def end_game(room, host):
    """End game in the top bar stops a running game after a confirmation."""
    start_game(room, host, 'Reflex Rush')
    host.wait_for_selector('#endBtn:not([hidden])')
    host.once('dialog', lambda d: d.accept())
    host.click('#endBtn')
    host.wait_for_selector('.lobby')
    assert room.phase == 'lobby' and room.game is None


def big_text(room, host, shot):
    """115 % text for a TV: game screens grow, the lobby keeps its layout."""
    scale = lambda: host.evaluate('() => document.body.style.getPropertyValue("--scale")')
    host.click('#setBtn')
    host.click('#setScale button:has-text("115%")')
    host.click('#closeSet')
    until(lambda: scale() == '1')
    start_game(room, host, 'Ballpark')
    until(lambda: scale() == '1.15')
    time.sleep(.5)
    shot(host, 'host-ballpark-115')
    host.once('dialog', lambda d: d.accept())
    host.click('#endBtn')
    host.wait_for_selector('.lobby')
    host.click('#setBtn')
    host.click('#setScale button:has-text("100%")')
    host.click('#closeSet')


def big_lobby(room, host, phones, shot):
    """13 more players (in-process connections) for a 16-player lobby and round table."""
    from tests.helpers import FakeConn, send
    host.click('#setBtn')
    host.click('#setMax button:has-text("16")')
    host.click('#closeSet')
    bots = []
    for i in range(13):
        conn = FakeConn()
        send(room, conn, t='join', room=room.code, name='Bot %d' % (i + 1))
        send(room, conn, t='ready', value=True)
        bots.append(conn)
    deadline = time.time() + 10
    while host.locator('.slot:not(.empty)').count() != 16 and time.time() < deadline:
        time.sleep(.1)
    assert host.locator('.slot:not(.empty)').count() == 16
    for panel in host.locator('.lobby .panel').all():       # nothing cut off with 16 players
        size = panel.evaluate('el => [el.scrollHeight, el.clientHeight]')
        assert size[0] <= size[1] + 1, size
    time.sleep(.3)
    shot(host, 'host-lobby-16')
    host.set_viewport_size({'width': 1280, 'height': 720})     # a small TV or laptop
    time.sleep(.3)
    shot(host, 'host-lobby-16-720')
    for panel in host.locator('.lobby .panel:not(.join)').all():
        size = panel.evaluate('el => [el.scrollHeight, el.clientHeight]')
        assert size[0] <= size[1] + 1, size
    host.set_viewport_size({'width': 1600, 'height': 900})
    host.click('.gamecard:has-text("Ballpark")')
    host.click('.start')
    host.wait_for_selector('#stage .game')
    deadline = time.time() + 90
    while time.time() < deadline:
        with room.lock:
            step = room.game.step
            answer = room.game.q['a']
        if step == 'answer':
            for i, page in enumerate(phones):
                field = page.locator('#bpInput')
                if field.count():
                    field.fill(str(answer + i))
                    tap(page.locator('.askform button'))
            for k, conn in enumerate(bots):
                send(room, conn, t='input', value=answer * (2 + k))
        if step == 'reveal':
            break
        time.sleep(.2)
    host.wait_for_selector('.rank2')
    time.sleep(.4)
    shot(host, 'host-ballpark-16')
    send(room, bots[0], t='leave')
    with room.lock:
        room.to_lobby()
        for conn in bots[1:]:
            pid = room.conns.get(conn)
            if pid:
                room.remove(pid, 'kicked')
        room.settings.update({'max_players': 8})
        room.push()
    host.wait_for_selector('.lobby')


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
        edit_profile(room, host, phones, shot)
        for page in phones[:2]:
            page.click('.readybtn')
        host.wait_for_function('document.querySelectorAll(".slot.ready").length === 2')
        assert host.locator('.start').is_enabled()
        phones[2].click('.readybtn')
        host.wait_for_function('document.querySelectorAll(".slot.ready").length === 3')
        time.sleep(.3)
        shot(host, 'host-lobby')
        host.click('.start')

        play_reflex(room, host, phones, shot)
        assert room.phase == 'results', 'game did not finish: %s' % room.phase
        host.wait_for_selector('.podium')
        time.sleep(.6)
        shot(host, 'host-results')
        phones[0].wait_for_selector('.place')
        shot(phones[0], 'phone-results')
        scores = [row['score'] for row in room.final]
        assert scores == sorted(scores, reverse=True) and scores[0] > 0, scores
        assert all(p.avatar for p in room.players.values()), 'avatars missing'
        assert host.locator('.award').count() >= 1, 'no awards'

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
        for fn in (play_retrollion, play_oddone, play_auction, play_zoom, play_brush, play_beat, play_racer, play_pindrop):
            fn(room, host, phones, shot)
            play_again(room, host, phones, lang)
        play_marathon(room, host, phones, shot, lang, late=lambda: latecomer(room, browser, base, shot, lang))
        end_game(room, host)
        big_text(room, host, shot)
        if lang == 'en':
            big_lobby(room, host, phones, shot)
        assert not errors, errors
        browser.close()
    room.close()
    server.stop()
    print('browser test OK (%s) · shots in %s' % (lang, SHOTS))


if __name__ == '__main__':
    for code in (sys.argv[1:] or ['en', 'pl']):
        main(code)
