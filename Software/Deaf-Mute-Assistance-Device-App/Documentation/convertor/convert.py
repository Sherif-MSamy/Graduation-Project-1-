#!/usr/bin/env python3
"""Convert README.md to a professional PDF with mermaid diagrams and screenshots."""

import base64
import json
import os
import re
import subprocess
import sys
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(BASE_DIR)
README_PATH = os.path.join(APP_DIR, "README.md")
SCREENSHOTS_DIR = os.path.join(APP_DIR, "Screenshots")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ── Mermaid rendering ─────────────────────────────────────────────

def extract_mermaid_blocks(md_text):
    pattern = re.compile(r'```mermaid\n(.*?)```', re.DOTALL)
    return [m for m in pattern.finditer(md_text)]


def render_mermaid(code, index):
    b64 = base64.urlsafe_b64encode(code.encode('utf-8')).decode('ascii').rstrip('=')
    # Use /img endpoint which returns a rendered JPEG (text is rasterized, not foreignObject)
    url = f"https://mermaid.ink/img/{b64}"
    img_path = os.path.join(OUTPUT_DIR, f"mermaid_{index}.jpeg")

    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            with open(img_path, 'wb') as f:
                f.write(data)
            print(f"  OK diagram {index}")
            return img_path
    except Exception as e:
        print(f"  FAIL diagram {index}: {e}", file=sys.stderr)
        return None


def image_to_data_uri(path):
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('ascii')
    ext = os.path.splitext(path)[1][1:].replace('jpeg', 'jpg')
    return f'data:image/{ext};base64,{data}'



# ── Markdown processing ───────────────────────────────────────────

def process_markdown(md_text):
    # Phase 1: replace mermaid blocks with rendered JPEG images from mermaid.ink
    blocks = extract_mermaid_blocks(md_text)
    replacements = []
    for i, match in enumerate(blocks):
        code = match.group(1).strip()
        img_path = render_mermaid(code, i)
        if img_path:
            uri = image_to_data_uri(img_path)
            tag = f'<p style="text-align:center;margin:20px 0;"><img src="{uri}" alt="Diagram {i}" style="max-width:95%;height:auto;"/></p>'
        else:
            tag = f'<pre><code>{code}</code></pre>'
        replacements.append((match.start(), match.end(), tag))

    replacements.sort(key=lambda x: x[0], reverse=True)
    result = md_text
    for start, end, tag in replacements:
        result = result[:start] + tag + result[end:]

    # Phase 2: resolve screenshot paths to data URIs
    def _img_src(m):
        filename = m.group(1)
        full = os.path.join(SCREENSHOTS_DIR, filename)
        if os.path.exists(full):
            uri = image_to_data_uri(full)
            return m.group(0).replace(f'Screenshots/{filename}', uri)
        return m.group(0)

    result = re.sub(r'<img src="Screenshots/([^"]+)"', _img_src, result)

    def _md_img(m):
        alt = m.group(1)
        filename = m.group(2)
        full = os.path.join(SCREENSHOTS_DIR, filename)
        if os.path.exists(full):
            uri = image_to_data_uri(full)
            return f'<img src="{uri}" alt="{alt}" style="max-width:270px;border-radius:6px;box-shadow:0 1px 6px rgba(0,0,0,0.12);"/>'
        return m.group(0)

    result = re.sub(r'!\[([^\]]*)\]\(Screenshots/([^)]+)\)', _md_img, result)
    return result


# ── HTML generation ───────────────────────────────────────────────

def md_to_html(md_text):
    import markdown

    body = markdown.markdown(md_text, extensions=['extra', 'codehilite', 'tables', 'fenced_code'])

    # Style tables
    body = re.sub(r'<table>',
        '<table style="border-collapse:collapse;width:100%;margin:14px 0;font-size:9pt;">', body)
    body = re.sub(r'<th>',
        '<th style="padding:7px 10px;text-align:left;font-weight:700;border:1px solid #999;">', body)
    body = re.sub(r'<td>',
        '<td style="padding:5px 10px;border:1px solid #ccc;">', body)

    full = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @page {{
    size: A4;
    margin: 2.4cm 2cm;
    @top-center {{ content: "Chapter 6: The Mobile Application"; font-size: 8pt; color: #666; font-family: 'DejaVu Sans', sans-serif; }}
    @bottom-center {{ content: counter(page); font-size: 8pt; color: #666; font-family: 'DejaVu Sans', sans-serif; }}
  }}
  body {{
    font-family: 'DejaVu Serif', Georgia, serif;
    font-size: 10.5pt;
    line-height: 1.65;
    color: #1a1a1a;
  }}

  h1 {{
    font-family: 'DejaVu Sans', 'Helvetica Neue', sans-serif;
    font-size: 22pt;
    font-weight: 700;
    margin-top: 30px;
    padding-bottom: 6px;
    border-bottom: 2px solid #333;
  }}

  h2 {{
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 15pt;
    font-weight: 700;
    margin-top: 24px;
    padding-bottom: 3px;
    border-bottom: 1px solid #999;
  }}

  h3 {{
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 12pt;
    font-weight: 700;
    margin-top: 20px;
  }}

  h4 {{
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 10.5pt;
    font-weight: 700;
    margin-top: 16px;
  }}

  p {{ margin: 7px 0; text-align: justify; }}

  pre {{
    background: #f5f5f5;
    border: 1px solid #ddd;
    border-radius: 3px;
    padding: 8px 12px;
    font-family: 'DejaVu Sans Mono', 'Courier New', monospace;
    font-size: 7pt;
    line-height: 1.3;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-word;
    margin: 10px 0;
  }}

  code {{
    font-family: 'DejaVu Sans Mono', 'Courier New', monospace;
    font-size: 7.5pt;
    background: #f0f0f0;
    padding: 1px 3px;
    border-radius: 2px;
  }}

  pre code {{ background: none; padding: 0; }}

  blockquote {{
    border-left: 3px solid #999;
    margin: 10px 0;
    padding: 6px 14px;
    background: #f8f8f8;
    font-style: italic;
  }}

  img {{ max-width: 100%; height: auto; }}

  hr {{ border: none; border-top: 1px solid #ccc; margin: 20px 0; }}

  ul, ol {{ margin: 7px 0; padding-left: 22px; }}
  li {{ margin: 3px 0; }}

  strong {{ font-weight: 700; }}
  em {{ color: #555; }}

  table tr:nth-child(even) td {{ background: #fafafa; }}
  td, th {{ vertical-align: top; }}
</style>
</head>
<body>
{body}
</body>
</html>"""
    return full


# ── Main ──────────────────────────────────────────────────────────

def main():
    print("=== Chapter 6 PDF Generator ===\n")

    with open(README_PATH, 'r') as f:
        md_text = f.read()

    print("[1/3] Rendering mermaid diagrams...")
    processed = process_markdown(md_text)

    print("\n[2/3] Converting to HTML...")
    html = md_to_html(processed)
    html_path = os.path.join(OUTPUT_DIR, "chapter6.html")
    with open(html_path, 'w') as f:
        f.write(html)
    print(f"  HTML: {html_path}")

    print("\n[3/3] Generating PDF...")
    from weasyprint import HTML as W
    pdf_path = os.path.join(OUTPUT_DIR, "Chapter6_Mobile_Application.pdf")
    W(string=html, base_url=APP_DIR).write_pdf(pdf_path)

    size = os.path.getsize(pdf_path) / 1024
    print(f"\nDone: {pdf_path}  ({size:.0f} KB)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
