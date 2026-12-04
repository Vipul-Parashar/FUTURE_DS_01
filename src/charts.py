"""
Publication-quality chart generator (high-DPI PNG + vector SVG) for FUTURE_DS_01.
Uses Pillow with 2x supersampling for crisp anti-aliased PNGs and clean SVG output.
"""

from __future__ import annotations

import os
from html import escape
from typing import Sequence
from PIL import Image, ImageDraw, ImageFont


PALETTE = {
    "bg": "#FFFFFF",
    "panel": "#F8FAFC",
    "grid": "#E2E8F0",
    "axis": "#94A3B8",
    "text": "#0F172A",
    "muted": "#475569",
    "primary": "#2563EB",
    "secondary": "#0EA5E9",
    "accent": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "purple": "#7C3AED",
}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    )
    for name in candidates:
        for base in ["", "C:/Windows/Fonts/"]:
            try:
                return ImageFont.truetype(base + name, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _fmt_currency(val: float) -> str:
    if abs(val) >= 1_000_000:
        return f"${val / 1_000_000:.2f}M"
    if abs(val) >= 1_000:
        return f"${val / 1_000:.1f}K"
    return f"${val:,.0f}"


def save_dual_line_chart(
    out_png: str,
    out_svg: str,
    title: str,
    subtitle: str,
    labels: Sequence[str],
    series_a: Sequence[float],
    series_b: Sequence[float],
    name_a: str,
    name_b: str,
) -> None:
    """Render a dual-series monthly trend line chart as both 2x PNG and SVG."""
    w, h = 1100, 560
    s = 2  # 2x supersampling for crisp anti-aliasing
    img = Image.new("RGB", (w * s, h * s), PALETTE["bg"])
    draw = ImageDraw.Draw(img)

    f_title = _load_font(22 * s, bold=True)
    f_sub = _load_font(13 * s)
    f_axis = _load_font(11 * s)
    f_leg = _load_font(12 * s, bold=True)

    pad_l, pad_r, pad_t, pad_b = 95, 40, 105, 78
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b

    # Header
    draw.text((40 * s, 26 * s), title, fill=PALETTE["text"], font=f_title)
    draw.text((40 * s, 56 * s), subtitle, fill=PALETTE["muted"], font=f_sub)

    # Legend
    draw.rectangle([w * s - 310 * s, 38 * s, w * s - 294 * s, 46 * s], fill=PALETTE["primary"])
    draw.text((w * s - 288 * s, 33 * s), name_a, fill=PALETTE["text"], font=f_leg)
    draw.rectangle([w * s - 165 * s, 38 * s, w * s - 149 * s, 46 * s], fill=PALETTE["accent"])
    draw.text((w * s - 143 * s, 33 * s), name_b, fill=PALETTE["text"], font=f_leg)

    max_v = max(max(series_a), max(series_b)) * 1.12
    min_v = 0.0

    # Grid lines & Y ticks
    n_ticks = 5
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">',
        f'<text x="40" y="44" font-size="22" font-weight="700" fill="{PALETTE["text"]}">{escape(title)}</text>',
        f'<text x="40" y="68" font-size="13" fill="{PALETTE["muted"]}">{escape(subtitle)}</text>',
        f'<rect x="{w-310}" y="38" width="16" height="6" rx="2" fill="{PALETTE["primary"]}"/>',
        f'<text x="{w-288}" y="45" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(name_a)}</text>',
        f'<rect x="{w-165}" y="38" width="16" height="6" rx="2" fill="{PALETTE["accent"]}"/>',
        f'<text x="{w-143}" y="45" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(name_b)}</text>',
    ]

    for i in range(n_ticks + 1):
        frac = i / n_ticks
        val = min_v + frac * (max_v - min_v)
        y = pad_t + ch - frac * ch
        draw.line([(pad_l * s, y * s), ((w - pad_r) * s, y * s)], fill=PALETTE["grid"], width=1 * s)
        lbl = _fmt_currency(val)
        draw.text((18 * s, (y - 7) * s), lbl, fill=PALETTE["muted"], font=f_axis)
        svg_parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w-pad_r}" y2="{y:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg_parts.append(f'<text x="{pad_l-10}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="{PALETTE["muted"]}">{escape(lbl)}</text>')

    n = len(labels)
    xs = [pad_l + (i / max(1, n - 1)) * cw for i in range(n)]

    def to_y(v: float) -> float:
        return pad_t + ch - ((v - min_v) / (max_v - min_v)) * ch

    pts_a = [(xs[i], to_y(series_a[i])) for i in range(n)]
    pts_b = [(xs[i], to_y(series_b[i])) for i in range(n)]

    # Lines & points
    for pts, color in [(pts_a, PALETTE["primary"]), (pts_b, PALETTE["accent"])]:
        draw.line([(x * s, y * s) for x, y in pts], fill=color, width=3 * s)
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        svg_parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" points="{poly}"/>')
        for x, y in pts:
            r = 4
            draw.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=color, outline="#FFFFFF", width=1 * s)
            svg_parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')

    # X labels (show every 2nd label if > 14)
    step = 2 if n > 14 else 1
    for i in range(0, n, step):
        x = xs[i]
        draw.text(((x - 22) * s, (pad_t + ch + 14) * s), labels[i], fill=PALETTE["muted"], font=f_axis)
        svg_parts.append(f'<text x="{x:.1f}" y="{pad_t+ch+22}" text-anchor="middle" font-size="11" fill="{PALETTE["muted"]}">{escape(labels[i])}</text>')

    svg_parts.append("</svg>")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.resize((w, h), Image.Resampling.LANCZOS).save(out_png, "PNG")
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_parts))


