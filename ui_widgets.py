"""Reusable touch widgets for the CELNAV PRO phone interface (Kivy)."""
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty,
                             ObjectProperty, StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.widget import Widget

# ------------------------------------------------------------------ theme
BG = (0.055, 0.09, 0.145, 1)
BAR = (0.04, 0.065, 0.11, 1)
CARD = (0.105, 0.155, 0.235, 1)
CARD2 = (0.14, 0.20, 0.30, 1)
FIELD = (0.07, 0.11, 0.18, 1)
ACCENT = (0.20, 0.56, 0.96, 1)
ACCENT_DK = (0.13, 0.38, 0.70, 1)
OK = (0.22, 0.72, 0.42, 1)
WARN = (0.96, 0.66, 0.20, 1)
ERR = (0.92, 0.32, 0.32, 1)
TEXT = (0.94, 0.96, 0.99, 1)
DIM = (0.63, 0.70, 0.79, 1)

DAY_THEME = dict(
    BG=(0.055, 0.09, 0.145, 1),
    BAR=(0.04, 0.065, 0.11, 1),
    CARD=(0.105, 0.155, 0.235, 1),
    CARD2=(0.14, 0.20, 0.30, 1),
    FIELD=(0.07, 0.11, 0.18, 1),
    ACCENT=(0.20, 0.56, 0.96, 1),
    ACCENT_DK=(0.13, 0.38, 0.70, 1),
    OK=(0.22, 0.72, 0.42, 1),
    WARN=(0.96, 0.66, 0.20, 1),
    ERR=(0.92, 0.32, 0.32, 1),
    TEXT=(0.94, 0.96, 0.99, 1),
    DIM=(0.63, 0.70, 0.79, 1),
)

RED_THEME = dict(
    BG=(0.04, 0.005, 0.005, 1),
    BAR=(0.07, 0.008, 0.008, 1),
    CARD=(0.11, 0.015, 0.015, 1),
    CARD2=(0.15, 0.022, 0.022, 1),
    FIELD=(0.06, 0.008, 0.008, 1),
    ACCENT=(0.68, 0.09, 0.09, 1),
    ACCENT_DK=(0.45, 0.05, 0.05, 1),
    OK=(0.62, 0.14, 0.10, 1),
    WARN=(0.76, 0.18, 0.08, 1),
    ERR=(0.86, 0.12, 0.12, 1),
    TEXT=(0.88, 0.22, 0.20, 1),
    DIM=(0.56, 0.14, 0.13, 1),
)


def apply_theme(night_red=False):
    pal = RED_THEME if night_red else DAY_THEME
    globals().update(pal)
    return pal

DEG = "\u00b0"
ICON_FONT = "data/fonts/DejaVuSans.ttf"        # ships with Kivy; has the symbols Roboto lacks
_SYMBOLS = set("\u2190\u2192\u2302\u2713\u2717\u2605\u2600\u263e\u25cf\u26a0\u2032\u2033\u2248\u03c3\u00b1\u232b\u25c0\u25b6\u2212")


def pick_font(text):
    return ICON_FONT if any(c in _SYMBOLS for c in text) else "Roboto"


def fs(size):
    return sp(size)


