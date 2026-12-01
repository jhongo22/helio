#!/usr/bin/env python3
"""Build all local original WebP assets for Helio & Co (zero external URLs)."""

import math
import os
from collections import deque
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = r"D:\Jhongo\COSAS DE GCRISK\demos-autonomek\helio-co"
RAW = os.path.join(BASE, "_raw")
IMG = os.path.join(BASE, "img")
ARTIFACTS = r"C:\Users\jngonzalez\.gemini\antigravity\brain\d5a5c8fa-47f4-410b-8cc6-b5414aeb9d41"
os.makedirs(IMG, exist_ok=True)

SOURCES = {
    "chilli_0": os.path.join(ARTIFACTS, "dried_red_chilli_pepper_clean_1796132255839.jpg"),
    "chilli_1": os.path.join(ARTIFACTS, "dried_red_chilli_pepper_clean_1796132254465.jpg"),
    "pepper_single": os.path.join(ARTIFACTS, "pepper_single_1796064442396.jpg"),
    "pepper_pair": os.path.join(ARTIFACTS, "black_peppercorns_macro_clean_1796132335425.jpg"),
    "tacos": os.path.join(ARTIFACTS, "gourmet_artisanal_tacos_1796132319683.jpg"),
}


def cutout_white_bg_clean(im: Image.Image, thresh: int = 236, feather: int = 28) -> Image.Image:
    """Flood-fill remove white background from borders + defringe edge pixels for crisp dark-stage alphaTest."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    visited = bytearray(w * h)
    bg_mask = bytearray(w * h)
    q = deque()

    def is_bg_seed(r, g, b):
        return r >= thresh and g >= thresh and b >= thresh and (max(r, g, b) - min(r, g, b)) <= 26

    for x in range(w):
        for y in (0, h - 1):
            r, g, b, _ = px[x, y]
            if is_bg_seed(r, g, b):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            r, g, b, _ = px[x, y]
            if is_bg_seed(r, g, b):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))

    while q:
        cx, cy = q.popleft()
        bg_mask[cy * w + cx] = 1
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not visited[idx]:
                    r, g, b, _ = px[nx, ny]
                    if r >= (thresh - feather) and g >= (thresh - feather) and b >= (thresh - feather) and (max(r, g, b) - min(r, g, b)) <= 30:
                        visited[idx] = 1
                        q.append((nx, ny))

    # Build strict alpha channel (erode light-grey edge pixels so alphaTest 0.5 has zero white halo)
    alpha = Image.new("L", (w, h), 255)
    apx = alpha.load()
    for y in range(h):
        for x in range(w):
            if bg_mask[y * w + x]:
                apx[x, y] = 0
            else:
                # Distance-1 border check
                touches_bg = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and bg_mask[ny * w + nx]:
                        touches_bg = True
                        break
                if touches_bg:
                    r, g, b, _ = px[x, y]
                    lum = (r + g + b) / 3.0
                    if lum > 175:
                        apx[x, y] = 0
                    elif lum > 125:
                        apx[x, y] = max(0, min(255, int((175 - lum) * 5.0)))

    # Color-decontaminate boundary pixels using nearest darker interior pixel
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            a = apx[x, y]
            if 0 < a < 255:
                rs = gs = bs = cnt = 0
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and apx[nx, ny] == 255:
                            r, g, b, _ = px[nx, ny]
                            if (r + g + b) < 520:
                                rs += r
                                gs += g
                                bs += b
                                cnt += 1
                if cnt > 0:
                    px[x, y] = (rs // cnt, gs // cnt, bs // cnt, a)
                else:
                    r, g, b, _ = px[x, y]
                    px[x, y] = (r, g, b, a)
            else:
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, a)

    # Slight smooth on alpha for clean edges
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=0.5))
    rgba.putalpha(alpha)

    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


def fit_into_rect(item: Image.Image, target_w: int, target_h: int) -> Image.Image:
    iw, ih = item.size
    scale = min((target_w * 0.94) / iw, (target_h * 0.94) / ih)
    nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
    resized = item.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    canvas.paste(resized, ((target_w - nw) // 2, (target_h - nh) // 2), resized)
    return canvas


def build_object_sheet():
    sheet = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    cells = [
        ("chilli_0", 0.079, 0.114, 0.358, 0.308),
        ("chilli_1", 0.586, 0.136, 0.341, 0.286),
        ("pepper_single", 0.160, 0.617, 0.213, 0.219),
        ("pepper_pair", 0.584, 0.649, 0.324, 0.171),
    ]
    for key, x, y, w, h in cells:
        src_path = SOURCES[key]
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Missing source: {src_path}")
        raw_im = Image.open(src_path)
        clean = cutout_white_bg_clean(raw_im)
        tx = int(round(x * 2048))
        ty = int(round(y * 2048))
        tw = int(round(w * 2048))
        th = int(round(h * 2048))
        placed = fit_into_rect(clean, tw, th)
        sheet.paste(placed, (tx, ty), placed)
        print(f"Placed {key} -> ({tx}, {ty}, {tw}x{th})")

    out_path = os.path.join(IMG, "object-sheet.webp")
    sheet.save(out_path, "WEBP", quality=90, method=6)
    print("Saved", out_path, os.path.getsize(out_path), "bytes")


def draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill):
    draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


def build_label_solar():
    """Original artisanal Spanish label alphaMap (pure white on pure black)."""
    W, H = 2048, 1360
    im = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(im)
    ink = (255, 255, 255)
    mid_ink = (210, 210, 210)
    ttf_path = os.path.join(RAW, "Anton-Regular.ttf")

    # Original double frame with corner diamonds
    draw.rectangle([290, 48, W - 290, H - 48], outline=mid_ink, width=4)
    draw.rectangle([308, 66, W - 308, H - 66], outline=(155, 155, 155), width=2)
    for cx, cy in [(290, 48), (W - 290, 48), (290, H - 48), (W - 290, H - 48)]:
        draw_diamond(draw, cx, cy, 11, ink)

    # Top brand header: HELIO & CO
    font_brand = ImageFont.truetype(ttf_path, 94)
    brand_txt = "HELIO & CO"
    bb = draw.textbbox((0, 0), brand_txt, font=font_brand)
    bw = bb[2] - bb[0]
    draw.text(((W - bw) // 2 - bb[0], 112 - bb[1]), brand_txt, fill=ink, font=font_brand)

    # Ornamental divider above main word
    draw.line([(470, 234), (988, 234)], fill=mid_ink, width=3)
    draw.line([(1060, 234), (W - 470, 234)], fill=mid_ink, width=3)
    draw_diamond(draw, W // 2, 234, 10, ink)

    # Main word "SOLAR" fitted to x 669..1377, baseline 652, capHeight 368 (top 284)
    # Fits completely inside FLARE blackout rect (655, 274, 736, 392)
    font_main = ImageFont.truetype(ttf_path, 520)
    tmp = Image.new("L", (1500, 700), 0)
    tdraw = ImageDraw.Draw(tmp)
    tdraw.text((50, 50), "SOLAR", fill=255, font=font_main)
    tbox = tmp.getbbox()
    glyph_crop = tmp.crop(tbox)
    glyph_stretched = glyph_crop.resize((708, 368), Image.Resampling.LANCZOS)
    im.paste(Image.merge("RGB", (glyph_stretched, glyph_stretched, glyph_stretched)), (669, 284))

    # Divider below SOLAR
    draw.line([(470, 694), (W - 470, 694)], fill=mid_ink, width=3)

    # Original compass-sunburst emblem centered at (1024, 858)
    cx, cy = W // 2, 858
    for i in range(20):
        ang = (i / 20.0) * math.tau
        is_major = (i % 5 == 0)
        is_mid = (i % 2 == 0)
        r_in = 48
        r_out = 108 if is_major else (86 if is_mid else 68)
        w_ray = 9 if is_major else (5 if is_mid else 3)
        x1 = cx + math.cos(ang) * r_in
        y1 = cy + math.sin(ang) * r_in
        x2 = cx + math.cos(ang) * r_out
        y2 = cy + math.sin(ang) * r_out
        draw.line([(x1, y1), (x2, y2)], fill=ink, width=w_ray)
    draw.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], outline=ink, width=6)
    draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], outline=mid_ink, width=3)
    draw_diamond(draw, cx, cy, 13, ink)

    # Subtitle in Spanish
    font_sub = ImageFont.truetype(ttf_path, 56)
    sub_txt = "SALSA PICANTE ARTESANAL  ·  LOTE PEQUEÑO"
    sb = draw.textbbox((0, 0), sub_txt, font=font_sub)
    sw = sb[2] - sb[0]
    draw.text(((W - sw) // 2 - sb[0], 1018 - sb[1]), sub_txt, fill=ink, font=font_sub)

    # Origin footer line
    font_sig = ImageFont.truetype(ttf_path, 40)
    sig_txt = "BOGOTÁ  ·  HECHO A MANO  ·  150 ML"
    gb = draw.textbbox((0, 0), sig_txt, font=font_sig)
    gw = gb[2] - gb[0]
    draw.text(((W - gw) // 2 - gb[0], 1138 - gb[1]), sig_txt, fill=mid_ink, font=font_sig)

    out_path = os.path.join(IMG, "label-solar.webp")
    im.save(out_path, "WEBP", quality=92, method=6)
    print("Saved", out_path, os.path.getsize(out_path), "bytes")


def cover_resize(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def build_tacos():
    src = Image.open(SOURCES["tacos"])
    for out_name, w, h, q in [("tacos.webp", 1400, 1244, 86), ("tacos-800.webp", 800, 711, 82)]:
        out = cover_resize(src, w, h)
        out_path = os.path.join(IMG, out_name)
        out.save(out_path, "WEBP", quality=q, method=6)
        print("Saved", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    build_object_sheet()
    build_label_solar()
    build_tacos()
