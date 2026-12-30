"""CELNAV PRO 4.0 — phone interface (Kivy).

Screens live in ui_screens.py, widgets in ui_widgets.py / ui_parts.py, the
calculation core in celnav_core.py (driven through celnav_service.py) and the
guided tests in celnav_scenarios.py."""
import os
import threading
import traceback

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import NoTransition, ScreenManager, SlideTransition
from kivy.utils import platform

import json as _json
import ui_widgets as _uw
try:
    _cands = [
        os.path.join(os.getcwd(), "settings.json"),
        os.path.join(os.path.expanduser("~"), ".celnavpro", "settings.json"),
    ]
    if os.getenv("APPDATA"):
        _cands.append(os.path.join(os.getenv("APPDATA"), "celnavpro", "settings.json"))
    if platform == "android":
        try:
            from jnius import autoclass
            _act = autoclass("org.kivy.android.PythonActivity").mActivity
            _cands.insert(0, os.path.join(_act.getFilesDir().getAbsolutePath(), "settings.json"))
        except Exception:
            pass
        _cands.extend([
            "/data/user/0/org.celnav.celnavpro/files/settings.json",
            "/data/data/org.celnav.celnavpro/files/settings.json",
        ])
    for _cand in _cands:
        if _cand and os.path.exists(_cand):
            with open(_cand, "r", encoding="utf-8") as _f:
                _uw.apply_theme(bool(_json.load(_f).get("night_red", 0)))
            break
except Exception:
    pass
if platform not in ('android', 'ios'):
    Window.size = (410, 820)
import celnav_service as sv
from ui_screens import (FORMS, AboutScreen, FinderScreen, HomeScreen, LanForm, ResultScreen,
                        SelfTestScreen, SettingsScreen, SightForm, TestCenter)
from ui_parts import StarPicker
from ui_widgets import (ACCENT, BAR, BG, CARD2, ERR, OK, TEXT, WARN, Btn, Keypad, Lbl,
                        NumField, fs)
from kivy.uix.label import Label

def android_insets():
    """(top_px, bottom_px) occupied by the status / navigation bars.

    Android 15+ draws apps edge-to-edge: content reaches under the status bar and
    under the gesture/navigation bar.  Buttons placed in that bottom strip are the
    ones the system steals touches from, so the whole UI is lifted above it.
    Falls back to typical values when the real insets cannot be read."""
    if platform != "android":
        return 0, 0
    try:
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        view = act.getWindow().getDecorView()
        ins = view.getRootWindowInsets()
        if ins is not None:
            Type = autoclass("android.view.WindowInsets$Type")
            sb = ins.getInsets(Type.systemBars() | Type.displayCutout())
            top, bottom = int(sb.top), int(sb.bottom)
            if top or bottom:
                return top, bottom
    except Exception:
        pass
    return int(dp(26)), int(dp(48))


class AppBar(BoxLayout):
    def __init__(self, app, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(54),
                         padding=[dp(6), 0, dp(6), 0], spacing=dp(4), **kw)
        from kivy.graphics import Color, Rectangle
        with self.canvas.before:
            Color(*BAR)
            self._r = Rectangle()
        self.bind(pos=lambda w, v: setattr(self._r, "pos", w.pos),
                  size=lambda w, v: setattr(self._r, "size", w.size))
        self.back = Btn("\u2190", kind="ghost", size=22, height=48, size_hint_x=None, width=dp(52))
        self.back.bind(on_release=lambda *_: app.go_back())
        self.title = Label(text=sv.APP_NAME, font_size=fs(18), bold=True, color=TEXT, halign="left",
                           valign="middle", shorten=True, shorten_from="right")
        self.title.bind(size=lambda w, v: setattr(w, "text_size", w.size))
        self.home = Btn("\u2302", kind="ghost", size=24, height=48, size_hint_x=None, width=dp(52))
        self.home.bind(on_release=lambda *_: app.go_home())
        for w in (self.back, self.title, self.home):
            self.add_widget(w)
        self.back.size_hint_y = None
        self.home.size_hint_y = None

    def set_top_inset(self, px):
        self.height = dp(54) + px
        self.padding = [dp(6), px, dp(6), 0]

    def set(self, title, at_home):
        self.title.text = title
        self.back.opacity = 0 if at_home else 1
        self.back.disabled = at_home
        self.home.opacity = 0 if at_home else 1
        self.home.disabled = at_home


