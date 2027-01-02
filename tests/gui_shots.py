"""Headless GUI walkthrough: xvfb-run -a python3 tests/gui_shots.py. Saves PNGs to <project>/shots"""
import os, sys, shutil, traceback
from pathlib import Path

os.environ["KIVY_NO_ARGS"] = "1"
from kivy.config import Config
Config.set("graphics", "width", "360"); Config.set("graphics", "height", "760"); Config.set("graphics", "resizable", "0")
Config.set("kivy", "log_level", "warning")

HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parent if (HERE.parent / "main.py").is_file() else HERE
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from kivy.clock import Clock
from kivy.core.window import Window
import main as M
import celnav_scenarios as scn

from kivy.base import EventLoop
from kivy.input.providers.mouse import MouseMotionEvent

def real_tap(x, y):
    """A real touch (down+up) at window coordinates, the way a finger arrives."""
    t = MouseMotionEvent('mouse', 1, (x / Window.width, y / Window.height)); t.is_touch = True
    EventLoop.post_dispatch_input('begin', t); Clock.tick(); EventLoop.idle()
    EventLoop.post_dispatch_input('end', t); Clock.tick(); EventLoop.idle()

OUT = os.environ.get("CELNAV_SHOTS_DIR", str(APP_DIR / "shots"))
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT, exist_ok=True)
app = M.CelNavApp(); app.sync = True
steps = []; errors = []

def _capture_widget(app, out_png):
    target = getattr(app, "root", None)
    if target is None and Window.children:
        target = Window.children[0]
    if target is not None and hasattr(target, "export_to_png"):
        target.export_to_png(out_png)
        return
    tmp = os.path.join(os.path.dirname(out_png), "tmp.png")
    p = Window.screenshot(name=tmp)
    os.replace(p, out_png)

def shot(name):
    def _f(a):
        for _ in range(5):
            Clock.tick(); EventLoop.idle()
        _capture_widget(a, os.path.join(OUT, name + ".png"))
    return _f

def step(fn, delay=0.4):
    steps.append((fn, delay))

def scroll(screen_name, y):
    def _f(a): a.screens[screen_name].sv.scroll_y = y
    return _f

def run_steps(dt):
    if not steps:
        app.stop(); return
    fn, delay = steps.pop(0)
    try:
        fn(app)
    except Exception:
        errors.append(traceback.format_exc()); print(errors[-1])
    Clock.schedule_once(run_steps, delay)

step(lambda a: None, 1.2)
step(shot("01_home"))
step(lambda a: a.open_scenario(scn.get_scenario("M1-1")))
step(shot("02_single_form"))
step(scroll("single", 0.0))
step(lambda a: a.screens["single"].cards[0].fields()[0].on_release(), 0.5)
step(shot("03_keypad"))
step(lambda a: a.keypad.dismiss())
step(lambda a: a.screens["single"].submit(), 0.8)
step(shot("04_single_result"))
step(lambda a: a.go_home())
step(lambda a: a.open_scenario(scn.get_scenario("M2-A")))
step(shot("05_fix2_form"))
step(lambda a: a.screens["fix2"].submit(), 0.8)
step(shot("06_fix2_result"))
step(lambda a: setattr(a.result.sv, "scroll_y", 0.0))
step(shot("07_fix2_result_bottom"))

def toggle(a):
    for w in a.result.col.children:
        txt = (getattr(w, "text", "") or "").lower()
        if isinstance(w, M.Btn) and "detail" in txt:
            w.dispatch("on_release"); return
    raise RuntimeError("detail button not found")

step(toggle)
step(lambda a: setattr(a.result.sv, "scroll_y", 0.0))
step(shot("07b_detail_output"))
step(lambda a: a.go_home())
step(lambda a: a.open_scenario(scn.get_scenario("M6-C")))
step(lambda a: a.screens["multi"].submit(), 0.8)
step(shot("08_multi_result"))
step(lambda a: a.go_home())
step(lambda a: a.open_scenario(scn.get_scenario("M7-A")))
step(shot("09_finder_rows"))
step(lambda a: a.screens["finder"]._tab("pairs"))
step(shot("10_finder_pairs"))
step(lambda a: a.screens["finder"]._tab("triples"))
step(shot("11_finder_triples"))
step(lambda a: a.leave_test_mode())
step(lambda a: a.go_home())
step(lambda a: a.open_menu("tests"))
step(lambda a: a.screens["tests"].run_all(), 1.0)
step(shot("12_testcenter"))
step(lambda a: a.screens["tests"].seg.select(4))
step(shot("12b_testcenter_menu4"))
step(lambda a: a.open_menu("settings"))
step(shot("13_settings"))
step(lambda a: a.go_home())
step(lambda a: a.open_menu("selftest"), 1.0)
step(shot("14_selftest"))
step(lambda a: a.go_home())
step(lambda a: a.open_menu("about"))
step(shot("16_about"))
step(lambda a: a.go_home())
step(lambda a: a.open_menu("fix2"))
step(lambda a: a.screens["fix2"].cards[0].star_btn.dispatch("on_release") or None)
step(lambda a: a.star_picker().present(lambda i: None, 4), 0.6)

