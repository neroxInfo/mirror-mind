"""MIRROR MIND - the hunters learn how YOU run away. Pydroid 3 + pygame."""
import array
import json
import math
import os
import random
import re
import sys

import pygame

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
info = pygame.display.Info()
NATIVE_W, NATIVE_H = info.current_w, info.current_h
W = 540
H = int(W * NATIVE_H / NATIVE_W) if NATIVE_H > NATIVE_W > 0 else 960
try:
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
    SW, SH = W, H
except (pygame.error, AttributeError):
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    SW, SH = screen.get_size()
canvas = pygame.Surface((W, H)).convert()
clock = pygame.time.Clock()
# ---------- Persian text: join the letters and lay them out right-to-left ----------
REVERSE = True     # set to False if your phone shows the words backwards


def _forms():
    table, code = {}, 0xFE80
    # number of shapes per letter, in Unicode presentation-form order
    for ch, n in zip("ءآأؤإئابةتثجحخدذرزسشصضطظعغ",
                     [1, 2, 2, 2, 2, 4, 2, 4, 2, 4, 4, 4, 4, 4, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4, 4, 4]):
        table[ch] = [chr(code + i) for i in range(n)]
        code += n
    code = 0xFED1
    for ch, n in zip("فقکلمنهوىي", [4, 4, 4, 4, 4, 4, 4, 2, 2, 4]):
        table[ch] = [chr(code + i) for i in range(n)]
        code += n
    for ch, start, n in (("پ", 0xFB56, 4), ("چ", 0xFB7A, 4), ("ژ", 0xFB8A, 2),
                         ("ک", 0xFB8E, 4), ("گ", 0xFB92, 4), ("ی", 0xFBFC, 4)):
        table[ch] = [chr(start + i) for i in range(n)]
    return table


FORMS = _forms()
LAM_ALEF = {"ا": 0xFEFB, "آ": 0xFEF5}
DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(text):
    text = str(text).translate(DIGITS)
    out, i, joined = [], 0, False      # joined: previous letter connects forward
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch not in FORMS:
            if ch != "\u200c":        # half-space only breaks the joining
                out.append(ch)
            joined = False
        elif ch == "ل" and nxt in LAM_ALEF:
            out.append(chr(LAM_ALEF[nxt] + joined))
            joined = False
            i += 1
        else:
            shapes = FORMS[ch]
            link_next = len(shapes) == 4 and nxt in FORMS and len(FORMS[nxt]) > 1
            link_prev = joined and len(shapes) > 1
            index = (3 if link_next else 1) if link_prev else (2 if link_next else 0)
            out.append(shapes[index])
            joined = link_next
        i += 1
    if not REVERSE:
        return "".join(out)
    result = "".join(reversed(out))
    # numbers still read left to right
    return re.sub("[۰-۹]+", lambda m: m.group()[::-1], result)


