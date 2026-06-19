from PIL import Image, ImageDraw

_COLORS: dict[str, str] = {
    'running': '#22c55e',  # green
    'paused':  '#eab308',  # yellow
    'error':   '#ef4444',  # red
    'idle':    '#6b7280',  # gray
}


def get_icon(status: str) -> Image.Image:
    color = _COLORS.get(status, _COLORS['idle'])
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, 60, 60], fill=color)
    return img
