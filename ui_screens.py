"""Screens of the CELNAV PRO phone app."""
import datetime

from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.app import App

import celnav_scenarios as scn
import celnav_service as sv
from sky_chart_widget import SkyChartWidget
from ui_parts import CelestialCanvas, SightCard, SolarIeModal
from kivy.effects.scroll import ScrollEffect
from ui_widgets import (ACCENT, BG, CARD, CARD2, DEG, DIM, ERR, FIELD, OK, QBar, TEXT, WARN, Btn,
                        hemi_chip,
                        Card, DmsField, Lbl, NumField, Row, Segmented, collect_fields,
                        date_field, fs, time_field)

core = sv.core


def app():
    return App.get_running_app()


def fmt_dm(deg, pos, neg):
    """41.1553 -> 41° 09.3′ N style for the headline."""
    a = abs(deg)
    d = int(a)
    m = (a - d) * 60.0
    if round(m, 1) >= 60.0:
        d += 1
        m = 0.0
    return "%d%s %04.1f' %s" % (d, DEG, m, pos if deg >= 0 else neg)


def fmt_lat_dm(lat):
    return fmt_dm(lat, "N", "S")


def fmt_lon_dm(lon):
    a = abs(lon)
    d = int(a)
    m = (a - d) * 60.0
    if round(m, 1) >= 60.0:
        d += 1
        m = 0.0
    return "%03d%s %04.1f' %s" % (d, DEG, m, "E" if lon >= 0 else "W")


# ---------------------------------------------------------------- base
class Page(Screen):
    """Scrollable page with a vertical column of cards."""
    title = "CELNAV PRO"

    def __init__(self, **kw):
        super().__init__(**kw)
        # scroll_distance is in pixels: 20 px is only ~7 dp on a phone, so a normal finger
        # wobble turned taps into (ignored) scrolls.  Use a dp based tolerance.
        self.sv = ScrollView(bar_width=dp(4), scroll_type=["bars", "content"], do_scroll_x=False,
                             scroll_distance=dp(14), effect_cls=ScrollEffect)
        self.col = BoxLayout(orientation="vertical", size_hint_y=None, padding=[dp(12), dp(10)],
                             spacing=dp(12))
        self.col.bind(minimum_height=self.col.setter("height"))
        self.sv.add_widget(self.col)
        self.add_widget(self.sv)

    def fields(self):
        return collect_fields(self.col)

    def scroll_to_field(self, field):
        Clock.schedule_once(lambda dt: self._scroll(field), 0.12)

    def _scroll(self, field):
        try:
            self.sv.scroll_to(field, padding=dp(70), animate=False)
        except Exception:
            pass

    def on_pre_enter(self, *a):
        a_ = app()
        if a_:
            a_.keypad.get_fields = self.fields

    def toast(self, msg, kind="warn"):
        app().toast(msg, kind)


def _fixed(text, size, height, bold=False, color=TEXT, dim=False):
    from kivy.uix.label import Label
    l = Label(text=text, font_size=fs(size), bold=bold, color=DIM if dim else color, halign="left",
              valign="top", size_hint_y=None, height=dp(height))
    l.bind(size=lambda w, v: setattr(w, "text_size", (w.width, w.height)))
    return l


class TapCard(ButtonBehavior, Card):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.min_state_time = 0.10

    def on_press(self):
        self.set_bg(ACCENT)

    def on_release(self):
        Clock.schedule_once(lambda dt: self.set_bg(CARD2), 0.16)


class MenuCard(ButtonBehavior, BoxLayout):

    def __init__(self, num, title, sub, accent=False, **kw):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(2), size_hint_y=None, **kw)
        self.height = dp(108)
        self.min_state_time = 0.10
        self.accent = accent
        self.add_widget(_fixed(str(num), 22, 30, True, ACCENT if not accent else TEXT))
        self.add_widget(_fixed(title, 16, 24, True))
        self.add_widget(_fixed(sub, 12, 34, dim=True))
        self._flash = False
        self.bind(pos=self._paint, size=self._paint, state=self._paint)

    def on_press(self):
        self._flash = True
        self._paint()
        Clock.schedule_once(self._clear_flash, 0.16)

    def _clear_flash(self, dt):
        self._flash = False
        self._paint()

    def _paint(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            base = ACCENT if (self._flash or self.state == "down" or self.accent) else CARD
            Color(*base)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])


# ---------------------------------------------------------------- home
class HomeScreen(Page):
    title = sv.APP_NAME

    def __init__(self, **kw):
        super().__init__(name="home", **kw)
        self.dr_card = TapCard(bg=CARD2)
        self.dr_lbl = Lbl("", size=14)
        self.dr_card.add_widget(self.dr_lbl)
        self.dr_card.bind(on_release=lambda *_: app().open_menu("settings"))
        self.test_banner = Card(bg=(0.45, 0.30, 0.05, 1), pad=10)
        self.test_lbl = Lbl("", size=13)
        self.test_banner.add_widget(self.test_lbl)
        b = Btn("Exit test settings", kind="ghost", height=38, size=13)
        b.bind(on_release=lambda *_: app().leave_test_mode())
        self.test_banner.add_widget(b)
        self.col.add_widget(self.dr_card)
        # Test Center and About: small, side by side, near the TOP of the page
        # (targets close to the bottom edge are hard to hit on gesture-navigation phones).
        util = Row(height=50, gap=10)
        tc = Btn("Test Center", kind="primary", height=50, size=15)
        tc.bind(on_release=lambda *_: app().open_menu("tests"))
        ab = Btn("About", kind="secondary", height=50, size=15)
        ab.bind(on_release=lambda *_: app().open_menu("about"))
        util.add_widget(tc)
        util.add_widget(ab)
        self.col.add_widget(util)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        items = [(1, "Single Sight", "Intercept & azimuth, single LOP", "single"),
                 (2, "Two-Sight Fix", "Lat-lon, running fix", "fix2"),
                 (3, "Meridian Latitude", "Noon sight, vessel motion", "meridian"),
                 (4, "Polaris / Sigma Octantis", "Polaris · Sigma Octantis", "polar"),
                 (5, "LAN Time", "Sun's meridian passage", "lan"),
                 (6, "Multi-Sight Fix", "3–6 sights, least squares", "multi"),
                 (7, "Star Finder", "Visible bodies, 2-3 LOP suggestions", "finder"),
                 (8, "Settings", "DR, corrections, watch", "settings")]
        for n, t, s_, target in items:
            c = MenuCard(n, t, s_)
            c.bind(on_release=lambda _c, tg=target: app().open_menu(tg))
            grid.add_widget(c)
        self.col.add_widget(grid)
        self.col.add_widget(Widget_pad(60))

    def on_pre_enter(self, *a):
        st = app().settings
        hor_s = " · Art. Horizon" if st.get('art_hor', 0) else ""
        self.dr_lbl.text = "DR  %s   %s\nUTC%+g · IE %+.1f′ · eye %.0f m · %.0f mb · %.0f °C%s   (Tap for Settings)" % (
            fmt_lat_dm(st['lat']), fmt_lon_dm(st['lon']), st['zone'], st['ie'], st['eye'], st['pres'], st['temp'], hor_s)
        if app().test_backup is not None:
            if self.test_banner.parent is None:
                self.col.add_widget(self.test_banner, index=len(self.col.children))
            self.test_lbl.text = "TEST SETTINGS ACTIVE — your DR/settings are temporarily overridden."
        elif self.test_banner.parent is not None:
            self.col.remove_widget(self.test_banner)
        super().on_pre_enter(*a)



