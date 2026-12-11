#!/usr/bin/env python3
"""Build a self-contained showcase HTML page from a project's README.

Parses the README: title, tagline, intro bullets (feature cards),
'**Caption** + <img src="...">' pairs under named sections. Raster
images inline as base64 data URIs; SVGs inline live (animations and
prefers-color-scheme theming preserved).

Usage:
  build_showcase.py <repo_root> [--readme README.md] [--out docs/showcase.html]
    [--eyebrow TEXT] [--headline TEXT] [--sub TEXT] [--chips "a, b, c"]
    [--shots-section NAME] [--diagrams-section NAME]
    [--shots-label TEXT] [--shots-title TEXT]
    [--diagrams-label TEXT] [--diagrams-title TEXT]
    [--feature-titles "a, b, c"] [--footer TEXT]
"""
import argparse
import base64
import html as htmllib
import re
import struct
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("repo")
p.add_argument("--readme", default="README.md")
p.add_argument("--out", default="docs/showcase.html")
p.add_argument("--eyebrow")
p.add_argument("--headline")
p.add_argument("--sub")
p.add_argument("--chips")
p.add_argument("--shots-section", default="Screenshots")
p.add_argument("--diagrams-section", default="Architecture")
p.add_argument("--shots-label")
p.add_argument("--shots-title")
p.add_argument("--diagrams-label")
p.add_argument("--diagrams-title")
p.add_argument("--feature-titles")
p.add_argument("--footer")
args = p.parse_args()

repo = Path(args.repo).resolve()
md = (repo / args.readme).read_text()
out = repo / args.out
esc = htmllib.escape


def section(name):
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1) if m else ""


def pairs(sec):
    return re.findall(r"\*\*(.+?)\*\*\s*\n\s*\n<img src=\"([^\"]+)\"([^>]*)>", sec)


def data_uri(path):
    mime = "image/jpeg" if path.suffix in (".jpg", ".jpeg") else "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def image_size(path):
    data = path.read_bytes()[:65536]
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            if data[i + 1] in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2 : i + 4])[0]
    return None


def is_portrait(src):
    size = image_size(repo / src)
    return bool(size and size[1] > size[0])


intro = md.split("## ")[0]
title = re.search(r"^# (.+)", intro, re.M).group(1)
paras = [s.strip() for s in intro.split("\n\n") if s.strip()]
tagline = paras[1].rstrip(":").rstrip(".") if len(paras) > 1 else ""
features = re.findall(r"^- (.+)", intro, re.M)
feature_titles = (args.feature_titles or "").split(",") if args.feature_titles else []


def feat_title(i, text):
    if i < len(feature_titles) and feature_titles[i].strip():
        return feature_titles[i].strip()
    return " ".join(text.split()[:3]).rstrip(",.")


shots = pairs(section(args.shots_section))
diags = [(c, s) for c, s, a in pairs(section(args.diagrams_section)) if s.endswith(".svg")]


def diagram_svg(src):
    svg = (repo / src).read_text()
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    return re.sub(r'\s(width|height)="\d+"', "", svg, count=2).strip()


shot_cards = []
for i, (cap, src, attrs) in enumerate(shots):
    if i == 0:
        cls, span = "shot shot-hero", ' style="grid-column: 1 / -1"'
    else:
        cls, span = ("shot shot-tall" if is_portrait(src) else "shot"), ""
    shot_cards.append(
        f'<figure class="{cls}"{span}><img src="{data_uri(repo / src)}" alt="{esc(cap)}">'
        f"<figcaption>{esc(cap)}</figcaption></figure>"
    )

diag_cards = [
    f'<figure class="diagram"><figcaption>{esc(cap)}</figcaption>{diagram_svg(src)}</figure>'
    for cap, src in diags
]
feat_cards = "".join(
    f'<div class="feature"><h3>{esc(feat_title(i, f))}</h3><p>{esc(f)}</p></div>'
    for i, f in enumerate(features)
)
chips = "".join(f'<span class="chip">{esc(c.strip())}</span>' for c in (args.chips or "").split(",") if c.strip())
headline = (args.headline or title).replace("\n", "<br>")
sub = args.sub if args.sub is not None else tagline


def block(label, sec_title, grid_cls, cards):
    if not cards:
        return ""
    h2 = f'<h2 class="sec-title">{esc(sec_title)}</h2>' if sec_title else ""
    return (
        f'<section><p class="sec-label">{esc(label)}</p>{h2}'
        f'<div class="{grid_cls}">{"".join(cards)}</div></section>'
    )


