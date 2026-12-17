#!/usr/bin/env python3
"""Build a self-contained showcase HTML page from a project's README.

Parses the README: title, tagline, intro bullets (feature cards),
'**Caption** + <img src="...">' pairs under named sections. Raster
images inline as base64 data URIs; SVGs inline live (animations and
prefers-color-scheme theming preserved).

Usage:
  build_showcase.py <repo_root> [--mode showcase|doc] [--readme README.md]
    [--out docs/showcase.html|docs/readme.html]
    [--eyebrow TEXT] [--headline TEXT] [--sub TEXT] [--chips "a, b, c"]
    [--shots-section NAME] [--diagrams-section NAME]
    [--shots-label TEXT] [--shots-title TEXT]
    [--diagrams-label TEXT] [--diagrams-title TEXT]
    [--feature-titles "a, b, c"] [--footer TEXT]

--mode doc renders the full README as a reading page (pandoc required):
sticky TOC, anchor links, figure captions, same inlining and tokens.
"""
import argparse
import base64
import html as htmllib
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("repo")
p.add_argument("--mode", choices=["showcase", "doc"], default="showcase")
p.add_argument("--readme", default="README.md")
p.add_argument("--out")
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
ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
md = (repo / args.readme).read_text()
out = repo / (args.out or ("docs/readme.html" if args.mode == "doc" else "docs/showcase.html"))
esc = htmllib.escape


def section(name):
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", md, re.MULTILINE | re.DOTALL)
    return m.group(1) if m else ""


def pairs(sec):
    return re.findall(r'\*\*((?:[^\n*]|\*[^\n*])+)\*\*[ \t\r]*\n[ \t\r]*\n<img src="([^">]+)"([^>]*)>', sec)


def remote(src):
    return bool(re.match(r"(?:https?:)?//", src, re.IGNORECASE))


def remote_placeholder(alt=""):
    label = f"Remote image omitted: {alt}" if alt else "Remote image omitted"
    return f'<span class="remote-image">{esc(label)}</span>'


def local_path(src):
    path = (repo / src).resolve()
    if not path.is_relative_to(repo):
        raise ValueError(f"image path escapes repo: {src}")
    return path


def data_uri(src):
    path = local_path(src)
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
    size = None if remote(src) else image_size(local_path(src))
    return bool(size and size[1] > size[0])


intro = md.split("## ")[0]
title = re.search(r"^# (.+)", intro, re.MULTILINE).group(1)
paras = [s.strip() for s in intro.split("\n\n") if s.strip()]
tagline = paras[1].rstrip(":").rstrip(".") if len(paras) > 1 else ""
features = re.findall(r"^- (.+)", intro, re.MULTILINE)
feature_titles = (args.feature_titles or "").split(",") if args.feature_titles else []


def feat_title(i, text):
    if i < len(feature_titles) and feature_titles[i].strip():
        return feature_titles[i].strip()
    return " ".join(text.split()[:3]).rstrip(",.")


sub = args.sub if args.sub is not None else tagline
chips = "".join(f'<span class="chip">{esc(c.strip())}</span>' for c in (args.chips or "").split(",") if c.strip())


SVG_UNSAFE_TAGS = {
    "script", "foreignobject", "iframe", "object", "embed", "audio", "video",
    "canvas", "handler", "listener", "cursor", "font-face-uri",
}
SVG_ANIMATION_TAGS = {"animate", "animatecolor", "animatemotion", "animatetransform", "set"}


def svg_name(name):
    return name.rsplit("}", 1)[-1].lower()


def safe_ref(value):
    value = value.strip()
    return value.startswith("#") or value.lower().startswith("data:image/")


def unsafe_css(text):
    if re.search(r"javascript:|expression\s*\(|@import|behavior\s*:|-moz-binding", text, re.IGNORECASE):
        return True
    return any(not safe_ref(m.group(1).strip("\"'")) for m in re.finditer(r'url\(\s*([^\s)]+)', text, re.IGNORECASE))


def clean_svg(el):
    for attr, value in list(el.attrib.items()):
        name = svg_name(attr)
        if (
            name.startswith("on")
            or (name in {"href", "src"} and not safe_ref(value))
            or (name == "style" and unsafe_css(value))
        ):
            del el.attrib[attr]
    if svg_name(el.tag) in SVG_ANIMATION_TAGS:
        target = el.get("attributeName", "").rsplit(":", 1)[-1].lower()
        if (
            target.startswith("on")
            or target in {"href", "src"}
            or unsafe_css(" ".join(el.get(k, "") for k in ("from", "to", "by", "values")))
        ):
            return False
    for child in list(el):
        if svg_name(child.tag) in SVG_UNSAFE_TAGS or not clean_svg(child):
            el.remove(child)
    return svg_name(el.tag) != "style" or not unsafe_css(el.text or "")


def diagram_svg(src):
    svg = local_path(src).read_text()
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", svg, re.IGNORECASE):
        raise ValueError(f"unsupported SVG directives: {src}")
    root = ET.fromstring(svg)
    if svg_name(root.tag) != "svg" or not clean_svg(root):
        raise ValueError(f"unsafe SVG: {src}")
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    return ET.tostring(root, encoding="unicode").strip()


