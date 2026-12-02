"""Draw simple national flags with Pillow for the demonstration data.

National flag designs are not subject to copyright; these renderings are drawn
from their official proportions and colours, so no third-party image licence
applies.
"""
from io import BytesIO

from PIL import Image, ImageDraw

WIDTH = 600


def _canvas(height_ratio, background):
    height = round(WIDTH * height_ratio)
    image = Image.new('RGB', (WIDTH, height), background)
    return image, ImageDraw.Draw(image), height


def _horizontal(colors, weights=None, ratio=2 / 3):
    weights = weights or [1] * len(colors)
    image, draw, height = _canvas(ratio, colors[0])
    total, top = sum(weights), 0.0
    for color, weight in zip(colors, weights):
        bottom = top + height * weight / total
        draw.rectangle([0, round(top), WIDTH, round(bottom)], fill=color)
        top = bottom
    return image


def _vertical(colors, ratio=2 / 3):
    image, draw, height = _canvas(ratio, colors[0])
    band = WIDTH / len(colors)
    for index, color in enumerate(colors):
        draw.rectangle([round(index * band), 0, round((index + 1) * band), height], fill=color)
    return image


def _nordic(field, crosses, units_wide, units_high):
    """`crosses` are (colour, x0, x1, y0, y1) in flag units, drawn outer to inner."""
    image, draw, height = _canvas(units_high / units_wide, field)
    sx, sy = WIDTH / units_wide, height / units_high
    for color, x0, x1, y0, y1 in crosses:
        draw.rectangle([round(x0 * sx), 0, round(x1 * sx) - 1, height], fill=color)
        draw.rectangle([0, round(y0 * sy), WIDTH, round(y1 * sy) - 1], fill=color)
    return image


def _disc(background, color, ratio=2 / 3, diameter=3 / 5):
    image, draw, height = _canvas(ratio, background)
    radius = height * diameter / 2
    cx, cy = WIDTH / 2, height / 2
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)
    return image


FLAG_PAINTERS = {
    'NL': lambda: _horizontal(['#AE1C28', '#FFFFFF', '#21468B']),
    'DE': lambda: _horizontal(['#000000', '#DD0000', '#FFCE00'], ratio=3 / 5),
    'FR': lambda: _vertical(['#002654', '#FFFFFF', '#CE1126']),
    'BG': lambda: _horizontal(['#FFFFFF', '#00966E', '#D62612'], ratio=3 / 5),
    'SE': lambda: _nordic('#006AA7', [('#FECC00', 5, 7, 4, 6)], 16, 10),
    'NO': lambda: _nordic('#BA0C2F', [('#FFFFFF', 6, 10, 6, 10), ('#00205B', 7, 9, 7, 9)], 22, 16),
    'DK': lambda: _nordic('#C8102E', [('#FFFFFF', 12, 16, 12, 16)], 37, 28),
    'FI': lambda: _nordic('#FFFFFF', [('#002F6C', 5, 8, 4, 7)], 18, 11),
    'IS': lambda: _nordic('#02529C', [('#FFFFFF', 7, 11, 7, 11), ('#DC1E35', 8, 10, 8, 10)], 25, 18),
    'JP': lambda: _disc('#FFFFFF', '#BC002D'),
    'TH': lambda: _horizontal(['#A51931', '#F4F5F8', '#2D2A4A', '#F4F5F8', '#A51931'], [1, 1, 2, 1, 1]),
    'NG': lambda: _vertical(['#008751', '#FFFFFF', '#008751'], ratio=1 / 2),
    'PE': lambda: _vertical(['#D91023', '#FFFFFF', '#D91023']),
}


def _to_png(image):
    buffer = BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


def flag_png(iso_alpha2):
    """PNG bytes for a supported flag, or None (the site then shows an emoji fallback)."""
    painter = FLAG_PAINTERS.get(iso_alpha2)
    return _to_png(painter()) if painter else None


def flag_strip_png(iso_codes, size=(1200, 675), background='#F6F7F4'):
    """A cover image showing several flags side by side."""
    canvas = Image.new('RGB', size, background)
    flags = [FLAG_PAINTERS[code]() for code in iso_codes]
    gap = 40
    flag_height = 130
    widths = [round(flag.width * flag_height / flag.height) for flag in flags]
    x = (size[0] - sum(widths) - gap * (len(flags) - 1)) // 2
    y = (size[1] - flag_height) // 2
    for flag, width in zip(flags, widths):
        canvas.paste(flag.resize((width, flag_height)), (x, y))
        x += width + gap
    return _to_png(canvas)
