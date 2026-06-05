#!/usr/bin/env python3
"""
Generate the architecture diagram SVG for the README.

Requires: python3 (stdlib only — no pip packages needed)
Usage:    python3 scripts/diagram/generate.py
Output:   Screenshots/architecture.svg
"""

import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "Screenshots" / "architecture.svg"

W, H = 1100, 650


def E(tag, **attrib):
    return ET.SubElement if isinstance(tag, ET.Element) else ET.Element(tag, attrib)


def svg_el():
    svg = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg",
        "viewBox": f"0 0 {W} {H}",
        "width": str(W), "height": str(H),
    })
    defs = ET.SubElement(svg, "defs")
    return svg, defs


def gradient(defs, _id, x1=0, y1=0, x2=0, y2=1, stops=None):
    lg = ET.SubElement(defs, "linearGradient", id=_id, x1=str(x1), y1=str(y1), x2=str(x2), y2=str(y2))
    for offset, color in (stops or []):
        ET.SubElement(lg, "stop", offset=str(offset), **{"stop-color": color})


def marker(defs, _id, color):
    m = ET.SubElement(defs, "marker", id=_id, markerWidth="12", markerHeight="8",
                      refX="10", refY="4", orient="auto")
    ET.SubElement(m, "path", d="M0,0 L12,4 L0,8 L2,4 Z", fill=color)


def filter_(defs, _id, shadow=True, glow=False):
    f = ET.SubElement(defs, "filter", id=_id, x="-20%", y="-20%", width="140%", height="140%")
    if shadow:
        ET.SubElement(f, "feDropShadow", dx="0", dy="2", stdDeviation="4",
                      flood_color="#000", flood_opacity="0.3")
    if glow:
        ET.SubElement(f, "feGaussianBlur", stdDeviation="2", result="blur")
        m = ET.SubElement(f, "feMerge")
        ET.SubElement(m, "feMergeNode", in_="blur")
        ET.SubElement(m, "feMergeNode", in_="SourceGraphic")


def rect(parent, x, y, w, h, **kw):
    a = {"x": str(x), "y": str(y), "width": str(w), "height": str(h)}
    a.update(kw)
    return ET.SubElement(parent, "rect", a)


def txt(parent, x, y, text, **kw):
    a = {"x": str(x), "y": str(y), "font-family": "system-ui,-apple-system,sans-serif",
         "text-anchor": "middle", "fill": "#ffffff"}
    a.update(kw)
    el = ET.SubElement(parent, "text", a)
    el.text = text
    return el


def line(parent, x1, y1, x2, y2, **kw):
    a = {"x1": str(x1), "y1": str(y1), "x2": str(x2), "y2": str(y2),
         "fill": "none", "stroke": "#ffffff"}
    a.update(kw)
    return ET.SubElement(parent, "line", a)


def path(parent, d, **kw):
    a = {"d": d, "fill": "none"}
    a.update(kw)
    return ET.SubElement(parent, "path", a)


def circle(parent, cx, cy, r, **kw):
    a = {"cx": str(cx), "cy": str(cy), "r": str(r)}
    a.update(kw)
    return ET.SubElement(parent, "circle", a)


def poly(parent, points, **kw):
    return ET.SubElement(parent, "polygon", {"points": points, **kw})


# ─── Build ───────────────────────────────────────────────────────────────

svg, defs = svg_el()

# Gradients
gradient(defs, "bg", stops=[(0, "#1a1a2e"), (1, "#16213e")])
gradient(defs, "mobile", stops=[(0, "#1e3a5f"), (1, "#152b4a")])
gradient(defs, "external", stops=[(0, "#2a2a3d"), (1, "#1e1e2e")])
gradient(defs, "box", stops=[(0, "#ffffff"), (1, "#f0f2f5")])
gradient(defs, "piBox", stops=[(0, "#2d2416"), (1, "#1f1a10")])

# Filters
filter_(defs, "shadow")
filter_(defs, "glow", shadow=False, glow=True)