# --------------------------------------------------------------- about
class AboutScreen(Page):
    title = "About"

    def __init__(self, **kw):
        super().__init__(name="about", **kw)
        c = Card()
        c.add_widget(Lbl(sv.APP_NAME, size=26, bold=True, halign="center"))
        c.add_widget(Lbl("Celestial navigation calculator", size=14, dim=True, halign="center"))
        self.col.add_widget(c)
        c2 = Card()
        c2.add_widget(kv("Version", sv.APP_VERSION, bold=True))
        c2.add_widget(kv("Author", sv.APP_AUTHOR, bold=True))
        c2.add_widget(kv("Amateur radio callsign", sv.APP_CALLSIGN, bold=True, color=ACCENT))
        self.col.add_widget(c2)
        c3 = Card()
        c3.add_widget(Lbl("Capabilities", size=15, bold=True))
        c3.add_widget(Lbl("Single sight, two-sight fix, meridian latitude, pole star latitude, LAN time, 3–6 sight least-squares fix, and Star Finder using the Sun, Moon, 4 navigational planets, Polaris, and 26 stars. All calculations run offline on-device (1900–2049).", size=13))
        self.col.add_widget(c3)
        c4 = Card(bg=(0.30, 0.20, 0.05, 1))
        c4.add_widget(Lbl("Notice", size=15, bold=True, color=WARN))
        c4.add_widget(Lbl("For navigational safety, always cross-check results using independent methods (log, bearings, GPS) and a current almanac.", size=13))
        self.col.add_widget(c4)
        self.col.add_widget(Widget_pad(30))


# ------------------------------------------------------------- settings
class SettingsScreen(Page):
    title = "Settings"

    def __init__(self, **kw):
        super().__init__(name="settings", **kw)
        c1 = Card()
        c1.add_widget(Lbl("Dead reckoning (DR) position", size=16, bold=True))
        c1.add_widget(Lbl("Latitude", size=12, dim=True))
        self.lat = DmsField("Latitude", 90, hemi=[("N", "North"), ("S", "South")])
        c1.add_widget(self.lat)
        c1.add_widget(Lbl("Longitude", size=12, dim=True))
        self.lon = DmsField("Longitude", 180, hemi=[("E", "East"), ("W", "West")])
        c1.add_widget(self.lon)
        self.col.add_widget(c1)
        c2 = Card()
        c2.add_widget(Lbl("Sextant & environmental corrections", size=16, bold=True))
        c2.add_widget(Lbl("Horizon type (Artificial horizon halves Hs+IE and sets dip to 0)", size=12, dim=True))
        self.art_hor = Segmented([(0, "Sea horizon"), (1, "Artificial horizon")], 0, height=42, size=13)
        c2.add_widget(self.art_hor)
        self.ie = self._row(c2, "Index error IE (′) — off the arc +, on the arc −", "ie", -60.0, 60.0, True)
        self._solar_modal = SolarIeModal(on_apply=self._set_solar_ie)
        ie_btn = Btn("Calculate IE from Sun", kind="secondary", height=40, size=13)
        ie_btn.bind(on_release=lambda *_: self._open_solar_ie())
        c2.add_widget(ie_btn)
        self.eye = self._row(c2, "Height of eye (m) — dip correction", "eye", 0.0, 100.0)
        self.pres = self._row(c2, "Pressure (mb / hPa) — refraction", "pres", 800.0, 1100.0)
        self.temp = self._row(c2, "Temperature (°C) — refraction", "temp", -50.0, 60.0, True)
        self.col.add_widget(c2)
        c3 = Card()
        c3.add_widget(Lbl("Time", size=16, bold=True))
        c3.add_widget(Lbl("Watch time = UTC + time zone (e.g. Turkey: +3). Sight times are converted to UTC using this offset.", size=12, dim=True))
        self.zone = self._row(c3, "Time zone (UTC+ hours)", "zone", -14.0, 14.0, True)
        self.werr = self._row(c3, "Watch error (sec) — + watch fast", "werr", -3600.0, 3600.0, True)
        self.col.add_widget(c3)
        c_theme = Card()
        c_theme.add_widget(Lbl("Bridge night vision (red theme)", size=16, bold=True))
        c_theme.add_widget(Lbl("When enabled, the UI and sky chart switch to dark-adaptation red tones.", size=12, dim=True))
        self.night_red = Segmented([(0, "Standard"), (1, "Red")], 0, height=42)
        c_theme.add_widget(self.night_red)
        self.col.add_widget(c_theme)
        self.save = Btn("SAVE", kind="primary", height=54, size=18)
        self.save.bind(on_release=lambda *_: self.do_save())
        self.col.add_widget(self.save)
        self.col.add_widget(Widget_pad())

    def _row(self, card, label, key, lo, hi, signed=False):
        card.add_widget(Lbl(label, size=12, dim=True))
        r = Row(height=46)
        f = NumField(label.split(" — ")[0], "float", lo, hi, signed=signed, width=130, hint="0")
        r.add_widget(f)
        card.add_widget(r)
        setattr(f, "key", key)
        return f

    def load(self, st):
        self.lat.set_deg(st['lat'])
        self.lon.set_deg(st['lon'])
        for f in (self.ie, self.eye, self.pres, self.temp, self.zone, self.werr):
            f.set_value(float(st[f.key]))
        self.art_hor.select(int(st.get('art_hor', 0)), notify=False)
        self.night_red.select(int(st.get('night_red', 0)), notify=False)

    def current(self):
        st = dict(app().settings)
        st['lat'] = self.lat.get_deg()
        st['lon'] = self.lon.get_deg()
        for f in (self.ie, self.eye, self.pres, self.temp, self.zone, self.werr):
            st[f.key] = f.get(0.0)
        st['sf_link'] = 1
        st['art_hor'] = int(self.art_hor.value or 0)
        st['night_red'] = int(self.night_red.value or 0)
        return st

    def _open_solar_ie(self):
        app().keypad.dismiss()
        self._solar_modal.present()

    def _set_solar_ie(self, val):
        self.ie.set_value(val)
        app().toast("IE updated to %+.2f'" % val, "ok")

    def on_pre_enter(self, *a):
        self.load(app().settings)
        super().on_pre_enter(*a)

    def do_save(self):
        for w in (self.lat, self.lon):
            msg = w.check()
            if msg:
                return self.toast(msg, "err")
        for f in (self.ie, self.eye, self.pres, self.temp, self.zone, self.werr):
            msg = f.check()
            if msg:
                return self.toast(msg, "err")
        st = self.current()
        problems = sv.validate_settings(st)
        if problems:
            return self.toast(problems[0][1], "err")
        app().keypad.dismiss()
        prev_red = int(app().settings.get("night_red", 0))
        app().save_settings(st)
        # Apply the palette to ALL controls together on the next app launch.
        if int(st["night_red"]) != prev_red:
            app().toast("Theme saved; restart the app for full effect", "ok")
        else:
            app().toast("Settings saved", "ok")
        app().go_back()