class Lbl(Label):
    """Left-aligned, wrapping label that sizes its own height."""

    def __init__(self, text="", size=14, color=TEXT, bold=False, dim=False,
                 halign="left", markup=False, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(text=text, font_size=fs(size), color=DIM if dim else color,
                         bold=bold, halign=halign, valign="middle", markup=markup, **kw)
        self.font_name = pick_font(text)
        self.bind(width=self._wrap, texture_size=self._fit,
                  text=lambda w, v: setattr(w, "font_name", pick_font(v)))
        self._wrap()

    def _wrap(self, *_):
        self.text_size = (self.width, None)

    def _fit(self, *_):
        self.height = max(dp(22), self.texture_size[1] + dp(4))


class Btn(ButtonBehavior, Label):
    """Flat rounded button.  kind: primary | secondary | ghost | danger | ok

    The background instructions are created once; touching or scrolling only
    updates their position/size/colour (rebuilding canvases was a major source
    of UI lag on phones)."""

    def __init__(self, text="", kind="secondary", size=16, height=48, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(text=text, font_size=fs(size), bold=True, color=TEXT,
                         halign="center", valign="middle", **kw)
        self.height = dp(height)
        self.min_state_time = 0.10
        self.kind = kind
        self.font_name = pick_font(text)
        self.bind(text=lambda w, v: setattr(w, "font_name", pick_font(v)))
        with self.canvas.before:
            self._col = Color(*self._base())
            self._rr = RoundedRectangle(radius=[dp(10)])
            self._ocol = Color(*DIM[:3], 0.5 if kind == "ghost" else 0)
            self._line = Line(width=1)
        self._flash = False
        self._active = False
        self.bind(pos=self._geom, size=self._geom, state=self._recolor)
        self.bind(size=lambda *_: setattr(self, "text_size", (self.width - dp(12), None)))
        self._geom()

    def _base(self):
        return {"primary": ACCENT, "secondary": CARD2, "ghost": (0, 0, 0, 0),
                "danger": ERR, "ok": OK}[self.kind]

    def on_press(self):
        # A bright transient is still perceptible on fast taps, even on ghost keys.
        self._flash = True
        self._recolor()
        Clock.schedule_once(self._end_flash, 0.16)

    def _end_flash(self, dt):
        self._flash = False
        self._recolor()

    def set_active(self, active):
        self._active = bool(active)
        self._recolor()

    def _recolor(self, *_):
        base = self._base()
        if self._flash or self.state == "down":
            # Visible confirmation in both normal and bridge-red palettes.
            self._col.rgba = (min(1, base[0] * 0.40 + ACCENT[0] * 0.60),
                              min(1, base[1] * 0.40 + ACCENT[1] * 0.60),
                              min(1, base[2] * 0.40 + ACCENT[2] * 0.60), 1)
            self._ocol.rgba = (1, 1, 1, 0.98)
            self._line.width = dp(2.6)
        elif self._active:
            self._col.rgba = (min(1, base[0] * 0.65 + ACCENT[0] * 0.35),
                              min(1, base[1] * 0.65 + ACCENT[1] * 0.35),
                              min(1, base[2] * 0.65 + ACCENT[2] * 0.35), 1)
            self._ocol.rgba = (*ACCENT[:3], 0.95)
            self._line.width = dp(2.2)
        else:
            self._col.rgba = base
            self._ocol.rgba = (*DIM[:3], 0.55 if self.kind == "ghost" else 0.18)
            self._line.width = dp(1.0)

    def _geom(self, *_):
        self._rr.pos = self.pos
        self._rr.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))


