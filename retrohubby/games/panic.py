"""PanicRoom: a co-op escape against the clock.

The big screen shows the lock panel of a room: a warning light, a 3-digit code and a row of
buttons, each with a colour and a number. The rules that say which button opens the door are
split across the phones, so nobody can solve it alone. Rules are read from 1 upward; the first
rule whose condition is true and whose button exists wins. Any phone may press a button.

Everyone shares the result: every opened room gives each player the same points.
"""
from __future__ import annotations

from .base import Game

INTRO = 4.0
ROOM_TIME = 75.0
STRIKE_PENALTY = 15.0
MAX_STRIKES = 3
COOLDOWN = 2.0          # a player who pressed wrong waits a moment
REVEAL = 6.0
BASE_POINTS = 400
PER_SECOND = 5
LETTERS = 'ABCDEF'

COLORS = ('red', 'blue', 'yellow', 'green', 'white')
LIGHTS = ('red', 'blue', 'yellow', 'green')
# English, Polish feminine (the light), masculine (a button), plural (buttons)
NAMES = {
    'red': ('red', 'czerwona', 'czerwony', 'czerwone'),
    'blue': ('blue', 'niebieska', 'niebieski', 'niebieskie'),
    'yellow': ('yellow', 'żółta', 'żółty', 'żółte'),
    'green': ('green', 'zielona', 'zielony', 'zielone'),
    'white': ('white', 'biała', 'biały', 'białe'),
}


def make_panel(rng) -> dict:
    n = rng.randint(4, 6)
    return {'light': rng.choice(LIGHTS), 'code': rng.randint(100, 999),
            'buttons': [{'color': rng.choice(COLORS), 'number': rng.randint(1, 9)} for _ in range(n)]}


# --- conditions ------------------------------------------------------------------
def holds(cond, panel) -> bool:
    kind, arg = cond[0], cond[1:]
    code = str(panel['code'])
    if kind == 'light':
        return panel['light'] == arg[0]
    if kind == 'even':
        return panel['code'] % 2 == 0
    if kind == 'odd':
        return panel['code'] % 2 == 1
    if kind == 'has':
        return str(arg[0]) in code
    if kind == 'count':
        return sum(b['color'] == arg[0] for b in panel['buttons']) >= arg[1]
    return kind == 'always'


def target(tgt, panel):
    """Index of the button the rule points at, or None if it does not exist."""
    kind, arg = tgt[0], tgt[1:]
    buttons = panel['buttons']
    if kind == 'first':
        return next((i for i, b in enumerate(buttons) if b['color'] == arg[0]), None)
    if kind == 'last':
        return next((i for i in range(len(buttons) - 1, -1, -1) if buttons[i]['color'] == arg[0]), None)
    if kind == 'position':
        return arg[0] - 1 if arg[0] <= len(buttons) else None
    if kind == 'number':
        return next((i for i, b in enumerate(buttons) if b['number'] == arg[0]), None)
    if kind in ('highest', 'lowest'):
        values = [b['number'] for b in buttons]
        return values.index(max(values) if kind == 'highest' else min(values))
    if kind == 'digit':
        d = panel['code'] % 10
        return d - 1 if 1 <= d <= len(buttons) else None
    return None


def solve(rules, panel):
    """(button index, rule number) of the first rule that applies."""
    for n, (cond, tgt) in enumerate(rules, 1):
        if holds(cond, panel):
            i = target(tgt, panel)
            if i is not None:
                return i, n
    return None, None


# --- text --------------------------------------------------------------------------
def cond_text(cond) -> dict:
    kind = cond[0]
    if kind == 'light':
        en, f, _, _ = NAMES[cond[1]]
        return {'en': 'If the light is %s,' % en, 'pl': 'Jeśli lampka jest %s,' % f}
    if kind == 'even':
        return {'en': 'If the code is even,', 'pl': 'Jeśli kod jest parzysty,'}
    if kind == 'odd':
        return {'en': 'If the code is odd,', 'pl': 'Jeśli kod jest nieparzysty,'}
    if kind == 'has':
        return {'en': 'If the code contains a %d,' % cond[1], 'pl': 'Jeśli w kodzie jest cyfra %d,' % cond[1]}
    if kind == 'count':
        en, _, _, plural = NAMES[cond[1]]
        return {'en': 'If there are at least %d %s buttons,' % (cond[2], en),
                'pl': 'Jeśli są co najmniej %d %s przyciski,' % (cond[2], plural)}
    return {'en': 'Otherwise,', 'pl': 'W każdym innym przypadku'}


def target_text(tgt) -> dict:
    kind = tgt[0]
    if kind in ('first', 'last'):
        en, _, m, _ = NAMES[tgt[1]]
        side = ('leftmost', 'pierwszy od lewej') if kind == 'first' else ('rightmost', 'pierwszy od prawej')
        return {'en': 'press the %s %s button.' % (side[0], en), 'pl': 'naciśnij %s %s przycisk.' % (side[1], m)}
    if kind == 'position':
        return {'en': 'press button %s.' % LETTERS[tgt[1] - 1], 'pl': 'naciśnij przycisk %s.' % LETTERS[tgt[1] - 1]}
    if kind == 'number':
        return {'en': 'press the button showing %d.' % tgt[1], 'pl': 'naciśnij przycisk z liczbą %d.' % tgt[1]}
    if kind == 'highest':
        return {'en': 'press the button with the highest number.', 'pl': 'naciśnij przycisk z największą liczbą.'}
    if kind == 'lowest':
        return {'en': 'press the button with the lowest number.', 'pl': 'naciśnij przycisk z najmniejszą liczbą.'}
    return {'en': 'press the button at the position of the code\'s last digit (A = 1).',
            'pl': 'naciśnij przycisk na pozycji ostatniej cyfry kodu (A = 1).'}


