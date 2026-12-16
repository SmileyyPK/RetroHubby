"""Odd One Out: everyone answers the same question, except one player who got a slightly
different one. The answers go up on the big screen with the real question; then everyone votes
for the player whose answer does not fit.

answer  everyone answers their own question on the phone (40 s)
vote    the answers and the majority question are on the big screen; vote for the odd one (30 s)
reveal  the odd one and their question; points (7 s)

Points: +500 for voting for the odd one; the odd one gets +200 for every player who did not,
and +500 more if they were not the most voted player.
"""
from __future__ import annotations

from .base import Game
from .whosaid import clean_text

ANSWER_TIME = 40.0
VOTE_TIME = 30.0
REVEAL = 7.0
FOUND = 500
HIDDEN = 200
ESCAPED = 500


class OddOneOut(Game):
    id = 'oddone'
    title = 'Odd One Out'
    min_players = 3
    content = 'oddone'
    awards = (('sherlock', 'found', 'high'), ('chameleon', 'escaped', 'high'))

    def begin(self):
        self.pairs = self.room.deck(self.content).draw(self.rounds)
        self.was_odd = {}
        self.round = -1
        self.next_round()

    def next_round(self):
        self.new_step()
        self.round += 1
        if self.round >= len(self.pairs):
            self.stopped = True
            self.room.finish(self.standings())
            return
        self.pair = self.pairs[self.round]
        here = self.active() or self.players
        fewest = min(self.was_odd.get(pid, 0) for pid in here)
        self.odd = self.rng.choice([pid for pid in here if self.was_odd.get(pid, 0) == fewest])
        self.was_odd[self.odd] = self.was_odd.get(self.odd, 0) + 1
        self.answers, self.votes, self.gained = {}, {}, {}
        self.step = 'answer'
        self.until(ANSWER_TIME)
        self.later(ANSWER_TIME, self.to_vote)

    def to_vote(self):
        self.new_step()
        if len(self.answers) < 3 or self.odd not in self.answers:
            return self.next_round()           # nothing to find without the odd one's answer
        self.step = 'vote'
        self.until(VOTE_TIME)
        self.later(VOTE_TIME, self.reveal)

    def reveal(self):
        self.new_step()
        self.step = 'reveal'
        counts = {}
        for choice in self.votes.values():
            counts[choice] = counts.get(choice, 0) + 1
        for voter, choice in self.votes.items():
            if choice == self.odd:
                self.gained[voter] = FOUND
                self.note('found', voter)
        fooled = sum(1 for pid in self.voters() if self.votes.get(pid) != self.odd)
        bonus = HIDDEN * fooled
        top = max(counts.values(), default=0)
        if counts.get(self.odd, 0) < top:
            bonus += ESCAPED
            self.note('escaped', self.odd)
        if bonus:
            self.gained[self.odd] = bonus
        self.counts = counts
        for pid, pts in self.gained.items():
            self.score[pid] += pts
        self.until(REVEAL)
        self.later(REVEAL, self.next_round)

    def voters(self) -> list:
        return [pid for pid in self.active() if pid in self.answers and pid != self.odd]

    def check_done(self):
        if self.step == 'answer' and all(pid in self.answers for pid in self.active()):
            self.to_vote()
        elif self.step == 'vote' and all(pid in self.votes for pid in self.voters()):
            self.reveal()

    def input(self, pid, msg: dict):
        if pid not in self.players:
            return
        if self.step == 'answer' and pid not in self.answers:
            text = clean_text(msg.get('text'))
            if not text:
                return
            self.answers[pid] = text[:60]
        elif self.step == 'vote' and pid in self.answers and pid != self.odd and pid not in self.votes:
            choice = msg.get('choice')
            if choice not in self.answers or choice == pid:
                return
            self.votes[pid] = choice
        else:
            return
        self.check_done()

    def player_left(self, pid):
        self.check_done()

    # --- views --------------------------------------------------------------
    def common(self) -> dict:
        view = {'step': self.step, 'round': self.round + 1, 'rounds': len(self.pairs), 'ends_in': self.ends_in()}
        if self.step in ('vote', 'reveal'):
            view['question'] = self.pair['q']
            view['answers'] = [{'id': pid, 'text': self.answers[pid]} for pid in self.players if pid in self.answers]
        if self.step == 'reveal':
            view.update(odd=self.odd, odd_question=self.pair['odd'])
        return view

    def host_view(self) -> dict:
        view = self.common()
        view.update(players=self.players, scores={str(k): v for k, v in self.score.items()},
                    answered=list(self.answers if self.step == 'answer' else self.votes))
        if self.step == 'reveal':
            view['votes'] = {str(k): v for k, v in self.votes.items()}
            view['gained'] = {str(k): v for k, v in self.gained.items()}
        return view

    def phone_view(self, pid) -> dict:
        view = self.common()
        if self.step == 'answer':
            # Nobody is told whether their question is the odd one.
            view['question'] = self.pair['odd'] if pid == self.odd else self.pair['q']
            view['mine'] = self.answers.get(pid)
        elif self.step == 'vote':
            view['can_vote'] = pid in self.answers and pid != self.odd
            view['vote'] = self.votes.get(pid)
            view['is_odd'] = pid == self.odd
            view['names'] = {str(p): self.room.players[p].name for p in self.answers if p in self.room.players}
        else:
            view.update(is_odd=pid == self.odd, gained=self.gained.get(pid, 0), total=self.score.get(pid, 0),
                        vote=self.votes.get(pid),
                        names={str(p): self.room.players[p].name for p in self.answers if p in self.room.players})
        return view
