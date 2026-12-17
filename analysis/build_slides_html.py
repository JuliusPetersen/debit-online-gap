"""Render the deck as HTML slides and print them to PDF with headless Chrome.

Run: .venv/bin/python analysis/build_slides_html.py
Writes public/downloads/debit-online-gap-deck.pdf (and the HTML source next to it in build/).
The layout mirrors build_deck.py (same inches, 96 px per inch), the charts are SVG.
"""
import pathlib
import subprocess
from html import escape

import deck_content as dc
import svg_charts as sc

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
PDF = ROOT / "public" / "downloads" / "debit-online-gap-deck.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PX = 96

CSS = """
@page { size: 13.333in 7.5in; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: Arial, Helvetica, sans-serif; color: #1F2933; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.slide { position: relative; width: 1280px; height: 720px; overflow: hidden; page-break-after: always; break-after: page; background: #fff; }
.abs { position: absolute; }
.title { font-size: 29px; font-weight: 700; line-height: 1.2; }
.bar { background: #257DE0; }
.src { font-size: 11px; color: #52606D; line-height: 1.3; }
.pg { font-size: 11px; color: #52606D; text-align: right; }
.notes { margin: 0; padding: 0 0 0 16px; font-size: 16px; line-height: 1.38; }
.notes li { margin-bottom: 12px; }
.lbl { font-size: 13px; color: #52606D; }
table { border-collapse: collapse; font-size: 15px; }
th { background: #E4E7EB; text-align: left; font-size: 14px; padding: 6px 10px; vertical-align: top; }
td { padding: 7px 10px; vertical-align: top; line-height: 1.3; }
tbody tr:nth-child(even) td { background: #F5F7FA; }
td:first-child { font-weight: 700; }
.box { background: #F5F7FA; border: 1px solid #E4E7EB; padding: 10px 14px; }
.box h4 { margin: 0 0 6px; font-size: 16px; color: #257DE0; }
.box p { margin: 0; font-size: 15px; line-height: 1.35; }
.step { background: #CCE3FD; display: flex; align-items: center; justify-content: center; font-size: 15px; text-align: center; }
.step.last { background: #257DE0; color: #fff; }
.colh { font-size: 19px; font-weight: 700; color: #257DE0; }
.num { color: #257DE0; font-weight: 700; margin-right: 12px; }
.exec p { font-size: 20px; line-height: 1.38; margin: 0 0 16px; }
svg.chart { width: 100%; height: auto; display: block; }
.t-pri { fill: #1F2933; } .t-sec { fill: #52606D; }
.m-de { fill: #257DE0; } .m-at { fill: #F47230; } .m-be { fill: #00B894; } .m-eu { fill: #7B8794; } .m-other { fill: #B8C0CA; } .m-ink { fill: #1F2933; }
.m-de-stroke { stroke: #257DE0; } .m-at-stroke { stroke: #F47230; } .m-be-stroke { stroke: #00B894; } .m-eu-stroke { stroke: #7B8794; }
.ring { stroke: #fff; stroke-width: 2; }
.grid { stroke: #E4E7EB; stroke-width: 1; } .axis { stroke: #9AA5B1; stroke-width: 1; }
.hit { fill: transparent; } .crosshair { display: none; }
"""


def pos(x, y, w, h):
    return f"left:{x * PX:.0f}px;top:{y * PX:.0f}px;width:{w * PX:.0f}px;height:{h * PX:.0f}px"


def frame(s, n, body):
    src = f'<div class="abs src" style="{pos(0.6, 6.82, 10.6, 0.5)}">{escape(s["source"])}</div>' if s.get("source") else ""
    return (f'<section class="slide"><div class="abs title" style="{pos(0.6, 0.42, 12.1, 1.1)}">{escape(s["title"])}</div>'
            f'<div class="abs bar" style="{pos(0.6, 1.52, 0.9, 0.05)}"></div>{body}{src}'
            f'<div class="abs pg" style="{pos(11.4, 7.0, 1.33, 0.3)}">Julius Petersen&nbsp;&nbsp;{n}</div></section>')


def notes(items, x, y, w, h):
    lis = "".join(f"<li>{escape(i)}</li>" for i in items)
    return f'<ul class="abs notes" style="{pos(x, y, w, h)}">{lis}</ul>'


