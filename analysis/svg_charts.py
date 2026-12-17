"""Small SVG chart helpers for the HTML slides (PDF) and the web page.

Colours come from CSS classes (m-de, m-at, m-be, m-eu, m-other, m-ink), so the page can
switch light and dark without new SVG. Every chart has a title and description for screen
readers; marks carry data-tip text for the page's hover layer.
"""
from html import escape

FONT = "font-family:inherit"


def _fmt(v, fmt):
    if fmt == "pct":
        return f"{v * 100:.1f}%"
    if fmt == "mio":
        return f"{v:,.0f}m"
    if fmt == "k":
        return f"{v:,.0f}k"
    return f"{v:,.2f}"


_ids = iter(range(1, 10_000))


def _open(w, h, title, desc):
    n = next(_ids)
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="c{n}t c{n}d" class="chart" '
            f'xmlns="http://www.w3.org/2000/svg"><title id="c{n}t">{escape(title)}</title><desc id="c{n}d">{escape(desc)}</desc>')


def _bar_path(x0, y, length, h, r=3, horizontal=True):
    """Bar anchored at the baseline, rounded only at the data end."""
    if length <= 0:
        return ""
    r = min(r, h / 2, length)
    if horizontal:
        return (f"M{x0:.1f},{y:.1f}h{length - r:.1f}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r:.1f}"
                f"a{r},{r} 0 0 1 -{r},{r}h-{length - r:.1f}z")
    # vertical: x0 is left edge, y is the baseline, grows upward
    return (f"M{x0:.1f},{y:.1f}v-{length - r:.1f}a{r},{r} 0 0 1 {r},-{r}h{h - 2 * r:.1f}"
            f"a{r},{r} 0 0 1 {r},{r}v{length - r:.1f}z")


def hbar(categories, values, classes, fmt="pct", title="", desc="", width=760, row=16, max_v=None):
    label_w, right_pad, top = 104, 56, 6
    h = top + row * len(categories) + 24
    max_v = max_v or max(values) * 1.05
    plot_w = width - label_w - right_pad
    out = [_open(width, h, title, desc)]
    for i, (c, v, cls) in enumerate(zip(categories, values, classes)):
        y = top + i * row
        bh = row - 5
        length = plot_w * v / max_v
        strong = cls in ("m-de", "m-ink")
        weight = ' font-weight="700"' if strong else ""
        out.append(f'<text x="{label_w - 8}" y="{y + bh / 2 + 4:.1f}" text-anchor="end" class="t-sec" font-size="12"{weight}>{escape(c)}</text>')
        out.append(f'<path class="{cls} mark" d="{_bar_path(label_w, y, length, bh)}" data-tip="{escape(c)}: {_fmt(v, fmt)}"/>')
        out.append(f'<text x="{label_w + length + 6:.1f}" y="{y + bh / 2 + 4:.1f}" class="t-pri" font-size="11.5"{weight}>{_fmt(v, fmt)}</text>')
    base_y = top + row * len(categories)
    out.append(f'<line x1="{label_w}" x2="{label_w}" y1="{top - 2}" y2="{base_y - 4}" class="axis"/>')
    out.append("</svg>")
    return "".join(out)


def _nice_max(v, step):
    import math
    return math.ceil(v / step) * step


def line(labels, series, fmt="pct", title="", desc="", width=760, height=380, step=0.05, every=1, right=150):
    left, top, bottom = 46, 16, 34
    max_v = _nice_max(max(max(vals) for _, vals, _ in series) * 1.05, step)
    pw, ph = width - left - right, height - top - bottom
    xs = [left + pw * i / (len(labels) - 1) for i in range(len(labels))]

    def y(v):
        return top + ph * (1 - v / max_v)

    out = [_open(width, height, title, desc)]
    t = 0.0
    while t <= max_v + 1e-9:
        out.append(f'<line x1="{left}" x2="{left + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="grid"/>')
        out.append(f'<text x="{left - 8}" y="{y(t) + 4:.1f}" text-anchor="end" class="t-sec" font-size="11">{t * 100:.0f}%</text>')
        t += step
    for i, lab in enumerate(labels):
        if i % every == 0:
            out.append(f'<text x="{xs[i]:.1f}" y="{height - 10}" text-anchor="middle" class="t-sec" font-size="11">{escape(lab)}</text>')
    ends = []
    for name, vals, cls in series:
        pts = " ".join(f"{x:.1f},{y(v):.1f}" for x, v in zip(xs, vals))
        sw = 2.5 if cls == "m-de" else 2
        dash = ' stroke-dasharray="6 4"' if cls == "m-eu" else ""  # grey reference line: dashed, not colour alone
        out.append(f'<polyline points="{pts}" fill="none" class="{cls}-stroke" stroke-width="{sw}" stroke-linejoin="round"{dash}/>')
        for x, v in zip(xs, vals):
            out.append(f'<circle cx="{x:.1f}" cy="{y(v):.1f}" r="4" class="{cls} ring"/>')
        ends.append([y(vals[-1]), name, vals[-1]])
    ends.sort()
    for i in range(1, len(ends)):  # keep end labels at least 15 units apart
        if ends[i][0] - ends[i - 1][0] < 15:
            ends[i][0] = ends[i - 1][0] + 15
    for ly, name, v in ends:
        out.append(f'<text x="{xs[-1] + 10:.1f}" y="{ly + 4:.1f}" class="t-pri" font-size="12">{escape(name)} {_fmt(v, fmt)}</text>')
    out.append(f'<line class="crosshair" x1="0" x2="0" y1="{top}" y2="{top + ph}"/>')
    for i, lab in enumerate(labels):  # hover columns
        tip = f"{lab}: " + "; ".join(f"{n} {_fmt(v[i], fmt)}" for n, v, _ in series)
        x0 = xs[i] - pw / (len(labels) - 1) / 2
        out.append(f'<rect x="{max(left, x0):.1f}" y="{top}" width="{pw / (len(labels) - 1):.1f}" height="{ph}" class="hit" data-tip="{escape(tip)}" data-x="{xs[i]:.1f}"/>')
    out.append("</svg>")
    return "".join(out)