def find_font():
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [os.path.join(here, "font.ttf"),
             "/system/fonts/NotoNaskhArabic-Regular.ttf",
             "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
             "/system/fonts/NotoSansArabic-Regular.ttf",
             "/system/fonts/DroidNaskh-Regular.ttf",
             "C:/Windows/Fonts/tahoma.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    sample = fa("پچژگ سلام می‌کنی 123")
    for path in paths:
        try:
            if os.path.exists(path) and None not in pygame.font.Font(path, 30).metrics(sample):
                return path
        except (pygame.error, OSError):
            pass
    return None


FONT_PATH = find_font()
FONT = pygame.font.Font(FONT_PATH, 27 if FONT_PATH else 30)
BIG = pygame.font.Font(FONT_PATH, 56 if FONT_PATH else 60)
EVENT_NAMES = {"": "", "GOLD RUSH": "باران طلا", "FOG": "مه", "TURBO": "توربو"}
BUTTON_NAMES = {"RESUME": "ادامه", "RESTART": "شروع دوباره", "MAIN MENU": "منوی اصلی"}

BG, WHITE, CYAN = (10, 10, 20), (240, 240, 245), (0, 230, 255)
RED, PURPLE, GOLD = (255, 75, 75), (185, 100, 255), (255, 210, 70)
DIRS = ["راست", "پایین راست", "پایین", "پایین چپ", "چپ", "بالا چپ", "بالا", "بالا راست"]
ARENA = pygame.Rect(15, 100, W - 30, H - 140)
MEMORY_FILE = "mind.json"
ROUND = 20.0
RESET = pygame.Rect(W // 2 - 110, H - 90, 220, 50)
PAUSE = pygame.Rect(12, 8, 50, 46)
BUTTONS = [(name, pygame.Rect(W // 2 - 150, H // 2 - 130 + i * 80, 300, 60))
           for i, name in enumerate(["RESUME", "RESTART", "SOUND", "MAIN MENU"])]
ORANGE, GREEN, ICE = (255, 140, 40), (80, 255, 140), (150, 210, 255)
ITEMS = {"SHIELD": (CYAN, "س", "سپر: جلوی یک ضربه را می‌گیرد"),
         "FREEZE": (ICE, "ی", "یخ: شکارچی‌ها را خرد کن"),
         "DECOY": (GREEN, "ب", "بدل: دنبال سایه‌ات می‌روند"),
         "SCRAMBLE": (PURPLE, "؟", "گیجی: ذهن کور شد"),
         "NOVA": (ORANGE, "ا", "انفجار: دشمن‌ها پرت شدند"),
         "HEART": (RED, "ج", "یک جان اضافه")}
EVENTS = ["", "GOLD RUSH", "FOG", "TURBO"]
MUTED = [False]


GLOWS = {}
TEXTS = {}


def glow(color, pos, radius):
    """Soft additive neon light (cached, so it stays fast on phones)."""
    key = (color, radius)
    if key not in GLOWS:
        surf = pygame.Surface((radius * 2, radius * 2))
        for i in range(8, 0, -1):
            k = (9 - i) / 30
            pygame.draw.circle(surf, tuple(int(v * k) for v in color),
                               (radius, radius), radius * i // 8)
        GLOWS[key] = surf.convert()
    canvas.blit(GLOWS[key], (int(pos[0]) - radius, int(pos[1]) - radius),
                special_flags=pygame.BLEND_RGB_ADD)


def make_sound(f0, f1, ms, vol):
    info = pygame.mixer.get_init()
    if not info:
        return None
    rate, _, channels = info
    n = int(rate * ms / 1000)
    data, phase = array.array("h"), 0.0
    for i in range(n):
        t = i / n
        phase += (f0 + (f1 - f0) * t) / rate
        v = int(math.sin(phase * math.tau) * (1 - t) * vol * 32767)
        data.extend([v] * channels)
    return pygame.mixer.Sound(buffer=data.tobytes())


SOUNDS = {"star": make_sound(600, 1400, 150, 0.25),
          "hit": make_sound(260, 50, 400, 0.5),
          "win": make_sound(400, 900, 600, 0.3)}


def play(name):
    if SOUNDS[name] and not MUTED[0]:
        SOUNDS[name].play()


def sector(dx, dy):
    return int(round(math.atan2(dy, dx) / (math.tau / 8))) % 8


class Mind:
    """What the hunters know: flee[where the threat was][where you ran]."""

    def __init__(self):
        self.forget()
        try:
            with open(MEMORY_FILE) as f:
                data = json.load(f)
            self.flee, self.spots = data["flee"], data["spots"]
            self.chain = data.get("chain", self.chain)
            self.level, self.best = data.get("level", 1), data.get("best", 0)
        except (OSError, ValueError, KeyError):
            pass

    def forget(self):
        self.flee = [[0] * 8 for _ in range(8)]
        self.spots = {}
        self.chain = [[0] * 8 for _ in range(8)]   # which move follows which
        self.level, self.best = 1, 0

    def save(self):
        try:
            with open(MEMORY_FILE, "w") as f:
                json.dump({"flee": self.flee, "spots": self.spots, "chain": self.chain,
                           "level": self.level, "best": self.best}, f)
        except OSError:
            pass

    def learn(self, threat, run, x, y, previous=None):
        self.flee[threat][run] += 1
        if previous is not None:
            self.chain[previous][run] += 1
        key = f"{int(x // 90)},{int(y // 90)}"
        self.spots[key] = self.spots.get(key, 0) + 1

    def totals(self):
        return [sum(row[d] for row in self.flee) for d in range(8)]

    def predict(self, threat, previous=None):
        """Average direction you are expected to run; longer = more predictable."""
        row = self.flee[threat]
        need = max(2, 9 - self.level)      # a stronger mind needs less evidence
        if sum(row) < need:
            row = self.totals()
        if previous is not None and self.level >= 2 and sum(self.chain[previous]) >= need:
            a, b = max(1, sum(row)), sum(self.chain[previous])
            w = min(0.7, self.level * 0.1)
            row = [(1 - w) * row[d] / a + w * self.chain[previous][d] / b for d in range(8)]
            n = sum(row)
        else:
            n = sum(row)
            if n < need:
                return 0.0, 0.0
        if not n:
            return 0.0, 0.0
        x = sum(v * math.cos(d * math.tau / 8) for d, v in enumerate(row)) / n
        y = sum(v * math.sin(d * math.tau / 8) for d, v in enumerate(row)) / n
        return x, y

    def favourite_spots(self, count):
        best = sorted(self.spots, key=self.spots.get, reverse=True)[:count]
        return [tuple(int(v) * 90 + 45 for v in key.split(",")) for key in best]

    def report(self):
        total = self.totals()
        n = sum(total)
        if n == 0:
            return "هنوز چیزی درباره‌ات نمی‌دانم"
        d = max(range(8), key=total.__getitem__)
        return f"{total[d] * 100 // n}٪ مواقع به سمت {DIRS[d]} فرار می‌کنی"


class Game:
    def __init__(self):
        self.mind = Mind()
        self.state = "menu"
        self.drag = None
        self.clock = self.shake = self.flash = 0.0
        self.sparks, self.trail = [], []
        self.dust = [[random.uniform(0, W), random.uniform(0, H), random.uniform(8, 40)]
                     for _ in range(60)]
        self.reset()

    def reset(self):
        self.round, self.score, self.lives = 0, 0, 3
        self.shield = False
        self.next_round()

    def next_round(self):
        self.round += 1
        self.x, self.y = ARENA.centerx, ARENA.centery
        self.tx, self.ty = self.x, self.y
        self.time, self.safe, self.sample = ROUND, 2.0, 0.0
        self.last = (self.x, self.y)
        self.trail, self.sparks = [], []
        self.hunters = []
        self.heading = None
        self.item, self.item_timer, self.decoy = None, 4.0, (0, 0)
        self.timers = {"FREEZE": 0.0, "DECOY": 0.0, "SCRAMBLE": 0.0}
        self.event = EVENTS[(self.round - 1) % len(EVENTS)]
        self.note, self.note_time = f"دور {self.round}  {EVENT_NAMES[self.event]}", 2.0
        for i in range(min(2 + self.round // 2 + self.mind.level // 4, 8)):
            kind = "prophet" if i % 2 else "chaser"
            if i == 2 and (self.round >= 3 or self.mind.level >= 3):
                kind = "dasher"
            hx = ARENA.left + 30 if i % 4 < 2 else ARENA.right - 30
            hy = ARENA.top + 30 if i % 3 else ARENA.bottom - 30
            self.hunters.append({"x": hx, "y": hy, "vx": 0.0, "vy": 0.0,
                                 "kind": kind, "gx": hx, "gy": hy, "charge": 0.0})
        # from round 2, traps grow where you like to hide
        self.traps = []
        if self.round > 1:
            for sx, sy in self.mind.favourite_spots(min(self.round, 5)):
                if math.hypot(sx - self.x, sy - self.y) > 80:
                    self.traps.append((sx, sy))
        self.new_star()

    def new_star(self):
        self.star = (random.randint(ARENA.left + 30, ARENA.right - 30),
                     random.randint(ARENA.top + 30, ARENA.bottom - 30))

    def burst(self, x, y, color, count):
        for _ in range(min(count // 2 + 1, 120 - len(self.sparks))):
            a, v = random.uniform(0, math.tau), random.uniform(60, 340)
            self.sparks.append([x, y, math.cos(a) * v, math.sin(a) * v,
                                random.uniform(0.3, 0.9), color])

    def effects(self, dt):
        self.clock += dt
        self.shake = max(0, self.shake - dt)
        self.flash = max(0, self.flash - dt)
        for d in self.dust:
            d[1] = (d[1] + d[2] * dt) % H
        for p in self.sparks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.sparks = [p for p in self.sparks if p[4] > 0]

    def update(self, dt):
        self.effects(dt)
        if self.state != "play":
            return
        self.time -= dt
        self.safe -= dt
        # the player follows the finger with limited speed
        dx, dy = self.tx - self.x, self.ty - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            step = min(dist, (420 if self.event == "TURBO" else 330) * dt)
            self.x += dx / dist * step
            self.y += dy / dist * step
        self.trail = (self.trail + [(self.x, self.y)])[-18:]

        nearest = min(self.hunters, key=lambda h: math.hypot(h["x"] - self.x, h["y"] - self.y))
        threat = sector(nearest["x"] - self.x, nearest["y"] - self.y)
        self.sample += dt
        if self.sample >= 0.25:
            mx, my = self.x - self.last[0], self.y - self.last[1]
            close = math.hypot(nearest["x"] - self.x, nearest["y"] - self.y) < 220
            if close and math.hypot(mx, my) > 15:
                run = sector(mx, my)
                if self.timers["SCRAMBLE"] <= 0:
                    self.mind.learn(threat, run, self.x, self.y, self.heading)
                self.heading = run
            self.last, self.sample = (self.x, self.y), 0.0

        self.items_update(dt)
        level = self.mind.level
        for h in ([] if self.timers["FREEZE"] > 0 else self.hunters):
            gx, gy = self.x, self.y
            if self.timers["DECOY"] > 0:
                gx, gy = self.decoy
            elif h["kind"] != "chaser":
                px, py = self.mind.predict(sector(h["x"] - self.x, h["y"] - self.y), self.heading)
                if self.timers["SCRAMBLE"] > 0:
                    px, py = -px, -py
                reach = min(140 + level * 20, math.hypot(h["x"] - self.x, h["y"] - self.y))
                gx = max(ARENA.left, min(ARENA.right, gx + px * reach))
                gy = max(ARENA.top, min(ARENA.bottom, gy + py * reach))
            h["gx"], h["gy"] = gx, gy
            ax, ay = gx - h["x"], gy - h["y"]
            d = math.hypot(ax, ay) or 1
            speed = min(115 + self.round * 8 + level * 4, 250)
            if self.event == "TURBO":
                speed *= 1.2
            turn = 3
            if h["kind"] == "dasher":     # waits, flashes, then charges
                h["charge"] = (h["charge"] + dt) % 3.2
                if h["charge"] > 2.6:
                    speed, turn = speed * 2.3, 9
                elif h["charge"] > 2.0:
                    speed *= 0.2
                else:
                    speed *= 0.7
            h["vx"] += (ax / d * speed - h["vx"]) * min(1, turn * dt)
            h["vy"] += (ay / d * speed - h["vy"]) * min(1, turn * dt)
            h["x"] = max(ARENA.left, min(ARENA.right, h["x"] + h["vx"] * dt))
            h["y"] = max(ARENA.top, min(ARENA.bottom, h["y"] + h["vy"] * dt))

        # keep hunters from stacking on top of each other
        for i, a in enumerate(self.hunters):
            for b in self.hunters[i + 1:]:
                ox, oy = a["x"] - b["x"], a["y"] - b["y"]
                d = math.hypot(ox, oy)
                if d < 34:
                    ox, oy, d = (ox, oy, d) if d else (1, 0, 1)
                    push = (34 - d) / 2 / d
                    a["x"] += ox * push
                    a["y"] += oy * push
                    b["x"] -= ox * push
                    b["y"] -= oy * push

        if math.hypot(self.star[0] - self.x, self.star[1] - self.y) < 28:
            self.score += 10 * self.round * (3 if self.event == "GOLD RUSH" else 1)
            self.burst(*self.star, GOLD, 30)
            play("star")
            self.new_star()

        touching = [h for h in self.hunters if math.hypot(h["x"] - self.x, h["y"] - self.y) < 28]
        if self.timers["FREEZE"] > 0:
            for h in touching:
                self.hunters.remove(h)
                self.score += 50 * self.round
                self.burst(h["x"], h["y"], ICE, 40)
                play("star")
            touching = []
            if not self.hunters:
                self.time = 0
        if self.safe <= 0:
            trapped = any(math.hypot(tx - self.x, ty - self.y) < 24 for tx, ty in self.traps)
            if touching or trapped:
                self.safe = 1.8
                self.shake, self.flash = 0.45, 0.3
                self.burst(self.x, self.y, CYAN, 60)
                play("hit")
                if self.shield:
                    self.shield, self.flash = False, 0
                    self.say("سپرت شکست")
                else:
                    self.lives -= 1
                if self.lives <= 0:
                    self.state = "over"
                    self.mind.level = min(10, self.mind.level + 1)
                    self.mind.best = max(self.mind.best, self.score)
                    self.mind.save()

        if self.state == "play" and self.time <= 0:
            self.score += 100 * self.round
            self.state = "report"
            self.mind.best = max(self.mind.best, self.score)
            play("win")
            for c in (CYAN, GOLD, PURPLE):
                self.burst(W / 2, H * 0.35, c, 50)
            self.mind.save()

    def say(self, message):
        self.note, self.note_time = message, 1.8

    def items_update(self, dt):
        self.note_time -= dt
        for name in self.timers:
            self.timers[name] -= dt
        self.item_timer -= dt
        if self.item_timer <= 0:
            if self.item:
                self.item, self.item_timer = None, 3.0
            else:
                name = random.choice(list(ITEMS))
                self.item = (name, random.randint(ARENA.left + 30, ARENA.right - 30),
                             random.randint(ARENA.top + 30, ARENA.bottom - 30))
                self.item_timer = 7.0
        if self.item and math.hypot(self.item[1] - self.x, self.item[2] - self.y) < 32:
            self.use(self.item[0])
            self.item, self.item_timer = None, 4.0

    def use(self, name):
        color, _, hint = ITEMS[name]
        self.say(hint)
        self.burst(self.x, self.y, color, 40)
        play("win")
        if name in self.timers:
            self.timers[name] = 4.0 if name != "SCRAMBLE" else 6.0
            if name == "DECOY":
                self.decoy = (self.x, self.y)
        elif name == "SHIELD":
            self.shield = True
        elif name == "HEART":
            self.lives = min(4, self.lives + 1)
        else:  # NOVA
            self.traps = []
            self.shake = 0.4
            for h in self.hunters:
                ox, oy = h["x"] - self.x, h["y"] - self.y
                d = math.hypot(ox, oy) or 1
                h["vx"], h["vy"] = ox / d * 700, oy / d * 700

    def pause(self):
        if self.state == "play":
            self.state, self.drag = "pause", None

    def press(self, pos):
        if self.state == "play":
            if PAUSE.collidepoint(pos):
                self.pause()
            else:
                self.drag = pos
            return
        if self.state == "pause":
            for name, rect in BUTTONS:
                if not rect.collidepoint(pos):
                    continue
                if name == "RESUME":
                    self.state = "play"
                elif name == "RESTART":
                    self.reset()
                    self.state = "play"
                elif name == "SOUND":
                    MUTED[0] = not MUTED[0]
                else:
                    self.mind.save()
                    self.reset()
                    self.state = "menu"
            return
        if self.state == "menu" and RESET.collidepoint(pos):
            self.mind.forget()
            self.mind.save()
            return
        if self.state == "over":
            self.reset()
        elif self.state == "report":
            self.next_round()
        self.state = "play"

    def motion(self, pos):
        if self.state == "play" and self.drag:
            self.tx = max(ARENA.left + 14, min(ARENA.right - 14,
                                               self.tx + (pos[0] - self.drag[0]) * 1.4))
            self.ty = max(ARENA.top + 14, min(ARENA.bottom - 14,
                                              self.ty + (pos[1] - self.drag[1]) * 1.4))
            self.drag = pos

    def text(self, msg, y, color=WHITE, font=FONT):
        rect = None
        key = (msg, color, font is BIG)
        img = TEXTS.get(key)
        if img is None:
            front = font.render(fa(msg), True, color)
            shadow = font.render(fa(msg), True, tuple(v // 4 for v in color))
            img = pygame.Surface((front.get_width() + 3, front.get_height() + 3), pygame.SRCALPHA)
            img.blit(shadow, (3, 3))
            img.blit(front, (0, 0))
            if img.get_width() > W - 30:
                img = pygame.transform.smoothscale(
                    img, (W - 30, img.get_height() * (W - 30) // img.get_width()))
            if len(TEXTS) > 200:
                TEXTS.clear()
            TEXTS[key] = img
        canvas.blit(img, img.get_rect(center=(W // 2, y)))

    def background(self):
        canvas.fill(BG)
        for x, y, v in self.dust:
            c = int(50 + v * 3)
            pygame.draw.circle(canvas, (c, c, min(255, c + 60)), (int(x), int(y)), 1 + int(v > 28))

    def arena(self):
        pulse = 0.5 + 0.5 * math.sin(self.clock * 2)
        line = (22, 24, 52)
        for x in range(ARENA.left, ARENA.right, 45):
            pygame.draw.line(canvas, line, (x, ARENA.top), (x, ARENA.bottom))
        for y in range(ARENA.top, ARENA.bottom, 45):
            pygame.draw.line(canvas, line, (ARENA.left, y), (ARENA.right, y))
        for grow, tone in ((6, (25, 30, 80)), (2, (45, 60, 140)),
                           (0, (90, int(140 + 90 * pulse), 255))):
            pygame.draw.rect(canvas, tone, ARENA.inflate(grow, grow), 2, border_radius=14)

    def hunter(self, h):
        x, y = h["x"], h["y"]
        smart = h["kind"] == "prophet"
        color = PURPLE if smart else RED
        if h["kind"] == "dasher":
            color = ORANGE
            if 2.0 < h["charge"] < 2.6 and int(self.clock * 12) % 2:
                color = WHITE
        if self.timers["FREEZE"] > 0:
            color = ICE
        if smart and self.timers["FREEZE"] <= 0:     # animated beam towards the guessed position
            gx, gy = h["gx"], h["gy"]
            for i in range(10):
                t = (i + self.clock * 3 % 1) / 10
                pygame.draw.circle(canvas, (130, 80, 190),
                                   (int(x + (gx - x) * t), int(y + (gy - y) * t)), 2)
            pygame.draw.circle(canvas, color, (int(gx), int(gy)),
                               int(11 + 3 * math.sin(self.clock * 8)), 2)
        glow(color, (x, y), 46)
        spikes = 6 if smart else 9
        spin = self.clock * (2 if smart else -3)
        points = []
        for i in range(spikes * 2):
            a = spin + i * math.pi / spikes
            r = 20 if i % 2 == 0 else 13
            points.append((x + math.cos(a) * r, y + math.sin(a) * r))
        pygame.draw.polygon(canvas, tuple(v // 3 for v in color), points)
        pygame.draw.polygon(canvas, color, points, 2)
        look = math.atan2(self.y - y, self.x - x)    # the eye watches you
        pygame.draw.circle(canvas, WHITE, (int(x), int(y)), 8)
        pygame.draw.circle(canvas, (20, 0, 20),
                           (int(x + math.cos(look) * 4), int(y + math.sin(look) * 4)), 4)

    def player(self):
        for i, (x, y) in enumerate(self.trail):
            k = (i + 1) / len(self.trail)
            pygame.draw.circle(canvas, (0, int(150 * k), int(190 * k)),
                               (int(x), int(y)), max(1, int(11 * k)))
        if self.safe > 0:
            pygame.draw.circle(canvas, CYAN, (int(self.x), int(self.y)),
                               int(23 + 3 * math.sin(self.clock * 14)), 2)
        glow(CYAN, (self.x, self.y), 60)
        pygame.draw.circle(canvas, CYAN, (int(self.x), int(self.y)), 14)
        pygame.draw.circle(canvas, WHITE, (int(self.x), int(self.y)), 7)

    def star_shape(self, x, y, r):
        points = []
        for i in range(10):
            a = self.clock * 1.5 + i * math.pi / 5
            d = r if i % 2 == 0 else r * 0.45
            points.append((x + math.cos(a) * d, y + math.sin(a) * d))
        pygame.draw.polygon(canvas, GOLD, points)

    def heart(self, x, y):
        pygame.draw.circle(canvas, RED, (x - 6, y - 4), 7)
        pygame.draw.circle(canvas, RED, (x + 6, y - 4), 7)
        pygame.draw.polygon(canvas, RED, [(x - 13, y - 2), (x + 13, y - 2), (x, y + 13)])

    def panel(self, rect):
        shade = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        shade.fill((12, 10, 34, 225))
        canvas.blit(shade, rect[:2])
        pygame.draw.rect(canvas, PURPLE, rect, 2, border_radius=16)

    def draw(self):
        self.background()
        if not FONT_PATH:
            for i, line in enumerate(["Persian font not found.", "Put a font file named font.ttf",
                                      "(e.g. Vazirmatn) next to this file."]):
                img = FONT.render(line, True, WHITE)
                canvas.blit(img, img.get_rect(center=(W // 2, H // 2 + i * 45)))
            return
        if self.state == "menu":
            eye = (W // 2, int(H * 0.16))
            glow(PURPLE, eye, 130)
            pygame.draw.ellipse(canvas, WHITE, (eye[0] - 80, eye[1] - 40, 160, 80), 4)
            look = int(math.sin(self.clock) * 35)
            pygame.draw.circle(canvas, PURPLE, (eye[0] + look, eye[1]), 28)
            pygame.draw.circle(canvas, BG, (eye[0] + look, eye[1]), 12)
            self.text("ذهن آینه‌ای", H * 0.29, CYAN, BIG)
            lines = ["انگشتت را بکش و ۲۰ ثانیه دوام بیاور", "ستاره‌های طلایی را جمع کن",
                     "شکارچی قرمز دنبالت می‌آید", "شکارچی بنفش فرارت را حدس می‌زند",
                     "تو را به یاد می‌سپارند. غافلگیرشان کن"]
            for i, line in enumerate(lines):
                self.text(line, H * 0.39 + i * 36)
            self.text(self.mind.report(), H * 0.63, PURPLE)
            tone = 190 + 20 * round(3 * math.sin(self.clock * 4))
            self.text("برای شروع لمس کن", H * 0.74, (tone, int(tone * 0.8), 60))
            pygame.draw.rect(canvas, RED, RESET, 2, border_radius=12)
            self.text("پاک کردن حافظه", RESET.centery, RED)
            self.text(f"سطح هوش {self.mind.level}      رکورد {self.mind.best}", H * 0.68, GREEN)
            return
        self.arena()
        for tx, ty in self.traps:
            glow(PURPLE, (tx, ty), 36)
            for i in range(4):
                a = self.clock * 2 + i * math.pi / 4
                ox, oy = math.cos(a) * 17, math.sin(a) * 17
                pygame.draw.line(canvas, PURPLE, (tx - ox, ty - oy), (tx + ox, ty + oy), 2)
        glow(GOLD, self.star, 42)
        self.star_shape(self.star[0], self.star[1], 15 + 2 * math.sin(self.clock * 5))
        for h in self.hunters:
            self.hunter(h)
        if self.item:
            name, ix, iy = self.item
            color, letter, _ = ITEMS[name]
            glow(color, (ix, iy), 52)
            pygame.draw.circle(canvas, color, (ix, iy), int(17 + 2 * math.sin(self.clock * 7)), 3)
            img = FONT.render(fa(letter), True, WHITE)
            canvas.blit(img, img.get_rect(center=(ix, iy)))
        if self.timers["DECOY"] > 0:
            glow(GREEN, self.decoy, 55)
            pygame.draw.circle(canvas, GREEN, (int(self.decoy[0]), int(self.decoy[1])), 14, 3)
        self.player()
        if self.shield:
            pygame.draw.circle(canvas, ICE, (int(self.x), int(self.y)), 25, 3)
        if self.event == "FOG":
            # one big sheet with a hole, moved with the player
            if "fog" not in GLOWS:
                sheet = pygame.Surface((W * 2, H * 2)).convert()
                sheet.fill((8, 8, 16))
                sheet.set_colorkey((255, 0, 255))
                pygame.draw.circle(sheet, (255, 0, 255), (W, H), 170)
                GLOWS["fog"] = sheet
            canvas.blit(GLOWS["fog"], (int(self.x) - W, int(self.y) - H))
        for x, y, vx, vy, life, color in self.sparks:
            pygame.draw.line(canvas, color, (x, y), (x - vx * 0.04, y - vy * 0.04),
                             max(1, int(life * 5)))
        self.text(f"دور {self.round}      امتیاز {self.score}", 30, CYAN)
        for i in range(self.lives):
            self.heart(W - 35 - i * 34, 68)
        pygame.draw.rect(canvas, PURPLE, PAUSE, 2, border_radius=10)
        for dx in (15, 29):
            pygame.draw.rect(canvas, WHITE, (PAUSE.left + dx, PAUSE.top + 12, 7, 22))
        if self.note_time > 0:
            self.text(self.note, ARENA.top + 35, GOLD)
        self.text(f"سطح هوش {self.mind.level}", H - 20, PURPLE)
        width = W - 190
        pygame.draw.rect(canvas, (35, 35, 70), (30, 62, width, 14), border_radius=7)
        left = max(0, self.time) / ROUND
        pygame.draw.rect(canvas, GOLD if left > 0.25 else RED,
                         (30 + width - max(1, int(width * left)), 62, max(1, int(width * left)), 14), border_radius=7)
        if self.flash > 0:
            canvas.fill((int(400 * self.flash), 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        if self.state == "pause":
            self.panel((W // 2 - 180, H // 2 - 220, 360, 450))
            self.text("توقف", H // 2 - 175, CYAN, BIG)
            self.text(f"فریم بر ثانیه {int(clock.get_fps())}", H // 2 + 200, GOLD)
            for name, rect in BUTTONS:
                pygame.draw.rect(canvas, CYAN, rect, 2, border_radius=14)
                if name == "SOUND":
                    label = "صدا: خاموش" if MUTED[0] else "صدا: روشن"
                else:
                    label = BUTTON_NAMES[name]
                self.text(label, rect.centery)
        if self.state in ("report", "over"):
            self.panel((20, H // 2 - 120, W - 40, 240))
            won = self.state == "report"
            self.text("زنده ماندی" if won else "تو را شناختم", H // 2 - 70,
                      GOLD if won else RED, BIG)
            self.text(self.mind.report(), H // 2, PURPLE)
            self.text("برای دور بعد لمس کن" if won else "باهوش‌تر شدم. دوباره لمس کن", H // 2 + 70)


def main():
    game = Game()
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for ev in pygame.event.get():
            back = ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_AC_BACK)
            if back and game.state == "play":
                game.pause()
            elif ev.type == pygame.QUIT or back:
                game.mind.save()
                pygame.quit()
                sys.exit()
            elif ev.type == pygame.WINDOWFOCUSLOST:
                game.pause()
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                game.press((ev.pos[0] * W / SW, ev.pos[1] * H / SH))
            elif ev.type == pygame.MOUSEMOTION:
                game.motion((ev.pos[0] * W / SW, ev.pos[1] * H / SH))
            elif ev.type == pygame.MOUSEBUTTONUP:
                game.drag = None
        game.update(dt)
        game.draw()
        ox = oy = 0
        if game.shake > 0:
            ox, oy = random.randint(-9, 9), random.randint(-9, 9)
        screen.fill((0, 0, 0))
        if (SW, SH) == (W, H):
            screen.blit(canvas, (ox, oy))
        else:
            screen.blit(pygame.transform.scale(canvas, (SW, SH)), (ox, oy))
        pygame.display.flip()


if __name__ == "__main__":
    main()
