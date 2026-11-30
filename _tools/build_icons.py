#!/usr/bin/env python3
"""Generate local favicons and web manifest for Helio & Co."""

import json
import math
import os
from PIL import Image, ImageDraw

BASE = r"D:\Jhongo\COSAS DE GCRISK\demos-autonomek\helio-co"


def render_icon(size: int) -> Image.Image:
    im = Image.new("RGBA", (size, size), (20, 18, 11, 255))
    draw = ImageDraw.Draw(im)
    cx = cy = size / 2.0
    r_core = size * 0.18
    for i in range(8):
        ang = i * math.tau / 8.0
        x1 = cx + math.cos(ang) * (size * 0.26)
        y1 = cy + math.sin(ang) * (size * 0.26)
        x2 = cx + math.cos(ang) * (size * 0.41)
        y2 = cy + math.sin(ang) * (size * 0.41)
        draw.line([(x1, y1), (x2, y2)], fill=(230, 194, 84, 255), width=max(2, int(size * 0.06)))
    draw.ellipse([cx - r_core, cy - r_core, cx + r_core, cy + r_core], fill=(230, 194, 84, 255))
    return im


def main():
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#14120b"/>
  <circle cx="32" cy="32" r="11" fill="#e6c254"/>
  <g stroke="#e6c254" stroke-width="3.2" stroke-linecap="round">
    <line x1="32" y1="6" x2="32" y2="15"/>
    <line x1="32" y1="49" x2="32" y2="58"/>
    <line x1="6" y1="32" x2="15" y2="32"/>
    <line x1="49" y1="32" x2="58" y2="32"/>
    <line x1="13.6" y1="13.6" x2="20" y2="20"/>
    <line x1="44" y1="44" x2="50.4" y2="50.4"/>
    <line x1="50.4" y1="13.6" x2="44" y2="20"/>
    <line x1="20" y1="44" x2="13.6" y2="50.4"/>
  </g>
</svg>'''
    with open(os.path.join(BASE, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(svg)

    render_icon(180).save(os.path.join(BASE, "apple-touch-icon.png"))
    render_icon(192).save(os.path.join(BASE, "icon-192.png"))
    render_icon(512).save(os.path.join(BASE, "icon-512.png"))
    render_icon(64).save(os.path.join(BASE, "favicon.ico"), format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])

    manifest = {
        "name": "Helio & Co — Salsa Picante Artesanal",
        "short_name": "Helio & Co",
        "start_url": "./",
        "display": "standalone",
        "background_color": "#14120b",
        "theme_color": "#e6c254",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    with open(os.path.join(BASE, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("Generated favicons and site.webmanifest")


if __name__ == "__main__":
    main()
