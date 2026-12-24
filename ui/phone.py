"""Touch layout for upright screens: the meadow on top, big controls and tabs below.

The canvas is always PHONE_W pixels wide, exactly the width of the meadow area, so the meadow needs no
scaling. A phone shows it at roughly 0.4x, which is why every size here looks large.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import pygame

import config as C
from gameplay.challenges import CHALLENGES
from graphics import animals as art
from ui.graph import draw_graph
from ui.interface import HELP_GUIDE, PARAMS, PRESETS, SPEEDS, STATUS_COLORS, TOOLS, Button, Interface, Slider, wrap
from version import VERSION

PHONE_W = C.WORLD_AREA_W
PHONE_MIN_H, PHONE_MAX_H = 1500, 2080
TABS = [("tools", "Tools"), ("rules", "Rules"), ("graph", "Graph"), ("help", "Help"), ("more", "More")]
PAD = 20
STATS_BOTTOM = 736
CARD = (255, 252, 244)
NOWHERE = (-1, -1)              # a finger does not hover


def phone_size(width: float, height: float) -> Tuple[int, int]:
    """Canvas size for an upright page of this shape."""
    h = int(PHONE_W * height / max(1.0, width))
    return PHONE_W, max(PHONE_MIN_H, min(PHONE_MAX_H, h))


class PhoneInterface(Interface):
    touch = True
    grab = (40, 90)             # how far outside a slider a finger may land

    def __init__(self, height: int = 1700, tab: str = "tools") -> None:
        self.tab = tab
        self.height = height
        self._page = pygame.Surface((PHONE_W, height))      # the painted controls, kept between frames
        self._stats_key: object = None
        self._panel_key: object = None
        super().__init__()

    # ------------------------------------------------------------ layout
    def _build_controls(self) -> None:
        self.x0, self.w = PAD, PHONE_W - 2 * PAD
        self.all_sliders: Dict[str, Slider] = {
            "speed": Slider("speed", pygame.Rect(0, 0, 1, 1), 0.5, 8.0, SPEEDS)}
        for pid, _, _, _, vmin, vmax in PARAMS:
            self.all_sliders[pid] = Slider(pid, pygame.Rect(0, 0, 1, 1), vmin, vmax)
        self._layout()

    def _layout(self) -> None:
        """Only what is on the open tab goes into ``buttons`` and ``sliders``, so nothing hidden can be tapped."""
        x0, w = self.x0, self.w
        self.buttons = []
        self.sliders = {}

        def row(y, h, items, gap=14):
            total = sum(it[2] for it in items)
            x = float(x0)
            for bid, label, share, icon in items:
                bw = (w - gap * (len(items) - 1)) * share / total
                self.buttons.append(Button(bid, pygame.Rect(round(x), y, round(bw), h), label, "", icon=icon))
                x += bw + gap

        row(744, 104, [("play", "Play", 1.35, None), ("step", "Step", 1, None),
                       ("restart", "Restart", 1.1, None), ("new", "New", 1, None)])
        row(866, 86, [("tab_" + t, label, 1, None) for t, label in TABS], gap=6)
        self.panel_rect = pygame.Rect(x0, 972, w, self.height - 972 - PAD)
        top, room = self.panel_rect.y, self.panel_rect.h
        labels = {t[0]: t[1] for t in TOOLS}
        if self.tab == "tools":
            h = min(170, (room - 130) // 2)
            row(top, h, [("tool_" + t, labels[t], 1, t) for t in ("rabbit", "fox", "grass")])
            row(top + h + 16, h, [("tool_" + t, labels[t], 1, t) for t in ("inspect", "remove")])
        elif self.tab == "rules":
            self.rule_h = min(210, room // 3)
            col = (w - 60) // 2
            for i, pid in enumerate([p[0] for p in PARAMS] + ["speed"]):
                sl = self.all_sliders[pid]
                sl.rect = pygame.Rect(x0 + 18 + (i % 2) * (col + 60), top + (i // 2) * self.rule_h + 58, col - 36, 24)
                self.sliders[pid] = sl
            self.buttons.append(Button("reset_rules", pygame.Rect(x0 + col + 60, top + 2 * self.rule_h + 22, col, 92),
                                       "Reset rules", ""))
        elif self.tab == "more":
            h = min(150, (room - 90) // 2)
            row(top, h, [("setup", "Setup", 1, None), ("menu", "Challenges", 1, None)])
            row(top + h + 16, h, [("guide", "Guide", 1, None), ("export", "Export CSV", 1, None)])

    def open_tab(self, tab: str) -> None:
        self.tab = tab
        self._layout()

    def take_actions(self) -> List[tuple]:
        keep = []
        for act in super().take_actions():
            if act[0] == "button" and act[1].startswith("tab_"):
                self.open_tab(act[1][4:])
            else:
                keep.append(act)
        return keep

    # ------------------------------------------------------------ drawing helpers
    def _make_icons(self) -> Dict[str, pygame.Surface]:
        return {k: pygame.transform.smoothscale(s, (s.get_width() * 2, s.get_height() * 2))
                for k, s in super()._make_icons().items()}

    def _face(self, surf, r, label, base, col, size=32, icon=None, down=False, ring=False) -> None:
        r = r.move(0, 4 if down else 0)
        pygame.draw.rect(surf, art.shade(base, 0.8), r.move(0, 2 if down else 6), border_radius=18)
        pygame.draw.rect(surf, base, r, border_radius=18)
        if ring:
            pygame.draw.rect(surf, C.HIGHLIGHT, r, 6, border_radius=18)
        font = self.fonts.get(size, True)
        while size > 22 and font.size(label)[0] + (84 if icon else 0) > r.w - 20:
            size -= 1
            font = self.fonts.get(size, True)
        img = font.render(label, True, col)
        x = r.centerx - (img.get_width() + (icon.get_width() + 10 if icon else 0)) // 2
        if icon:
            surf.blit(icon, (x, r.centery - icon.get_height() // 2))
            x += icon.get_width() + 10
        surf.blit(img, (x, r.centery - img.get_height() // 2))

    def _draw_slider(self, surf, sl: Slider, ticks=False) -> None:
        r = sl.rect
        pygame.draw.rect(surf, (214, 205, 184), (r.x, r.centery - 8, r.w, 16), border_radius=8)
        kx = r.x + int(sl.frac() * r.w)
        pygame.draw.rect(surf, C.ACCENT, (r.x, r.centery - 8, max(1, kx - r.x), 16), border_radius=8)
        if not ticks:
            f = (1.0 - sl.vmin) / (sl.vmax - sl.vmin)
            if 0 < f < 1:
                pygame.draw.line(surf, C.INK_SOFT, (r.x + int(f * r.w), r.centery + 14), (r.x + int(f * r.w), r.centery + 24), 3)
        k = 27 if self.dragging is sl else 24
        pygame.draw.circle(surf, art.shade(C.ACCENT_DARK, 0.7), (kx, r.centery + 4), k)
        pygame.draw.circle(surf, CARD, (kx, r.centery), k)
        pygame.draw.circle(surf, C.ACCENT_DARK, (kx, r.centery), k, 6)

    # ------------------------------------------------------------ below the meadow
    def draw_sidebar(self, surf, game, mouse) -> None:
        """Most frames nothing down here has changed, so repaint only the counters or the panel when they do."""
        w = game.world
        stats = (w.day, len(w.rabbits), len(w.foxes), round(w.grass_pct()))
        panel = (game.playing, game.speed, game.tool, tuple(vars(game.params).values()), self.tab, self.pressed,
                 self.dragging and self.dragging.id, w.seed,
                 (id(w), w.day) if self.tab == "graph" else tuple(game.why) if self.tab == "help" else None)
        if panel != self._panel_key:
            self._panel_key = panel
            self._page.fill(C.PANEL, (0, STATS_BOTTOM, PHONE_W, self.height))
            self._paint_panel(self._page, game)
        if stats != self._stats_key:
            self._stats_key = stats
            self._page.fill(C.PANEL, (0, C.WORLD_AREA_H, PHONE_W, STATS_BOTTOM - C.WORLD_AREA_H))
            self._paint_stats(self._page, game)
        surf.blit(self._page, (0, C.WORLD_AREA_H), (0, C.WORLD_AREA_H, PHONE_W, self.height))

    def _paint_stats(self, surf, game) -> None:
        x0, w, world = self.x0, self.w, game.world
        pygame.draw.line(surf, C.PANEL_LINE, (0, C.WORLD_AREA_H + 1), (PHONE_W, C.WORLD_AREA_H + 1), 3)
        cw = (w - 3 * 12) // 4
        stats = [("rabbit", str(len(world.rabbits)), C.COL_RABBIT), ("fox", str(len(world.foxes)), (200, 96, 30)),
                 ("grass", "%d%%" % round(world.grass_pct()), C.COL_GRASS), (None, "Day %d" % world.day, C.INK)]
        for i, (icon, val, col) in enumerate(stats):
            r = pygame.Rect(x0 + i * (cw + 12), 654, cw, 74)
            self.panel(surf, r, fill=CARD, radius=14, shadow=False)
            if icon:
                ic = self.icons[icon]
                surf.blit(ic, (r.x + 14, r.centery - ic.get_height() // 2))
                self.text(surf, val, 38, col, (r.right - 18, r.centery), bold=True, anchor="midright")
            else:
                self.text(surf, val, 34, col, r.center, bold=True, anchor="center")

    def _paint_panel(self, surf, game) -> None:
        x0, w = self.x0, self.w
        for b in self.buttons:
            down = self.pressed == b.id
            if b.id.startswith("tab_"):
                on = b.id[4:] == self.tab
                if on:
                    pygame.draw.rect(surf, C.ACCENT, (b.rect.x + 14, b.rect.bottom - 8, b.rect.w - 28, 8), border_radius=4)
                self.text(surf, b.label, 32, C.ACCENT_DARK if on else C.INK_SOFT, b.rect.center, bold=True, anchor="center")
                continue
            accent = (b.id == "play" and not game.playing) or b.id == "tool_" + game.tool
            label = "Pause" if b.id == "play" and game.playing else b.label
            self._face(surf, b.rect, label, C.ACCENT if accent else C.PANEL_DARK, (255, 255, 255) if accent else C.INK,
                       34 if b.rect.y < 860 else 32, self.icons.get(b.icon) if b.icon else None, down,
                       ring=b.id == "tool_" + game.tool)
        pygame.draw.line(surf, C.PANEL_LINE, (x0, 953), (x0 + w, 953), 2)
        getattr(self, "_tab_" + self.tab)(surf, game)

    def _tab_tools(self, surf, game) -> None:
        tip = touch_words([t for t in TOOLS if t[0] == game.tool][0][2])
        y = max(b.rect.bottom for b in self.buttons) + 26
        for ln in wrap(tip, self.fonts.get(28), self.w - 20):
            self.text(surf, ln, 28, C.INK_SOFT, (PHONE_W // 2, y), anchor="midtop")
            y += 36

    def _tab_rules(self, surf, game) -> None:
        rows = [(pid, title, lo, hi) for pid, title, lo, hi, _, _ in PARAMS] + [("speed", "Speed", "Slow", "Fast")]
        for pid, title, lo, hi in rows:
            sl = self.sliders[pid]
            sl.value = game.speed if pid == "speed" else getattr(game.params, pid)
            shown = "%gx" % sl.value if pid == "speed" else "×%.2f" % sl.value if sl.value != 1.0 else "normal"
            left, right, y = sl.rect.x - 18, sl.rect.right + 18, sl.rect.y - 56
            self.text(surf, title, 32, C.INK, (left, y), bold=True)
            self.text(surf, shown, 26, C.ACCENT_DARK, (right, y + 5), bold=True, anchor="topright")
            self._draw_slider(surf, sl, ticks=pid == "speed")
            self.text(surf, lo, 24, C.INK_SOFT, (left, sl.rect.bottom + 20))
            self.text(surf, hi, 24, C.INK_SOFT, (right, sl.rect.bottom + 20), anchor="topright")

    def _tab_graph(self, surf, game) -> None:
        r = self.panel_rect
        draw_graph(surf, pygame.Rect(0, r.y, PHONE_W, min(r.h, 640)), game.world.history, self.fonts, scale=2)

    def _tab_help(self, surf, game) -> None:
        r = self.panel_rect
        for size in range(32, 21, -1):      # the biggest text that fits
            f, step = self.fonts.get(size), round(size * 1.25)
            now = [wrap(m, f, r.w - 40) for m in game.why]
            rules = [wrap(touch_words(m), f, r.w - 40) for m in HELP_GUIDE]
            if sum(len(b) * step + 8 for b in now + rules) + 2 * (step + 12) <= r.h:
                break
        y = r.y
        for title, blocks, ink in (("What is happening?", now, C.INK), ("How it works", rules, C.INK_SOFT)):
            self.text(surf, title, size + 1, C.ACCENT_DARK, (r.x, y), bold=True)
            y += step + 6
            for lines in blocks:
                pygame.draw.circle(surf, C.ACCENT, (r.x + 12, y + step // 2), 6)
                for ln in lines:
                    self.text(surf, ln, size, ink, (r.x + 34, y))
                    y += step
                y += 8
            y += 6

    def _tab_more(self, surf, game) -> None:
        y = max(b.rect.bottom for b in self.buttons) + 30
        self.text(surf, "World #%d   ·   Tiny Ecosystem v%s" % (game.world.seed, VERSION), 28, C.INK_SOFT,
                  (PHONE_W // 2, y), anchor="midtop")

    # ------------------------------------------------------------ over the meadow
    def draw_world_overlays(self, surf, game) -> None:
        run = game.run
        if run is not None:
            r = pygame.Rect(16, 12, PHONE_W - 32, 112)
            self.panel(surf, r, radius=16)
            size = 30
            while size > 22 and self.fonts.get(size, True).size(run.challenge.goal)[0] > r.w - 40:
                size -= 1
            self.text(surf, run.challenge.goal, size, C.INK, (r.x + 20, r.y + 14), bold=True)
            label = self.text(surf, "Day %d / %d" % (run.days, run.challenge.days), 28, C.INK, (r.right - 20, r.y + 62),
                              bold=True, anchor="topright")
            bar = pygame.Rect(r.x + 20, r.y + 70, label.x - r.x - 44, 20)
            pygame.draw.rect(surf, (226, 220, 202), bar, border_radius=10)
            pygame.draw.rect(surf, C.ACCENT, (bar.x, bar.y, max(20, int(bar.w * run.progress)), bar.h), border_radius=10)
        a = game.selected_animal()
        if a is not None:
            self._draw_inspector(surf, game, a)

    def _draw_inspector(self, surf, game, a) -> None:
        cfg = game.world.cfg
        fx, fy = game.renderer.feet(a)
        ax, ay = fx + game.renderer.ox, fy + game.renderer.oy
        r = pygame.Rect(0, 0, 370, 206)
        r.topleft = (ax + 40, ay - 150)
        if r.right > PHONE_W - 8:
            r.right = ax - 40
        r.clamp_ip(pygame.Rect(8, 8 if game.run is None else 134, PHONE_W - 16, C.WORLD_AREA_H - 16))
        r.bottom = min(r.bottom, C.WORLD_AREA_H - 8)
        self.panel(surf, r, radius=16)
        rabbit = a.kind == "rabbit"
        self.text(surf, "%s #%d" % ("Rabbit" if rabbit else "Fox", a.id), 34, C.COL_RABBIT if rabbit else (200, 96, 30),
                  (r.x + 20, r.y + 12), bold=True)
        self.text(surf, "Age: %d days" % a.age, 28, C.INK, (r.x + 20, r.y + 58))
        maxe = cfg.rabbit_max_energy if rabbit else cfg.fox_max_energy
        self.text(surf, "Energy", 28, C.INK, (r.x + 20, r.y + 98))
        bar = pygame.Rect(r.x + 130, r.y + 108, r.w - 154, 18)
        frac = max(0.0, min(1.0, a.energy / maxe))
        pygame.draw.rect(surf, (226, 220, 202), bar, border_radius=9)
        pygame.draw.rect(surf, (110, 180, 80) if frac > 0.3 else (214, 90, 60), (bar.x, bar.y, max(12, int(bar.w * frac)), bar.h),
                         border_radius=9)
        pygame.draw.circle(surf, STATUS_COLORS.get(a.status, (150, 150, 160)), (r.x + 32, r.y + 164), 11)
        self.text(surf, a.status, 28, C.INK, (r.x + 54, r.y + 145), bold=True)

    def draw_graph(self, surf, game, mouse=NOWHERE) -> None:
        """The graph lives on its own tab; only the 'Saved' message is drawn here."""
        toast = game.toast
        if toast and self.now < toast[1]:
            f = self.fonts.get(28, True)
            lines = wrap(toast[0].replace("Downloaded ", "Downloaded: "), f, PHONE_W - 120)
            r = pygame.Rect(0, 0, max(f.size(l)[0] for l in lines) + 48, len(lines) * 38 + 24)
            r.midbottom = (PHONE_W // 2, C.WORLD_AREA_H - 20)
            pygame.draw.rect(surf, C.INK, r, border_radius=22)
            for i, ln in enumerate(lines):
                self.text(surf, ln, 28, (255, 255, 255), (r.centerx, r.y + 11 + i * 38), bold=True, anchor="midtop")

    def draw_tooltip(self, surf, game, mouse) -> None:
        pass

    # ------------------------------------------------------------ dialogs
    def _card(self, surf, title, parts, title_color=C.INK, top=None) -> None:
        """Stack parts down a full-width card. A part is (height, draw(rect)); the card is centred unless top is given."""
        r = pygame.Rect(PAD + 6, 0, PHONE_W - 2 * PAD - 12, 118 + sum(h for h, _ in parts) + 24)
        r.y = top if top is not None else max(10, (self.height - r.h) // 2)
        self.panel(surf, r, radius=26)
        self.text(surf, title, 48, title_color, (r.centerx, r.y + 32), bold=True, anchor="midtop")
        y = r.y + 118
        for h, draw in parts:
            draw(pygame.Rect(r.x + 36, y, r.w - 72, h))
            y += h

    def _para(self, surf, s, size=31, color=C.INK, bold=False, gap=20):
        f, step = self.fonts.get(size, bold), round(size * 1.28)
        lines = wrap(s, f, PHONE_W - 2 * PAD - 84)

        def draw(r):
            for i, ln in enumerate(lines):
                self.text(surf, ln, size, color, (r.centerx, r.y + i * step), bold=bold, anchor="midtop")
        return len(lines) * step + gap, draw

    def _row(self, surf, items, h=104, gap=20, size=32):
        def draw(r):
            bw = (r.w - 16 * (len(items) - 1)) // len(items)
            for i, (bid, label, accent) in enumerate(items):
                br = pygame.Rect(r.x + i * (bw + 16), r.y, bw, h)
                self._face(surf, br, label, C.ACCENT if accent else C.PANEL_DARK, (255, 255, 255) if accent else C.INK, size)
                self.modal_buttons.append((bid, br))
        return h + gap, draw

    def _modal_intro(self, surf, game, mouse) -> None:
        self._card(surf, "Welcome to Tiny Ecosystem!", [
            self._para(surf, "Rabbits eat grass. Foxes hunt rabbits.", 34, bold=True, gap=26),
            self._para(surf, "Hungry rabbits search for greener spots. If they find no food, they starve.", color=C.INK_SOFT),
            self._para(surf, "A hungry fox that spots a rabbit chases it. The rabbit runs, and a running rabbit can't eat.",
                       color=C.INK_SOFT),
            self._para(surf, "Babies need two grown-up, well-fed animals close together.", color=C.INK_SOFT),
            self._para(surf, "Tap an animal to see how it is doing. Open the Rules tab to change how the meadow works.",
                       color=C.INK_SOFT, gap=26),
            self._para(surf, "Can you keep the meadow in balance?", 34, bold=True, gap=34),
            self._row(surf, [("start", "Let's go!", True), ("menu", "Challenges", False)]),
        ])

    def _modal_menu(self, surf, game, mouse) -> None:
        def challenge(ch):
            f = self.fonts.get(28)
            lines = wrap(ch.goal, f, PHONE_W - 2 * PAD - 84 - 240)
            h = max(150, 74 + len(lines) * 36 + 16)

            def draw(r):
                card = pygame.Rect(r.x, r.y, r.w, h)
                self.panel(surf, card, fill=CARD, radius=18, shadow=False)
                self.text(surf, "%d. %s" % (ch.id, ch.title), 34, C.INK, (card.x + 22, card.y + 18), bold=True)
                for i, ln in enumerate(lines):
                    self.text(surf, ln, 28, C.INK_SOFT, (card.x + 22, card.y + 68 + i * 36))
                br = pygame.Rect(card.right - 190, card.centery - 50, 168, 96)
                self._face(surf, br, "Start", C.ACCENT, (255, 255, 255))
                self.modal_buttons.append(("c%d" % ch.id, br))
            return h + 20, draw
        self._card(surf, "Challenges", [challenge(ch) for ch in CHALLENGES] + [
            (12, lambda r: None), self._row(surf, [("freeplay", "Free play", False), ("close", "Back", False)])])

    def _modal_outcome(self, surf, game, mouse) -> None:
        run, ch = game.run, game.run.challenge
        won = run.status == "won"
        parts = [self._para(surf, ch.title, 36, bold=True)]
        if won:
            parts.append(self._para(surf, "You kept the meadow alive for %d days. Nicely balanced!" % ch.days, 34, gap=34))
        else:
            parts.append(self._para(surf, "%s It happened on day %d." % (run.reason, game.world.day), 34))
            parts.append(self._para(surf, "Hint: " + ch.hint, 30, C.INK_SOFT, gap=34))
        parts += [self._row(surf, [("retry", "Try again", True)]),
                  self._row(surf, [("menu", "Challenges", False), ("freeplay", "Keep playing", False)])]
        self._card(surf, "Challenge complete!" if won else "Not this time...", parts, C.ACCENT_DARK if won else (176, 80, 50))

    def _modal_end(self, surf, game, mouse) -> None:
        self._card(surf, "The meadow is empty", [
            self._para(surf, "On day %d every rabbit and fox was gone, and the grass grew back with nothing to eat it."
                       % game.world.day, 34),
            self._para(surf, "Try more rabbits, fewer foxes, or a lower Fox Hunger.", 30, C.INK_SOFT, gap=34),
            self._row(surf, [("end_restart", "Restart", True)]),
            self._row(surf, [("end_new", "New world", False), ("close", "Close", False)])])

    def _modal_setup(self, surf, game, mouse) -> None:
        spec = game.spec

        def slider(sid, title, lo, hi, integer, shown):
            def draw(r):
                sl = Slider("s_" + sid, pygame.Rect(r.x + 24, r.y + 56, r.w - 48, 24), lo, hi, integer=integer)
                sl.value = spec[sid]
                if self.dragging and self.dragging.id == sl.id:
                    self.dragging = sl
                self.modal_sliders[sl.id] = sl
                self.text(surf, title, 32, C.INK, (r.x, r.y), bold=True)
                self.text(surf, shown, 34, C.ACCENT_DARK, (r.right, r.y - 2), bold=True, anchor="topright")
                self._draw_slider(surf, sl, ticks=True)
            return 112, draw
        presets = [("p_" + p[0], p[1], False) for p in PRESETS]
        self._card(surf, "Set up your meadow", [
            self._row(surf, presets[:2], 76, 14, 30), self._row(surf, presets[2:], 76, 24, 30),
            slider("rabbits", "Rabbits at the start", 0, 100, True, str(spec["rabbits"])),
            slider("foxes", "Foxes at the start", 0, 30, True, str(spec["foxes"])),
            slider("grass", "Grass at the start", 0.1, 1.0, False, "%d%%" % round(spec["grass"] * 100)),
            self._row(surf, [("dice", "New world", False), ("reset", "Defaults", False), ("start", "Start!", True)], 96, 0),
        ], top=C.WORLD_AREA_H + 6)          # below the meadow, so you can watch it change


def touch_words(s: str) -> str:
    return s.replace("Click", "Tap").replace("click", "tap")
