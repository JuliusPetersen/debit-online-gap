"""Render the 1200x630 preview image public/og.png from the ranking chart (light colours only)."""
import pathlib
import subprocess

import deck_content as dc
import svg_charts as sc

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

spec = dc.slides()[2]["chart"]
svg = sc.from_spec(spec, width=560, row=19)
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:1200px;height:630px;background:#fff;color:#1f2933;font-family:"Avenir Next","Helvetica Neue",Arial,sans-serif;display:flex;}}
.l{{width:560px;padding:64px 40px 48px 64px;display:flex;flex-direction:column;}}
h1{{font-size:54px;line-height:1.05;letter-spacing:-0.025em;margin:0 0 24px;font-weight:650;}}
p{{font-family:Charter,Georgia,serif;font-size:24px;line-height:1.45;margin:0;color:#1f2933}}
.by{{margin-top:auto;font-size:18px;color:#52606d;font-family:inherit}}
.r{{flex:1;background:#f3f5f8;padding:30px 40px 10px 8px;}}
.t-pri{{fill:#1f2933}}.t-sec{{fill:#52606d}}.m-de{{fill:#257de0}}.m-eu{{fill:#7b8794}}.m-other{{fill:#b8c0ca}}.axis{{stroke:#9aa5b1}}
svg{{width:100%;height:auto;font-family:inherit}}
</style></head><body><div class="l"><h1>Germans rarely pay online with their debit card</h1>
<p>{dc.pct(dc.F["de_online_share_n"])} of debit card payments online in Germany, against {dc.pct(dc.F["eu_online_share_n"])} in the EU. What one bank can do in the 2027 reissue.</p>
<p class="by">Julius Petersen, independent work sample from public data</p></div>
<div class="r">{svg}</div></body></html>"""
out = ROOT / "build" / "og.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630",
                f"--screenshot={ROOT / 'public' / 'og.png'}", out.as_uri()], check=True, capture_output=True, timeout=90)
print("wrote", ROOT / "public" / "og.png")
