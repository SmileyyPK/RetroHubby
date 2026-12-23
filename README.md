<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="RetroHubby icon">
</p>

<h1 align="center">🕹️ RetroHubby</h1>

<p align="center">
  <b>Party games on the big screen, with phones as the controllers.</b><br>
  One person starts RetroHubby on a computer or TV. Everyone else scans a QR code and plays from their phone's browser, with no app to install.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/RetroHubby/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/RetroHubby?label=release&color=ff2a3d" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/macOS-12%2B-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/phones-Android%20%7C%20iOS-333" alt="Android and iOS phones">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/dependencies-none-2ea043" alt="No runtime dependencies">
  <img src="https://img.shields.io/badge/internet-not%20needed-2ea043" alt="Works offline on local Wi-Fi">
  <img src="https://img.shields.io/badge/language-EN%20%7C%20PL-555" alt="English and Polish">
  <a href="https://github.com/SmileyyPK/RetroHubby/actions/workflows/tests.yml"><img src="https://github.com/SmileyyPK/RetroHubby/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://smileyypk.github.io/"><b>smileyypk.github.io</b></a> · all my apps in one place
</p>

<p align="center">
  <img src="assets/screenshots/host-lobby.jpg" width="860" alt="Lobby on the big screen with QR code and players">
</p>

---

## At a glance

| Where | What you do |
|---|---|
| **Computer / TV** | Start RetroHubby. The lobby shows a big QR code, the room code and who has joined. |
| **Phone** | Scan the QR code, type a nickname, doodle an avatar, tap **I'm ready**. |
| **Computer** | Pick a game and press **Start game** once enough players are ready (2–3 minimum, up to 16). |
| **Big screen** | Shows the whole game: challenges, countdowns, round results, podium and tonight's totals. |
| **Phone** | Shows only your private stuff: the tap zone, your result, your place, **Play again**. |

Phones and the computer must be on the same Wi-Fi. Nothing goes to the internet. The interface is
in English by default; Polish is one click away in Settings, and every phone follows that choice.

## Table of contents

