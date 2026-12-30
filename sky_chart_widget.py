"""Kivy polar sky chart (no extra dependencies)."""
import math

from kivy.app import App
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget

CONSTELLATION_EDGES = {
    "Orion": [("Betelgeuse", "Rigel")],
    "Southern Cross": [("Acrux", "Gacrux"), ("Mimosa", "Gacrux")],
    "Centaurus": [("Rigil Kentaurus", "Hadar")],
    "Omurga": [("Canopus", "Miaplacidus"), ("Miaplacidus", "Avior")],
    "Summer Triangle": [("Vega", "Altair")],
    "Winter Triangle": [("Betelgeuse", "Sirius"), ("Aldebaran", "Betelgeuse")],
}


def hc_to_hs_approx(hc_deg):
    if hc_deg <= -1.0:
        return hc_deg
    ref = 1.0 / math.tan(math.radians(hc_deg + 7.31 / (hc_deg + 4.4)))
    return hc_deg + max(ref, 0.0) / 60.0


class SkyChartWidget(Widget):
    """Polar sky chart for DR and UTC (North up, Zn clockwise)."""

    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(330), **kw)
        self.data = None
        self.highlight = []
        self.title_text = ""
        self._hit_points = []
        self._label_boxes = []
        self.bind(pos=self._redraw, size=self._redraw)

    def set_sky(self, finder_data, highlight_items=None, title_text=""):
        self.data = finder_data
        self.highlight = [it["name"] for it in (highlight_items or [])]
        self.title_text = title_text
        self._redraw()

    def _draw_text(self, text, cx, cy, size_sp=10, color=(0.95, 0.97, 1.0, 1), bold=False, avoid=True):
        lbl = CoreLabel(text=text, font_size=dp(size_sp), bold=bold, color=color)
        lbl.refresh()
        tex = lbl.texture
        if not tex:
            return
        w, h = tex.size
        y_pos = cy
        if avoid:
            for shift in (0, 12, -12, 24, -24):
                cand_y = cy + dp(shift)
                x0, y0 = cx - w / 2.0, cand_y - h / 2.0
                overlap = any(
                    not (x0 + w < bx0 or x0 > bx1 or y0 + h < by0 or y0 > by1)
                    for (bx0, by0, bx1, by1) in self._label_boxes
                )
                if not overlap:
                    y_pos = cand_y
                    break
        x0, y0 = cx - w / 2.0, y_pos - h / 2.0
        self._label_boxes.append((x0, y0, x0 + w, y0 + h))
        Color(1, 1, 1, 1)
        Rectangle(texture=tex, pos=(x0, y0), size=(w, h))

    def _polar_xy(self, cx, cy, radius, zn_deg, alt_deg):
        r = radius * max(0.0, min(90.0, 90.0 - alt_deg)) / 90.0
        th = math.radians(zn_deg)
        return cx + r * math.sin(th), cy + r * math.cos(th)

    def _redraw(self, *_):
        self.canvas.clear()
        self._hit_points = []
        self._label_boxes = []
        if not self.data:
            return
        running = App.get_running_app()
        red_mode = bool(running and running.settings.get("night_red", 0))
        day = bool(self.data.get("day"))

        rows = list(self.data.get("rows", []))
        seen = {r["name"] for r in rows}
        for p in self.data.get("day_planets", []):
            if p["name"] not in seen:
                rows.append(p)

        hl_order = {name: i + 1 for i, name in enumerate(self.highlight)}

        pad_top = dp(26)
        pad_bot = dp(18)
        avail_w = max(dp(120), self.width - dp(28))
        avail_h = max(dp(120), self.height - pad_top - pad_bot)
        radius = min(avail_w, avail_h) * 0.46
        cx = self.x + self.width / 2.0
        cy = self.y + pad_bot + avail_h / 2.0

        with self.canvas:
            if red_mode:
                Color(0.04, 0.005, 0.005, 1)
            elif day:
                Color(0.06, 0.15, 0.25, 1)
            else:
                Color(0.035, 0.07, 0.11, 1)
            Rectangle(pos=self.pos, size=self.size)

            for alt_ring in (0, 15, 30, 60):
                rr = radius * (90.0 - alt_ring) / 90.0
                if red_mode:
                    Color(0.45, 0.07, 0.07, 0.85 if alt_ring == 0 else 0.45)
                else:
                    Color(0.22, 0.34, 0.47, 0.85 if alt_ring == 0 else 0.45)
                Line(circle=(cx, cy, rr), width=dp(1.2 if alt_ring == 0 else 0.7))

            if red_mode:
                Color(0.42, 0.07, 0.07, 0.45)
            else:
                Color(0.22, 0.34, 0.47, 0.45)
            Line(points=[cx - radius, cy, cx + radius, cy], width=dp(0.7))
            Line(points=[cx, cy - radius, cx, cy + radius], width=dp(0.7))

            by_name = {r["name"]: r for r in rows}
            if not day or any(by_name.get(n, {}).get("type") == "*" for n in hl_order):
                if red_mode:
                    Color(0.72, 0.14, 0.12, 0.45 if hl_order else 0.75)
                else:
                    Color(1.0, 0.83, 0.23, 0.45 if hl_order else 0.78)
                for pairs in CONSTELLATION_EDGES.values():
                    for a_name, b_name in pairs:
                        if a_name in by_name and b_name in by_name:
                            ax_, ay_ = self._polar_xy(cx, cy, radius, by_name[a_name]["zn"], by_name[a_name]["hc"])
                            bx_, by_ = self._polar_xy(cx, cy, radius, by_name[b_name]["zn"], by_name[b_name]["hc"])
                            Line(points=[ax_, ay_, bx_, by_], width=dp(1.0))

            for r in rows:
                px, py = self._polar_xy(cx, cy, radius, r["zn"], r["hc"])
                hs = r.get("hs", hc_to_hs_approx(r["hc"]))
                self._hit_points.append((px, py, r, hs))
                is_hl = r["name"] in hl_order

                if is_hl:
                    d = dp(18)
                    Color(*(0.85, 0.16, 0.14, 1) if red_mode else (0.13, 0.83, 0.93, 1))
                    Ellipse(pos=(px - d / 2, py - d / 2), size=(d, d))
                    self._draw_text(str(hl_order[r["name"]]), px, py, size_sp=10, color=(0.04, 0.02, 0.02, 1), bold=True)
                    self._draw_text(
                        "%s  Zn:%03.0f° est. Hs:%.1f°" % (r["label"], r["zn"], hs),
                        px,
                        py + dp(14),
                        size_sp=9,
                        color=(0.95, 0.35, 0.32, 1) if red_mode else (0.65, 0.96, 1.0, 1),
                        bold=True,
                    )
                elif r["type"] == "S":
                    d = dp(13)
                    Color(*(0.82, 0.18, 0.12, 1) if red_mode else (0.99, 0.88, 0.28, 1))
                    Ellipse(pos=(px - d / 2, py - d / 2), size=(d, d))
                    self._draw_text("Sun %.0f°/%.0f°" % (r["zn"], hs), px, py + dp(12), size_sp=9,
                                    color=(0.90, 0.28, 0.22, 1) if red_mode else (1, 0.94, 0.55, 1))
                elif r["type"] == "M":
                    d = dp(11)
                    Color(*(0.68, 0.16, 0.16, 1) if red_mode else (0.89, 0.92, 0.96, 1))
                    Ellipse(pos=(px - d / 2, py - d / 2), size=(d, d))
                    self._draw_text("Moon %.0f°/%.0f°" % (r["zn"], hs), px, py - dp(12), size_sp=9,
                                    color=(0.82, 0.26, 0.24, 1) if red_mode else (0.9, 0.93, 0.98, 1))
                elif r["type"] == "P":
                    d = dp(8)
                    Color(*(0.75, 0.15, 0.12, 1) if red_mode else (0.99, 0.72, 0.45, 1))
                    Ellipse(pos=(px - d / 2, py - d / 2), size=(d, d))
                    self._draw_text("%s %.0f°" % (r["label"], hs), px, py + dp(10), size_sp=8.5,
                                    color=(0.84, 0.24, 0.20, 1) if red_mode else (1, 0.82, 0.62, 1))
                else:
                    d = dp(5.5)
                    if red_mode:
                        Color(0.75, 0.18, 0.16, 0.42 if hl_order else 0.85)
                    else:
                        Color(0.86, 0.91, 0.96, 0.42 if hl_order else 0.85)
                    Ellipse(pos=(px - d / 2, py - d / 2), size=(d, d))

            txt_col = (0.88, 0.24, 0.22, 1) if red_mode else (0.82, 0.88, 0.95, 1)
            self._draw_text("K (0°)", cx, cy + radius + dp(9), size_sp=9.5, color=txt_col, bold=True)
            self._draw_text("G (180°)", cx, cy - radius - dp(9), size_sp=9, color=txt_col)
            self._draw_text("D", cx + radius + dp(9), cy, size_sp=9, color=txt_col)
            self._draw_text("B", cx - radius - dp(9), cy, size_sp=9, color=txt_col)
            head = self.title_text or ("DAY CHART (Zn / est. Hs)" if day else "NIGHT CHART (Zn / est. Hs)")
            self._draw_text(head, cx, self.top - dp(13), size_sp=10, color=txt_col, bold=True)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._hit_points:
            best = min(
                self._hit_points,
                key=lambda item: math.hypot(item[0] - touch.x, item[1] - touch.y),
            )
            if math.hypot(best[0] - touch.x, best[1] - touch.y) <= dp(26):
                _, _, r, hs = best
                running = App.get_running_app()
                if running:
                    extra = (' · ' + r['con']) if r.get('con') else ''
                    running.toast(
                        '%s%s — Zn %03.0f° · Hc %.1f° · est. Hs %.1f°' % (r['label'], extra, r['zn'], r['hc'], hs),
                        'ok',
                    )
                return True
        return super().on_touch_down(touch)