def save_horizontal_bar_chart(
    out_png: str,
    out_svg: str,
    title: str,
    subtitle: str,
    labels: Sequence[str],
    values: Sequence[float],
    value_formatter=_fmt_currency,
    bar_color: str = PALETTE["primary"],
    secondary_labels: Sequence[str] | None = None,
) -> None:
    """Render a clean horizontal bar chart with value labels to 2x PNG and SVG."""
    w, h = 1100, max(440, 145 + len(labels) * 44)
    s = 2
    img = Image.new("RGB", (w * s, h * s), PALETTE["bg"])
    draw = ImageDraw.Draw(img)

    f_title = _load_font(22 * s, bold=True)
    f_sub = _load_font(13 * s)
    f_lbl = _load_font(12 * s, bold=True)
    f_val = _load_font(11 * s, bold=True)

    pad_l, pad_r, pad_t, pad_b = 260, 155, 100, 40
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b
    min_v = min(0.0, min(values) * 1.15)
    max_v = max(0.0, max(values) * 1.15)
    span = max(1e-6, max_v - min_v)
    zero_x = pad_l + (-min_v / span) * cw

    draw.text((40 * s, 26 * s), title, fill=PALETTE["text"], font=f_title)
    draw.text((40 * s, 56 * s), subtitle, fill=PALETTE["muted"], font=f_sub)

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">',
        f'<text x="40" y="44" font-size="22" font-weight="700" fill="{PALETTE["text"]}">{escape(title)}</text>',
        f'<text x="40" y="68" font-size="13" fill="{PALETTE["muted"]}">{escape(subtitle)}</text>',
    ]

    row_h = ch / max(1, len(labels))
    bar_h = min(26.0, row_h * 0.60)

    if min_v < 0:
        draw.line([(zero_x * s, pad_t * s), (zero_x * s, (pad_t + ch) * s)], fill=PALETTE["axis"], width=1 * s)
        svg_parts.append(f'<line x1="{zero_x:.1f}" y1="{pad_t}" x2="{zero_x:.1f}" y2="{pad_t+ch}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')

    for i, (lbl, val) in enumerate(zip(labels, values)):
        y_center = pad_t + (i + 0.5) * row_h
        y0 = y_center - bar_h / 2
        y1 = y_center + bar_h / 2
        val_x = pad_l + ((val - min_v) / span) * cw
        bx0 = min(zero_x, val_x)
        bx1 = max(zero_x, val_x)
        fill_c = PALETTE["danger"] if val < 0 else bar_color

        # Subtle row track
        draw.rounded_rectangle([pad_l * s, y0 * s, (pad_l + cw) * s, y1 * s], radius=4 * s, fill=PALETTE["panel"])
        if bx1 - bx0 >= 1.0:
            draw.rounded_rectangle([bx0 * s, y0 * s, bx1 * s, y1 * s], radius=4 * s, fill=fill_c)

        short_lbl = lbl if len(lbl) <= 30 else lbl[:28] + ".."
        draw.text((38 * s, (y_center - 8) * s), short_lbl, fill=PALETTE["text"], font=f_lbl)

        val_text = value_formatter(val)
        if secondary_labels is not None:
            val_text = f"{val_text}  ({secondary_labels[i]})"
        text_x = bx1 + 10
        draw.text((text_x * s, (y_center - 7) * s), val_text, fill=PALETTE["danger"] if val < 0 else PALETTE["muted"], font=f_val)

        svg_parts.append(f'<rect x="{pad_l}" y="{y0:.1f}" width="{cw}" height="{bar_h:.1f}" rx="4" fill="{PALETTE["panel"]}"/>')
        svg_parts.append(f'<rect x="{bx0:.1f}" y="{y0:.1f}" width="{max(1.0, bx1-bx0):.1f}" height="{bar_h:.1f}" rx="4" fill="{fill_c}"/>')
        svg_parts.append(f'<text x="{pad_l-14}" y="{y_center+4:.1f}" text-anchor="end" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(short_lbl)}</text>')
        svg_parts.append(f'<text x="{text_x:.1f}" y="{y_center+4:.1f}" font-size="11" font-weight="600" fill="{PALETTE["danger"] if val < 0 else PALETTE["muted"]}">{escape(val_text)}</text>')

    svg_parts.append("</svg>")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.resize((w, h), Image.Resampling.LANCZOS).save(out_png, "PNG")
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_parts))