def rule_text(rule) -> dict:
    c, t = cond_text(rule[0]), target_text(rule[1])
    return {lang: c[lang] + ' ' + t[lang] for lang in ('en', 'pl')}


def make_rules(rng, count: int) -> list:
    rules = []
    for _ in range(count):
        cond = rng.choice([
            ('light', rng.choice(LIGHTS)), ('even',), ('odd',), ('has', rng.randint(0, 9)),
            ('count', rng.choice(COLORS), 2)])
        tgt = rng.choice([
            ('first', rng.choice(COLORS)), ('last', rng.choice(COLORS)), ('position', rng.randint(1, 4)),
            ('number', rng.randint(1, 9)), ('highest',), ('lowest',), ('digit',)])
        rules.append((cond, tgt))
    rules.append((('always',), rng.choice([('highest',), ('lowest',), ('position', 1)])))
    return rules


def make_room_puzzle(rng, count: int):
    """A panel and rules where the deciding rule is not just the fallback, when possible."""
    best = None
    for _ in range(60):
        panel, rules = make_panel(rng), make_rules(rng, count)
        answer, n = solve(rules, panel)
        if answer is None:
            continue
        best = (panel, rules, answer, n)
        if 2 <= n < len(rules):
            break
    return best


class PanicRoom(Game):
    id = 'panic'
    title = 'PanicRoom'
    awards = (('keyholder', 'opened', 'high'),)

    def begin(self):
        self.round = -1
        self.solved = 0
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= self.rounds:
            self.stopped = True
            self.room.finish(self.standings())
            return
        count = min(8, max(5, len(self.players))) - 1
        self.panel, self.rules, self.answer, self.rule_no = make_room_puzzle(self.rng, count)
        order = list(self.players)
        self.rng.shuffle(order)
        self.owner = {n: order[(n - 1) % len(order)] for n in range(1, len(self.rules) + 1)}
        self.strikes = 0
        self.wrong = []           # pressed wrong buttons, shown on the panel
        self.cool = {}            # pid -> time until they may press again
        self.result = None
        self.step = 'intro'
        self.until(INTRO)
        self.later(INTRO, self.play)

    def play(self):
        self.new_step()
        self.step = 'play'
        self.deadline = self.room.clock.now() + ROOM_TIME
        self.schedule_timeout()

    def schedule_timeout(self):
        self.new_step()
        self.later(max(0.0, self.deadline - self.room.clock.now()), lambda: self.finish_room(False))

    def finish_room(self, opened: bool):
        self.new_step()
        self.step = 'reveal'
        self.result = 'open' if opened else 'locked'
        if opened:
            self.solved += 1
            gain = BASE_POINTS + PER_SECOND * int(self.ends_in())
            self.gain = gain
            for pid in self.players:
                self.score[pid] += gain
        else:
            self.gain = 0
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def input(self, pid, msg: dict):
        if pid not in self.players or self.step != 'play':
            return
        press = msg.get('press')
        if not isinstance(press, int) or isinstance(press, bool) or not 0 <= press < len(self.panel['buttons']):
            return
        now = self.room.clock.now()
        if self.cool.get(pid, 0) > now:
            return
        if press == self.answer:
            self.note('opened', pid)
            self.finish_room(True)
            return
        self.strikes += 1
        if press not in self.wrong:
            self.wrong.append(press)
        self.cool[pid] = now + COOLDOWN
        self.deadline -= STRIKE_PENALTY
        if self.strikes >= MAX_STRIKES or self.deadline <= now:
            self.finish_room(False)
        else:
            self.schedule_timeout()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        return {'step': self.step, 'round': self.round + 1, 'rounds': self.rounds,
                'ends_in': self.ends_in(), 'strikes': self.strikes, 'max_strikes': MAX_STRIKES,
                'buttons': len(self.panel['buttons']), 'result': self.result, 'solved': self.solved,
                'room_time': ROOM_TIME}

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=[], panel=self.panel, wrong=self.wrong, rules=len(self.rules))
        if self.step == 'reveal':
            view.update(answer=self.answer, rule_no=self.rule_no, gain=self.gain)
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['rules'] = [{'n': n, 'text': rule_text(self.rules[n - 1])}
                         for n in sorted(self.owner) if self.owner[n] == pid]
        view['total_rules'] = len(self.rules)
        view['wrong'] = self.wrong
        view['cool'] = round(max(0.0, self.cool.get(pid, 0) - self.room.clock.now()), 2)
        if self.step == 'reveal':
            view.update(answer=self.answer, rule_no=self.rule_no, gain=self.gain,
                        total=self.score.get(pid, 0))
        return view