def Widget_pad(h=40):
    from kivy.uix.widget import Widget
    w = Widget(size_hint_y=None)
    w.height = dp(h)
    return w


# ---------------------------------------------------------------- forms
FORMS = {
    'single': dict(title="Single Sight", n=(1, 1), bodies=(1, 2, 3, 4, 5), motion=False,
                   help="Computes intercept and azimuth (Zn) from a single body. The result is a single Line of Position (LOP), not a 2D fix."),
    'fix2': dict(title="Two-Sight Fix", n=(2, 2), bodies=(1, 2, 3, 4, 5), motion=True,
                 help="Intersection of two LOPs. If sights are ≥ 1 min apart, vessel motion (running fix) is applied. DR is at the first sight."),
    'meridian': dict(title="Meridian Latitude", n=(1, 1), bodies=(1, 2, 4, 5), motion=True, readings=False, bearing=True,
                     help="Latitude from maximum altitude at meridian passage. If underway, enter speed and course to correct the shift of max altitude."),
    'polar': dict(title="Pole Star Latitude", n=(1, 1), auto_polar=True, motion=False,
                  help="Automatically selects Polaris (North DR) or Sigma Octantis (South DR). Latitude is not simply Hs; full reduction is computed."),
    'multi': dict(title="Multi-Sight Fix (3–6 sights)", n=(3, 6), bodies=(1, 2, 3, 4, 5), motion=True,
                  help="Least-squares fix from 3–6 LOPs. Shows residuals per LOP; with 4+ sights a single bad one can usually be identified."),
}


class SightForm(Page):
    """Generic form for modes that take sextant sights."""

    def __init__(self, mode, **kw):
        super().__init__(name=mode, **kw)
        self.mode = mode
        self.cfg = FORMS[mode]
        self.title = self.cfg['title']
        self.scenario = None
        self.cards = []
        self.summary = Card(bg=CARD2, pad=10)
        self.sum_lbl = Lbl("", size=13)
        self.summary.add_widget(self.sum_lbl)
        b = Btn("Change DR / corrections", kind="ghost", height=38, size=13)
        b.bind(on_release=lambda *_: app().open_menu("settings"))
        self.summary.add_widget(b)
        self.col.add_widget(self.summary)
        self.col.add_widget(Lbl(self.cfg['help'], size=13, dim=True))
        self.cards_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12))
        self.cards_box.bind(minimum_height=self.cards_box.setter("height"))
        self.col.add_widget(self.cards_box)
        lo, hi = self.cfg['n']
        for i in range(lo):
            self.add_card()
        if hi > lo:
            self.add_btn = Btn("+ Add sight", kind="ghost", height=46)
            self.add_btn.bind(on_release=lambda *_: self.add_card())
            self.col.add_widget(self.add_btn)
        self.motion = None
        if self.cfg.get('bearing'):
            c = Card()
            c.add_widget(Lbl("Meridian transit side", size=14, bold=True))
            self.bearing = Segmented([(0, "Auto"), (1, "South"), (2, "North")], 0, height=42, size=14)
            c.add_widget(self.bearing)
            self.col.add_widget(c)
        if self.cfg['motion']:
            self.motion = Card()
            self.motion.add_widget(Lbl("Vessel motion", size=14, bold=True))
            self.motion.add_widget(Lbl("Enter 0 if stopped. Enter speed/course if sights are ≥ 1 min apart or moving during meridian sight.", size=12, dim=True))
            r = Row(height=46)
            self.sog = NumField("Speed (knots)", "float", 0.0, 60.0, width=100, hint="0")
            self.cog = NumField("Course (deg)", "float", 0.0, 360.0, width=100, hint="0")
            r.add_widget(Lbl("Speed kn", size=12, dim=True, size_hint=(None, 1), width=dp(64)))
            r.add_widget(self.sog)
            r.add_widget(Lbl("Course °", size=12, dim=True, size_hint=(None, 1), width=dp(52)))
            r.add_widget(self.cog)
            self.motion.add_widget(r)
            self.col.add_widget(self.motion)
        self.go = Btn("CALCULATE", kind="primary", height=56, size=19)
        self.go.bind(on_release=lambda *_: self.submit())
        self.col.add_widget(self.go)
        self.col.add_widget(Widget_pad(60))

    # -- cards
    def add_card(self):
        n = len(self.cards) + 1
        lo, hi = self.cfg['n']
        card = SightCard("Sight %d" % n, allowed=self.cfg.get('bodies', (1, 2, 3, 4, 5)),
                         allow_readings=self.cfg.get('readings', True),
                         removable=hi > lo, on_remove=self.remove_card,
                         auto_polar=self.cfg.get('auto_polar', False))
        if self.cards:
            prev = self.cards[-1]
            card.date.set_values(prev.date.values())
            card.time.set_values(prev.time.values())
        else:
            card.auto_date = sv.date_tuple(sv.watch_now(app().settings if app() else None))
            card.date.set_values(card.auto_date)
        self.cards.append(card)
        self.cards_box.add_widget(card)
        self._update_add()
        return card

    def remove_card(self, card):
        lo, hi = self.cfg['n']
        if len(self.cards) <= lo:
            return
        self.cards.remove(card)
        self.cards_box.remove_widget(card)
        for i, c in enumerate(self.cards):
            c.title = "Sight %d" % (i + 1)
            c.head.text = c.title
        self._update_add()

    def _update_add(self):
        if hasattr(self, "add_btn"):
            self.add_btn.disabled = len(self.cards) >= self.cfg['n'][1]
            self.add_btn.opacity = 0.4 if self.add_btn.disabled else 1

    def on_pre_enter(self, *a):
        st = app().settings
        hor_s = " · Art. Horizon" if st.get('art_hor', 0) else ""
        self.sum_lbl.text = "DR  %s   %s\nUTC%+g · IE %+.1f′ · eye %.0f m · %.0f mb · %.0f °C%s" % (
            fmt_lat_dm(st['lat']), fmt_lon_dm(st['lon']), st['zone'], st['ie'], st['eye'], st['pres'], st['temp'], hor_s)
        today = sv.date_tuple(sv.watch_now(st))
        for card in self.cards:
            card.refresh_hs_limit()
            # move an untouched default date along with the clock / time zone
            if card.time.f[0].text_value == "" and card.date.values() == card.auto_date:
                card.auto_date = today
                card.date.set_values(today)
        super().on_pre_enter(*a)

    # -- prefill (tests / finder)
    def prefill(self, sights, params=None, scenario=None):
        self.scenario = scenario
        lo, hi = self.cfg['n']
        while len(self.cards) < len(sights) and len(self.cards) < hi:
            self.add_card()
        while len(self.cards) > max(lo, len(sights)):
            self.remove_card(self.cards[-1])
        for card, sp in zip(self.cards, sights):
            card.refresh_hs_limit()
            card.load_spec(sp)
        params = params or {}
        if self.motion is not None:
            self.sog.set_value(float(params.get('sog', 0) or 0))
            self.cog.set_value(float(params.get('cog', 0) or 0))
        if self.cfg.get('bearing'):
            self.bearing.select(int(params.get('bearing', 0) or 0), notify=False)

    # -- run
    def submit(self):
        app().keypad.dismiss()
        for c in self.cards:
            msg = c.problems()
            if msg:
                return self.toast(msg, "err")
        if self.motion is not None:
            for f in (self.sog, self.cog):
                msg = f.check()
                if msg:
                    return self.toast(msg, "err")
        st = dict(app().settings)
        sights = [c.to_spec(polar_south=st['lat'] < 0) for c in self.cards]
        params = {}
        if self.motion is not None:
            params['sog'] = self.sog.get(0.0)
            params['cog'] = self.cog.get(0.0)
        if self.cfg.get('bearing') and self.bearing.value:
            params['bearing'] = self.bearing.value
        mode = self.mode
        app().run_async("Calculating…", lambda: sv.run_mode(mode, st, sights, params),
                        lambda out: app().show_result(out, mode, self.scenario))


