"""Mock ti_draw module for Android/PC: records drawing commands for CelestialCanvas."""

_commands = []
_color = (0, 0, 0)


def clear():
    _commands.clear()


def use_buffer():
    pass


def paint_buffer():
    pass


def set_color(r, g, b):
    global _color
    _color = (int(r), int(g), int(b))


def fill_rect(x, y, w, h):
    _commands.append(("fill_rect", _color, (float(x), float(y), float(w), float(h))))


def fill_circle(x, y, r):
    _commands.append(("fill_circle", _color, (float(x), float(y), float(r))))


def draw_circle(x, y, r):
    _commands.append(("draw_circle", _color, (float(x), float(y), float(r))))


def draw_line(x1, y1, x2, y2):
    _commands.append(("draw_line", _color, (float(x1), float(y1), float(x2), float(y2))))


def draw_text(x, y, text):
    _commands.append(("draw_text", _color, (float(x), float(y), str(text))))