def check_order(a):
    rows = [w for w in a.star_picker().box.children if hasattr(w, "c")][::-1]
    hems = [w.c['hem'] for w in rows]
    south = {"S", "G"}
    north = {"N", "K"}
    if any(h in south for h in hems) and any(h in north for h in hems):
        first_s = next(i for i, h in enumerate(hems) if h in south)
        last_n = len(hems) - 1 - next(i for i, h in enumerate(reversed(hems)) if h in north)
        if first_s < last_n:
            raise AssertionError("southern star listed before northern: %s" % hems)
    if len(rows) != 26 or set(hems[:7]) - north:
        raise AssertionError("star list order unexpected: %s" % hems)

step(check_order)
step(shot("15_starpicker"))
step(lambda a: setattr(a.star_picker().sv, "scroll_y", 0.45))
step(shot("15b_starpicker_south"))
step(lambda a: a.star_picker().dismiss(animation=False))

def home_touch(a):
    from ui_screens import MenuCard
    expect = {
        "Test Center": "tests",
        "About": "about",
    }
    home = a.screens["home"]
    targets = []
    for w in home.walk():
        if isinstance(w, MenuCard):
            targets.append((w, None))
        elif w.__class__.__name__ == "Btn" and getattr(w, "text", "") in expect:
            targets.append((w, expect[w.text]))
    if len(targets) != 10:
        raise AssertionError("Expected 10 home buttons, found %d" % len(targets))
    for w, want in targets:
        a.go_home()
        for _ in range(14):
            Clock.tick(); EventLoop.idle()
        home.sv.scroll_y = 1
        Clock.tick()
        cx, cy = w.to_window(w.center_x, w.center_y)
        if not (0 < cy < Window.height):
            home.sv.scroll_to(w, animate=False); Clock.tick()
            cx, cy = w.to_window(w.center_x, w.center_y)
        before = a.sm.current
        real_tap(cx, cy)
        for _ in range(14):
            Clock.tick(); EventLoop.idle()
        if a.sm.current == before:
            raise AssertionError("Touch unresponsive: %s (y=%d)" % (getattr(w, 'text', w), cy))
        if want and a.sm.current != want:
            raise AssertionError("%s opened wrong screen: %s" % (want, a.sm.current))
    a.go_home()

step(home_touch, 0.6)

def finder_transfer(a):
    import celnav_scenarios as S2
    a.go_home()
    a.open_scenario(S2.get_scenario("M7-A"))
    f = a.screens["finder"]
    for _ in range(4): Clock.tick()
    opt = f.data['triples'][0]
    f.transfer(opt, 'multi')
    form = a.screens["multi"]
    for c in form.cards:
        if c.est_hs is None or not c.hs.d.text_value:
            raise AssertionError("Hs was not transferred")
    form.submit()
    res = a.result.ctx['out']['result']
    d = S2._dist_nm(res['lat'], res['lon'], 41.0, 28.0)
    if d > 0.2:
        raise AssertionError("transferred Hs did not fix to DR: %.2f NM" % d)
    print("finder->multi check: %.3f NM" % d)

step(finder_transfer, 0.8)
step(shot("17_finder_transfer_result"))
step(lambda a: a.go_back(), 0.6)
step(lambda a: setattr(a.screens["multi"].sv, "scroll_y", 1.0))
step(shot("18_multi_form_with_transferred_hs"))
step(lambda a: a.leave_test_mode())
step(lambda a: a.go_home())

def check_fixes(a):
    """GUI side of the art. horizon, meridian DR and LOP mark fixes."""
    own = dict(a.settings)
    form = a.screens["single"]
    try:
        for art, limit in ((1, 130), (0, 90)):
            a.settings["art_hor"] = art
            a.go_home(); a.open_menu("single")
            if form.cards[0].hs.max_deg != limit:
                raise AssertionError("Hs limit should be %d" % limit)
    finally:
        a.settings = own
    a.go_home()
    a.open_scenario(scn.get_scenario("M3-B"))
    a.screens["meridian"].submit()
    res = a.result.ctx['out']['result']
    a.settings["lon"] = 5.0
    a.result.set_dr(res, M.Btn(""))
    if a.settings["lon"] != 5.0 or a.settings["lat"] != res["lat"]:
        raise AssertionError("meridian must set latitude only")
    a.leave_test_mode(); a.go_home()
    a.open_scenario(scn.get_scenario("M6-C"))
    a.screens["multi"].submit()
    if any(l["bad"] for l in a.result.ctx['out']['result']['lops']):
        raise AssertionError("3 LOPs: no single sight may be marked")
    a.leave_test_mode(); a.go_home()
    print("fix checks OK")

step(check_fixes, 0.8)

def on_start(*_):
    Clock.schedule_once(run_steps, 0.8)

app.bind(on_start=on_start)
app.run()
print("DONE errors=%d" % len(errors)); sys.exit(1 if errors else 0)