class LanForm(Page):
    title = "Automatic LAN Time"

    def __init__(self, **kw):
        super().__init__(name="lan", **kw)
        self.scenario = None
        self.summary = Card(bg=CARD2, pad=10)
        self.sum_lbl = Lbl("", size=13)
        self.summary.add_widget(self.sum_lbl)
        b = Btn("Change DR / watch settings", kind="ghost", height=38, size=13)
        b.bind(on_release=lambda *_: app().open_menu("settings"))
        self.summary.add_widget(b)
        self.col.add_widget(self.summary)
        self.col.add_widget(Lbl("Computes Local Apparent Noon (LAN) of the Sun to help plan sights; does not produce a fix.", size=13, dim=True))
        c = Card()
        c.add_widget(Lbl("Local Sun date", size=14, bold=True))
        self.date = date_field()
        c.add_widget(self.date)
        self.auto_date = None
        self.col.add_widget(c)
        self.go = Btn("CALCULATE", kind="primary", height=56, size=19)
        self.go.bind(on_release=lambda *_: self.submit())
        self.col.add_widget(self.go)
        self.col.add_widget(Widget_pad(60))

    def on_pre_enter(self, *a):
        st = app().settings
        self.sum_lbl.text = "DR  %s   %s\nUTC%+g · watch error %+.0f s" % (
            fmt_lat_dm(st['lat']), fmt_lon_dm(st['lon']), st['zone'], st['werr'])
        if self.auto_date is None or self.date.values() == self.auto_date:
            self.auto_date = sv.date_tuple(sv.solar_now(st['lon']))
            self.date.set_values(self.auto_date)
        super().on_pre_enter(*a)

    def prefill(self, sights=None, params=None, scenario=None):
        self.scenario = scenario
        if params and 'date' in params:
            self.date.set_values(params['date'])

    def submit(self):
        app().keypad.dismiss()
        msg = self.date.check()
        if msg:
            return self.toast(msg, "err")
        d, m, y = (int(v) for v in self.date.values())
        if d > core.days_in_month(y, m):
            return self.toast("%d/%d/%d invalid date" % (d, m, y), "err")
        st = dict(app().settings)
        app().run_async("Calculating…", lambda: sv.run_mode('lan', st, [], dict(date=(d, m, y))),
                        lambda out: app().show_result(out, 'lan', self.scenario))


# --------------------------------------------------------------- result
def kv(label, value, bold=False, color=TEXT):
    r = BoxLayout(orientation="horizontal", size_hint_y=None, spacing=dp(8))
    a = Lbl(label, size=13, dim=True, size_hint_x=0.42)
    b = Lbl(value, size=14, bold=bold, color=color, halign="right", size_hint_x=0.58)
    r.add_widget(a)
    r.add_widget(b)
    r.height = max(a.height, b.height)
    a.bind(height=lambda *_: setattr(r, "height", max(a.height, b.height)))
    b.bind(height=lambda *_: setattr(r, "height", max(a.height, b.height)))
    return r


