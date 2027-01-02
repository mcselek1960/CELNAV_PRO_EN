"""Composite parts: plot canvas, star picker, sight card, result renderer."""
import datetime
from kivy.app import App
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

import celnav_service as sv
from kivy.uix.behaviors import ButtonBehavior
from kivy.effects.scroll import ScrollEffect
from kivy.graphics import Color, RoundedRectangle
from ui_widgets import (ACCENT, ACCENT_DK, BG, CARD, CARD2, DIM, ERR, FIELD, NORTH_FILL, OK,
                        SOUTH_FILL, TEXT, WARN, Btn, Card, Lbl, Row, Segmented, date_field,
                        time_field, DmsField, NumField, fs, hemi_chip)

core = sv.core


class CelestialCanvas(Widget):
    """Renders the ti_draw command list produced by the core plots."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.commands = []
        self.bind(pos=self.redraw, size=self.redraw, parent=self.redraw)

    def set_commands(self, commands):
        self.commands = commands
        self.redraw()

    def _xy(self, x, y, scale, ox, oy):
        return self.x + ox + x * scale, self.y + oy + (228 - y) * scale

    def redraw(self, *_):
        if not self.width or not self.height:
            return
        scale = min(self.width / 318.0, self.height / 228.0)
        ox = (self.width - 318.0 * scale) / 2.0
        oy = (self.height - 228.0 * scale) / 2.0
        self.canvas.clear()
        _run = App.get_running_app()
        _red = bool(_run and _run.settings.get('night_red', 0))
        with self.canvas:
            Color(*((0.05, 0.008, 0.008, 1) if _red else (0.98, 0.99, 1.0, 1)))
            Rectangle(pos=self.pos, size=self.size)
            for kind, rgb, values in self.commands:
                if _red:
                    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0
                    ink = (min(0.95, 0.35 + (1.0 - lum) * 0.60), 0.14, 0.12, 1)
                    Color(*ink)
                else:
                    Color(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, 1)
                if kind == "fill_rect":
                    x, y, w, h = values
                    px, py = self._xy(x, y + h, scale, ox, oy)
                    Rectangle(pos=(px, py), size=(w * scale, h * scale))
                elif kind in ("fill_circle", "draw_circle"):
                    x, y, r = values
                    px, py = self._xy(x, y, scale, ox, oy)
                    size = 2 * r * scale
                    if kind == "fill_circle":
                        Ellipse(pos=(px - size / 2, py - size / 2), size=(size, size))
                    else:
                        Line(circle=(px, py, r * scale), width=dp(1.1))
                elif kind == "draw_line":
                    x1, y1, x2, y2 = values
                    p1 = self._xy(x1, y1, scale, ox, oy)
                    p2 = self._xy(x2, y2, scale, ox, oy)
                    Line(points=(p1[0], p1[1], p2[0], p2[1]), width=dp(1.2))
                elif kind == "draw_text":
                    x, y, text = values
                    px, py = self._xy(x, y, scale, ox, oy)
                    title = (text.isupper() and len(text) > 8)
                    label = CoreLabel(text=text, font_size=max(dp(9), (13.5 if title else 11.5) * scale),
                                      color=((0.92, 0.28, 0.25, 1) if _red else (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, 1)))
                    label.refresh()
                    Rectangle(texture=label.texture, pos=(px, py - label.texture.size[1]),
                              size=label.texture.size)


class StarRow(ButtonBehavior, BoxLayout):
    def __init__(self, c, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, padding=[dp(12), dp(6)],
                         spacing=dp(8), **kw)
        self.height = dp(66)
        self.min_state_time = 0.10
        self.c = c
        self.selected = False
        with self.canvas.before:
            self._col = Color(*CARD2)
            self._rr = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._geom, size=self._geom, state=self._recolor)
        left = BoxLayout(orientation="vertical", spacing=dp(1))
        left.add_widget(_flat("[b]%s[/b]   [color=a0adc0]%s[/color]" % (c['name'], c['con']), 16, 24))
        left.add_widget(_flat("No %d · mag %.1f · %s" % (c['number'], c['mag'], c['hint']), 11, 30, dim=True))
        self.add_widget(left)
        chip = hemi_chip(c['hem'], w=58)
        from kivy.uix.anchorlayout import AnchorLayout
        holder = AnchorLayout(anchor_x="right", anchor_y="center", size_hint_x=None, width=dp(62))
        holder.add_widget(chip)
        self.add_widget(holder)
        self._geom()

    def _geom(self, *_):
        self._rr.pos = self.pos
        self._rr.size = self.size

    def on_press(self):
        self._col.rgba = ACCENT

    def on_release(self):
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: self._recolor(), 0.16)

    def _recolor(self, *_):
        self._col.rgba = ACCENT if self.state == "down" else (ACCENT_DK if self.selected else CARD2)

    def _sync_select_border(self, *_):
        self.canvas.after.clear()
        if (getattr(self, "selected", False) and self.parent is not None
                and self.width > 2 and self.height > 2):
            with self.canvas.after:
                Color(*ACCENT[:3], 0.9)
                Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=dp(1.8))

    def mark(self, selected):
        self.selected = bool(selected)
        self._recolor()
        if not getattr(self, "_sel_bound", False):
            self.bind(pos=self._sync_select_border, size=self._sync_select_border, parent=self._sync_select_border)
            self._sel_bound = True
        self._sync_select_border()


def _flat(text, size, height, dim=False):
    from kivy.uix.label import Label
    l = Label(text=text, markup=True, font_size=fs(size), color=DIM if dim else TEXT, halign="left",
              valign="middle", size_hint_y=None, height=dp(height))
    l.bind(size=lambda w, v: setattr(w, "text_size", (w.width, w.height)))
    return l


def _section_header(text, fill, ink=(0.05, 0.10, 0.20, 1)):
    from kivy.uix.label import Label
    l = Label(text=text, font_size=fs(13), bold=True, color=ink, halign="left", valign="middle",
              size_hint_y=None, height=dp(30), padding=(dp(12), 0))
    with l.canvas.before:
        Color(*fill)
        rr = RoundedRectangle(radius=[dp(8)])
    l.bind(pos=lambda w, v: setattr(rr, "pos", w.pos), size=lambda w, v: setattr(rr, "size", w.size))
    l.bind(size=lambda w, v: setattr(w, "text_size", (w.width, w.height)))
    return l


class StarPicker(ModalView):
    def __init__(self, **kw):
        super().__init__(size_hint=(0.94, 0.88), background_color=(0, 0, 0, 0.75),
                         auto_dismiss=True, **kw)
        self.on_pick = None
        self.current = None
        self.filter = "all"
        self.sort = "name"
        self.catalog = sv.star_catalog()
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        with root.canvas.before:
            Color(*BG)
            self._bg = RoundedRectangle(radius=[dp(16)])
        root.bind(pos=lambda w, v: setattr(self._bg, "pos", w.pos),
                  size=lambda w, v: setattr(self._bg, "size", w.size))
        root.add_widget(Lbl("Select star", size=18, bold=True))
        self.search = TextInput(hint_text="Search: name or constellation", multiline=False, size_hint_y=None,
                                height=dp(46), font_size=fs(16), background_color=FIELD,
                                foreground_color=TEXT, hint_text_color=(*DIM[:3], 0.6),
                                cursor_color=ACCENT, padding=[dp(12), dp(12)])
        self.search.bind(text=lambda *_: self.refresh())
        root.add_widget(self.search)
        self.seg_f = Segmented([("all", "All"), ("K", "North"), ("G", "South")], "all",
                               on_change=self._set_filter, height=40, size=13)
        root.add_widget(self.seg_f)
        self.seg_s = Segmented([("name", "Name"), ("mag", "Magnitude"), ("con", "Constellation")], "name",
                               on_change=self._set_sort, height=40, size=13)
        root.add_widget(self.seg_s)
        self.sv = ScrollView(bar_width=dp(4), scroll_distance=dp(14), effect_cls=ScrollEffect)
        self.box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.box.bind(minimum_height=self.box.setter("height"))
        self.sv.add_widget(self.box)
        root.add_widget(self.sv)
        close = Btn("Close", kind="ghost", height=44)
        close.bind(on_release=lambda *_: self.dismiss())
        root.add_widget(close)
        self.add_widget(root)
        self.rows = {}
        for c in self.catalog:
            r = StarRow(c)
            r.bind(on_release=lambda _r, i=c['idx']: self._pick(i))
            self.rows[c['idx']] = r
        self.hdr_n = _section_header("NORTHERN CELESTIAL HEMISPHERE", NORTH_FILL)
        self.hdr_s = _section_header("SOUTHERN CELESTIAL HEMISPHERE", SOUTH_FILL)
        self.empty = Lbl("No matching stars.", dim=True)
        self.refresh()

    def present(self, on_pick, current=None):
        self.on_pick = on_pick
        self.current = current
        for i, r in self.rows.items():
            r.mark(i == current)
        self.open(animation=False)

    def _set_filter(self, v):
        self.filter = v
        self.refresh()

    def _set_sort(self, v):
        self.sort = v
        self.refresh()

    def refresh(self):
        q = self.search.text.strip().lower()
        key = {"name": lambda c: c['name'].lower(), "mag": lambda c: c['mag'],
               "con": lambda c: (c['con'].lower(), c['name'].lower())}[self.sort]
        self.box.clear_widgets()
        shown = 0
        for hem, hdr in (("K", self.hdr_n), ("G", self.hdr_s)):
            if self.filter not in ("all", hem):
                continue
            items = [c for c in self.catalog if c['hem'] == hem and
                     (not q or q in c['name'].lower() or q in c['con'].lower())]
            if not items:
                continue
            items.sort(key=key)
            if self.filter == "all":
                self.box.add_widget(hdr)
            for c in items:
                self.box.add_widget(self.rows[c['idx']])
                shown += 1
        if not shown:
            self.box.add_widget(self.empty)
        self.sv.scroll_y = 1

    def _pick(self, idx):
        self.dismiss(animation=False)
        if self.on_pick:
            self.on_pick(idx)


BODY_OPTIONS = [(1, "Sun"), (2, "Moon"), (3, "Polaris"), (4, "Star"), (5, "Planets")]


def _hs_max():
    running = App.get_running_app()
    settings = getattr(running, "settings", None) or {}
    return core.hs_limit(settings.get("art_hor", 0))


class SightCard(Card):
    def __init__(self, title, allowed=(1, 2, 3, 4, 5), allow_readings=True,
                 removable=False, on_remove=None, auto_polar=False, **kw):
        super().__init__(**kw)
        self.title = title
        self.auto_date = None
        self.allowed = allowed
        self.auto_polar = auto_polar
        self.allow_readings = allow_readings
        self.star_idx = 0
        self.planet_idx = 0
        self.extra = []
        head = Row(height=34)
        self.head = Lbl(title, size=17, bold=True)
        head.add_widget(self.head)
        if removable:
            x = Btn("Remove", kind="ghost", height=34, size=13, size_hint_x=None, width=dp(78))
            x.bind(on_release=lambda *_: on_remove and on_remove(self))
            head.add_widget(x)
        self.add_widget(head)

        if auto_polar:
            self.body_seg = None
            self.add_widget(Lbl("Body: auto from DR latitude — Polaris in North, Sigma Octantis in South.",
                                size=13, dim=True))
        else:
            self.body_seg = Segmented([o for o in BODY_OPTIONS if o[0] in allowed],
                                      value=allowed[0], on_change=self._body_changed, height=42, size=13)
            self.add_widget(self.body_seg)
        self.star_btn = Btn("", kind="secondary", height=46, size=15)
        self.star_btn.bind(on_release=lambda *_: self._open_star_picker())
        self.planet_seg = Segmented([(i, n) for i, n in enumerate(sv.PLANET_LABELS)], 0,
                                    on_change=self._planet_changed, height=42, size=13)
        self.obj_box = BoxLayout(orientation="vertical", size_hint_y=None, height=0, opacity=0)
        self.add_widget(self.obj_box)

        self.add_widget(Lbl("Date  (day / month / year)", size=12, dim=True))
        self.date = date_field()
        self.add_widget(self.date)
        self.time_lbl = Lbl("Sight time  (watch time — per Settings time zone)", size=12, dim=True)
        self.add_widget(self.time_lbl)
        self.time = time_field()
        self.add_widget(self.time)
        self.add_widget(Lbl("Sextant altitude Hs", size=12, dim=True))
        self.hs = DmsField("Hs", max_deg=_hs_max())
        self.add_widget(self.hs)
        self.limb_box = BoxLayout(orientation="vertical", size_hint_y=None, height=0, spacing=dp(4))
        self.limb_lbl = Lbl("Observed limb", size=12, dim=True)
        self.limb = Segmented([(1, "Lower limb"), (2, "Upper limb")], 1, height=42, size=14)
        self.add_widget(self.limb_box)
        self.extra_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.extra_box.bind(minimum_height=self.extra_box.setter("height"))
        self.extra_box.height = 0
        self.add_widget(self.extra_box)
        if allow_readings:
            self.add_btn = Btn("+ Add reading (average)", kind="ghost", height=40, size=14)
            self.add_btn.bind(on_release=lambda *_: self.add_reading())
            self.add_widget(self.add_btn)
        self.est_hs = None
        self.est_lbl = Lbl("", size=12, color=WARN)
        self.add_widget(self.est_lbl)
        self.utc_lbl = Lbl("", size=12, dim=True)
        self.add_widget(self.utc_lbl)
        for f in self.fields():
            f.on_commit = lambda _f: self.update_preview()
        self._body_changed(self.body())

    def refresh_hs_limit(self):
        for f in [self.hs] + [r['hs'] for r in self.extra]:
            f.set_max(_hs_max())

    def fields(self):
        out = self.date.fields() + self.time.fields() + self.hs.fields()
        for r in self.extra:
            out += r['time'].fields() + r['hs'].fields()
        return out

    def body(self):
        return self.body_seg.value if self.body_seg is not None else 3

    def _swap_obj(self, widget, height):
        self.obj_box.clear_widgets()
        if widget is None:
            self.obj_box.height = 0
            self.obj_box.opacity = 0
            return
        self.obj_box.add_widget(widget)
        self.obj_box.height = dp(height)
        self.obj_box.opacity = 1

    def _body_changed(self, body):
        if body == 4:
            self._swap_obj(self.star_btn, 46)
            self._update_star_text()
        elif body == 5:
            self._swap_obj(self.planet_seg, 42)
        else:
            self._swap_obj(None, 0)
        show_limb = body in (1, 2)
        self.limb_box.clear_widgets()
        if show_limb:
            self.limb_box.add_widget(self.limb_lbl)
            self.limb_box.add_widget(self.limb)
        self.limb_box.height = dp(26 + 46) if show_limb else 0
        self.update_preview()

    def _update_star_text(self):
        cat = sv.star_catalog()[self.star_idx]
        self.star_btn.text = "★ %s · %s   (change)" % (cat['name'], cat['con'])

    def _open_star_picker(self):
        App.get_running_app().star_picker().present(self.set_star, self.star_idx)

    def set_star(self, idx):
        self.star_idx = idx
        self._update_star_text()
        self.update_preview()

    def _planet_changed(self, idx):
        self.planet_idx = idx
        self.update_preview()

    def add_reading(self, t=None, hs=None):
        if len(self.extra) >= 4:
            return None
        box = Card(bg=CARD2, pad=8, gap=6)
        head = Row(height=30)
        title_lbl = Lbl("Reading %d" % (len(self.extra) + 2), size=14, bold=True)
        head.add_widget(title_lbl)
        rm = Btn("Remove", kind="ghost", height=30, size=12, size_hint_x=None, width=dp(72))
        head.add_widget(rm)
        box.add_widget(head)
        tf, hf = time_field(), DmsField("Hs", max_deg=_hs_max())
        box.add_widget(Lbl("Time", size=12, dim=True))
        box.add_widget(tf)
        box.add_widget(Lbl("Hs", size=12, dim=True))
        box.add_widget(hf)
        row = dict(box=box, title_lbl=title_lbl, time=tf, hs=hf)
        if t is not None:
            tf.set_values(t)
        if hs is not None:
            hf.set_dms(*hs)
        rm.bind(on_release=lambda *_: self.remove_reading(row))
        self.extra.append(row)
        self.extra_box.add_widget(box)
        for f in tf.fields() + hf.fields():
            f.on_commit = lambda _f: self.update_preview()
        self.add_btn.disabled = len(self.extra) >= 4
        return row

    def remove_reading(self, row):
        self.extra_box.remove_widget(row['box'])
        self.extra.remove(row)
        for i, r in enumerate(self.extra):
            lbl = r.get("title_lbl")
            if lbl is not None:
                lbl.text = "Reading %d" % (i + 2)
        self.add_btn.disabled = False

    def problems(self):
        for w in [self.date, self.time, self.hs] + [x for r in self.extra for x in (r['time'], r['hs'])]:
            msg = w.check()
            if msg:
                return "%s — %s" % (self.title, msg)
        d, m, y = self.date.values()
        if not (self.date.f[0].text_value and self.date.f[1].text_value and self.date.f[2].text_value):
            return "%s — missing date" % self.title
        if not self.time.f[0].text_value:
            return "%s — missing time" % self.title
        if not self.hs.d.text_value:
            return "%s — missing Hs degrees" % self.title
        if d > core.days_in_month(y, m):
            return "%s — %d/%d/%d invalid date" % (self.title, d, m, y)
        return None

    def to_spec(self, polar_south=False):
        if self.auto_polar:
            body, idx = ((4, -1) if polar_south else (3, 0))
        else:
            body = self.body()
            idx = self.star_idx if body == 4 else (self.planet_idx if body == 5 else 0)
        readings = [dict(t=self.time.values(), hs=self.hs.get_dms())]
        for r in self.extra:
            readings.append(dict(t=r['time'].values(), hs=r['hs'].get_dms()))
        return dict(body=body, idx=idx, date=tuple(int(v) for v in self.date.values()),
                    readings=readings, limb=self.limb.value or 1)

    def load_spec(self, sp):
        if self.body_seg is not None and sp['body'] in self.allowed:
            self.body_seg.select(sp['body'], notify=False)
        if sp['body'] == 4:
            self.star_idx = sp['idx'] % len(core.STARS)
        if sp['body'] == 5:
            self.planet_idx = sp['idx']
            self.planet_seg.select(sp['idx'], notify=False)
        self._body_changed(sp['body'])
        self.date.set_values(sp['date'])
        r0 = sp['readings'][0]
        self.time.set_values(r0['t'])
        self.hs.set_dms(*r0['hs'])
        if sp['body'] in (1, 2):
            self.limb.select(sp.get('limb', 1), notify=False)
        self.est_hs = tuple(r0['hs']) if sp.get('est') else None
        for r in list(self.extra):
            self.remove_reading(r)
        for r in sp['readings'][1:]:
            self.add_reading(r['t'], r['hs'])
        self.update_preview()

    def _est_note(self):
        if self.est_hs is None:
            self.est_lbl.text = ""
        elif tuple(self.hs.get_dms()) == self.est_hs:
            self.est_lbl.text = ("Hs imported from Star Finder (estimated from Hc). Replace with your reading; tapping CALCULATE untouched should plot on DR (check).")
        else:
            self.est_lbl.text = "Hs edited manually."

    def update_preview(self):
        self._est_note()
        try:
            if self.problems():
                self.utc_lbl.text = ""
                return
            app = App.get_running_app()
            sp = self.to_spec()
            jd = sv.clock_to_jd(sp['date'], sp['readings'][0]['t'], app.settings if app else None)
            name = core.body_name(sp['body'], sp['idx'])
            self.utc_lbl.text = "%s · UTC %s" % (name, sv.jd_text(jd))
        except Exception:
            self.utc_lbl.text = ""


class SolarIeModal(ModalView):
    def __init__(self, on_apply=None, **kw):
        super().__init__(size_hint=(1, 1), background_color=(0, 0, 0, 0.78),
                         auto_dismiss=True, **kw)
        self.on_apply = on_apply
        self._kp_parent = None
        self._kp_index = 0
        from kivy.uix.anchorlayout import AnchorLayout
        self.shell = BoxLayout(orientation="vertical", size_hint=(1, 1))
        holder = AnchorLayout(anchor_x="center", anchor_y="center", padding=[dp(14), dp(10)])
        root = BoxLayout(orientation="vertical", size_hint=(1, None), padding=dp(14), spacing=dp(8))
        root.bind(minimum_height=root.setter("height"))
        with root.canvas.before:
            Color(*BG)
            self._bg = RoundedRectangle(radius=[dp(16)])
        root.bind(pos=lambda w, v: setattr(self._bg, "pos", w.pos),
                  size=lambda w, v: setattr(self._bg, "size", w.size))
        root.add_widget(Lbl("Calculate IE from Sun Diameter", size=17, bold=True))
        root.add_widget(Lbl("Enter positive dial readings (arcmin).", size=12, dim=True))
        r1 = Row(height=46)
        r1.add_widget(Lbl("Off the arc (+ ')", size=13, size_hint_x=0.55))
        self.off_f = NumField("Off the arc (')", "float", 0.0, 60.0, width=110, hint="32.0")
        r1.add_widget(self.off_f)
        root.add_widget(r1)
        r2 = Row(height=46)
        r2.add_widget(Lbl("On the arc (- ')", size=13, size_hint_x=0.55))
        self.on_f = NumField("On the arc (')", "float", 0.0, 60.0, width=110, hint="32.0")
        r2.add_widget(self.on_f)
        root.add_widget(r2)
        self.res_lbl = Lbl("Enter both readings and tap Compute.", size=13, color=WARN)
        root.add_widget(self.res_lbl)
        calc_btn = Btn("COMPUTE IE", kind="secondary", height=44, size=14)
        calc_btn.bind(on_release=lambda *_: self._compute())
        root.add_widget(calc_btn)
        act = Row(height=46, gap=8)
        cancel_btn = Btn("Cancel", kind="ghost", height=46, size=14)
        cancel_btn.bind(on_release=lambda *_: self.dismiss())
        self.apply_btn = Btn("Apply to IE", kind="primary", height=46, size=14)
        self.apply_btn.disabled = True
        self.apply_btn.bind(on_release=lambda *_: self._apply())
        act.add_widget(cancel_btn)
        act.add_widget(self.apply_btn)
        root.add_widget(act)
        holder.add_widget(root)
        self.shell.add_widget(holder)
        self.kp_slot = BoxLayout(orientation="vertical", size_hint_y=None, height=0)
        self.shell.add_widget(self.kp_slot)
        self.add_widget(self.shell)
        self._last_ie = None

    def _modal_fields(self):
        return [self.off_f, self.on_f]

    def on_open(self):
        running = App.get_running_app()
        if running and running.keypad is not None:
            kp = running.keypad
            kp.dismiss()
            self._kp_parent = kp.parent
            if self._kp_parent is not None:
                self._kp_index = self._kp_parent.children.index(kp)
                self._kp_parent.remove_widget(kp)
            self._prev_gf = kp.get_fields
            kp.get_fields = self._modal_fields
            kp.bind(height=self._sync_h)
            self.kp_slot.add_widget(kp)
            self.kp_slot.height = kp.height
            kp.attach(self.off_f)

    def _sync_h(self, kp, h):
        self.kp_slot.height = h

    def on_dismiss(self):
        running = App.get_running_app()
        if running and running.keypad is not None:
            kp = running.keypad
            kp.unbind(height=self._sync_h)
            kp.dismiss()
            if kp.parent is self.kp_slot:
                self.kp_slot.remove_widget(kp)
            if hasattr(self, "_prev_gf"):
                kp.get_fields = self._prev_gf
            if self._kp_parent is not None and kp.parent is None:
                self._kp_parent.add_widget(kp, index=self._kp_index)
            self._kp_parent = None

    def present(self):
        self._last_ie = None
        self.apply_btn.disabled = True
        self.res_lbl.text = "Enter both readings and tap Compute."
        self.res_lbl.color = WARN
        self.open(animation=False)

    def _compute(self):
        running = App.get_running_app()
        if running and running.keypad.field is not None:
            running.keypad.dismiss()
        for f in (self.off_f, self.on_f):
            msg = f.check()
            if msg:
                self.res_lbl.text = msg
                self.res_lbl.color = ERR
                return
        if not self.off_f.text_value or not self.on_f.text_value:
            self.res_lbl.text = "Please enter both readings."
            self.res_lbl.color = ERR
            return
        now = datetime.datetime.now(datetime.timezone.utc)
        res = sv.calc_solar_ie(self.off_f.get(0.0), self.on_f.get(0.0),
                               (now.day, now.month, max(1900, min(2049, now.year))))
        self._last_ie = res["ie"]
        side = "Off the arc (+)" if res["ie"] >= 0 else "On the arc (-)"
        sd_txt = "Measured SD: %.2f'" % res["sd_obs"]
        if res["sd_alm"] is not None:
            sd_txt += " (Almanac: %.2f', diff %+.2f')" % (res["sd_alm"], res["diff_sd"])
        self.res_lbl.text = "IE = %+.2f' [%s]\n%s" % (res["ie"], side, sd_txt)
        self.res_lbl.color = OK if (res["diff_sd"] is None or abs(res["diff_sd"]) <= 0.5) else WARN
        self.apply_btn.disabled = False

    def _apply(self):
        if self._last_ie is not None and self.on_apply:
            self.on_apply(self._last_ie)
        self.dismiss()
