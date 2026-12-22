import colorsys

FALLBACK = "#dee2e6"  # used when an item has no category or an invalid colour


def _to_rgb(hex_color):
    value = (hex_color or "").strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        return None
    try:
        return tuple(int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return None


def _to_hex(r, g, b):
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def _luminance(rgb):
    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _shade(hue, lightness, saturation):
    lightness = min(max(lightness, 0), 1)
    saturation = min(max(saturation, 0), 1)
    return _to_hex(*colorsys.hls_to_rgb(hue % 1.0, lightness, saturation))


def card_palette(hex_color):
    """Build a matching set of colours from one base colour."""
    rgb = _to_rgb(hex_color) or _to_rgb(FALLBACK)
    h, l, s = colorsys.rgb_to_hls(*rgb)
    light_bg = _luminance(rgb) > 0.35

    ink = _shade(h, 0.16, s) if light_bg else _shade(h, 0.93, s)

    neighbour = h + 30 / 360  # 30 degrees round the colour wheel
    badge = (
        _shade(neighbour, l - 0.14, s) if light_bg else _shade(neighbour, l + 0.14, s)
    )
    badge_ink = "#1a1a2e" if _luminance(_to_rgb(badge)) > 0.3 else "#ffffff"

    return {"bg": _to_hex(*rgb), "ink": ink, "badge": badge, "badge_ink": badge_ink}