class ResultScreen(Page):
    title = "Result"

    def __init__(self, **kw):
        super().__init__(name="result", **kw)
        self.ctx = None

    def show(self, out, mode, scenario=None):
        self.ctx = dict(out=out, mode=mode, scenario=scenario)
        self.col.clear_widgets()
        res = out['result']
        if not out['ok']:
            c = Card(bg=(0.35, 0.12, 0.12, 1))
            c.add_widget(Lbl("Calculation could not be completed", size=18, bold=True))
            msg = out['error'] or "unknown error"
            first = msg.strip().splitlines()[-1] if "Traceback" in msg else msg
            c.add_widget(Lbl(first, size=14))
            for w in out.get('warnings_tr', out['warnings']):
                c.add_widget(Lbl("• " + w, size=13, dim=True))
            self.col.add_widget(c)
            self._actions(out, mode, scenario, can_dr=False)
            return
        kind = res.get('kind')
        head = Card()
        if kind == 'single':
            inter = res['inter']
            head.add_widget(Lbl("SINGLE LOP", size=12, dim=True))
            if abs(inter) < 0.05:
                head.add_widget(Lbl("Intercept ≈ 0.0 NM", size=22, bold=True))
                head.add_widget(Lbl("Ho ≈ Hc: DR lies on this line of position.", size=13, dim=True))
            else:
                head.add_widget(Lbl("Intercept  %.1f NM  %s" % (abs(inter), "TO (toward)" if inter >= 0 else "FROM (away)"),
                                    size=22, bold=True))
            head.add_widget(Lbl("Azimuth Zn  %.1f°" % res['zn'], size=20, bold=True, color=ACCENT))
            head.add_widget(kv("Body", sv.tr_name(res['name'])))
            head.add_widget(kv("Ho (observed)", core.fmt_alt(res['ho']).replace(core.DEG, DEG)))
            head.add_widget(kv("Hc (computed)", core.fmt_alt(res['hc']).replace(core.DEG, DEG)))
            head.add_widget(kv("GHA", core.fmt_dms(res['gha']).replace(core.DEG, DEG)))
            head.add_widget(kv("Dec", core.fmt_dms(res['dec'], " N", " S").replace(core.DEG, DEG)))
            head.add_widget(Lbl("To plot: step intercept from DR along Zn (To) or Zn+180° (From) and draw a perpendicular LOP.", size=12, dim=True))
        elif kind in ('fix2', 'multi'):
            head.add_widget(Lbl("FIX" if kind == 'fix2' else "FIX · %d LOPs, LEAST SQUARES" % res['n'], size=12, dim=True))
            head.add_widget(Lbl(fmt_lat_dm(res['lat']), size=26, bold=True))
            head.add_widget(Lbl(fmt_lon_dm(res['lon']), size=26, bold=True))
            head.add_widget(kv("Decimal", "%.5f, %.5f" % (res['lat'], res['lon'])))
            head.add_widget(kv("From last DR", "%.1f NM, bearing %03.0f°" % (res['off'], res['brg'])))
            if kind == 'fix2':
                head.add_widget(kv("Cut angle", "%.0f°" % res['cut'],
                                   color=OK if 30 <= res['cut'] <= 150 else WARN))
            else:
                head.add_widget(kv("RMS", "%.2f NM" % res['rms'], color=OK if res['rms'] <= 1.0 else WARN))
                head.add_widget(kv("Estimated error (1σ)", "%.2f NM" % res['err']))
        elif kind == 'meridian':
            head.add_widget(Lbl("MERIDIAN LATITUDE", size=12, dim=True))
            head.add_widget(Lbl(fmt_lat_dm(res['lat']), size=28, bold=True))
            head.add_widget(kv("Estimated longitude (LAN)", fmt_lon_dm(res['lon'])))
            head.add_widget(kv("Body", sv.tr_name(res['name'])))
            head.add_widget(kv("Max altitude shift", "%+.1f min" % res['shift']))
            head.add_widget(kv("Altitude correction", "%+.2f′" % res['corr']))
            head.add_widget(kv("Meridian passage (UTC)", res['mer_utc']))
        elif kind == 'polar':
            head.add_widget(Lbl(res['name'] + " LATITUDE", size=12, dim=True))
            head.add_widget(Lbl(fmt_lat_dm(res['lat']), size=28, bold=True))
            head.add_widget(kv("Ho", core.fmt_alt(res['ho']).replace(core.DEG, DEG)))
            head.add_widget(kv("Zn", "%.1f°" % res['zn']))
        elif kind == 'lan':
            head.add_widget(Lbl("LOCAL APPARENT NOON (LAN)", size=12, dim=True))
            head.add_widget(Lbl(res['lan_utc'].split()[-1] + " UTC", size=28, bold=True))
            head.add_widget(kv("Date (UTC)", res['lan_utc'].split()[0]))
            head.add_widget(kv("Start sighting (−5 min)", res['start_utc'] + " UTC"))
            head.add_widget(kv("Sun Dec", core.fmt_dms(res['dec'], " N", " S").replace(core.DEG, DEG)))
            head.add_widget(kv("Expected Hc", core.fmt_alt(res['hc']).replace(core.DEG, DEG)))
            head.add_widget(kv("Expected Zn", "%.1f°" % res['zn']))
        elif mode == 'selftest':
            self._selftest(head, out)
        self.col.add_widget(head)
        if kind in ('fix2', 'multi'):
            t = Card()
            t.add_widget(Lbl("LOP details", size=15, bold=True))
            if kind == 'fix2':
                for i, (nm, it, zn) in enumerate([(res['name1'], res['int1'], res['zn1']), (res['name2'], res['int2'], res['zn2'])]):
                    side = "≈ 0" if abs(it) < 0.05 else "%.1f NM %s" % (abs(it), "To" if it >= 0 else "From")
                    t.add_widget(kv("%d · %s" % (i + 1, sv.tr_name(nm)), "Zn %03.0f°   %s" % (zn, side)))
            else:
                t.add_widget(Lbl("Each row: Zn, intercept (To/From), and distance r (NM) to fix. ⚠ marks the sight that does not agree with the others (needs 4+ LOPs).", size=12, dim=True))
                for i, lop in enumerate(res['lops']):
                    bad = lop['bad']
                    t.add_widget(kv("%d · %s" % (i + 1, sv.tr_name(lop['name'])),
                                    "Zn %03.0f°  %s  r %+.1f%s" % (lop['zn'], "≈0" if abs(lop['inter']) < 0.05 else "%.1f %s" % (abs(lop['inter']), "To" if lop['inter'] >= 0 else "From"), lop['res'], "  ⚠" if bad else ""),
                                    color=WARN if bad else TEXT))
            self.col.add_widget(t)
        if out['warnings']:
            w = Card(bg=(0.30, 0.20, 0.05, 1))
            w.add_widget(Lbl("Warnings", size=15, bold=True, color=WARN))
            for line in out.get('warnings_tr', out['warnings']):
                w.add_widget(Lbl("• " + line, size=13))
            self.col.add_widget(w)
        if scenario is not None:
            self._test_card(out, mode, scenario)
        plot_cmds = out.get('plot') or []
        if plot_cmds:
            pc = Card(pad=8)
            cv = CelestialCanvas(size_hint_y=None)
            cv.height = dp(300)
            pc.add_widget(cv)
            pc.bind(width=lambda w, v, c=cv: setattr(c, "height", max(dp(220), (v - dp(16)) * 228.0 / 318.0)))
            self.col.add_widget(pc)
            cmds = list(plot_cmds)
            Clock.schedule_once(lambda dt, c=cv, p=cmds: c.parent and c.set_commands(p), 0.22)
        self._actions(out, mode, scenario, can_dr=kind in ('fix2', 'multi', 'meridian', 'polar'))

    def _selftest(self, card, out):
        card.add_widget(Lbl("SELF-TEST", size=12, dim=True))
        lines = [l for l in out['output'].splitlines() if l.strip()]
        allpass = any("ALL PASS" in l for l in lines)
        card.add_widget(Lbl("ALL PASSED" if allpass else "ERRORS", size=26, bold=True, color=OK if allpass else ERR))
        import re
        for l in lines:
            if l.startswith("===") or l.startswith("RESULT"):
                continue
            m = re.match(r"^(\S+(?:\s+South)?)\s+(.*?)\s*(PASS|FAIL)\s*$", l)
            if not m:
                card.add_widget(Lbl(l, size=13))
                continue
            name, val, status = m.groups()
            r = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(6))
            r.add_widget(Lbl(sv.tr_name(name), size=14, bold=True, size_hint_x=0.34))
            r.add_widget(Lbl(val, size=12, dim=True, size_hint_x=0.46))
            r.add_widget(Lbl("✓ PASSED" if status == "PASS" else "✗ FAIL", size=13, bold=True,
                             color=OK if status == "PASS" else ERR, halign="right", size_hint_x=0.2))
            card.add_widget(r)

    def _test_card(self, out, mode, sc):
        rows = scn.evaluate_outcome(sc, out)
        ok = all(r['ok'] for r in rows) and rows
        c = Card(bg=(0.07, 0.25, 0.16, 1) if ok else (0.32, 0.10, 0.10, 1))
        c.add_widget(Lbl("TEST · %s" % sc['id'], size=12, dim=True))
        c.add_widget(Lbl("PASSED" if ok else "FAILED", size=22, bold=True, color=OK if ok else ERR))
        for r in rows:
            c.add_widget(Lbl("%s %s" % ("✓" if r['ok'] else "✗", r['label']), size=13, bold=True, color=OK if r['ok'] else ERR))
            c.add_widget(Lbl("expected  %s\nactual    %s" % (r['expected'], r['actual']), size=12, dim=True))
        self.col.add_widget(c)

    def _actions(self, out, mode, scenario, can_dr):
        if can_dr:
            lat_only = out['result'].get('kind') in ('meridian', 'polar')
            b = Btn("Set latitude as new DR" if lat_only else "Set this position as new DR", kind="ok", height=50)
            b.bind(on_release=lambda *_: self.set_dr(out['result'], b))
            self.col.add_widget(b)
        if out['output']:
            self.out_lbl = None
            tg = Btn("Show / hide detailed output", kind="ghost", height=44, size=14)
            box = BoxLayout(orientation="vertical", size_hint_y=None, height=0, opacity=0)
            tg.bind(on_release=lambda *_: self._toggle(box, out['output']))
            self.col.add_widget(tg)
            self.col.add_widget(box)
        r = Row(height=52)
        if mode == 'selftest':
            back = Btn("Run again", kind="secondary", height=52)
            back.bind(on_release=lambda *_: (app().go_home(), app().open_menu("selftest")))
        else:
            back = Btn("Recalculate", kind="secondary", height=52)
            back.bind(on_release=lambda *_: app().go_back())
        home = Btn("Main menu", kind="secondary", height=52)
        home.bind(on_release=lambda *_: app().go_home())
        r.add_widget(back)
        r.add_widget(home)
        self.col.add_widget(r)
        if scenario is not None:
            t = Btn("Back to Test Center", kind="primary", height=50)
            t.bind(on_release=lambda *_: app().open_menu("tests"))
            self.col.add_widget(t)
        self.col.add_widget(Widget_pad(30))

    def _toggle(self, box, text):
        if box.height:
            box.clear_widgets()
            box.height = 0
            box.opacity = 0
            return
        l = Lbl(text, size=11, font_name="data/fonts/RobotoMono-Regular.ttf")
        card = Card(bg=FIELD, pad=8)
        card.add_widget(l)
        box.add_widget(card)
        box.height = card.height + dp(10)
        card.bind(height=lambda w, v: setattr(box, "height", v + dp(10)))
        box.opacity = 1

    def set_dr(self, res, button):
        st = dict(app().settings)
        st['lat'] = res['lat']
        if res.get('kind') in ('fix2', 'multi'):   # meridian longitude is too rough
            st['lon'] = res['lon']
        app().save_settings(st)
        button.text = "✓ DR updated"
        button.disabled = True
        app().toast("DR updated", "ok")