class Card(BoxLayout):
    """Rounded vertical container that grows with its content."""

    def __init__(self, bg=CARD, pad=12, gap=8, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("size_hint_y", None)
        super().__init__(padding=dp(pad), spacing=dp(gap), **kw)
        with self.canvas.before:
            self._bgc = Color(*bg)
            self._rr = RoundedRectangle(radius=[dp(14)])
        self.bind(minimum_height=self.setter("height"), pos=self._geom, size=self._geom)
        self._geom()

    def set_bg(self, rgba):
        self._bgc.rgba = rgba

    def _geom(self, *_):
        self._rr.pos = self.pos
        self._rr.size = self.size


class QBar(Widget):
    """Thin progress bar (0..1) used for the 3-LOP quality."""

    def __init__(self, q, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(**kw)
        self.height = dp(8)
        self.q = max(0.0, min(1.0, q))
        with self.canvas:
            Color(*FIELD)
            self._back = RoundedRectangle(radius=[dp(4)])
            Color(*(OK if self.q >= 0.7 else WARN))
            self._fill = RoundedRectangle(radius=[dp(4)])
        self.bind(pos=self._geom, size=self._geom)

    def _geom(self, *_):
        self._back.pos = self.pos
        self._back.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (self.width * self.q, self.height)


class Chip(Label):
    """Small coloured tag (hemisphere, type).  Dark text on a light fill."""

    def __init__(self, text, fill, ink=(0.05, 0.10, 0.20, 1), size=11, w=64, h=24, **kw):
        kw.setdefault("size_hint", (None, None))
        super().__init__(text=text, font_size=fs(size), bold=True, color=ink,
                         halign="center", valign="middle", **kw)
        self.size = (dp(w), dp(h))
        with self.canvas.before:
            Color(*fill)
            self._rr = RoundedRectangle(radius=[dp(h / 2.0)])
        self.bind(pos=self._geom, size=self._geom)
        self.bind(size=lambda *_: setattr(self, "text_size", self.size))
        self._geom()

    def _geom(self, *_):
        self._rr.pos = self.pos
        self._rr.size = self.size


# Hemisphere colours: light blue for North, light yellow for South.
NORTH_FILL = (0.66, 0.84, 1.00, 1)
SOUTH_FILL = (1.00, 0.92, 0.55, 1)


def hemi_chip(hem, w=64):
    """hem: 'K' / 'G' (also accepts North/South)."""
    north = hem in ("K", "N", "North")
    return Chip("NORTH" if north else "SOUTH", NORTH_FILL if north else SOUTH_FILL, w=w)


class Row(BoxLayout):
    def __init__(self, height=48, gap=6, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(orientation="horizontal", spacing=dp(gap), **kw)
        self.height = dp(height)


class Segmented(BoxLayout):
    """Row of exclusive toggle buttons.  .value is the selected key."""
    value = ObjectProperty(None, allownone=True)

    def __init__(self, options, value=None, on_change=None, height=44, size=14, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(orientation="horizontal", spacing=dp(4), **kw)
        self.height = dp(height)
        self._cb = on_change
        self._buttons = {}
        self._group = "seg%d" % id(self)
        for key, label in options:
            b = ToggleButton(text=label, group=self._group, font_size=fs(size), bold=True,
                             background_normal="", background_down="",
                             background_color=CARD2, color=TEXT, allow_no_selection=False)
            b.bind(on_release=lambda _b, k=key: self.select(k))
            b.bind(state=lambda _b, state, k=key: self._pressed(k, state))
            self._buttons[key] = b
            self.add_widget(b)
        self.select(value if value in self._buttons else options[0][0], notify=False)

    def _pressed(self, key, state):
        b = self._buttons.get(key)
        if b is not None:
            # A selected toggle is still visibly highlighted on repeated taps.
            b.color = (1, 1, 1, 1) if state == "down" else TEXT

    def select(self, key, notify=True):
        if key not in self._buttons:
            return
        self.value = key
        for k, b in self._buttons.items():
            is_sel = (k == key)
            b.state = "down" if is_sel else "normal"
            b.background_color = ACCENT if is_sel else CARD2
            b._seg_selected = is_sel

            def _redraw_seg(btn, *_args):
                btn.canvas.after.clear()
                if (getattr(btn, "_seg_selected", False) and btn.parent is not None
                        and btn.width > 2 and btn.height > 2):
                    with btn.canvas.after:
                        Color(1, 1, 1, 0.75)
                        Line(rounded_rectangle=(btn.x, btn.y, btn.width, btn.height, dp(8)), width=dp(1.5))

            if not getattr(b, "_seg_bound", False):
                b.bind(pos=_redraw_seg, size=_redraw_seg, parent=_redraw_seg)
                b._seg_bound = True
            _redraw_seg(b)
        if notify and self._cb:
            self._cb(key)

    def enable(self, keys):
        for k, b in self._buttons.items():
            b.disabled = k not in keys
            b.opacity = 1.0 if k in keys else 0.35


# ------------------------------------------------------------- numeric field
class NumField(ButtonBehavior, Label):
    """Read-only numeric box.  Tapping it opens the in-app keypad."""
    keypad = None                    # shared Keypad, set by the app
    text_value = StringProperty("")
    active = BooleanProperty(False)
    invalid = BooleanProperty(False)

    def __init__(self, name="", kind="int", lo=None, hi=None, signed=False,
                 default="", width=64, hint="0", **kw):
        kw.setdefault("size_hint", (None, None))
        super().__init__(font_size=fs(18), color=TEXT, halign="center", valign="middle", **kw)
        self.name = name
        self.kind = kind
        self.lo = lo
        self.hi = hi
        self.signed = signed
        self.hint = hint
        self.default = default
        self.width = dp(width)
        self.height = dp(46)
        self.text_value = str(default) if default != "" else ""
        self.on_commit = None
        self._flash = False
        with self.canvas.before:
            Color(*FIELD)
            self._rr = RoundedRectangle(radius=[dp(8)])
            self._bcol = Color(1, 1, 1, 0.10)
            self._line = Line(width=1)
        self.bind(pos=self._geom, size=self._geom, active=self._border, invalid=self._border,
                  text_value=self._refresh)
        self.bind(size=lambda *_: setattr(self, "text_size", self.size))
        self._refresh()
        self._geom()

    # --- value access
    def _refresh(self, *_):
        if self.text_value == "":
            self.text = self.hint
            self.color = (*DIM[:3], 0.45)
        else:
            self.text = self.text_value
            self.color = TEXT

    def set_value(self, v):
        if v is None or v == "":
            self.text_value = ""
        elif isinstance(v, float) and self.kind == "int":
            self.text_value = str(int(round(v)))
        elif isinstance(v, float):
            self.text_value = ("%.4f" % v).rstrip("0").rstrip(".")
        else:
            self.text_value = str(v)
        self.invalid = False

    def get(self, empty=0):
        t = self.text_value
        if t in ("", "-", ".", "-."):
            return empty
        try:
            return int(t) if self.kind == "int" else float(t)
        except ValueError:
            return empty

    def check(self):
        """Return None when valid, else a short message."""
        t = self.text_value
        if t in ("", "-", ".", "-."):
            ok = True if t == "" else False
            if not ok:
                return "%s: invalid number" % self.name
            v = 0
        else:
            try:
                v = int(t) if self.kind == "int" else float(t)
            except ValueError:
                return "%s: invalid number" % self.name
        if self.lo is not None and v < self.lo:
            return "%s: at least %s" % (self.name, self.lo)
        if self.hi is not None and v > self.hi:
            return "%s: at most %s" % (self.name, self.hi)
        return None

    # --- interaction
    def on_press(self):
        self._flash = True
        self._border()
        Clock.schedule_once(self._end_flash, 0.16)

    def _end_flash(self, dt):
        self._flash = False
        self._border()

    def on_release(self):
        if self.keypad is not None:
            self.keypad.attach(self)

    def commit(self):
        self.invalid = self.check() is not None
        if self.on_commit:
            self.on_commit(self)

    def _geom(self, *_):
        self._rr.pos = self.pos
        self._rr.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(8))

    def _border(self, *_):
        if self.invalid:
            self._bcol.rgba = ERR
        elif self.active or self._flash or self.state == "down":
            self._bcol.rgba = ACCENT
        else:
            self._bcol.rgba = (1, 1, 1, 0.10)
        self._line.width = dp(2.5) if (self.active or self.invalid or self._flash or self.state == "down") else 1


class Keypad(BoxLayout):
    """Docked numeric keypad that edits the active NumField.

    IMPORTANT: while hidden, its buttons are removed from the widget tree.  A
    0-px-high BoxLayout still lays its (fixed height) children out, so they used
    to spill over the bottom ~300 px of the screen and silently swallowed the
    touches meant for the buttons underneath (opacity 0 does not stop touches)."""

    def __init__(self, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=0, **kw)
        self.field = None
        self.fresh = True
        self.get_fields = lambda: []
        self.on_show = None
        with self.canvas.before:
            Color(*BAR)
            self._bg = Rectangle()
            Color(*ACCENT[:3], 0.6)
            self._top = Rectangle()
        self.bind(pos=self._geom, size=self._geom)
        self.body = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        self.title = Lbl("", size=13, dim=True)
        self.title.height = dp(22)
        self.body.add_widget(self.title)
        grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(4 * 52 + 3 * 6))
        keys = ["7", "8", "9", "\u232b", "4", "5", "6", "C", "1", "2", "3", "\u00b1",
                ".", "0", "\u25c0", "\u25b6"]
        for k in keys:
            kind = "ghost" if k in ("\u232b", "C", "\u00b1", ".", "\u25c0", "\u25b6") else "secondary"
            b = Btn(k, kind="secondary" if kind == "secondary" else "ghost", size=20, height=52)
            b.bind(on_press=lambda _b, key=k: self.press(key))      # react on touch-down
            grid.add_widget(b)
        self.body.add_widget(grid)
        self.done = Btn("Done", kind="primary", size=18, height=50)
        self.done.bind(on_press=lambda *_: self.dismiss())
        self.body.add_widget(self.done)
        self._full = dp(22 + 4 * 52 + 3 * 6 + 50 + 6 * 3 + 16)
        self._shown = False

    def _geom(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        active = (self.parent is not None and self.height > dp(2) and self.width > 0)
        if active:
            self._top.pos = (self.x, self.top - dp(2))
            self._top.size = (self.width, dp(2))
        else:
            self._top.pos = (self.x, self.y)
            self._top.size = (0, 0)

    # --- show / hide
    def attach(self, field):
        if self.field is not None and self.field is not field:
            self._leave(self.field)
        self.field = field
        field.active = True
        self.fresh = True
        self._update_title()
        if not self._shown:
            self.add_widget(self.body)
            self._shown = True
        self.height = self._full
        Clock.schedule_once(lambda dt: self._notify(field), 0.05)

    def _notify(self, field):
        if self.on_show:                 # host scrolls the field into view
            self.on_show(field)

    def _leave(self, field):
        field.active = False
        field.commit()

    def dismiss(self):
        if self.field is not None:
            self._leave(self.field)
        self.field = None
        self.height = 0
        if self._shown:
            self.remove_widget(self.body)          # no invisible buttons left on screen
            self._shown = False

    def _update_title(self):
        f = self.field
        rng = ""
        if f.lo is not None and f.hi is not None:
            rng = "   (%s … %s)" % (f.lo, f.hi)
        self.title.text = f.name + rng

    def press(self, key):
        f = self.field
        if f is None:
            return
        t = f.text_value
        if key in "0123456789":
            if self.fresh:
                t = ""
            t += key
        elif key == ".":
            if f.kind == "float":
                if self.fresh:
                    t = ""
                if "." not in t:
                    t += "." if t not in ("", "-") else "0."
        elif key == "\u00b1":
            if f.signed or f.lo is None or f.lo < 0:
                t = t[1:] if t.startswith("-") else "-" + t
        elif key == "\u232b":
            t = t[:-1]
        elif key == "C":
            t = ""
        elif key in ("\u25c0", "\u25b6"):
            self.move(-1 if key == "\u25c0" else 1)
            return
        self.fresh = False
        f.text_value = t
        f.invalid = f.check() is not None

    def move(self, step):
        fields = [x for x in self.get_fields() if not x.disabled]
        if self.field not in fields:
            return
        i = fields.index(self.field) + step
        if 0 <= i < len(fields):
            self.attach(fields[i])
        else:
            self.dismiss()


# ---------------------------------------------------------- composite fields
def _sep(text, w=14):
    l = Label(text=text, font_size=fs(16), color=DIM, size_hint=(None, None))
    l.width = dp(w)
    l.height = dp(46)
    return l


class DmsField(BoxLayout):
    """Degrees / minutes / seconds, optionally with a hemisphere toggle."""

    def __init__(self, title, max_deg=90, hemi=None, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, spacing=dp(2), **kw)
        self.height = dp(46)
        self.max_deg = max_deg
        self.d = NumField(title + " deg", "int", 0, max_deg, width=54, hint="0")
        self.m = NumField(title + " min", "int", 0, 59, width=46, hint="0")
        self.s = NumField(title + " sec", "float", 0.0, 59.999, width=58, hint="0.0")
        for w in (self.d, _sep(DEG, 12), self.m, _sep("'", 10), self.s, _sep('"', 12)):
            self.add_widget(w)
        self.hemi = None
        if hemi:
            self.hemi = Segmented(hemi, height=46, size=11, size_hint_x=None, width=dp(78))
            self.add_widget(self.hemi)

    def set_max(self, max_deg):
        self.max_deg = self.d.hi = max_deg

    def fields(self):
        return [self.d, self.m, self.s]

    def set_deg(self, deg):
        from celnav_service import dms
        d, m, s = dms(deg)
        self.d.set_value(d)
        self.m.set_value(m)
        self.s.set_value(s)
        if self.hemi is not None:
            keys = self.hemi_keys()
            self.hemi.select(keys[0] if deg >= 0 else keys[1], notify=False)

    def hemi_keys(self):
        return list(self.hemi._buttons.keys())

    def set_dms(self, d, m, s):
        self.d.set_value(d)
        self.m.set_value(m)
        self.s.set_value(s)

    def get_dms(self):
        return (self.d.get(0), self.m.get(0), self.s.get(0.0))

    def get_deg(self):
        d, m, s = self.get_dms()
        v = d + m / 60.0 + s / 3600.0
        if self.hemi is not None and self.hemi.value == self.hemi_keys()[1]:
            v = -v
        return v

    def check(self):
        for f in self.fields():
            msg = f.check()
            if msg:
                return msg
        d, m, s = self.get_dms()
        if d + m / 60.0 + s / 3600.0 > self.max_deg + 1e-9:
            return "%s: at most %s°" % (self.d.name.split(" ")[0], self.max_deg)
        return None


class TripleField(BoxLayout):
    """Three small integer/float fields with separators (date, time)."""

    def __init__(self, specs, seps, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, spacing=dp(2), **kw)
        self.height = dp(46)
        self.f = []
        for i, sp_ in enumerate(specs):
            nf = NumField(sp_['name'], sp_.get('kind', 'int'), sp_.get('lo'), sp_.get('hi'),
                          width=sp_.get('width', 56), hint=sp_.get('hint', '0'))
            self.f.append(nf)
            self.add_widget(nf)
            if i < len(seps):
                self.add_widget(_sep(seps[i], 14))

    def fields(self):
        return list(self.f)

    def values(self):
        return tuple(x.get(0) for x in self.f)

    def set_values(self, vals):
        for nf, v in zip(self.f, vals):
            nf.set_value(v)

    def check(self):
        for nf in self.f:
            msg = nf.check()
            if msg:
                return msg
        return None


def date_field():
    return TripleField([dict(name="Day", lo=1, hi=31, hint="dd"),
                        dict(name="Month", lo=1, hi=12, hint="mm"),
                        dict(name="Year", lo=1900, hi=2049, width=76, hint="yyyy")], ["/", "/"])


def time_field():
    return TripleField([dict(name="Hour", lo=0, hi=23, hint="hh"),
                        dict(name="Min", lo=0, hi=59, hint="mm"),
                        dict(name="Sec", kind="float", lo=0.0, hi=59.999, width=70, hint="ss.s")],
                       [":", ":"])


def collect_fields(widget):
    """All NumFields below `widget`, in on-screen reading order."""
    out = []

    def walk(w):
        if isinstance(w, NumField):
            out.append(w)
        for c in getattr(w, "children", []):
            walk(c)
    walk(widget)
    out = [f for f in out if f.parent is not None and not f.disabled and f.opacity > 0.01]
    out.sort(key=lambda f: (-round(f.to_window(f.x, f.top)[1] / dp(6)), f.to_window(f.x, f.y)[0]))
    return out
