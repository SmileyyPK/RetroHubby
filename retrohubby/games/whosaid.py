"""Who Said It?: everyone answers a question about themselves, then the others guess
who wrote each answer.

write   one prompt for everybody, each phone types an answer
guess   answers appear one by one on the big screen; the others vote for the author
reveal  the author: +CORRECT for a right guess, +FOOLED to the author for every wrong one
"""
from __future__ import annotations

from .base import Game

WRITE_TIME = 60.0
GUESS_TIME = 20.0
REVEAL = 5.0
CORRECT = 500
FOOLED = 250
TEXT_MAX = 80
PROMPTS = {3: 2, 5: 3, 8: 4}
MAX_ITEMS = 8                  # a big group plays 8 answers a prompt, the least shown authors first    # every prompt plays one answer per player, so fewer prompts


def clean_text(value) -> str:
    if not isinstance(value, str):
        return ''
    text = ' '.join(''.join(ch if ch.isprintable() else ' ' for ch in value).split())
    return text[:TEXT_MAX]


class WhoSaidIt(Game):
    id = 'whosaid'
    title = 'Who Said It?'
    min_players = 3
    content = 'whosaid'
    awards = (('detective', 'correct', 'high'), ('mystery', 'fooled', 'high'))

    @classmethod
    def rounds_for(cls, setting: int) -> int:
        return PROMPTS.get(setting, 3)

    def begin(self):
        self.prompts = self.room.deck(self.content).draw(self.rounds)
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.prompts):
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.prompt = self.prompts[self.round]
        self.step = 'write'
        self.answers = {}
        self.queue = []
        self.item = -1
        self.until(WRITE_TIME)
        self.later(WRITE_TIME, self.to_guess)

    def to_guess(self):
        self.new_step()
        self.queue = [pid for pid in self.players if pid in self.answers]
        self.rng.shuffle(self.queue)
        if len(self.queue) > MAX_ITEMS:
            shown = getattr(self, 'shown', {})
            self.queue = sorted(self.queue, key=lambda pid: shown.get(pid, 0))[:MAX_ITEMS]
            self.rng.shuffle(self.queue)
        self.shown = getattr(self, 'shown', {})
        for pid in self.queue:
            self.shown[pid] = self.shown.get(pid, 0) + 1
        if len(self.queue) < 2:        # with one answer there is nothing to guess
            return self.next_round()
        self.item = -1
        self.next_item()

    def next_item(self):
        self.new_step()
        self.item += 1
        if self.item >= len(self.queue):
            return self.next_round()
        self.author = self.queue[self.item]
        self.votes = {}
        self.gained = {}
        self.step = 'guess'
        self.until(GUESS_TIME)
        self.later(GUESS_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        for voter, choice in self.votes.items():
            if choice == self.author:
                self.gained[voter] = self.gained.get(voter, 0) + CORRECT
                self.note('correct', voter)
            else:
                self.gained[self.author] = self.gained.get(self.author, 0) + FOOLED
                self.note('fooled', self.author)
        for pid, pts in self.gained.items():
            self.score[pid] += pts
        self.until(REVEAL)
        self.later(REVEAL, self.next_item)

    def voters(self) -> list:
        return [pid for pid in self.active() if pid != self.author]

    def check_done(self):
        if self.step == 'write' and all(pid in self.answers for pid in self.active()):
            self.to_guess()
        elif self.step == 'guess' and all(pid in self.votes for pid in self.voters()):
            self.reveal()

    def input(self, pid, msg: dict):
        if pid not in self.players:
            return
        if self.step == 'write' and pid not in self.answers:
            text = clean_text(msg.get('text'))
            if not text:
                return
            self.answers[pid] = text
        elif self.step == 'guess' and pid != self.author and pid not in self.votes:
            choice = msg.get('choice')
            if choice not in self.players or choice == pid:
                return
            self.votes[pid] = choice
        else:
            return
        self.check_done()

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        view = {'step': self.step, 'round': self.round + 1, 'rounds': len(self.prompts),
                'ends_in': self.ends_in(), 'prompt': self.prompt}
        if self.step in ('guess', 'reveal'):
            view.update(item=self.item + 1, items=len(self.queue), answer=self.answers[self.author])
        if self.step == 'reveal':
            view['author'] = self.author
        return view

    def host_view(self) -> dict:
        view = self.common()
        view['players'] = self.players
        view['scores'] = {str(k): v for k, v in self.score.items()}
        if self.step == 'write':
            view['answered'] = list(self.answers)
        else:
            view['answered'] = list(self.votes)
        if self.step == 'reveal':
            view['votes'] = {str(k): v for k, v in self.votes.items()}
            view['gained'] = {str(k): v for k, v in self.gained.items()}
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        view['mine'] = self.answers.get(pid)
        if self.step in ('guess', 'reveal'):
            view['is_author'] = pid == self.author
            view['vote'] = self.votes.get(pid)
            view['choices'] = [{'id': p, 'name': self.room.players[p].name, 'color': self.room.players[p].color}
                               for p in self.players if p != pid and p in self.room.players]
        if self.step == 'reveal':
            view['gained'] = self.gained.get(pid, 0)
            view['fooled'] = sum(1 for v in self.votes.values() if v != self.author) if pid == self.author else 0
            view['total'] = self.score.get(pid, 0)
        return view