html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>
  :root {{
    --bg: #fbfbfd; --fg: #1d2129; --muted: #5d6472;
    --card: #ffffff; --border: #e2e5ec; --chip-bg: #f1f2f7; --shadow: 0 1px 2px rgba(16,24,40,.05), 0 8px 24px rgba(16,24,40,.06);
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #0b0d12; --fg: #e7eaf2; --muted: #9aa2b1;
      --card: #12151d; --border: #242a38; --chip-bg: #171b26; --shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.35);
    }}
  }}
  * {{ box-sizing: border-box; margin: 0; }}
  html {{ scroll-behavior: smooth; }}
  body {{
    background: var(--bg); color: var(--fg);
    font: 16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  ::selection {{ background: var(--muted); color: var(--bg); }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 0 28px; }}

  .hero {{ padding: 96px 0 56px; text-align: center; }}
  .eyebrow {{
    font: 600 12px/1 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    letter-spacing: 1px; text-transform: uppercase; color: var(--muted); margin-bottom: 20px;
  }}
  h1 {{
    font-size: clamp(40px, 6vw, 64px); font-weight: 700; letter-spacing: -0.03em; line-height: 1.05;
    background: linear-gradient(120deg, var(--fg) 55%, var(--muted));
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .sub {{ max-width: 620px; margin: 20px auto 0; font-size: 19px; color: var(--muted); }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 32px; }}
  .chip {{
    font: 500 12.5px/1 ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace;
    padding: 7px 12px; border: 1px solid var(--border); border-radius: 999px;
    background: var(--chip-bg); color: var(--muted);
  }}

  section {{ padding: 56px 0; }}
  .sec-label {{
    font: 600 11.5px/1 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    letter-spacing: 1px; text-transform: uppercase; color: var(--muted);
    text-align: center; margin-bottom: 10px;
  }}
  .sec-title {{ font-size: 28px; font-weight: 650; letter-spacing: -0.02em; text-align: center; margin-bottom: 36px; }}

  .features {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
  .feature {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 22px 24px; box-shadow: var(--shadow);
  }}
  .feature h3 {{ font-size: 15.5px; font-weight: 650; margin-bottom: 6px; }}
  .feature p {{ font-size: 14.5px; color: var(--muted); }}

  .shots {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }}
  .shot {{
    background: var(--card); border: 1px solid var(--border); border-radius: 16px;
    overflow: hidden; box-shadow: var(--shadow);
    transition: transform .25s ease, border-color .25s ease;
  }}
  .shot:hover {{ transform: translateY(-3px); border-color: var(--muted); }}
  .shot img {{ display: block; width: 100%; height: 100%; object-fit: cover; object-position: top; cursor: zoom-in; }}
  .shot-tall img {{ object-fit: contain; background: var(--chip-bg); }}
  .shot figcaption {{
    padding: 10px 16px; font-size: 13px; color: var(--muted); border-top: 1px solid var(--border);
  }}
  .shot-hero img {{ height: clamp(300px, 38vw, 460px); }}
  .shots .shot:not(.shot-hero) {{ aspect-ratio: 16/10; }}
  .shots .shot:not(.shot-hero) img {{ height: calc(100% - 39px); }}

  .diagrams {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 18px; }}
  .diagram {{
    background: var(--card); border: 1px solid var(--border); border-radius: 16px;
    padding: 18px; box-shadow: var(--shadow); cursor: zoom-in;
    transition: transform .25s ease, border-color .25s ease;
  }}
  .diagram:hover {{ transform: translateY(-3px); border-color: var(--muted); }}
  .diagram figcaption {{ font-size: 13.5px; font-weight: 600; margin-bottom: 12px; }}
  .diagram svg {{ display: block; width: 100%; height: auto; border-radius: 8px; }}

  footer {{
    margin-top: 48px; padding: 36px 0 48px; border-top: 1px solid var(--border);
    text-align: center; color: var(--muted); font-size: 13.5px;
  }}

  .lightbox {{
    position: fixed; inset: 0; z-index: 50; padding: 2vmin;
    display: flex; align-items: center; justify-content: center;
    background: rgba(0,0,0,.82); backdrop-filter: blur(6px);
    opacity: 0; pointer-events: none; transition: opacity .25s ease; cursor: zoom-out;
  }}
  .lightbox.open {{ opacity: 1; pointer-events: auto; }}
  .lightbox img {{
    max-width: 98vw; max-height: 95vh; border-radius: 12px;
    box-shadow: 0 24px 80px rgba(0,0,0,.5); object-fit: contain;
  }}
  .lightbox svg {{
    width: auto; height: min(92vh, 900px); max-width: 96vw;
    background: var(--card); border: 1px solid var(--border); border-radius: 16px;
    padding: 18px; box-shadow: 0 24px 80px rgba(0,0,0,.5);
  }}

  @media (max-width: 860px) {{
    .features, .shots {{ grid-template-columns: 1fr; }}
    .shots .shot {{ grid-column: auto !important; }}
    .shots .shot:not(.shot-tall) {{ aspect-ratio: auto; }}
    .diagrams {{ grid-template-columns: 1fr; }}
    .hero {{ padding: 64px 0 40px; }}
  }}
  @media print {{
    .shot:hover, .diagram:hover {{ transform: none; }}
    .lightbox {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    {f'<p class="eyebrow">{esc(args.eyebrow)}</p>' if args.eyebrow else ""}
    <h1>{headline}</h1>
    {f'<p class="sub">{esc(sub)}</p>' if sub else ""}
    {f'<div class="chips">{chips}</div>' if chips else ""}
  </header>

  {f"<section><div class='features'>{feat_cards}</div></section>" if feat_cards else ""}

  {block(args.shots_label or args.shots_section, args.shots_title, "shots", shot_cards)}
  {block(args.diagrams_label or args.diagrams_section, args.diagrams_title, "diagrams", diag_cards)}

  <footer><p>{esc(args.footer or title)}</p></footer>
</div>
<div class="lightbox" id="lightbox"></div>
<script>
const lb = document.getElementById('lightbox');
const openLb = node => {{ lb.replaceChildren(node); lb.classList.add('open'); }};
document.querySelectorAll('.shot img').forEach(img => {{
  img.addEventListener('click', () => openLb(img.cloneNode()));
}});
document.querySelectorAll('.diagram').forEach(fig => {{
  fig.addEventListener('click', () => openLb(fig.querySelector('svg').cloneNode(true)));
}});
lb.addEventListener('click', () => lb.classList.remove('open'));
document.addEventListener('keydown', e => {{ if (e.key === 'Escape') lb.classList.remove('open'); }});
</script>
</body>
</html>
"""

out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html)
print(out, out.stat().st_size, "bytes")