def stacked(labels, series, fmt="mio", title="", desc="", width=760, height=380, step=100, every=1):
    left, right, top, bottom = 46, 16, 36, 34
    totals = [sum(vals[i] for _, vals, _ in series) for i in range(len(labels))]
    max_v = _nice_max(max(totals) * 1.08, step)
    pw, ph = width - left - right, height - top - bottom
    slot = pw / len(labels)
    bw = slot * 0.62

    def y(v):
        return top + ph * (1 - v / max_v)

    out = [_open(width, height, title, desc)]
    lx = left
    for name, _, cls in series:  # legend in one row above the plot
        out.append(f'<rect x="{lx}" y="6" width="12" height="12" rx="2" class="{cls}"/>')
        out.append(f'<text x="{lx + 18}" y="16" class="t-sec" font-size="12">{escape(name)}</text>')
        lx += 30 + 7.2 * len(name)
    t = 0
    while t <= max_v + 1e-9:
        out.append(f'<line x1="{left}" x2="{left + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="grid"/>')
        out.append(f'<text x="{left - 8}" y="{y(t) + 4:.1f}" text-anchor="end" class="t-sec" font-size="11">{t:,.0f}</text>')
        t += step
    for i, lab in enumerate(labels):
        x = left + slot * i + (slot - bw) / 2
        base = 0.0
        for j, (name, vals, cls) in enumerate(series):
            v = vals[i]
            y_top, y_bot = y(base + v), y(base)
            gap = 1 if j > 0 else 0  # 2px surface gap between segments
            last = j == len(series) - 1
            if last:
                out.append(f'<path class="{cls} mark" d="{_bar_path(x, y_bot - gap, y_bot - gap - y_top, bw, r=3, horizontal=False)}" data-tip="{escape(lab)}, {escape(name)}: {_fmt(v, fmt)}"/>')
            else:
                out.append(f'<rect x="{x:.1f}" y="{y_top + 1:.1f}" width="{bw:.1f}" height="{max(0, y_bot - y_top - 1 - gap):.1f}" class="{cls} mark" data-tip="{escape(lab)}, {escape(name)}: {_fmt(v, fmt)}"/>')
            base += v
        out.append(f'<text x="{x + bw / 2:.1f}" y="{y(base) - 6:.1f}" text-anchor="middle" class="t-pri" font-size="11">{base:,.0f}</text>')
        if i % every == 0:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{height - 10}" text-anchor="middle" class="t-sec" font-size="11">{escape(lab)}</text>')
    out.append("</svg>")
    return "".join(out)


def vbar(categories, values, classes, fmt="k", title="", desc="", width=760, height=270, step=100):
    left, right, top, bottom = 46, 16, 24, 30
    max_v = _nice_max(max(values) * 1.1, step)
    pw, ph = width - left - right, height - top - bottom
    slot = pw / len(categories)
    bw = slot * 0.55

    def y(v):
        return top + ph * (1 - v / max_v)

    out = [_open(width, height, title, desc)]
    out.append(f'<line x1="{left}" x2="{left + pw}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="axis"/>')
    for i, (c, v, cls) in enumerate(zip(categories, values, classes)):
        x = left + slot * i + (slot - bw) / 2
        out.append(f'<path class="{cls} mark" d="{_bar_path(x, y(0), y(0) - y(v), bw, r=4, horizontal=False)}" data-tip="{escape(c)}: {_fmt(v, fmt)}"/>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{y(v) - 6:.1f}" text-anchor="middle" class="t-pri" font-size="12">{_fmt(v, fmt)}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{height - 8}" text-anchor="middle" class="t-sec" font-size="12">{escape(c)}</text>')
    out.append("</svg>")
    return "".join(out)


def from_spec(spec, **kw):
    """Draw a deck_content chart spec."""
    t = spec["type"]
    cls_map = {"#257DE0": "m-de", "#F47230": "m-at", "#00B894": "m-be", "#9AA5B1": "m-other", "#1F2933": "m-eu"}
    title = spec["label"]
    if t == "hbar":
        return hbar(spec["categories"][::-1], spec["values"][::-1], [cls_map[c] for c in spec["colors"]][::-1], spec["format"],
                    title=title, desc="Bar chart, countries sorted from highest to lowest.", max_v=0.45, **kw)
    if t == "line":
        series = [(n, v, "m-eu" if c == "#9AA5B1" else cls_map[c]) for n, v, c in spec["series"]]
        return line(spec["categories"], series, spec["format"], title=title,
                    desc="Line chart by half-year from 2022 to 2025.", **kw)
    if t == "stacked":
        series = [(n, v, cls_map[c]) for n, v, c in spec["series"]]
        return stacked(spec["categories"], series, spec["format"], title=title,
                       desc="Stacked columns by half-year from 2022 to 2025.", **kw)
    return vbar(spec["categories"], spec["values"], [cls_map[c] for c in spec["colors"]], spec["format"],
                title=title, desc="Column chart by lever.", **kw)