- [Features](#-features)
- [Games](#-games)
- [Download](#-download)
- [First launch](#first-launch)
- [How to use](#how-to-use)
- [Settings](#settings)
- [Privacy and security](#privacy-and-security)
- [Troubleshooting](#troubleshooting)
- [Build from source](#build-from-source)
- [Architecture](#architecture)
- [Releasing a new version](#releasing-a-new-version)
- [Uninstall](#uninstall)
- [License](#license)

## ✨ Features

| | Feature | What it means |
|---|---|---|
| 📱 | **Join by QR** | The camera opens the game page straight away. No app, no account. The address and the 4-letter room code also work by hand. |
| 🎨 | **Doodled avatars** | Each player draws an avatar on the phone; it appears in the lobby, during the game and on the podium. |
| 🔁 | **Rejoin without losing anything** | Lock the phone, refresh, lose Wi-Fi for a moment: the phone comes back as the same player with the same score. A new browser can take over its offline player by typing the same nickname. |
| ✏️ | **Change your name or doodle** | **Change name or avatar** in the phone's lobby, without leaving the room. |
| ⏱️ | **Fair timing** | Reaction times are measured on the phone itself, from the moment it shows the signal to the tap, so a slower Wi-Fi link costs no points. |
| 🏁 | **Marathon** | Several games in a row with one shared score and the podium only at the very end. Pick the games and their order, or **Random 3**. Latecomers can join from the next game. |
| 🏅 | **Awards** | Titles after every game and marathon: Fastest fingers, Bullseye, Detective, Chameleon, Deepest dive… on the big screen and on the winner's phone. |
| 🆕 | **New questions every evening** | Played questions are remembered between evenings; a deck starts over only when all of it has been played. |
| ⏹️ | **End game** | Stop a game or a whole marathon from the top bar and go back to the lobby. |
| 👥 | **Up to 16 players** | Lobby size 8, 10, 12, 14 or 16 in Settings; the screens switch to a compact layout for big groups. |
| 🏆 | **Round results, podium, tonight** | Points after every round, a podium after every game and a running total for the whole evening. |
| 🔊 | **Retro sound** | Short 8-bit beeps on the big screen, with a volume setting. |
| 📺 | **Made for a TV** | Bigger text (115 %) on game screens for a TV across the room, and animations can be turned off. |
| ⬆️ | **Updates** | The host screen tells you about a new version and installs it with one click. |
| 🌍 | **English and Polish** | Interface, rules and messages in both languages. Game names stay in English. |
| 🖥️ | **Windows and macOS** | Same app, same look on both. Phones: Android (Chrome and others) and iPhone (Safari). |

## 🎮 Games

| Game | Type | Players | How it works |
|---|---|---|---|
| **Reflex Rush** | skill | 2–16 | Lightning challenges, one per round, shuffled so you never get the same one twice in a row. |
| **Ballpark** | trivia | 2–16 | A number question nobody knows exactly ("How tall is Mount Everest?"). Everyone types a guess, then bets on the guess they think is closest. |
| **Who Said It?** | social | 3–16 | Everyone answers a question about themselves. The answers appear one by one and the others vote on who wrote each. |
| **PanicRoom** | co-op | 2–16 | Escape a locked room together. The big screen shows the lock panel; the rules that say which button opens it are split across the phones. |
| **Sketch Relay** | drawing | 3–16 | Draw a secret word, guess the drawing you are passed, draw that guess… then watch every chain replayed on the big screen. |
| **Odd One Out** | deduction | 3–16 | Everyone answers the same question, except one player who got a slightly different one. Find who does not fit. |
| **Junk Auction** | bluff | 2–16 | Live bidding on absurd items. Only the appraiser knows the real value, and earns a fee when someone overpays. |
| **Retrollion** | words | 2–16 | Name a right answer in a category that nobody else would think of. The rarer it is, the deeper you dive. |
| **One Brush** | co-op | 2–16 | One brush on the big screen, and every phone steers only one direction. Follow the dotted shape together. |
| **Beat Squad** | rhythm | 2–16 | The group is a drum machine: every phone is one drum. Tap in time and stay in sync with the others. |
| **Tilt Racer** | skill | 2–16 | A race on the big screen; the phone is the steering wheel. |
| **Pin Drop** | trivia | 2–16 | Find a famous place on an offline world map on your phone and drop a pin. The closer, the better. |
| **Zoom Out** | photos | 3–16 | One player photographs something nearby; the big screen zooms out from a tiny close-up while everyone guesses. |

### Reflex Rush

| Challenge | Rule | Best result |
|---|---|---|
| **Reaction** | Tap the moment your phone shows **GO!** Tapping before that is a false start. | Fastest tap |
| **Decoys** | Same, but fake **NO!** signals come first. Tapping a fake is a fault. | Fastest tap |
| **Seven** | A clock starts on the big screen and disappears after 3 seconds. Tap when you think exactly 7.00 s have passed. | Closest to 7.00 s |
| **Mash** | Tap as many times as you can in 5 seconds. Live bars on the big screen. | Most taps |

Points per round: 1000, 800, 650, 500, 400, 300, 200, 100 by place; ties share the better place;
a fault or no answer gets 0.

### Ballpark

| Step | On the phone | Points |
|---|---|---|
| Guess | Type a number (35 s). Both `1 234,5` and `1,234.5` work. | By place, closest first |
| Bet | Pick the guess you think is closest (15 s). | +300 if you picked the closest one |
| Reveal | The real answer, your guess and your points. | |

36 questions in English and Polish, drawn without repeats for the whole evening. The answers stay on
the computer until the reveal; phones never receive them early.

### Who Said It?

| Step | On the phone | Points |
|---|---|---|
| Write | Answer the prompt in up to 80 characters (60 s). | |
| Guess | Each answer appears on the big screen; vote for its author (20 s). You cannot vote on your own. | +500 for a right guess |
| Reveal | Who wrote it and who guessed right. | +250 to the author for every player fooled |

Every prompt plays one answer per player, so the game uses 2, 3 or 4 prompts for the 3, 5 or 8 rounds
setting. 30 prompts in English and Polish.

### PanicRoom

The lock panel has a warning light, a 3-digit code and 4–6 buttons, each with a colour and a number
(A, B, C… from the left). Each phone shows some of the numbered rules, for example *"If the code is
even, press the button with the highest number."* Read your rules out loud: the lowest-numbered rule
whose condition is true (and whose button exists) says which button opens the door. Anyone can press.

| | |
|---|---|
| Time per room | 75 s |
| Wrong button | a strike, −15 s, and that phone waits 2 s; 3 strikes lock the room |
| Door opened | 400 + 5 per second left, the same for everyone |
| Rooms | one per round; panels and rules are random every time |

### Sketch Relay

Every player starts a chain with a secret word. The phones pass the chains along: draw what you are
given (60 s), then guess the drawing you get (25 s), draw that guess, and so on. All chains move at
the same time and never come back to their starter. Then the big screen replays every chain.

| | Points |
|---|---|
| A guess that matches the chain's word (case, accents and "a/the" do not matter) | +300 to the guesser and to the player who drew it |
| A chain that ends on the right word | +200 to everyone in it |

Chains have 2 steps with 3 players, 4 with 4–5 players and 6 with 6 or more. One relay for the 3 or 5 rounds
setting, two for 8. 40 words in English and Polish.

### Odd One Out

| Step | On the phone | Points |
|---|---|---|
| Answer | Answer your question (40 s). Nobody is told whether theirs is the odd one. | |
| Vote | The big screen shows every answer and the question most of you got. Talk, then vote (30 s). | +500 for finding the odd one |
| Reveal | The odd one and their question. | Odd one: +200 per player fooled, +500 if not the most voted |

Everyone gets to be the odd one before anyone is twice. 30 question pairs in English and Polish.

### Junk Auction

Every player starts with 1000 coins. Each round one absurd item goes under the hammer with a wide
price range on the big screen. One player, the appraiser (a different one each round), sees the real
value on their phone. Bid live with +10, +50 or +100; every raise keeps the auction open for at least
5 more seconds (15 s minimum). The winner pays their bid and gets the item's value. When someone
else buys, the appraiser earns 20 % of the price, so bluffing the price up pays. Final score: coins
left + value of everything won. 30 items in English and Polish.

### Zoom Out

| Step | What happens | Points |
|---|---|---|
| Shoot | The photographer (everyone in turn) takes a photo with the phone camera and types what it is (60 s). | |
| Zoom | The big screen starts 9× zoomed in and zooms out over 30 s. Guess as often as you like. | Right guess: up to 900, more the sooner |
| Reveal | The whole photo, its name and who got it. | Photographer: +150 per player who got it |

Guesses ignore case, accents and "a/the". The photo is shrunk to about 640 px on the phone, sent only
to the big screen and kept only in memory.

### Retrollion

7 categories ("Name a sea animal", "Name a chemical element"…), 25 seconds each. Type any right
answer on your phone; it is checked against a built-in list in English and Polish (case, accents,
"a/the" and a plural "s" do not matter). An answer that is not on the list is refused and you can
try another until time runs out. Every listed answer has a rarity:

| Rarity | Points | Depth |
|---|---|---|
| Plankton (the most obvious) | 0 | 0 m |
| Common | 10 | 100 m |
| Uncommon | 30 | 300 m |
| Rare | 60 | 600 m |
| Legendary | 85 | 850 m |
| One in a Retrollion | 100 | 1000 m |

1 point is 10 metres, so a perfect dive reaches 7000 m; your depth is your score. Party twist: when
two or more players give the same answer, it drops one rarity. The big screen shows a pixel ocean
with every diver at their depth, and after each category a few of the rarest answers nobody found.
21 categories and 837 answers, all offline: no AI or internet is used to check answers.

### One Brush

The big screen shows a dotted shape and a single brush. Hold the button on your phone to push the brush
in your direction; two directions at once make a diagonal. Directions change hands every round.

| | |
|---|---|
| 2–3 players | the four directions are shared out, so some phones get two |
| 5 and more | one phone switches the colour: the line has two, and the wrong one paints nothing |
| 6 and more | several phones share a direction; it is strongest when all of them press |
| Time per shape | 50 s |
| Points | 10 per percent (painted × neatness) + 5 per second left on a finished shape, the same for everyone |

If a phone drops out, its direction goes to another player until it is back. 16 shapes, from a square to
a star, harder towards the end of the game.

### Beat Squad

Each round is 8 bars of a two-bar drum pattern, faster (88 to 124 BPM) and trickier every time. You play
one drum: kick, snare, hat or bell. Tap the pad when your dots reach the white line; the big screen keeps
the beat and plays every hit.

| | |
|---|---|
| Perfect / Good | within 55 ms / 120 ms of the beat |
| Own points | up to 700; a tap next to the beat takes a little away, so mashing does not pay |
| Squad points | up to 300, the same for everyone who plays, for beats you hit together |

Taps are timed on the phone against the computer's clock, so Wi-Fi delay costs nothing. A TV that plays
sound late is measured from everyone's taps and corrected.

### Tilt Racer

Cars drive by themselves; you only steer. Two laps on each of 5 tracks, one race per round (2, 3 or 5 races
for the 3, 5 or 8 rounds setting). Grass slows you down, yellow arrows speed you up, and a car stuck off
the road is put back. When the first car finishes, the others have 15 seconds left. Points go by place,
as in Reflex Rush.

**Steering:** hold your thumb on the wheel and slide it left or right. Tilting the phone takes over
where the browser shares its motion sensor. Most browsers, including Safari and Chrome, share it only over
HTTPS, while RetroHubby runs on plain HTTP in your Wi-Fi, so expect to steer by touch.

### Pin Drop

The big screen names a place (a landmark, a city, a mountain). On your phone drag the map, pinch or use
**+ / −** to zoom, tap to drop a pin and **Lock in**; you have 35 seconds. A pin that was not locked in still counts.
Within 100 km you get 1000 points, about 660 at 1000 km off and 170 at 4000 km. The reveal shows every pin and its
distance. 56 places in English and Polish; the map works offline.

### Marathon

Tick **Marathon: games in a row** under the game cards. The cards then work as a playlist: tap a card
to add or remove it, and the red number shows its place in the order. **All games** selects every
game, **Random 3** picks three the group is big enough for. Then **Start game**.

Games are played in that order, with a short "next game" screen in between. Points from all games add
up to one score; the podium comes only after the last game. Games the group is too small for (dashed
cards) are skipped, also when players leave halfway. A phone that joins during a marathon sees what is
being played and its rules, and can tap **Join from the next game**: it plays the rest of the marathon
and its marathon score starts from zero.

### Awards

Every game hands out a title or two when it ends; ties share them. In a marathon each game gives one,
and they all show next to the final podium.

| Game | Award |
|---|---|
| Reflex Rush | **Fastest fingers** (quickest tap), **Button masher** (most taps) |
| Ballpark | **Bullseye** (closest guess most often) |
| Who Said It? | **Detective** (most right guesses), **Mystery guest** (fooled the most players) |
| PanicRoom | **Keyholder** (pressed the right button most often) |
| Sketch Relay | **Star artist** (most drawings guessed) |
| Odd One Out | **Sherlock** (found the odd one most often), **Chameleon** (got away most often) |
| Junk Auction | **Bargain hunter** (best profit on one item) |
| Zoom Out | **Eagle eye** (most photos guessed) |
| Retrollion | **Deepest dive** (rarest single answer) |
| One Brush | **Steady hand** (longest time steering on the line) |
| Beat Squad | **Human metronome** (most perfect hits) |
| Tilt Racer | **Lead foot** (fastest lap) |
| Pin Drop | **Navigator** (closest pin) |

<p align="center">
  <img src="assets/screenshots/host-ballpark.jpg" width="49%" alt="Ballpark: bet on the closest guess">
  <img src="assets/screenshots/host-whosaid.jpg" width="49%" alt="Who Said It?: the author is revealed">
</p>
<p align="center">
  <img src="assets/screenshots/host-panic.jpg" width="49%" alt="PanicRoom: the lock panel">
  <img src="assets/screenshots/host-sketch.jpg" width="49%" alt="Sketch Relay: a chain is replayed">
</p>
<p align="center">
  <img src="assets/screenshots/host-oddone.jpg" width="49%" alt="Odd One Out: the odd one is revealed">
  <img src="assets/screenshots/host-auction.jpg" width="49%" alt="Junk Auction: live bidding">
</p>
<p align="center">
  <img src="assets/screenshots/host-zoom.jpg" width="49%" alt="Zoom Out: the whole photo is revealed">
  <img src="assets/screenshots/host-marathon.jpg" width="49%" alt="Marathon: the next game screen">
</p>
<p align="center">
  <img src="assets/screenshots/host-retrollion.jpg" width="49%" alt="Retrollion: rarity of every answer and the dive">
  <img src="assets/screenshots/host-brush.jpg" width="49%" alt="One Brush: three phones steer one brush">
</p>
<p align="center">
  <img src="assets/screenshots/host-beat.jpg" width="49%" alt="Beat Squad: every phone is one drum">
  <img src="assets/screenshots/host-racer.jpg" width="49%" alt="Tilt Racer: the race on the big screen">
</p>
<p align="center">
  <img src="assets/screenshots/host-pindrop.jpg" width="49%" alt="Pin Drop: every pin and its distance">
  <img src="assets/screenshots/host-lobby-16.jpg" width="49%" alt="Lobby with 16 players">
</p>
<p align="center">
  <img src="assets/screenshots/host-round.jpg" width="49%" alt="Round results on the big screen">
  <img src="assets/screenshots/host-results.jpg" width="49%" alt="Final podium and tonight's totals">
</p>
<p align="center">
  <img src="assets/screenshots/phones.jpg" width="860" alt="Phone: joining, ready, GO and round result">
</p>

## 📥 Download

| System | File |
|---|---|
| macOS · Apple Silicon (M1 and newer) | [RetroHubby-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/RetroHubby/releases/latest/download/RetroHubby-macOS-AppleSilicon.zip) |
| macOS · Intel | [RetroHubby-macOS-Intel.zip](https://github.com/SmileyyPK/RetroHubby/releases/latest/download/RetroHubby-macOS-Intel.zip) |
| Windows 10 / 11 | [RetroHubby-Windows.exe](https://github.com/SmileyyPK/RetroHubby/releases/latest/download/RetroHubby-Windows.exe) |

Phones need nothing: just a browser.

## First launch

- **macOS:** unzip, move `RetroHubby.app` where you like and open it. The app is not notarised, so the
  first time right-click it → **Open** → **Open**. If macOS asks whether RetroHubby may accept incoming
  network connections, click **Allow**; otherwise phones cannot reach it.
- **Windows:** run `RetroHubby-Windows.exe`. SmartScreen may warn about an unknown publisher:
  **More info** → **Run anyway**. When Windows Defender Firewall asks, tick **Private networks** and
  click **Allow access**.

RetroHubby opens the host screen in your default browser. Press **Full screen** for the TV.

## How to use

1. Start RetroHubby on the computer connected to the TV or projector.
2. Everyone connects their phone to the **same Wi-Fi** and scans the QR code.
3. On the phone: nickname, a quick doodle, **Join**, then **I'm ready**.
4. On the computer: **Start game**. Watch the big screen; tap on your phone.
5. After the podium, players press **Play again** on their phones. When everyone has, the lobby
   returns by itself; the host can also press **Back to lobby**.

Players who join during a game see the game, the round and its rules, and play in the next one (in a
marathon they can join from the next game). **End game** in the top bar stops a game halfway; its points
do not count. To remove someone, hover their tile in the lobby and click **×**. A phone that lost its
rejoin token (another browser, private mode) gets its player back by typing the same nickname while
that player is offline. Closing the host tab for more than 90 seconds closes RetroHubby; a reload in
between keeps the party going.

## Settings

Open **Settings** in the top-right corner of the host screen.

| Setting | Options | Default |
|---|---|---|
| Language | English, Polski | English |
| Rounds | 3, 5, 8 (Who Said It?: 2, 3, 4 prompts; Sketch Relay: 1, 1, 2 relays; Tilt Racer: 2, 3, 5 races) | 5 |
| Lobby size | 8, 10, 12, 14, 16 players | 8 |
| Volume | Off, 25, 50, 75, 100 | 75 |
| Text size | 100 %, 115 % on game and result screens, for a TV across the room (the lobby keeps its layout) | 100 % |
| Animations | On, Off (Off also calms the phones; the system's "reduce motion" is respected) | On |
| Updates | **Check for updates**; a new version also shows up in the top bar with **Update now** | |

Settings are saved in `~/.retrohubby/settings.json` (Windows: `%USERPROFILE%\.retrohubby`), and the
questions already played in `seen.json` next to it.

Command line (also used by [SmileyyHub](https://github.com/SmileyyPK/SmileyyHub)):

| Option | Effect |
|---|---|
| `--settings` | Opens the host screen with Settings shown |
| `--language en\|pl` | Switches and saves the interface language |
| `--ip 192.168.1.20` | Address to put in the QR code when the computer has several networks |
| `--port 8642` | Preferred port (a free one is picked if it is busy) |
| `--no-browser` | Start the server without opening the host screen |

## Privacy and security

- Everything stays on your local network. No accounts, no analytics. The only internet request is the
  update check of the packaged app: one anonymous request to `api.github.com` for the latest
  RetroHubby release (off with `SMILEYY_NO_UPDATE_CHECK=1`; games work without internet).
- Nicknames, avatars and Zoom Out photos live only in the app's memory and disappear when it closes. The phone keeps
  its nickname, doodle and a rejoin token in its own browser storage.
- The host screen only opens on the computer itself (`127.0.0.1`) and needs a secret token, so a phone
  cannot start, stop or change anything. Web sockets from other websites are refused.
- The connection is plain HTTP on your Wi-Fi: fine at home or a party, but do not play on networks you
  do not trust.

## Troubleshooting

| Problem | Fix |
|---|---|
| The phone cannot open the page | Same Wi-Fi as the computer, not mobile data. On Windows allow RetroHubby on **private networks** in the firewall. On macOS allow incoming connections. |
| Works at home, not at school / hotel / guest Wi-Fi | These networks isolate devices from each other. Turn on a hotspot on the computer or one phone and connect everyone to it. |
| The QR code shows the wrong address | The computer has several networks (VPN, Ethernet + Wi-Fi). Other addresses are listed under **Phones can't connect?**; start with `--ip <address>`. |
| "No Wi-Fi or network address found" | The computer is not on any network. Connect it and restart RetroHubby. |
| A phone locked mid-game | Unlock it: the page reconnects by itself and the player keeps their score. |
| "The room is full" | Raise **Lobby size** in Settings (up to 16), or remove someone who left in the lobby. |
| "That nickname is taken" after switching browsers | Only while that player is online. Once the old tab is closed, the same nickname takes the player back with its score. |
| No sound on the big screen | Click anywhere on the host screen once (browsers block sound until you interact), and check Settings → Volume. |
| The same questions as last time | Played questions are remembered in `~/.retrohubby/seen.json`; delete it to start every deck over. |

## Build from source

Requires Python 3.12. The app itself uses only the standard library.

```bash
git clone https://github.com/SmileyyPK/RetroHubby.git
cd RetroHubby
python -m retrohubby                 # start; the host screen opens in the browser
python -m unittest -v                # room, games, content, WebSocket and server tests
python -m retrohubby --self-test     # checks the bundled web files and translations

# every game in Chromium: a host and three phones, EN and PL, screenshots in build/shots
python -m pip install playwright pillow && python -m playwright install chromium
python -m tests.browser

# package for the current system (dist/upload/)
python -m pip install "pyinstaller>=6.10" pillow certifi
python packaging/build.py macOS-AppleSilicon   # or macOS-Intel / Windows
```

Tests run with a temporary home folder, so they never touch your real settings.

## Architecture

```
retrohubby/
  __main__.py      start-up, Hub contract (--settings, --language), single instance
  server.py        HTTP + WebSocket server (standard library), static files, origin checks
  ws.py            minimal RFC 6455 framing: masking, fragments, ping/pong, size limit
  room.py          players, rejoin tokens, host commands, marathon, state pushed to every screen
  clock.py         real and manual timers (tests run games without waiting)
  settings.py      ~/.retrohubby/settings.json
  updates.py       update check on GitHub Releases (same file in every Smileyy app)
  selfupdate.py    one-click update: download, verify, swap, restart (same file in every Smileyy app)
  i18n.py          Python-side texts from web/i18n.json
  games/
    base.py        game interface, timers, places and points, award counters
    reflex.py      Reflex Rush
    ballpark.py    Ballpark
    whosaid.py     Who Said It?
    panic.py       PanicRoom: panel, rules and their EN/PL text
    sketch.py      Sketch Relay
    oddone.py      Odd One Out
    auction.py     Junk Auction
    zoom.py        Zoom Out
    retrollion.py  Retrollion: answer lookup, rarity and depth
    brush.py       One Brush: shapes, who steers what, the moving brush
    beat.py        Beat Squad: patterns, clock sync, timing
    racer.py       Tilt Racer: tracks, cars, laps
    pindrop.py     Pin Drop: distance and points
  content/         questions and prompts (EN/PL), kept out of web/ so answers never reach phones early;
                   decks remember what was played in ~/.retrohubby/seen.json
  web/
    host.html/js/css   big screen: lobby with QR and game picker, results, settings
    phone.html/js/css  controller: join, avatar, own result
    games/<id>.js      each game's big-screen and phone views
    common.js          texts, DOM helper, reconnecting socket
    world.json         coastlines and borders for Pin Drop
    i18n.json          every interface text in English and Polish
packaging/         build.py (PyInstaller + smoke test), make_icon.py
tests/             unit tests + browser.py (end-to-end in Chromium)
```

Every message from a socket goes through `Room.handle()` under one lock. After each change the room
pushes a fresh state: the full picture to the host screen and a personal view to each phone. A new
game is a class in `games/` (`begin`, `input`, `host_view`, `phone_view`), a view module in
`web/games/<id>.js` and, if it needs content, a JSON file in `content/`.

## Releasing a new version

1. Raise `__version__` in `retrohubby/__init__.py`, commit and push.
2. `git tag v0.1.0 && git push origin v0.1.0`: GitHub Actions builds Windows and macOS and publishes the Release.
3. Build Apple Silicon locally from the same tag in a clean worktree
   (`GITHUB_REF_NAME=v0.1.0 python packaging/build.py macOS-AppleSilicon`), check `lipo -archs` → `arm64`,
   then `gh release upload v0.1.0 dist/upload/RetroHubby-macOS-AppleSilicon.zip`.
4. Check that every `releases/latest/download/...` link downloads.

## Uninstall

Delete `RetroHubby.app` (macOS) or `RetroHubby-Windows.exe` (Windows), and the `.retrohubby` folder in
your home folder.

## License

[MIT](LICENSE) © 2026 Smileyy.

Fonts: [Space Grotesk](https://github.com/floriankarsten/space-grotesk),
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) and
[Silkscreen](https://github.com/googlefonts/silkscreen), all under the SIL Open Font License
(license files in `retrohubby/web/fonts`). QR code generator by Kazuhiko Arase, MIT
(`retrohubby/web/qr-license.txt`). Map data: [Natural Earth](https://www.naturalearthdata.com), public domain.

---

<p align="center">Made by <a href="https://smileyypk.github.io">Smileyy</a> · more apps at <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