# Arrows
for name, color in [("arrowCyan", "#00d2ff"), ("arrowGreen", "#56ab2f"),
                    ("arrowOrange", "#f2994a"), ("arrowGray", "#8899aa")]:
    marker(defs, name, color)

# Background
rect(svg, 0, 0, W, H, fill="url(#bg)")
# Grid
g = ET.SubElement(svg, "g", opacity="0.03")
for y in range(100, 651, 100):
    line(g, 0, y, W, y, stroke="#fff", stroke_width="0.5")
for x in range(200, 1101, 200):
    line(g, x, 0, x, H, stroke="#fff", stroke_width="0.5")

# Title
txt(svg, 550, 40, "System Architecture", font_size="20", font_weight="700", filter="url(#glow)")
txt(svg, 550, 58, "Deaf Mute Assistance Device  ·  v0.5.2", font_size="11", fill="#8899aa")

# ─── MOBILE APP ──────────────────────────────────────────────────────────

mx, my, mw, mh = 25, 75, 660, 490
rect(svg, mx, my, mw, mh, rx="16", fill="url(#mobile)", stroke="#2a5298",
     stroke_width="1.5", filter="url(#shadow)")
rect(svg, mx, my, mw, 40, rx="16", fill="#00d2ff", opacity="0.15")
rect(svg, mx, my+24, mw, 16, fill="#00d2ff", opacity="0.08")
# Phone icon
rect(svg, 45, 86, 18, 28, rx="3", fill="none", stroke="#00d2ff", stroke_width="1.5")
line(svg, 50, 108, 58, 108, stroke="#00d2ff", stroke_width="1.2")
txt(svg, 75, 101, "MOBILE APP", font_size="14", font_weight="700", fill="#e0e8f5", text_anchor="start")
txt(svg, 230, 101, "Expo / React Native  ·  whisper.rn  ·  BLE",
    font_size="11", fill="#6688aa", text_anchor="start")

# Screens
screens = [("Home Screen", "index.tsx", 55), ("Settings", "settings.tsx", 255),
           ("Transcription", "transcript.tsx", 455)]
for name, fn, sx in screens:
    rect(svg, sx, 130, 175, 75, rx="10", fill="url(#box)", filter="url(#shadow)")
    txt(svg, sx+87, 157, name, font_size="13", font_weight="700", fill="#1a1a2e")
    txt(svg, sx+87, 190, fn, font_size="9.5", fill="#8899aa")

# Screen down arrows
for sx, _ in [(55, 130), (255, 130), (455, 130)]:
    cx = sx + 87
    poly(svg, f"{cx},205 {cx-5},215 {cx+5},215", fill="#00d2ff", opacity="0.5")
    line(svg, cx, 210, cx, 225, stroke="#00d2ff", stroke_width="1", opacity="0.5")

# Provider layer
rect(svg, 55, 230, 600, 175, rx="12", fill="#0d1f3c", stroke="#1a3a6a",
     stroke_width="1", opacity="0.8")
txt(svg, 355, 252, "CONTEXT PROVIDER LAYER", font_size="11", font_weight="600",
    fill="#6688aa")
line(svg, 200, 257, 510, 257, stroke="#1a3a6a", stroke_width="0.5")

