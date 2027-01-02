"""Touch audit: tap the centre of EVERY button / field on every screen.\n\nRun: xvfb-run -a python3 tests/touch_audit.py"""
import os, sys
from pathlib import Path

os.environ["KIVY_NO_ARGS"] = "1"
from kivy.config import Config
Config.set("graphics", "width", "360"); Config.set("graphics", "height", "760"); Config.set("graphics", "resizable", "0")
Config.set("kivy", "log_level", "error")

HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parent if (HERE.parent / "main.py").is_file() else HERE
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from kivy.clock import Clock
from kivy.base import EventLoop
from kivy.core.window import Window
from kivy.input.providers.mouse import MouseMotionEvent
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
import main as M
import celnav_scenarios as scn
from ui_widgets import NumField, Btn

if os.environ.get("CELNAV_SLOW"):
    import time as _t
    _idle = EventLoop.idle
    EventLoop.idle = lambda: (_t.sleep(0.045), _idle())[1]

app = M.CelNavApp(); app.sync = True
consumer = []
_orig_bb = ButtonBehavior.on_touch_down
def bb(self, touch):
    r = _orig_bb(self, touch)
    if r: consumer.append(self)
    return r
ButtonBehavior.on_touch_down = bb
_orig_w = Widget.on_touch_down
def wd(self, touch):
    if self.disabled and self.collide_point(*touch.pos):
        consumer.append(self); return True
    return _orig_w(self, touch)
Widget.on_touch_down = wd

def pump(n=6):
    for _ in range(n): Clock.tick(); EventLoop.idle()
def settle(max_frames=120):
    import time
    for _ in range(max_frames):
        if not app.sm.transition.is_active:
            break
        time.sleep(0.01); Clock.tick(); EventLoop.idle()
    pump(3)
def tap(x, y):
    consumer.clear()
    t = MouseMotionEvent('mouse', 1, (x / Window.width, y / Window.height)); t.is_touch = True
    EventLoop.post_dispatch_input('begin', t)
    import time
    for _ in range(8):
        time.sleep(0.02); Clock.tick(); EventLoop.idle()
    first = consumer[0] if consumer else None
    EventLoop.post_dispatch_input('end', t); pump(2)
    return first
def interactive(screen):
    out = []
    for w in screen.walk():
        if w is screen: continue
        if isinstance(w, (NumField, Btn)) and not w.disabled and w.parent is not None and w.opacity > 0.5 and w.height > 0:
            out.append(w)
    return out
def dp_(v):
    from kivy.metrics import dp; return dp(v)

def audit(name, screen):
    bad = []; n = 0
    sv = getattr(screen, "sv", None)
    for w in interactive(screen):
        n += 1
        if sv is not None:
            try: sv.scroll_to(w, padding=dp_(120), animate=False)
            except Exception: pass
            pump(2)
        cx, cy = w.to_window(w.center_x, w.center_y)
        if not (5 < cy < Window.height - 5): continue
        who = tap(cx, cy)
        app.keypad.dismiss(); app.star_picker().dismiss(animation=False)
        app.screens["settings"]._solar_modal.dismiss(animation=False); pump(2)
        if who is not w:
            bad.append((getattr(w, 'text', w.__class__.__name__)[:22], int(cy), (getattr(who, 'text', None) or who.__class__.__name__) if who else "none"))
        if app.sm.current != screen.name:
            app.go_home(); settle(); app.sm.current = screen.name; settle()
    print("%-10s %3d buttons/fields tested, %2d issues" % (name, n, len(bad)))
    for b in bad[:12]: print("      SWALLOWED/wrong:", b)
    return bad
def run(dt):
    pump(10); allbad = []
    for sid, mode in (("M1-4", "single"), ("M1-1", "single"), ("M2-A", "fix2"), ("M3-B", "meridian"), ("M4-A", "polar"), ("M6-A", "multi")):
        sc = scn.get_scenario(sid); app.open_scenario(sc); settle()
        allbad += audit("%s/%s" % (mode, sid), app.screens[mode]); app.leave_test_mode(); app.go_home(); settle()
    app.open_menu("lan"); settle(); allbad += audit("lan", app.screens["lan"]); app.go_home(); settle()
    app.open_menu("settings"); settle(); allbad += audit("settings", app.screens["settings"]); app.go_home(); settle()
    app.open_scenario(scn.get_scenario("M7-A")); settle(); allbad += audit("finder", app.screens["finder"]); app.leave_test_mode(); app.go_home(); settle()
    app.open_menu("tests"); settle(); allbad += audit("tests", app.screens["tests"]); app.go_home(); settle()
    app.open_menu("about"); settle(); allbad += audit("about", app.screens["about"]); app.go_home(); settle()
    print("TOTAL ISSUES:", len(allbad)); app.stop(); sys.exit(0)
app.bind(on_start=lambda *_: Clock.schedule_once(run, 0.8)); app.run()