def slugify(t):
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def build_doc():
    pandoc = shutil.which("pandoc")
    if not pandoc:
        sys.exit("doc mode needs pandoc on PATH (https://pandoc.org/installing.html)")
    frag = subprocess.run(
        [pandoc, "-f", "gfm", "-t", "html5", "--wrap=none", str(repo / args.readme)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    def inline_img(m):
        tag = m.group(0)
        src_m = re.search(r'src="([^"]+)"', tag)
        if not src_m:
            return tag
        src = src_m.group(1)
        if remote(src):
            alt_m = re.search(r'alt="([^"]*)"', tag)
            alt = htmllib.unescape(alt_m.group(1)) if alt_m else ""
            return remote_placeholder(alt)
        f = local_path(src)
        if not f.exists():
            return tag
        if f.suffix == ".svg":
            return diagram_svg(src)
        return tag.replace(src, data_uri(src))

    frag = re.sub(r"<img[^>]*>", inline_img, frag)
    frag = re.sub(r"<h1[^>]*>.*?</h1>", "", frag, count=1, flags=re.DOTALL)
    frag = re.sub(
        r"<p><strong>([^<]+)</strong></p>\s*(<img[^>]*>|<svg[\s\S]*?</svg>)",
        r"<figure><figcaption>\1</figcaption>\2</figure>",
        frag,
    )

    toc = []

    def heading(m):
        lvl, attrs, inner = m.groups()
        ident_m = re.search(r'id="([^"]+)"', attrs)
        ident = ident_m.group(1) if ident_m else slugify(inner)
        if not ident_m:
            attrs += f' id="{ident}"'
        toc.append((int(lvl), ident, re.sub(r"<[^>]+>", "", inner)))
        return f'<h{lvl}{attrs}>{inner}<a class="anchor" href="#{ident}">#</a></h{lvl}>'

    frag = re.sub(r"<h([23])([^>]*)>(.*?)</h\1>", heading, frag, flags=re.DOTALL)
    nav = "".join(f'<a class="toc-item l{lvl}" href="#{i}">{esc(t)}</a>' for lvl, i, t in toc)
    eyebrow = f'<p class="eyebrow">{esc(args.eyebrow)}</p>' if args.eyebrow else ""
    doc_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="icon" href="data:,">
<style>
{BASE_CSS}
  header.top {{ padding: 72px 0 36px; text-align: center; border-bottom: 1px solid var(--border); }}
  header.top h1 {{
    font-size: clamp(34px, 5vw, 48px); font-weight: 700; letter-spacing: -0.03em; line-height: 1.08;
    background: linear-gradient(120deg, var(--fg) 55%, var(--muted));
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  header.top .sub {{ max-width: 620px; margin: 16px auto 0; font-size: 17px; color: var(--muted); }}

  .doc-grid {{ display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 48px; padding: 44px 0 24px; }}
  .toc {{ position: sticky; top: 28px; align-self: start; }}
  .toc-item {{
    display: block; font-size: 13.5px; color: var(--muted); text-decoration: none;
    padding: 5px 0 5px 12px; border-left: 2px solid var(--border);
  }}
  .toc-item.l3 {{ padding-left: 26px; font-size: 12.5px; }}
  .toc-item:hover {{ color: var(--fg); border-left-color: var(--muted); }}

  .doc-body {{ min-width: 0; font-size: 16px; }}
  .doc-body h2 {{ font-size: 24px; letter-spacing: -.02em; margin: 42px 0 16px; padding-bottom: 8px; border-bottom: 1px solid var(--border); }}
  .doc-body h3 {{ font-size: 18px; margin: 28px 0 12px; }}
  .doc-body p, .doc-body ul, .doc-body ol {{ margin: 12px 0; }}
  .doc-body li {{ margin: 4px 0; }}
  .doc-body a {{ color: var(--fg); }}
  .doc-body code {{ font: 13px/1.5 ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace; background: var(--chip-bg); padding: 2px 6px; border-radius: 6px; }}
  .doc-body pre {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; overflow: auto; }}
  .doc-body pre code {{ background: none; padding: 0; }}
  .doc-body table {{ border-collapse: collapse; width: 100%; margin: 18px 0; font-size: 14.5px; }}
  .doc-body th, .doc-body td {{ border: 1px solid var(--border); padding: 8px 12px; text-align: left; }}
  .doc-body th {{ background: var(--chip-bg); }}
  .doc-body blockquote {{ border-left: 3px solid var(--border); margin: 12px 0; padding: 4px 16px; color: var(--muted); }}
  .doc-body figure {{ margin: 24px 0; }}
  .doc-body figcaption {{ font-size: 13px; font-weight: 600; color: var(--muted); margin-bottom: 10px; }}
  .doc-body figure p {{ margin: 0; }}
  .doc-body img {{ display: block; max-width: 100%; border: 1px solid var(--border); border-radius: 12px; }}
  .doc-body svg {{ display: block; width: 100%; height: auto; }}
  .anchor {{ color: var(--muted); text-decoration: none; opacity: 0; margin-left: 10px; font-weight: 400; transition: opacity .15s; }}
  .doc-body h2:hover .anchor, .doc-body h3:hover .anchor {{ opacity: 1; }}

  footer {{ margin-top: 48px; padding: 36px 0 48px; border-top: 1px solid var(--border); text-align: center; color: var(--muted); font-size: 13.5px; }}
  @media (max-width: 900px) {{
    .doc-grid {{ grid-template-columns: 1fr; }}
    .toc {{ position: static; display: flex; flex-wrap: wrap; gap: 2px 18px; }}
    .toc-item, .toc-item.l3 {{ border-left: none; padding: 3px 0; }}
  }}
  @media print {{
    .toc {{ display: none; }}
    .doc-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<header class="top"><div class="wrap">
  {eyebrow}
  <h1>{esc(title)}</h1>
  {f'<p class="sub">{esc(sub)}</p>' if sub else ""}
  {f'<div class="chips">{chips}</div>' if chips else ""}
</div></header>
<div class="wrap doc-grid">
  <nav class="toc">{nav}</nav>
  <main class="doc-body">{frag}</main>
</div>
<div class="wrap"><footer><p>{esc(args.footer or title)}</p></footer></div>
</body>
</html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc_html)
    print(out, out.stat().st_size, "bytes")


def block(label, sec_title, grid_cls, cards):
    if not cards:
        return ""
    h2 = f'<h2 class="sec-title">{esc(sec_title)}</h2>' if sec_title else ""
    return (
        f'<section><p class="sec-label">{esc(label)}</p>{h2}'
        f'<div class="{grid_cls}">{"".join(cards)}</div></section>'
    )


BASE_CSS = """
  :root {
    --bg: #fbfbfd; --fg: #1d2129; --muted: #5d6472;
    --card: #ffffff; --border: #e2e5ec; --chip-bg: #f1f2f7; --shadow: 0 1px 2px rgba(16,24,40,.05), 0 8px 24px rgba(16,24,40,.06);
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0b0d12; --fg: #e7eaf2; --muted: #9aa2b1;
      --card: #12151d; --border: #242a38; --chip-bg: #171b26; --shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.35);
    }
  }
  * { box-sizing: border-box; margin: 0; }
  html { scroll-behavior: smooth; }
  body {
    background: var(--bg); color: var(--fg);
    font: 16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  ::selection { background: var(--muted); color: var(--bg); }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 0 28px; }
  .eyebrow {
    font: 600 12px/1 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    letter-spacing: 1px; text-transform: uppercase; color: var(--muted); margin-bottom: 20px;
  }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 32px; }
  .chip {
    font: 500 12.5px/1 ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace;
    padding: 7px 12px; border: 1px solid var(--border); border-radius: 999px;
    background: var(--chip-bg); color: var(--muted);
  }
  .remote-image {
    display: flex; align-items: center; justify-content: center; min-height: 96px;
    padding: 24px; border: 1px solid var(--border); border-radius: 12px;
    background: var(--chip-bg); color: var(--muted); font-size: 14px; text-align: center;
  }
"""

if args.mode == "doc":
    build_doc()
    sys.exit(0)

shots = pairs(section(args.shots_section))
diags = [(c, s) for c, s, a in pairs(section(args.diagrams_section)) if s.endswith(".svg")]
shot_cards = []
for i, (cap, src, attrs) in enumerate(shots):
    if i == 0:
        cls, span = "shot shot-hero", ' style="grid-column: 1 / -1"'
    else:
        cls, span = ("shot shot-tall" if is_portrait(src) else "shot"), ""
    if remote(src):
        image = remote_placeholder(cap)
    else:
        image = f'<img src="{esc(data_uri(src), quote=True)}" alt="{esc(cap)}">'
    shot_cards.append(
        f'<figure class="{cls}"{span}>{image}'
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
headline = esc(args.headline or title).replace("\n", "<br>")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="icon" href="data:,">
<style>
{BASE_CSS}
  .hero {{ padding: 96px 0 56px; text-align: center; }}
  h1 {{
    font-size: clamp(40px, 6vw, 64px); font-weight: 700; letter-spacing: -0.03em; line-height: 1.05;
    background: linear-gradient(120deg, var(--fg) 55%, var(--muted));
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .sub {{ max-width: 620px; margin: 20px auto 0; font-size: 19px; color: var(--muted); }}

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
  .shot .remote-image {{ width: 100%; height: 100%; min-height: 0; border: 0; border-radius: 0; }}
  .shot-tall img {{ object-fit: contain; background: var(--chip-bg); }}
  .shot figcaption {{
    padding: 10px 16px; font-size: 13px; color: var(--muted); border-top: 1px solid var(--border);
  }}
  .shot-hero img, .shot-hero .remote-image {{ height: clamp(300px, 38vw, 460px); }}
  .shots .shot:not(.shot-hero) {{ aspect-ratio: 16/10; }}
  .shots .shot:not(.shot-hero) img, .shots .shot:not(.shot-hero) .remote-image {{ height: calc(100% - 39px); }}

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
