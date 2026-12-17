"""Build the PowerPoint deck with native, editable charts: public/downloads/debit-online-gap-deck.pptx.

Run: .venv/bin/python analysis/build_deck.py
"""
import pathlib

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

import deck_content as dc

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "downloads" / "debit-online-gap-deck.pptx"
FONT = "Arial"
W, H = 13.333, 7.5
LEFT, RIGHT_EDGE = 0.6, 12.733
BODY_TOP = 1.75


def rgb(hex_):
    return RGBColor.from_string(hex_.lstrip("#").upper())


def text(slide, x, y, w, h, paras, size=12, color=dc.INK, bold=False, bullet=False, space_after=6, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = para.add_run()
        run.text = ("• " if bullet else "") + p
        run.font.name, run.font.size, run.font.bold = FONT, Pt(size), bold
        run.font.color.rgb = rgb(color)
        para.space_after = Pt(space_after)
    return box


def frame(prs, s, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    text(slide, LEFT, 0.42, 12.1, 1.1, [s["title"]], size=22, bold=True, anchor=MSO_ANCHOR.TOP)
    bar = slide.shapes.add_shape(1, Inches(LEFT), Inches(1.52), Inches(0.9), Inches(0.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = rgb(dc.HIGHLIGHT)
    bar.line.fill.background()
    if s.get("source"):
        text(slide, LEFT, 6.82, 10.6, 0.5, [s["source"]], size=8.5, color=dc.MUTED, space_after=0)
    text(slide, 11.4, 7.0, 1.33, 0.3, [f"Julius Petersen  {number}"], size=8.5, color=dc.MUTED, space_after=0).text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    return slide


def style_axis(axis, fmt=None, size=10, visible=True):
    axis.has_major_gridlines = False
    axis.format.line.color.rgb = rgb("CBD2D9")
    axis.tick_labels.font.size = Pt(size)
    axis.tick_labels.font.name = FONT
    axis.tick_labels.font.color.rgb = rgb(dc.MUTED)
    if fmt:
        axis.tick_labels.number_format = fmt
        axis.tick_labels.number_format_is_linked = False
    if not visible:
        axis.tick_label_position = XL_TICK_LABEL_POSITION.NONE
        axis.format.line.fill.background()


def chart_label(slide, x, y, w, label):
    text(slide, x, y, w, 0.3, [label], size=10, color=dc.MUTED, space_after=0)


def add_chart(slide, spec, x, y, w, h):
    chart_label(slide, x, y, w, spec["label"])
    y += 0.35
    h -= 0.35
    data = CategoryChartData()
    data.categories = spec["categories"]
    t = spec["type"]
    if t in ("hbar", "vbar"):
        data.add_series(spec["label"], spec["values"])
        kind = XL_CHART_TYPE.BAR_CLUSTERED if t == "hbar" else XL_CHART_TYPE.COLUMN_CLUSTERED
    elif t == "line":
        for name, vals, _ in spec["series"]:
            data.add_series(name, vals)
        kind = XL_CHART_TYPE.LINE_MARKERS
    else:
        for name, vals, _ in spec["series"]:
            data.add_series(name, vals)
        kind = XL_CHART_TYPE.COLUMN_STACKED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data)
    ch = gf.chart
    ch.font.name, ch.font.size = FONT, Pt(10)
    ch.font.color.rgb = rgb(dc.MUTED)
    num_fmt = {"pct": "0%", "mio": "#,##0", "k": "#,##0"}[spec["format"]]
    label_fmt = {"pct": "0.0%", "mio": "#,##0", "k": '#,##0"k"'}[spec["format"]]
    plot = ch.plots[0]
    if t in ("hbar", "vbar"):
        ch.has_legend = False
        plot.gap_width = 40 if t == "hbar" else 60
        plot.vary_by_categories = False
        ser = plot.series[0]
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(spec["colors"][0])
        for i, c in enumerate(spec["colors"]):
            pt = ser.points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = rgb(c)
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.number_format, dl.number_format_is_linked = label_fmt, False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size, dl.font.name = Pt(9 if t == "hbar" else 10), FONT
        dl.font.color.rgb = rgb(dc.INK)
        style_axis(ch.category_axis, size=9 if t == "hbar" else 11)
        style_axis(ch.value_axis, num_fmt, visible=False)
        ch.value_axis.has_major_gridlines = False
        if t == "hbar":
            ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 0, 0.45
    elif t == "line":
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(10)
        for (name, vals, color), ser in zip(spec["series"], plot.series):
            ser.format.line.color.rgb = rgb(color)
            ser.format.line.width = Pt(2.25 if name == "Germany" else 1.75)
            ser.smooth = False
            if name == "EU":
                ser.format.line.dash_style = MSO_LINE.DASH
            ser.marker.size = 6
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = rgb(color)
            ser.marker.format.line.color.rgb = rgb("FFFFFF")
            last = ser.points[len(vals) - 1]
            last.data_label.has_text_frame = True
            last.data_label.text_frame.text = f"{name} {vals[-1] * 100:.1f}%"
            last.data_label.position = XL_LABEL_POSITION.RIGHT
            for r in last.data_label.text_frame.paragraphs[0].runs:
                r.font.size, r.font.name, r.font.color.rgb = Pt(9), FONT, rgb(dc.INK)
        style_axis(ch.category_axis, size=9)
        style_axis(ch.value_axis, num_fmt)
        ch.value_axis.has_major_gridlines = True
        ch.value_axis.major_gridlines.format.line.color.rgb = rgb("E4E7EB")
        ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 0, 0.25
        ch.value_axis.major_unit = 0.05
    else:
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(10)
        plot.gap_width, plot.overlap = 50, 100
        for (name, vals, color), ser in zip(spec["series"], plot.series):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = rgb(color)
            ser.format.line.color.rgb = rgb("FFFFFF")
        style_axis(ch.category_axis, size=9)
        style_axis(ch.value_axis, num_fmt)
        ch.value_axis.has_major_gridlines = True
        ch.value_axis.major_gridlines.format.line.color.rgb = rgb("E4E7EB")
    return gf


def add_table(slide, spec, x, y, row_h=0.42, size=11, header_size=10.5):
    rows, cols = len(spec["rows"]) + 1, len(spec["header"])
    widths = spec["widths"]
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(sum(widths)), Inches(row_h * rows))
    tbl = shape.table
    tbl.first_row = True
    for j, wd in enumerate(widths):
        tbl.columns[j].width = Inches(wd)
    for i in range(rows):
        for j in range(cols):
            cell = tbl.cell(i, j)
            val = spec["header"][j] if i == 0 else spec["rows"][i - 1][j]
            cell.text = val
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb("E4E7EB" if i == 0 else ("FFFFFF" if i % 2 else "F5F7FA"))
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.name = FONT
                    r.font.size = Pt(header_size if i == 0 else size)
                    r.font.bold = i == 0 or (j == 0 and spec.get("bold_first", True))
                    r.font.color.rgb = rgb(dc.INK)
    return shape


def build(only=None, out=OUT):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for n, s in enumerate(dc.slides(), start=1):
        if only is not None and n != only:
            continue
        if s["kind"] == "title":
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            bar = slide.shapes.add_shape(1, Inches(LEFT), Inches(2.2), Inches(1.2), Inches(0.07))
            bar.fill.solid()
            bar.fill.fore_color.rgb = rgb(dc.HIGHLIGHT)
            bar.line.fill.background()
            text(slide, LEFT, 2.45, 11.5, 1.0, [s["title"]], size=40, bold=True)
            text(slide, LEFT, 3.45, 11.5, 0.8, [s["subtitle"]], size=22, color=dc.MUTED)
            text(slide, LEFT, 5.6, 11.5, 0.9, s["lines"], size=12, color=dc.MUTED, space_after=4)
            continue
        slide = frame(prs, s, n)
        k = s["kind"]
        if k == "bullets":
            box = text(slide, LEFT, BODY_TOP + 0.05, 11.9, 4.9, [], size=15)
            tf = box.text_frame
            for i, b in enumerate(s["bullets"]):
                para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r1 = para.add_run()
                r1.text = f"{i + 1}   "
                r1.font.name, r1.font.size, r1.font.bold = FONT, Pt(15), True
                r1.font.color.rgb = rgb(dc.HIGHLIGHT)
                r2 = para.add_run()
                r2.text = b
                r2.font.name, r2.font.size = FONT, Pt(15)
                r2.font.color.rgb = rgb(dc.INK)
                para.space_after = Pt(12)
        elif k == "chart" and "side_table" in s:
            add_chart(slide, s["chart"], LEFT, BODY_TOP, 6.4, 2.75)
            add_table(slide, {**s["side_table"], "widths": [2.2, 1.4, 1.4, 1.4]}, LEFT, 4.65, row_h=0.36, size=11)
            text(slide, 7.55, BODY_TOP + 0.1, 5.15, 4.8, s["notes"], size=12.5, bullet=True, space_after=10)
        elif k == "chart":
            add_chart(slide, s["chart"], LEFT, BODY_TOP, 7.6, 5.0)
            text(slide, 8.65, BODY_TOP + 0.1, 4.05, 4.9, s["notes"], size=12.5, bullet=True, space_after=10)
        elif k == "table":
            many = len(s["table"]["rows"]) > 4
            add_table(slide, s["table"], LEFT, BODY_TOP + 0.05, row_h=0.62 if many else 0.42, size=11 if many else 12)
            if s["notes"]:
                text(slide, LEFT, 4.15, 12.1, 2.5, s["notes"], size=12.5, bullet=True, space_after=8)
        elif k == "pilot":
            bw, bh, gap = 3.9, 1.45, 0.2
            for i, (head, body) in enumerate(s["boxes"]):
                cx = LEFT + (i % 3) * (bw + gap)
                cy = BODY_TOP + 0.05 + (i // 3) * (bh + gap)
                rect = slide.shapes.add_shape(1, Inches(cx), Inches(cy), Inches(bw), Inches(bh))
                rect.fill.solid()
                rect.fill.fore_color.rgb = rgb("F5F7FA")
                rect.line.color.rgb = rgb("E4E7EB")
                text(slide, cx + 0.15, cy + 0.1, bw - 0.3, 0.3, [head], size=12, bold=True, color=dc.HIGHLIGHT, space_after=0)
                text(slide, cx + 0.15, cy + 0.42, bw - 0.3, bh - 0.5, [body], size=11.5, space_after=0)
            ty = BODY_TOP + 0.05 + 2 * (bh + gap) + 0.1
            sw = (12.1 - 3 * 0.1) / 4
            for i, step in enumerate(s["timeline"]):
                cx = LEFT + i * (sw + 0.1)
                rect = slide.shapes.add_shape(1, Inches(cx), Inches(ty), Inches(sw), Inches(0.7))
                rect.fill.solid()
                rect.fill.fore_color.rgb = rgb(dc.HIGHLIGHT if i == 3 else "CCE3FD")
                rect.line.fill.background()
                tf = rect.text_frame
                tf.text = f"{step[0]}\n{step[1]}"
                for p in tf.paragraphs:
                    p.alignment = PP_ALIGN.CENTER
                    for r in p.runs:
                        r.font.name, r.font.size = FONT, Pt(11)
                        r.font.color.rgb = rgb("FFFFFF" if i == 3 else dc.INK)
        elif k == "two_col":
            for col, (head, items) in enumerate(((s["left_title"], s["left"]), (s["right_title"], s["right"]))):
                cx = LEFT + col * 6.2
                text(slide, cx, BODY_TOP + 0.05, 5.8, 0.35, [head], size=14, bold=True, color=dc.HIGHLIGHT, space_after=0)
                text(slide, cx, BODY_TOP + 0.5, 5.8, 2.6, items, size=12.5, bullet=True, space_after=8)
            if s.get("network"):
                text(slide, LEFT, BODY_TOP + 2.85, 12.0, 0.35, [s["network_title"]], size=14, bold=True, color=dc.HIGHLIGHT, space_after=0)
                text(slide, LEFT, BODY_TOP + 3.3, 12.0, 1.5, s["network"], size=12.5, bullet=True, space_after=8)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.core_properties.author = "Julius Petersen"
    prs.core_properties.title = "Why German debit cards stay offline"
    prs.save(out)
    print("wrote", out)
    return prs


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 3:  # preview one slide: build_deck.py <n> <out.pptx>
        build(int(sys.argv[1]), pathlib.Path(sys.argv[2]))
    else:
        build()