# --------------------------------------------------------------- finder
class FinderScreen(Page):
    title = "Star Finder"

    def __init__(self, **kw):
        super().__init__(name="finder", **kw)
        self.summary = Card(bg=CARD2, pad=10)
        self.sum_lbl = Lbl("", size=13)
        self.summary.add_widget(self.sum_lbl)
        self.col.add_widget(self.summary)
        c = Card()
        c.add_widget(Lbl("Planning time (watch time — per Settings time zone)", size=13, dim=True))
        self.date = date_field()
        self.time = time_field()
        c.add_widget(self.date)
        c.add_widget(self.time)
        now = Btn("Now", kind="ghost", height=40, size=14)
        now.bind(on_release=lambda *_: self.set_now())
        go = Btn("CALCULATE", kind="primary", height=52, size=18)
        go.bind(on_release=lambda *_: self.compute())
        r = Row(height=52)
        r.add_widget(now)
        r.add_widget(go)
        c.add_widget(r)
        self.col.add_widget(c)
        self.res_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        self.res_box.bind(minimum_height=self.res_box.setter("height"))
        self.res_box.height = 0
        self.col.add_widget(self.res_box)
        self.col.add_widget(Widget_pad(40))
        self.data = None
        self.tab = "rows"
        self.scenario = None
        self.hl_items = None
        self.hl_key = None
        self.set_now(compute=False)

    def on_pre_enter(self, *a):
        st = app().settings
        self.sum_lbl.text = "DR  %s   %s   ·   UTC%+g" % (fmt_lat_dm(st['lat']), fmt_lon_dm(st['lon']), st['zone'])
        super().on_pre_enter(*a)

    def set_now(self, compute=True):
        st = app().settings if app() else sv.merge_settings()
        utc = datetime.datetime.now(datetime.timezone.utc)
        clock = sv.watch_now(st, utc)
        self.date.set_values(sv.date_tuple(clock))
        self.time.set_values((clock.hour, clock.minute, 0))

    def prefill(self, sights=None, params=None, scenario=None):
        self.scenario = scenario
        if params:
            self.date.set_values(params['date'])
            self.time.set_values(params['hms'])
            self.compute()

    def compute(self):
        self.hl_items = None
        self.hl_key = None
        app().keypad.dismiss()
        for w in (self.date, self.time):
            msg = w.check()
            if msg:
                return self.toast(msg, "err")
        d, m, y = (int(v) for v in self.date.values())
        if d > core.days_in_month(y, m):
            return self.toast("%d/%d/%d invalid date" % (d, m, y), "err")
        hms = self.time.values()
        st = dict(app().settings)
        self.when = ((d, m, y), hms)
        app().run_async("Calculating bodies…", lambda: sv.finder(st, (d, m, y), hms), self._show)

    def _show(self, data):
        self.data = data
        self.render()

    def render(self):
        b = self.res_box
        b.clear_widgets()
        f = self.data
        if f is None:
            return
        colors = {"day": (0.35, 0.28, 0.05, 1), "civil": (0.20, 0.25, 0.45, 1),
                  "nautical": (0.07, 0.30, 0.20, 1), "dark": (0.12, 0.14, 0.25, 1)}
        sky = Card(bg=colors[f['sky'][0]])
        sky.add_widget(Lbl(f['sky'][1], size=15, bold=True))
        sky.add_widget(Lbl("UTC %s · Sun altitude %.1f°" % (f['utc'], f['sun_alt']), size=13, dim=True))
        b.add_widget(sky)
        tabs = Segmented([("rows", "Bodies %d" % len(f['rows'])), ("pairs", "2 LOP %d" % len(f['pairs'])),
                          ("triples", "3 LOP %d" % len(f['triples']))], self.tab,
                         on_change=self._tab, height=44, size=14)
        b.add_widget(tabs)
        map_card = Card(pad=6)
        self.sky_chart = SkyChartWidget()
        hl = getattr(self, 'hl_items', None)
        hl_title = ('%d-BODY SELECTION CHART (Zn / Hs)' % len(hl)) if hl else ''
        self.sky_chart.set_sky(f, highlight_items=hl, title_text=hl_title)
        map_card.add_widget(self.sky_chart)
        if hl:
            clr = Btn('Show full sky', kind='ghost', height=36, size=13)
            clr.bind(on_release=lambda *_: self._preview_option(None))
            map_card.add_widget(clr)
        b.add_widget(map_card)
        if self.tab == "rows":
            if not f['rows']:
                b.add_widget(Lbl("No bodies above 10°.", dim=True))
            for r in f['rows']:
                b.add_widget(self._body_row(r))
        elif self.tab == "pairs":
            if f['weak']:
                w = f['weak']
                c = Card(bg=(0.30, 0.20, 0.05, 1))
                c.add_widget(Lbl("No good pair. Best: %s + %s (cut %.0f°)" % (w['a']['label'], w['b']['label'], w['cut']), size=14))
                if f['day']:
                    c.add_widget(Lbl("For daytime, shoot the Sun twice 1–3 hours apart for a running fix.", size=12, dim=True))
                b.add_widget(c)
            if not f['pairs'] and not f['weak']:
                b.add_widget(Lbl("No options.", dim=True))
            for i, p in enumerate(f['pairs']):
                b.add_widget(self._option_card(i + 1, [p['a'], p['b']], "cut %.0f°" % p['cut'], 'fix2', p, key='p%d' % i))
        else:
            if not f['triples']:
                b.add_widget(Lbl("No triple with cut angle ≥ 30°.", dim=True))
            for i, t in enumerate(f['triples']):
                b.add_widget(self._option_card(i + 1, t['items'], "quality Q %.0f%%" % (100 * t['q']), 'multi', t, q=t['q'], key='t%d' % i))

    def _tab(self, key):
        self.tab = key
        self.render()

    def _body_row(self, r):
        c = Card(bg=CARD, pad=10, gap=2)
        top = Row(height=26)
        top.add_widget(Lbl("%s" % r['label'], size=16, bold=True))
        tag = {"S": "Sun", "M": "Moon", "P": "Planets", "*": "Star"}[r['type']]
        top.add_widget(Lbl(tag, size=12, dim=True, halign="right"))
        if r['hem'] and r['type'] == "*":
            top.add_widget(hemi_chip(r['hem'], w=58))
        c.add_widget(top)
        c.add_widget(Lbl("Hc %.1f° · est. Hs %.1f°     Zn %03.0f°%s" % (r['hc'], r.get('hs', r['hc']), r['zn'], ("     " + r['con']) if r['con'] else ""),
                         size=14))
        return c

    def _option_card(self, n, items, meta, target, option, q=None, key=None):
        c = Card(bg=CARD, pad=10, gap=4)
        c.add_widget(Lbl("%d · %s" % (n, "  +  ".join(i['label'] for i in items)), size=16, bold=True))
        for it in items:
            c.add_widget(Lbl("%s  %s    Hc %.1f°    Zn %03.0f°" % ({"S": "☀", "M": "☾", "P": "●", "*": "★"}[it['type']], it['label'], it['hc'], it['zn']), size=13))
        c.add_widget(Lbl(meta, size=13, color=OK if (q is None or q >= 0.7) else WARN, bold=True))
        if q is not None:
            c.add_widget(QBar(q))
        label = "Send to Menu 2 →" if target == 'fix2' else "Send to Menu 6 →"
        act = Row(height=42, gap=8)
        is_sel = (key is not None and key == getattr(self, "hl_key", None))
        prev = Btn("Show on chart", kind="secondary", height=42, size=13)
        prev.set_active(is_sel)
        prev.bind(on_release=lambda *_: self._preview_option(items, key))
        btn = Btn(label, kind="primary", height=42, size=13)
        btn.bind(on_release=lambda *_: self.transfer(option, target))
        act.add_widget(prev)
        act.add_widget(btn)
        c.add_widget(act)
        return c

    def _preview_option(self, items, key=None):
        self.hl_items = items
        self.hl_key = key
        self.render()

    def transfer(self, option, target):
        date, hms = self.when
        sights = sv.sights_from_finder(option, date, hms, dict(app().settings))
        app().open_form(target, sights=sights, params={}, scenario=None)