def table(spec, x, y, size=15):
    head = "".join(f"<th style='width:{w * PX:.0f}px'>{escape(h)}</th>" for h, w in zip(spec["header"], spec["widths"]))
    rows = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in spec["rows"])
    return (f'<table class="abs" style="left:{x * PX:.0f}px;top:{y * PX:.0f}px;font-size:{size}px">'
            f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")


def chart(spec, x, y, w, h):
    return (f'<div class="abs lbl" style="{pos(x, y, w, 0.3)}">{escape(spec["label"])}</div>'
            f'<div class="abs" style="{pos(x, y + 0.35, w, h - 0.35)}">{sc.from_spec(spec)}</div>')


def render():
    out = []
    for n, s in enumerate(dc.slides(), start=1):
        k = s["kind"]
        if k == "title":
            lines = "<br>".join(escape(t) for t in s["lines"])
            out.append(f'<section class="slide"><div class="abs bar" style="{pos(0.6, 2.2, 1.2, 0.07)}"></div>'
                       f'<div class="abs" style="{pos(0.6, 2.45, 11.5, 1.0)};font-size:53px;font-weight:700">{escape(s["title"])}</div>'
                       f'<div class="abs" style="{pos(0.6, 3.45, 11.5, 0.8)};font-size:29px;color:#52606D">{escape(s["subtitle"])}</div>'
                       f'<div class="abs" style="{pos(0.6, 5.6, 11.5, 0.9)};font-size:16px;color:#52606D;line-height:1.5">{lines}</div></section>')
            continue
        if k == "bullets":
            ps = "".join(f'<p><span class="num">{i + 1}</span>{escape(b)}</p>' for i, b in enumerate(s["bullets"]))
            body = f'<div class="abs exec" style="{pos(0.6, 1.8, 11.9, 4.9)}">{ps}</div>'
        elif k == "chart" and "side_table" in s:
            st = {**s["side_table"], "widths": [2.2, 1.4, 1.4, 1.4]}
            body = chart(s["chart"], 0.6, 1.75, 6.4, 2.75) + table(st, 0.6, 4.65) + notes(s["notes"], 7.55, 1.85, 5.15, 4.8)
        elif k == "chart":
            body = chart(s["chart"], 0.6, 1.75, 7.6, 5.0) + notes(s["notes"], 8.65, 1.85, 4.05, 4.9)
        elif k == "table":
            many = len(s["table"]["rows"]) > 4
            body = table(s["table"], 0.6, 1.8, size=14 if many else 16)
            if s["notes"]:
                body += notes(s["notes"], 0.6, 4.15, 12.1, 2.5)
        elif k == "pilot":
            bw, bh, gap = 3.9, 1.45, 0.2
            body = ""
            for i, (head, text) in enumerate(s["boxes"]):
                cx, cy = 0.6 + (i % 3) * (bw + gap), 1.8 + (i // 3) * (bh + gap)
                body += f'<div class="abs box" style="{pos(cx, cy, bw, bh)}"><h4>{escape(head)}</h4><p>{escape(text)}</p></div>'
            ty, sw = 1.8 + 2 * (bh + gap) + 0.1, (12.1 - 0.3) / 4
            for i, step in enumerate(s["timeline"]):
                cls = "step last" if i == 3 else "step"
                body += f'<div class="abs {cls}" style="{pos(0.6 + i * (sw + 0.1), ty, sw, 0.7)}"><span><b>{escape(step[0])}</b><br>{escape(step[1])}</span></div>'
        else:  # two_col
            body = ""
            for col, (head, items) in enumerate(((s["left_title"], s["left"]), (s["right_title"], s["right"]))):
                cx = 0.6 + col * 6.2
                body += f'<div class="abs colh" style="{pos(cx, 1.8, 5.8, 0.35)}">{escape(head)}</div>'
                body += notes(items, cx, 2.25, 5.8, 2.6)
            if s.get("network"):
                body += f'<div class="abs colh" style="{pos(0.6, 4.9, 12.0, 0.35)}">{escape(s["network_title"])}</div>'
                body += notes(s["network"], 0.6, 5.35, 12.0, 1.4)
        out.append(frame(s, n, body))
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Why German debit cards stay offline</title><style>{CSS}</style></head><body>{"".join(out)}</body></html>'


def main():
    BUILD.mkdir(exist_ok=True)
    html_path = BUILD / "deck.html"
    html_path.write_text(render())
    PDF.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
                    f"--print-to-pdf={PDF}", html_path.as_uri()], check=True, capture_output=True, timeout=120)
    print("wrote", PDF)


if __name__ == "__main__":
    main()