def save_grouped_bar_chart(
    out_png: str,
    out_svg: str,
    title: str,
    subtitle: str,
    groups: Sequence[str],
    series_a: Sequence[float],
    series_b: Sequence[float],
    name_a: str,
    name_b: str,
    fmt_a=_fmt_currency,
    fmt_b=_fmt_currency,
) -> None:
    """Render a vertical grouped bar chart comparing two metrics across categories/regions."""
    w, h = 1100, 540
    s = 2
    img = Image.new("RGB", (w * s, h * s), PALETTE["bg"])
    draw = ImageDraw.Draw(img)

    f_title = _load_font(22 * s, bold=True)
    f_sub = _load_font(13 * s)
    f_axis = _load_font(11 * s)
    f_val = _load_font(10 * s, bold=True)
    f_leg = _load_font(12 * s, bold=True)

    pad_l, pad_r, pad_t, pad_b = 95, 40, 105, 70
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b

    draw.text((40 * s, 26 * s), title, fill=PALETTE["text"], font=f_title)
    draw.text((40 * s, 56 * s), subtitle, fill=PALETTE["muted"], font=f_sub)

    draw.rectangle([w * s - 310 * s, 38 * s, w * s - 294 * s, 48 * s], fill=PALETTE["primary"])
    draw.text((w * s - 288 * s, 34 * s), name_a, fill=PALETTE["text"], font=f_leg)
    draw.rectangle([w * s - 165 * s, 38 * s, w * s - 149 * s, 48 * s], fill=PALETTE["accent"])
    draw.text((w * s - 143 * s, 34 * s), name_b, fill=PALETTE["text"], font=f_leg)

    max_v = max(max(series_a), max(series_b)) * 1.15
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">',
        f'<text x="40" y="44" font-size="22" font-weight="700" fill="{PALETTE["text"]}">{escape(title)}</text>',
        f'<text x="40" y="68" font-size="13" fill="{PALETTE["muted"]}">{escape(subtitle)}</text>',
        f'<rect x="{w-310}" y="36" width="16" height="10" rx="2" fill="{PALETTE["primary"]}"/>',
        f'<text x="{w-288}" y="45" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(name_a)}</text>',
        f'<rect x="{w-165}" y="36" width="16" height="10" rx="2" fill="{PALETTE["accent"]}"/>',
        f'<text x="{w-143}" y="45" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(name_b)}</text>',
    ]

    for i in range(6):
        frac = i / 5
        val = frac * max_v
        y = pad_t + ch - frac * ch
        draw.line([(pad_l * s, y * s), ((w - pad_r) * s, y * s)], fill=PALETTE["grid"], width=1 * s)
        lbl = fmt_a(val)
        draw.text((18 * s, (y - 7) * s), lbl, fill=PALETTE["muted"], font=f_axis)
        svg_parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w-pad_r}" y2="{y:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg_parts.append(f'<text x="{pad_l-10}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="{PALETTE["muted"]}">{escape(lbl)}</text>')

    n = len(groups)
    slot_w = cw / n
    bar_w = min(44.0, slot_w * 0.28)
    gap = 8.0

    for i, grp in enumerate(groups):
        cx = pad_l + (i + 0.5) * slot_w
        h_a = (series_a[i] / max_v) * ch
        h_b = (series_b[i] / max_v) * ch
        y_base = pad_t + ch

        x_a0 = cx - bar_w - gap / 2
        x_b0 = cx + gap / 2

        draw.rounded_rectangle([x_a0 * s, (y_base - h_a) * s, (x_a0 + bar_w) * s, y_base * s], radius=4 * s, fill=PALETTE["primary"])
        draw.rounded_rectangle([x_b0 * s, (y_base - h_b) * s, (x_b0 + bar_w) * s, y_base * s], radius=4 * s, fill=PALETTE["accent"])

        lbl_a = fmt_a(series_a[i])
        lbl_b = fmt_b(series_b[i])
        draw.text((x_a0 * s, (y_base - h_a - 16) * s), lbl_a, fill=PALETTE["primary"], font=f_val)
        draw.text((x_b0 * s, (y_base - h_b - 16) * s), lbl_b, fill=PALETTE["accent"], font=f_val)
        draw.text(((cx - len(grp) * 3.2) * s, (y_base + 14) * s), grp, fill=PALETTE["text"], font=f_leg)

        svg_parts.append(f'<rect x="{x_a0:.1f}" y="{y_base-h_a:.1f}" width="{bar_w:.1f}" height="{h_a:.1f}" rx="4" fill="{PALETTE["primary"]}"/>')
        svg_parts.append(f'<rect x="{x_b0:.1f}" y="{y_base-h_b:.1f}" width="{bar_w:.1f}" height="{h_b:.1f}" rx="4" fill="{PALETTE["accent"]}"/>')
        svg_parts.append(f'<text x="{x_a0+bar_w/2:.1f}" y="{y_base-h_a-6:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{PALETTE["primary"]}">{escape(lbl_a)}</text>')
        svg_parts.append(f'<text x="{x_b0+bar_w/2:.1f}" y="{y_base-h_b-6:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{PALETTE["accent"]}">{escape(lbl_b)}</text>')
        svg_parts.append(f'<text x="{cx:.1f}" y="{y_base+24}" text-anchor="middle" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(grp)}</text>')

    svg_parts.append("</svg>")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.resize((w, h), Image.Resampling.LANCZOS).save(out_png, "PNG")
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_parts))