# ------------------------------------------------------------ self test
class SelfTestScreen(Page):
    title = "Self-test"

    def __init__(self, **kw):
        super().__init__(name="selftest", **kw)

    def on_pre_enter(self, *a):
        super().on_pre_enter(*a)
        app().run_async("Running self-test…", lambda: sv.run_mode('selftest', app().settings),
                        lambda out: app().show_result(out, 'selftest', None, replace=True))


# ---------------------------------------------------------- test center
def _res_markup(res):
    lines = []
    for row in res['rows']:
        col = "3cb871" if row['ok'] else "ec5252"
        lines.append("[color=%s]%s %s[/color]\n[color=a0adc0]   expected %s\n   actual   %s[/color]" % (
            col, "✓" if row['ok'] else "✗", row['label'], row['expected'], row['actual']))
    if res['error']:
        lines.append("[color=ec5252]Error: %s[/color]" % res['error'].strip().splitlines()[-1])
    return "\n".join(lines)


class TestCenter(Page):
    """Guided test scenarios.  Cards are built once per filter and updated in place
    (rebuilding all 30 cards on every tap froze the UI for a second on phones)."""
    title = "Test Center"

    def __init__(self, **kw):
        super().__init__(name="tests", **kw)
        self.results = {}
        self.filter = 1
        self.cards = {}
        self.head = Card(bg=CARD2)
        self.head.add_widget(Lbl("Guided test data", size=16, bold=True))
        self.head.add_widget(Lbl("Each scenario runs through the real menu calculation and is compared against expected values. \"Run\" checks automatically; \"Fill form\" loads the values so pressing Calculate compares again.", size=12, dim=True))
        self.sum_lbl = Lbl("Not run yet", size=18, bold=True)
        self.head.add_widget(self.sum_lbl)
        run = Btn("RUN ALL", kind="primary", height=52, size=17)
        run.bind(on_release=lambda *_: self.run_all())
        self.head.add_widget(run)
        self.col.add_widget(self.head)
        # --- Self-test is its own item
        self.st_card = Card(bg=(0.10, 0.20, 0.30, 1), gap=6)
        self.st_card.add_widget(Lbl("Self-test", size=17, bold=True, color=ACCENT))
        self.st_card.add_widget(Lbl("Built-in numerical self-check: calendar, Sun/Moon/Venus/Jupiter/Sirius ephemeris, reduction, and fix solver.", size=12, dim=True))
        self.st_res = None
        r = Row(height=44)
        b1 = Btn("Run", kind="secondary", height=44, size=14)
        b1.bind(on_release=lambda *_: self.run_selftest())
        b2 = Btn("Detailed result", kind="ghost", height=44, size=14)
        b2.bind(on_release=lambda *_: app().open_menu("selftest"))
        r.add_widget(b1)
        r.add_widget(b2)
        self.st_card.add_widget(r)
        self.col.add_widget(self.st_card)
        self.col.add_widget(Lbl("Menu scenarios", size=13, dim=True))
        opts = [(0, "All")] + [(i, str(i)) for i in range(1, 9)]
        self.seg = Segmented(opts, 1, on_change=self._filter, height=42, size=13)
        self.col.add_widget(self.seg)
        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.col.add_widget(self.list_box)
        self.col.add_widget(Widget_pad(40))
        self.render()

    def _visible(self):
        return [s for s in scn.scenarios_for(self.filter or None) if s['menu'] != 9]

    def _filter(self, v):
        self.filter = v
        self.render()

    def render(self):
        """(Re)build only the cards of the current menu filter."""
        self.list_box.clear_widgets()
        self.cards = {}
        last = None
        for sc in self._visible():
            if sc['menu'] != last:
                last = sc['menu']
                self.list_box.add_widget(Lbl(scn.MENU_TITLES[last], size=15, bold=True, color=ACCENT))
            card = self._card(sc)
            self.list_box.add_widget(card['box'])
            self.cards[sc['id']] = card
            if sc['id'] in self.results:
                self._apply(sc['id'], self.results[sc['id']])
        self._summary()

    def _card(self, sc):
        c = Card(bg=CARD, pad=10, gap=6)
        mark = "[color=a0adc0](comparison)[/color]" if sc.get('kind') == 'demo' else ""
        title = Lbl("[color=a0adc0]%s[/color]%s\n[b]%s[/b]" % (sc['id'], mark, sc['title']), size=15, markup=True)
        c.add_widget(title)
        c.add_widget(Lbl(sc['info'], size=12, dim=True))
        r = Row(height=44)
        run = Btn("Run", kind="secondary", height=44, size=14)
        run.bind(on_release=lambda *_: self.run_one(sc))
        fill = Btn("Fill form", kind="ghost", height=44, size=14)
        fill.bind(on_release=lambda *_: self.fill(sc))
        r.add_widget(run)
        r.add_widget(fill)
        c.add_widget(r)
        return dict(box=c, res=None, plot=None)

    def _apply(self, sid, res):
        card = self.cards.get(sid)
        if card is None:
            return
        card['box'].set_bg((0.07, 0.22, 0.15, 1) if res['ok'] else (0.30, 0.10, 0.10, 1))
        if card['res'] is None:
            card['res'] = Lbl("", size=12, markup=True)
            card['box'].add_widget(card['res'])
        card['res'].text = ("[b][color=%s]%s[/color][/b]\n" % ("3cb871" if res['ok'] else "ec5252",
                                                           "PASSED" if res['ok'] else "FAILED")) + _res_markup(res)
        out = res.get('outcome') or {}
        plot_cmds = out.get('plot') or []
        if plot_cmds:
            if card.get('plot') is None:
                cv = CelestialCanvas(size_hint_y=None, height=dp(220))
                card['box'].bind(width=lambda w, v, c=cv: setattr(c, "height", max(dp(180), (v - dp(20)) * 228.0 / 318.0)))
                card['box'].add_widget(cv)
                card['plot'] = cv
            cmds = list(plot_cmds)
            Clock.schedule_once(lambda dt, c=card['plot'], p=cmds: c.parent and c.set_commands(p), 0.15)
        elif card.get('plot') is not None:
            card['box'].remove_widget(card['plot'])
            card['plot'] = None

    def _summary(self):
        res = {k: v for k, v in self.results.items()}
        if res:
            passed = sum(1 for r in res.values() if r['ok'])
            self.sum_lbl.text = "%d / %d passed" % (passed, len(res))
            self.sum_lbl.color = OK if passed == len(res) else ERR

    def run_one(self, sc):
        app().run_async("Running…", lambda: scn.run_scenario(sc), lambda r: self._done(sc, r))

    def _done(self, sc, r):
        self.results[sc['id']] = r
        self._apply(sc['id'], r)
        self._summary()

    def run_all(self):
        items = scn.scenarios_for(None)

        def work():
            return [scn.run_scenario(s) for s in items]

        def done(rs):
            for s_, r in zip(items, rs):
                self.results[s_['id']] = r
                self._apply(s_['id'], r)
            self._show_selftest(self.results.get("M9-A"))
            self._summary()
        app().run_async("Running scenarios…", work, done)

    def run_selftest(self):
        sc = scn.get_scenario("M9-A")
        app().run_async("Running self-test…", lambda: scn.run_scenario(sc), self._selftest_done)

    def _selftest_done(self, r):
        self.results["M9-A"] = r
        self._show_selftest(r)
        self._summary()

    def _show_selftest(self, r):
        if r is None:
            return
        self.st_card.set_bg((0.07, 0.22, 0.15, 1) if r['ok'] else (0.30, 0.10, 0.10, 1))
        if self.st_res is None:
            self.st_res = Lbl("", size=13, markup=True)
            self.st_card.add_widget(self.st_res, index=len(self.st_card.children))
        self.st_res.text = ("[b][color=%s]%s[/color][/b]" % ("3cb871" if r['ok'] else "ec5252",
                                                         "ALL PASSED" if r['ok'] else "ERRORS"))

    def fill(self, sc):
        app().open_scenario(sc)