class CelNavApp(App):
    title = sv.APP_NAME
    sync = False                          # tests set True to run work inline

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"     # only the star search box uses the system keyboard
        self.settings_path = os.path.join(self.user_data_dir, "settings.json")
        self.settings = sv.load_settings(self.settings_path)
        self.apply_night_theme(self.settings.get('night_red', 0))
        self.test_backup = None
        self.stack = []
        self._busy = None
        self._lock = threading.Lock()
        root = FloatLayout()
        self.main = main = BoxLayout(orientation="vertical", size_hint=(1, 1))
        self.bar = AppBar(self)
        self.sm = ScreenManager(transition=SlideTransition(duration=0.16))
        self.keypad = Keypad()
        NumField.keypad = self.keypad
        self.keypad.on_show = self._on_keypad_show
        main.add_widget(self.bar)
        main.add_widget(self.sm)
        main.add_widget(self.keypad)
        root.add_widget(main)
        self.toast_lbl = Label(text="", size_hint=(None, None), font_size=fs(14), color=TEXT, opacity=0,
                               halign="center", valign="middle", padding=(dp(14), dp(10)))
        root.add_widget(self.toast_lbl)
        self.screens = {}
        for mode in FORMS:
            self._add(SightForm(mode))
        self._add(HomeScreen())
        self._add(LanForm())
        self._add(FinderScreen())
        self._add(SettingsScreen())
        self._add(SelfTestScreen())
        self._add(AboutScreen())
        self._add(TestCenter())
        self.result = ResultScreen()
        self._add(self.result)
        self._star_picker = None
        self.sm.current = "home"
        self.screens["home"].dispatch("on_pre_enter")
        if not self.sync:
            Clock.schedule_once(lambda dt: self.star_picker(), 1.0)      # build it while the user reads the menu
        self.bar.set(self.screens["home"].title, True)
        Window.bind(on_keyboard=self._on_key, on_resize=lambda *a: self.apply_insets())
        for delay in (0.2, 0.8, 2.0):                    # the window insets arrive a little after start
            Clock.schedule_once(lambda dt: self.apply_insets(), delay)
        return root

    def apply_insets(self):
        top, bottom = android_insets()
        self.insets = (top, bottom)
        self.bar.set_top_inset(top)
        self.main.padding = [0, 0, 0, bottom]
        scr = self.sm.current_screen
        if hasattr(scr, "on_insets"):
            scr.on_insets(top, bottom)

    def apply_night_theme(self, enabled):
        import ui_widgets as uw
        pal = uw.apply_theme(bool(enabled))
        Window.clearcolor = pal['BG']
        if hasattr(self, 'screens') and 'finder' in self.screens:
            f = self.screens['finder']
            if getattr(f, 'data', None) is not None:
                f.render()

    def _add(self, screen):
        self.screens[screen.name] = screen
        self.sm.add_widget(screen)

    # ---------------------------------------------------------- navigation
    def _goto(self, name, push=True, direction="left"):
        if push and self.sm.current != name:
            self.stack.append(self.sm.current)
        self.keypad.dismiss()
        self.sm.transition.direction = direction
        self.sm.current = name
        scr = self.screens[name]
        self.bar.set(scr.title, name == "home")

    def open_menu(self, target):
        names = {"single", "fix2", "meridian", "polar", "multi", "lan", "finder", "settings",
                 "selftest", "tests", "about"}
        if target in names:
            self._goto(target)

    def go_back(self):
        if self.keypad.field is not None:
            self.keypad.dismiss()
            return
        if self.stack:
            self._goto(self.stack.pop(), push=False, direction="right")
        else:
            self._goto("home", push=False, direction="right")

    def go_home(self):
        self.stack = []
        self._goto("home", push=False, direction="right")

    def open_form(self, mode, sights=None, params=None, scenario=None):
        form = self.screens[mode]
        form.prefill(sights or [], params or {}, scenario)
        self._goto(mode)

    def show_result(self, out, mode, scenario=None, replace=False):
        self.result.show(out, mode, scenario)
        self.result.sv.scroll_y = 1
        if replace:
            self._goto("result", push=False)
        else:
            self._goto("result")

    def _on_key(self, window, key, *args):
        if key == 27:                       # Android back button / Esc
            if self.keypad.field is not None:
                self.keypad.dismiss()
                return True
            if self.stack or self.sm.current != "home":
                self.go_back()
                return True
            return False
        return False

    def star_picker(self):
        """The star list is created once and reused (creating it took ~0.25 s)."""
        if self._star_picker is None:
            self._star_picker = StarPicker()
        return self._star_picker

    def _on_keypad_show(self, field):
        scr = self.sm.current_screen
        if hasattr(scr, "scroll_to_field"):
            scr.scroll_to_field(field)

    # ----------------------------------------------------------- settings
    def save_settings(self, st):
        self.settings = sv.merge_settings(st)
        if self.test_backup is None:
            try:
                sv.save_settings(self.settings, self.settings_path)
            except Exception:
                self.toast("Could not save settings to file", "err")

    def enter_test_mode(self, sc):
        if self.test_backup is None:
            self.test_backup = dict(self.settings)
        self.settings = sv.merge_settings(sc.get('settings'))

    def leave_test_mode(self):
        if self.test_backup is not None:
            self.settings = self.test_backup
            self.test_backup = None
            self.toast("Your own settings have been restored", "ok")
            scr = self.sm.current_screen
            scr.dispatch("on_pre_enter")

    def open_scenario(self, sc):
        mode = sc['mode']
        self.enter_test_mode(sc)
        if mode in FORMS:
            self.open_form(mode, sc['sights'], sc['params'], sc)
        elif mode == "lan":
            self.screens["lan"].prefill(None, sc['params'], sc)
            self._goto("lan")
        elif mode == "selftest":
            self._goto("selftest")
        elif mode in ("finder", "link2", "link6"):
            self.screens["finder"].prefill(None, sc['params'], sc)
            self._goto("finder")
        elif mode.startswith("settings"):
            self.screens["settings"].load(self.settings)
            self._goto("settings")
            self.toast("Test values loaded into form; tap Save to confirm", "ok")

    # --------------------------------------------------------------- async
    def run_async(self, message, fn, done):
        """Run fn off the UI thread (inline when self.sync) and call done(result) on it.

        The "busy" overlay appears only when the work takes longer than 0.35 s;
        short calculations finish without any modal window (a modal with
        open/close animations added ~0.2 s to every button press)."""
        if self.sync:
            done(fn())
            return
        self._busy_ev = Clock.schedule_once(lambda dt: self._show_busy(message), 0.35)

        def work():
            try:
                with self._lock:
                    res = fn()
                err = None
            except Exception:
                res, err = None, traceback.format_exc()

            def finish(dt):
                self._hide_busy()
                if err:
                    self.toast("Calculation error: " + err.strip().splitlines()[-1], "err")
                else:
                    done(res)
            Clock.schedule_once(finish, 0)
        threading.Thread(target=work, daemon=True).start()

    def _show_busy(self, message):
        if self._busy is None:
            v = ModalView(size_hint=(0.7, None), height=dp(90), auto_dismiss=False,
                          background_color=(0, 0, 0, 0.55))
            v.add_widget(Label(text=message, font_size=fs(17), color=TEXT))
            self._busy = v
        self._busy.children[0].text = message
        self._busy.open(animation=False)
        self._busy_open = True

    def _hide_busy(self):
        ev = getattr(self, "_busy_ev", None)
        if ev is not None:
            ev.cancel()
            self._busy_ev = None
        if self._busy is not None and getattr(self, "_busy_open", False):
            self._busy.dismiss(animation=False)
            self._busy_open = False

    def toast(self, msg, kind="warn"):
        col = {"ok": OK, "warn": WARN, "err": ERR}.get(kind, WARN)
        t = self.toast_lbl
        t.text = msg
        t.color = (1, 1, 1, 1)
        t.text_size = (Window.width - dp(48), None)
        t.texture_update()
        t.size = (min(Window.width - dp(24), t.texture_size[0] + dp(28)), t.texture_size[1] + dp(20))
        t.pos = ((Window.width - t.width) / 2, dp(90) + (self.keypad.height or 0))
        t.canvas.before.clear()
        from kivy.graphics import Color, RoundedRectangle
        with t.canvas.before:
            Color(*[c * 0.85 for c in col[:3]], 1)
            RoundedRectangle(pos=t.pos, size=t.size, radius=[dp(12)])
        Animation.cancel_all(t)
        t.opacity = 1
        Animation(opacity=0, duration=0.4, t="linear").start(t) if False else None
        anim = Animation(opacity=1, duration=2.4) + Animation(opacity=0, duration=0.4)
        anim.start(t)


if __name__ == "__main__":
    CelNavApp().run()
