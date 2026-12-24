"""Headless smoke test of the phone layout: every tab, dialog and control, at several screen shapes."""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame, config as C
from main import Game
from ui.phone import PHONE_MIN_H, TABS, phone_size
pygame.init()
E = pygame.event.Event

for shape in ((390, 664), (390, 844), (360, 560), (820, 1180)):
    g = Game(pygame.display.set_mode((C.WINDOW_W, C.WINDOW_H)), C.load_config())
    size = phone_size(*shape); g.set_layout(size)
    assert g.screen.get_size() == size and size[1] >= PHONE_MIN_H and g.ui.touch
    page = pygame.Rect((0, 0), size)

    def click(pos):
        g.handle_event(E(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)); g.handle_event(E(pygame.MOUSEBUTTONUP, pos=pos, button=1))
        g.apply_ui_actions(); g.update(1 / 60); g.draw()

    def btn(bid): return [b for b in g.ui.buttons if b.id == bid][0].rect.center
    def dialog(bid): return dict(g.ui.modal_buttons)[bid].center

    def check(rects, what):
        for i, r in enumerate(rects):
            assert page.contains(r), (shape, what, "off the page", r)
            assert r.h >= 70 and r.w >= 100, (shape, what, "too small for a finger", r)
            assert r.collidelist(rects[i + 1:]) < 0, (shape, what, "overlap", r)

    g.draw()
    for tab, _ in TABS:
        click(btn("tab_" + tab)); assert g.ui.tab == tab
        check([b.rect for b in g.ui.buttons], tab)
        assert all(page.contains(s.rect.inflate(0, 90)) for s in g.ui.sliders.values()), (shape, tab)
    for name in ("intro", "menu", "setup", "end"):
        g.open_modal(name); g.draw(); check([r for _, r in g.ui.modal_buttons], name)
    g.open_modal("menu"); g.draw(); click(dialog("c1")); assert g.run is not None and g.modal is None
    click(btn("play")); g.run.status = "lost"; g.run.reason = "There are fewer than 10 rabbits."
    g.open_modal("outcome"); g.draw(); check([r for _, r in g.ui.modal_buttons], "outcome"); click(dialog("freeplay")); assert g.run is None
    click(btn("play")); assert not g.playing

    click(btn("tab_tools")); click(btn("tool_rabbit")); n = len(g.world.rabbits); click((300, 300)); assert len(g.world.rabbits) == n + 1
    click(btn("tool_inspect")); a = g.world.foxes[0]; x, y = g.renderer.feet(a); click((int(x + g.renderer.ox), int(y + g.renderer.oy - 11)))
    assert g.selected is not None
    d = g.world.day; click(btn("step")); assert g.world.day == d + 1
    click(btn("tab_rules")); sl = g.ui.sliders["fox_hunger"]
    click((sl.rect.right, sl.rect.centery + 30)); assert g.params.fox_hunger == 1.5            # a sloppy tap still counts
    click(btn("reset_rules")); assert g.params.fox_hunger == 1.0
    sp = g.ui.sliders["speed"]; click((sp.rect.right, sp.rect.centery)); assert g.speed == 8.0
    click(btn("tab_tools")); click((sp.rect.x, sp.rect.centery)); assert g.speed == 8.0          # hidden sliders are out of reach
    click(btn("tab_more")); click(btn("setup")); s = g.ui.modal_sliders["s_foxes"]; click((s.rect.right, s.rect.centery)); assert len(g.world.foxes) == 30
    click(dialog("start")); assert g.playing and g.modal is None
    # turning the phone keeps the game going
    w, day = g.world, g.world.day
    g.set_layout((C.WINDOW_W, C.WINDOW_H)); g.draw(); assert not g.ui.touch and g.world is w
    g.set_layout(size); g.draw(); assert g.ui.touch and g.world is w and g.world.day == day
print("PHONE OK")