# Provider boxes
provs = [("Theme", 75), ("Download", 205), ("Bluetooth", 335), ("AudioSource", 465)]
for name, px in provs:
    pw = 140 if name == "AudioSource" else 110
    rect(svg, px, 272, pw, 42, rx="8", fill="#1a3a6a", stroke="#00d2ff",
         stroke_width="1.5", opacity="0.9")
    txt(svg, px+pw//2, 298, name, font_size="13", font_weight="700", fill="#00d2ff")
    if name == "AudioSource":
        txt(svg, px+pw//2, 310, "int mic  ·  Pi mic WS", font_size="8", fill="#6688aa")

# Chain arrows
for i in range(len(provs)-1):
    x1 = provs[i][1] + (140 if provs[i][0] == "AudioSource" else 110)
    x2 = provs[i+1][1]
    line(svg, x1, 293, x2, 293, stroke="#00d2ff", stroke_width="1.5", marker_end="url(#arrowCyan)")

txt(svg, 355, 335, "→ chain: Theme → Download → Bluetooth → AudioSource →",
    font_size="9", fill="#446688", font_style="italic")

# Down from AudioSource
line(svg, 535, 314, 535, 350, stroke="#00d2ff", stroke_width="1", opacity="0.5")
poly(svg, "535,350 530,358 540,358", fill="#00d2ff", opacity="0.5")

# Audio outputs row
outputs = [("Internal Mic", "Phone microphone", 65),
           ("Pi Mic Array (WS)", "2x INMP441 · 16kHz PCM16", 265),
           ("Cloud (Remote WS)", "WSS / WS server", 465)]
for name, sub, ox in outputs:
    rect(svg, ox, 365, 175, 42, rx="20", fill="#0a1f3a", stroke="#2a5298", stroke_width="1")
    txt(svg, ox+87, 382, name, font_size="10", fill="#8899aa")
    txt(svg, ox+87, 396, sub, font_size="9", fill="#556688")

# ─── ASL SCREEN ──────────────────────────────────────────────────────────

rect(svg, 55, 430, 600, 55, rx="10", fill="#2d1f0e", stroke="#c07a20",
     stroke_width="1.5", filter="url(#shadow)")
# Hand icon
circle(svg, 85, 457, 8, fill="none", stroke="#f2994a", stroke_width="1.5")
line(svg, 85, 449, 85, 443, stroke="#f2994a", stroke_width="1.5")
line(svg, 80, 452, 75, 448, stroke="#f2994a", stroke_width="1.5")
line(svg, 90, 452, 95, 448, stroke="#f2994a", stroke_width="1.5")
txt(svg, 105, 454, "ASL Sign Language Screen (asl.tsx)",
    font_size="12", font_weight="700", fill="#f2994a", text_anchor="start")
txt(svg, 105, 472, "Connects directly to ASL Server via WebSocket + MJPEG stream",
    font_size="9", fill="#886633", text_anchor="start")

# ─── EXTERNAL ────────────────────────────────────────────────────────────

ex_x, ex_w = 715, 360
rect(svg, ex_x, 75, ex_w, 490, rx="16", fill="url(#external)", stroke="#3a3a5a",
     stroke_width="1.5", filter="url(#shadow)")
rect(svg, ex_x, 75, ex_w, 40, rx="16", fill="#ffffff", opacity="0.05")
rect(svg, ex_x, 99, ex_w, 16, fill="#ffffff", opacity="0.03")
# Server icon
rect(svg, 733, 86, 22, 16, rx="2", fill="none", stroke="#8899aa", stroke_width="1.5")
rect(svg, 733, 90, 22, 4, fill="#8899aa", opacity="0.3")
circle(svg, 738, 96, 1, fill="#8899aa")
circle(svg, 750, 96, 1, fill="#8899aa")
txt(svg, 765, 101, "EXTERNAL / HARDWARE", font_size="14", font_weight="700",
    fill="#d0d8e5", text_anchor="start")

# BLE Glasses
rect(svg, 740, 375, 155, 85, rx="10", fill="#1a2e1a", stroke="#56ab2f",
     stroke_width="1.5", filter="url(#shadow)")
# Glasses icon
path(svg, "M760,400 Q760,392 768,392 Q776,392 776,400", stroke="#56ab2f", stroke_width="1.5")
path(svg, "M810,400 Q810,392 818,392 Q826,392 826,400", stroke="#56ab2f", stroke_width="1.5")
line(svg, 776, 400, 810, 400, stroke="#56ab2f", stroke_width="1.5")
txt(svg, 795, 425, "BLE Glasses", font_size="12", font_weight="700", fill="#a8e063")
txt(svg, 795, 442, "OLED / LCD Display", font_size="9", fill="#779977")
txt(svg, 795, 454, "UUID ffe0/ffe1", font_size="8", fill="#557755")

# Cloud
rect(svg, 910, 375, 150, 85, rx="10", fill="#1a1a2e", stroke="#5a6a8a",
     stroke_width="1.5", filter="url(#shadow)")
# Cloud icon
path(svg, "M945,408 Q935,408 935,400 Q935,392 945,392 Q948,385 958,385 Q968,385 970,392 Q980,392 980,400 Q980,408 970,408 Z",
      fill="none", stroke="#8899aa", stroke_width="1.5")
txt(svg, 970, 425, "Cloud WS Server", font_size="12", font_weight="700", fill="#c0c8d5")
txt(svg, 970, 442, "WSS / WS Remote", font_size="9", fill="#778899")
txt(svg, 970, 454, "PCM16 → JSON", font_size="8", fill="#556677")

# ─── PI ZERO 2W ──────────────────────────────────────────────────────────

rect(svg, 740, 130, 310, 220, rx="12", fill="url(#piBox)", stroke="#c07a20",
     stroke_width="1.5", filter="url(#shadow)")
# Pi icon
rect(svg, 758, 145, 20, 16, rx="2", fill="none", stroke="#f2994a", stroke_width="1.5")
circle(svg, 763, 153, 1.5, fill="#f2994a")
circle(svg, 770, 153, 1.5, fill="#f2994a")
txt(svg, 790, 158, "Raspberry Pi Zero 2W", font_size="13", font_weight="700", fill="#f2994a",
    text_anchor="start")
txt(svg, 1000, 158, "local network", font_size="9", fill="#886633", text_anchor="end")

# Pi subsystems
subs = [
    (760, 175, 135, 65, "OLED/BLE Display", "SSD1306 0.96\"", "OLED.py"),
    (760, 250, 135, 65, "MIC Array Audio", "2x INMP441 → DOA → BF → NR", "main.py · WS"),
    (910, 175, 125, 80, "ASL Server", "+ PiCam MJPEG", "MediaPipe + TF + Gemini"),
]
for sx, sy, sw, sh, name, sub1, sub2 in subs:
    rect(svg, sx, sy, sw, sh, rx="8", fill="#1f1a10", stroke="#c07a20",
         stroke_width="1", opacity="0.9")
    txt(svg, sx+sw//2, sy+22, name, font_size="11", font_weight="700", fill="#f0d080")
    if "ASL" in name:
        txt(svg, sx+sw//2, sy+37, sub1, font_size="10", font_weight="600", fill="#c0a060")
        txt(svg, sx+sw//2, sy+53, sub2, font_size="9", fill="#998866")
        txt(svg, sx+sw//2, sy+68, "asl_server.py", font_size="8", fill="#776644")
    else:
        txt(svg, sx+sw//2, sy+37, sub1, font_size="9", fill="#998866")
        txt(svg, sx+sw//2, sy+50, sub2, font_size="8", fill="#776644")

# Pi -> sub arrows
line(svg, 895, 208, 905, 208, stroke="#f2994a", stroke_width="1", marker_end="url(#arrowOrange)")
line(svg, 895, 283, 905, 283, stroke="#f2994a", stroke_width="1", marker_end="url(#arrowOrange)")

# ─── CONNECTIONS ─────────────────────────────────────────────────────────

# BLE -> Glasses
path(svg, "M485,340 Q540,340 560,350 Q580,360 630,390 Q680,420 735,417",
      stroke="#56ab2f", stroke_width="2.5", marker_end="url(#arrowGreen)", filter="url(#glow)")
rect(svg, 555, 372, 110, 18, rx="9", fill="#1a2e1a", stroke="#56ab2f", stroke_width="0.5")
txt(svg, 610, 385, "sendData (UTF-8) →", font_size="9", font_weight="600", fill="#a8e063")

# AudioSource -> Pi mic
path(svg, "M440,373 Q500,330 560,300 Q620,280 680,290 Q740,300 755,290",
      stroke="#8899aa", stroke_width="1.5", marker_end="url(#arrowGray)")
rect(svg, 570, 286, 90, 16, rx="8", fill="#1a1a2e", stroke="#556677", stroke_width="0.5")
txt(svg, 615, 298, "PCM16 audio ←", font_size="8", fill="#8899aa")

# AudioSource -> Cloud
path(svg, "M640,373 Q700,400 760,410 Q840,420 905,417",
      stroke="#8899aa", stroke_width="1.5", marker_end="url(#arrowGray)")
rect(svg, 740, 400, 90, 16, rx="8", fill="#1a1a2e", stroke="#556677", stroke_width="0.5")
txt(svg, 785, 412, "PCM16 audio →", font_size="8", fill="#8899aa")

# ASL -> ASL Server
path(svg, "M655,457 Q700,457 730,320 Q750,260 780,240 Q820,220 905,220",
      stroke="#f2994a", stroke_width="2", stroke_dasharray="8,5", marker_end="url(#arrowOrange)")
rect(svg, 725, 300, 90, 16, rx="8", fill="#2d1f0e", stroke="#c07a20", stroke_width="0.5")
txt(svg, 770, 312, "WS + MJPEG →", font_size="8", font_weight="600", fill="#f2994a")

# ─── PIPELINE DETAIL ─────────────────────────────────────────────────────

rect(svg, 55, 505, 600, 38, rx="8", fill="#0d1f3c", stroke="#1a3a6a",
     stroke_width="1", opacity="0.8")
for i, (dx, dy) in enumerate([(75,520),(80,516),(85,512)]):
    path(svg, f"M{dx},{dy} Q{dx-3},{dy-5} {dx-3},{dy+4} Q{dx-3},{dy+5} {dx},{dy}",
          stroke="#00d2ff", stroke_width="1", opacity="0.6")
txt(svg, 100, 529, "Audio Pipeline:", font_size="9", fill="#6688aa", text_anchor="start")
txt(svg, 210, 529,
    "2x INMP441 → SRP-PHAT DOA → Delay-and-Sum Beamformer → Wiener / MMSE-LSA → WebSocket (PCM16 16kHz mono)",
    font_size="9", fill="#8899aa", text_anchor="start")

# ─── LEGEND ──────────────────────────────────────────────────────────────

rect(svg, 730, 480, 330, 80, rx="10", fill="#1a1a2e", stroke="#3a3a5a",
     stroke_width="1", filter="url(#shadow)")
txt(svg, 895, 500, "Legend", font_size="11", font_weight="700", fill="#c0c8d5")

legend = [(750, 515, "#00d2ff", 2.5, "-", "Provider chain"),
          (750, 535, "#56ab2f", 2.5, "-", "BLE data stream"),
          (920, 515, "#f2994a", 2, "dash", "ASL WS + MJPEG"),
          (920, 535, "#8899aa", 2, "-", "PCM16 audio")]
for x, y, c, w, style, label in legend:
    dashattr = {"stroke-dasharray": "6,4"} if style == "dash" else {}
    line(svg, x, y, x+40, y, stroke=c, stroke_width=str(w), **dashattr)
    txt(svg, x+50, y+4, label, font_size="9", fill="#8899aa", text_anchor="start")

# ─── FOOTER ──────────────────────────────────────────────────────────────

txt(svg, 550, 630,
    "v0.5.2  ·  Expo SDK 54  ·  Pi Zero 2W  ·  whisper.rn  ·  react-native-ble-plx  ·  MediaPipe  ·  TensorFlow  ·  Gemini",
    font_size="9", fill="#445566")

# ─── Save ────────────────────────────────────────────────────────────────

tree = ET.ElementTree(svg)
tree.write(str(OUT), encoding="utf-8", xml_declaration=True)
print(f"Done: {OUT}")
