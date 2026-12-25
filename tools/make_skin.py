#!/usr/bin/env python3
"""Flapperz skin generator: retro sky arcade UI, glossy 3D pipes (12 gliding lanes),
smooth TrackAndThumb flying bird, glowing red 7-segment LED scores, medals,
Main Menu, High Scores, Options, Game Over, and browser_images.

Usage:
    python tools/make_skin.py build/params.json skins --preview docs/skin-preview
"""
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
FONTS_DIR = os.path.join(HERE, "fonts")

sys.path.insert(0, HERE)
import gc_mark

W, H = 1280, 628

# Vibrant arcade sky palette
C_SKY_TOP    = (56, 178, 224)
C_SKY_BOT    = (146, 226, 242)
C_GRASS_TOP  = (114, 214, 52)
C_GRASS_DARK = (72, 162, 30)
C_DIRT_TOP   = (224, 206, 134)
C_DIRT_BOT   = (196, 172, 98)
C_PIPE_DARK  = (38, 128, 34)
C_PIPE_MID   = (84, 198, 56)
C_PIPE_LIGHT = (158, 242, 104)
C_PIPE_OUT   = (28, 56, 20)
C_LED_ON     = (255, 34, 24)
C_LED_GLOW   = (255, 70, 30)
C_LED_OFF    = (56, 12, 10)
C_NAVY       = (22, 32, 68)
C_BEZEL_DARK = (22, 16, 22)
C_BEZEL_RIM  = (92, 62, 42)


def load_font(filename, size):
    path = os.path.join(FONTS_DIR, filename)
    if os.path.isfile(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_star(draw, cx, cy, r_outer, r_inner, fill, outline=None, width=2):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill, outline=outline)
    if outline and width > 1:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def draw_comic_text(im, text, cx, cy, font, fill_top, outline=C_NAVY, stroke=6, shadow=(6, 6)):
    tmp = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=stroke)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = int(cx - tw / 2 - bbox[0])
    y = int(cy - th / 2 - bbox[1])
    if shadow:
        d.text((x + shadow[0], y + shadow[1]), text, font=font, fill=(0, 0, 0, 145),
               stroke_width=stroke, stroke_fill=(0, 0, 0, 145))
    d.text((x, y), text, font=font, fill=fill_top + (255,),
           stroke_width=stroke, stroke_fill=outline + (255,))
    im.alpha_composite(tmp)


def draw_sky_world(im, ground_y=566):
    """Retro blue sky, fluffy clouds, distant cityscape, rolling bushes, and striped ground."""
    d = ImageDraw.Draw(im)
    # Sky gradient
    for y in range(ground_y):
        t = y / float(max(1, ground_y - 1))
        r = int(C_SKY_TOP[0] + (C_SKY_BOT[0] - C_SKY_TOP[0]) * t)
        g = int(C_SKY_TOP[1] + (C_SKY_BOT[1] - C_SKY_TOP[1]) * t)
        b = int(C_SKY_TOP[2] + (C_SKY_BOT[2] - C_SKY_TOP[2]) * t)
        d.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Fluffy arcade clouds
    cloud_col = (244, 252, 255, 235)
    for cx, cy, sc in ((150, 175, 1.0), (470, 145, 1.15), (840, 185, 0.95), (1140, 150, 1.1)):
        for ox, oy, rx, ry in ((-44, 12, 34, 22), (0, 0, 48, 30), (46, 10, 36, 22), (0, 18, 66, 18)):
            d.ellipse([cx + ox * sc - rx * sc, cy + oy * sc - ry * sc,
                       cx + ox * sc + rx * sc, cy + oy * sc + ry * sc], fill=cloud_col)

    # Distant soft pastel city skyline
    bldg_col = (126, 206, 220, 255)
    win_col  = (164, 228, 238, 255)
    bx = 20
    heights = [110, 75, 145, 90, 125, 65, 150, 95, 120, 80, 138, 105, 88, 132, 76, 118]
    for i, bh in enumerate(heights):
        bw = 62 + (i % 3) * 14
        top = ground_y - 36 - bh
        d.rectangle([bx, top, bx + bw, ground_y - 20], fill=bldg_col)
        for wy in range(top + 12, ground_y - 46, 20):
            for wx in range(bx + 10, bx + bw - 14, 18):
                d.rectangle([wx, wy, wx + 8, wy + 10], fill=win_col)
        bx += bw + 10

    # Rolling green bushes
    bush_col = (102, 202, 84, 255)
    bush_hi  = (134, 222, 104, 255)
    for x in range(-20, W + 40, 72):
        r = 38 + (x % 3) * 8
        d.ellipse([x - r, ground_y - 16 - r, x + r, ground_y + 10], fill=bush_col)
        d.ellipse([x - r + 8, ground_y - 12 - r, x + r - 12, ground_y - 10], fill=bush_hi)

    # Ground strip: crisp dark border + diagonal-striped bright grass + sandy dirt
    d.rectangle([0, ground_y, W, H], fill=C_DIRT_TOP + (255,))
    d.rectangle([0, ground_y + 26, W, H], fill=C_DIRT_BOT + (255,))
    d.rectangle([0, ground_y, W, ground_y + 22], fill=C_GRASS_TOP + (255,))
    for sx in range(-30, W + 30, 36):
        d.polygon([(sx, ground_y + 22), (sx + 16, ground_y + 22),
                   (sx + 28, ground_y + 3), (sx + 12, ground_y + 3)], fill=C_GRASS_DARK + (255,))
    d.rectangle([0, ground_y, W, ground_y + 4], fill=(42, 74, 24, 255))
    d.rectangle([0, ground_y + 22, W, ground_y + 26], fill=(154, 132, 68, 255))


def draw_bird(size=(76, 54)):
    """Cute chubby glossy cartoon arcade bird (for TrackAndThumb slider & menu mascot)."""
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    outline = (38, 24, 14, 255)

    # Tail feathers
    d.polygon([(4, 24), (16, 17), (16, 33)], fill=(238, 134, 24, 255), outline=outline)
    # Round yellow body
    d.ellipse([10, 6, 62, 48], fill=(255, 206, 36, 255), outline=outline, width=3)
    # Warm orange lower belly shading
    d.pieslice([12, 10, 60, 46], start=15, end=165, fill=(242, 152, 24, 255))
    # Glossy top highlight
    d.ellipse([20, 10, 46, 22], fill=(255, 246, 160, 235))

    # Cheeky red arcade headband!
    d.rounded_rectangle([14, 12, 58, 19], radius=3, fill=(228, 36, 28, 255), outline=outline, width=2)

    # Big expressive cartoon eye
    d.ellipse([38, 13, 58, 33], fill=(255, 255, 255, 255), outline=outline, width=2)
    d.ellipse([47, 18, 55, 27], fill=(24, 20, 18, 255))
    d.ellipse([49, 19, 52, 22], fill=(255, 255, 255, 255))

    # Bright orange beak
    d.polygon([(56, 26), (74, 31), (56, 37)], fill=(252, 108, 28, 255), outline=outline)
    d.line([(57, 32), (71, 32)], fill=outline, width=2)

    # Cream wing (flapping!)
    d.ellipse([15, 23, 41, 41], fill=(255, 248, 214, 255), outline=outline, width=2)
    return im


PIPE_W, FIELD_Y, FIELD_H = 60, 96, 470
LANES, LANE_PX = 12, 120        # as in src/Flapperz.cpp: lane n's pipe travels from x = -60 + 120 n over 120 px


def make_pipes(fw=PIPE_W, fh=FIELD_H):
    """pipe_1..5: glossy 3D green upper + lower pipe pair with the gap at heights
    0.74, 0.62, 0.50, 0.38, 0.26 (from bottom/ground, matching FlapperzEngine.h!)
    """
    out = []
    gap_centers = [0.50, 0.74, 0.62, 0.50, 0.38, 0.26]
    gap_h = 144  # generous, fair opening matching hitbox

    def draw_pipe_body(d, x0, y0, x1, y1):
        if y1 <= y0:
            return
        w = x1 - x0
        d.rectangle([x0, y0, x1, y1], fill=C_PIPE_MID + (255,))
        # Cylindrical 3D shading bands
        d.rectangle([x0 + 4, y0, x0 + int(w * 0.28), y1], fill=C_PIPE_LIGHT + (255,))
        d.rectangle([x0 + int(w * 0.10), y0, x0 + int(w * 0.18), y1], fill=(208, 255, 168, 255))
        d.rectangle([x0 + int(w * 0.68), y0, x1 - 3, y1], fill=C_PIPE_DARK + (255,))
        d.rectangle([x0, y0, x1, y1], outline=C_PIPE_OUT + (255,), width=3)

    cap_h = 26
    for idx in range(1, 6):
        fr = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(fr)
        # Convert birdY (0=bottom, 1=top) to screen y (0=top, fh=bottom)
        cy = int(round((1.0 - gap_centers[idx]) * fh))
        gap_top = max(cap_h + 10, cy - gap_h // 2)
        gap_bot = min(fh - cap_h - 10, cy + gap_h // 2)

        # Upper pipe shaft + flared lip cap
        draw_pipe_body(d, 5, -2, fw - 5, gap_top - cap_h + 2)
        draw_pipe_body(d, 1, gap_top - cap_h, fw - 1, gap_top)
        # Lower pipe shaft + flared lip cap
        draw_pipe_body(d, 5, gap_bot + cap_h - 2, fw - 5, fh + 2)
        draw_pipe_body(d, 1, gap_bot, fw - 1, gap_bot + cap_h)

        out.append(fr)

    return out


def make_led_digit_filmstrip(fw=34, fh=54):
    """11-frame glowing red 7-segment arcade LED digit strip: 0..9 + 10 (blank)."""
    SEGS = {
        0: (1, 1, 1, 1, 1, 1, 0), 1: (0, 1, 1, 0, 0, 0, 0),
        2: (1, 1, 0, 1, 1, 0, 1), 3: (1, 1, 1, 1, 0, 0, 1),
        4: (0, 1, 1, 0, 0, 1, 1), 5: (1, 0, 1, 1, 0, 1, 1),
        6: (1, 0, 1, 1, 1, 1, 1), 7: (1, 1, 1, 0, 0, 0, 0),
        8: (1, 1, 1, 1, 1, 1, 1), 9: (1, 1, 1, 1, 0, 1, 1),
        10: (0, 0, 0, 0, 0, 0, 0),
    }
    strip = Image.new("RGBA", (fw, fh * 11), (0, 0, 0, 0))
    m, t, mid_y = 5, 5, fh // 2

    def seg_poly(idx):
        if idx == 0:   return [(m + 3, m), (fw - m - 3, m), (fw - m - 6, m + t), (m + 6, m + t)]
        elif idx == 1: return [(fw - m, m + 3), (fw - m, mid_y - 2), (fw - m - t, mid_y - 4), (fw - m - t, m + 6)]
        elif idx == 2: return [(fw - m, mid_y + 2), (fw - m, fh - m - 3), (fw - m - t, fh - m - 6), (fw - m - t, mid_y + 4)]
        elif idx == 3: return [(m + 6, fh - m - t), (fw - m - 6, fh - m - t), (fw - m - 3, fh - m), (m + 3, fh - m)]
        elif idx == 4: return [(m, mid_y + 2), (m + t, mid_y + 4), (m + t, fh - m - 6), (m, fh - m - 3)]
        elif idx == 5: return [(m, m + 3), (m + t, m + 6), (m + t, mid_y - 4), (m, mid_y - 2)]
        else:          return [(m + 4, mid_y - t // 2), (fw - m - 4, mid_y - t // 2),
                               (fw - m - 2, mid_y), (fw - m - 4, mid_y + t // 2),
                               (m + 4, mid_y + t // 2), (m + 2, mid_y)]

    for digit in range(11):
        fr = Image.new("RGBA", (fw, fh), (18, 6, 8, 255))
        glow = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d, gd = ImageDraw.Draw(fr), ImageDraw.Draw(glow)
        bits = SEGS[digit]
        for s_i in range(7):
            if bits[s_i]:
                gd.polygon(seg_poly(s_i), fill=C_LED_GLOW + (200,))
            else:
                d.polygon(seg_poly(s_i), fill=C_LED_OFF + (255,))
        glow = glow.filter(ImageFilter.GaussianBlur(2.5))
        fr.alpha_composite(glow)
        d2 = ImageDraw.Draw(fr)
        for s_i in range(7):
            if bits[s_i]:
                d2.polygon(seg_poly(s_i), fill=C_LED_ON + (255,))
        strip.paste(fr, (0, digit * fh))
    return strip


def make_level_filmstrip(fw=64, fh=54):
    strip = Image.new("RGBA", (fw, fh * 9), (0, 0, 0, 0))
    font = load_font("Silkscreen-Bold.ttf", 28)
    for lvl in range(1, 10):
        fr = Image.new("RGBA", (fw, fh), (18, 10, 12, 255))
        d = ImageDraw.Draw(fr)
        d.rectangle([1, 1, fw - 2, fh - 2], outline=(90, 56, 36, 255), width=2)
        col = (255, 214, 52) if lvl < 7 else (255, 76, 40)
        txt = f"L{lvl}"
        bb = d.textbbox((0, 0), txt, font=font)
        d.text(((fw - (bb[2] - bb[0])) // 2 - bb[0], (fh - (bb[3] - bb[1])) // 2 - bb[1]),
               txt, font=font, fill=col + (255,))
        strip.paste(fr, (0, (lvl - 1) * fh))
    return strip


def make_ready(fw=680, fh=68):
    """GET READY prompt: TAP / HIT ANY PAD OR KEY TO FLAP! (its entry is hidden while flying)"""
    f1 = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(f1)
    d.rounded_rectangle([4, 4, fw - 5, fh - 5], radius=16,
                        fill=(24, 34, 72, 225), outline=(255, 216, 54, 255), width=4)
    font = load_font("ArchivoBlack-Regular.ttf", 24)
    draw_comic_text(f1, "TAP SCREEN OR HIT ANY PAD / KEY TO FLAP!", fw // 2, fh // 2,
                    font, (255, 248, 170), outline=(18, 22, 48), stroke=3, shadow=(2, 2))
    return f1


def make_medal_filmstrip(fw=260, fh=90):
    """5-frame medal badge for Game Over: 0=None, 1=Bronze, 2=Silver, 3=Gold, 4=Platinum."""
    strip = Image.new("RGBA", (fw, fh * 5), (0, 0, 0, 0))
    specs = [
        ("NO MEDAL", (82, 74, 78),   (52, 46, 50),  (180, 170, 165)),
        ("BRONZE",   (216, 132, 66), (146, 76, 26), (255, 232, 198)),
        ("SILVER",   (210, 222, 236),(132, 146, 164),(255, 255, 255)),
        ("GOLD",     (255, 214, 46), (192, 134, 14),(255, 252, 214)),
        ("PLATINUM", (158, 236, 255),(64, 162, 206),(255, 255, 255)),
    ]
    font = load_font("ArchivoBlack-Regular.ttf", 24)
    for idx, (label, c1, c2, tc) in enumerate(specs):
        fr = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(fr)
        d.rounded_rectangle([4, 6, fw - 5, fh - 7], radius=16, fill=(32, 24, 34, 240), outline=c1 + (255,), width=3)
        # Medal coin on left
        d.ellipse([18, 15, 78, 75], fill=c1 + (255,), outline=c2 + (255,), width=4)
        if idx > 0:
            draw_star(d, 48, 45, 17, 8, (255, 252, 220, 255), outline=c2 + (255,), width=2)
        d.text((94, 31), label, font=font, fill=tc + (255,))
        strip.paste(fr, (0, idx * fh))
    return strip


def make_new_best_filmstrip(fw=460, fh=66):
    strip = Image.new("RGBA", (fw, fh * 2), (0, 0, 0, 0))
    font = load_font("Bangers-Regular.ttf", 38)
    f0 = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    draw_comic_text(f0, "GOOD FLIGHT! TRY AGAIN!", fw // 2, fh // 2, font,
                    (255, 242, 180), outline=C_NAVY, stroke=4, shadow=(3, 3))
    strip.paste(f0, (0, 0))
    f1 = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(f1)
    d1.rounded_rectangle([6, 4, fw - 7, fh - 5], radius=16,
                         fill=(255, 206, 24, 255), outline=(200, 32, 16, 255), width=4)
    draw_star(d1, 38, fh // 2, 16, 7, (255, 255, 220, 255), outline=(180, 36, 12, 255), width=2)
    draw_star(d1, fw - 38, fh // 2, 16, 7, (255, 255, 220, 255), outline=(180, 36, 12, 255), width=2)
    draw_comic_text(f1, "NEW HIGH SCORE!", fw // 2, fh // 2, font,
                    (255, 255, 255), outline=(190, 22, 14), stroke=5, shadow=(3, 3))
    strip.paste(f1, (0, fh))
    return strip


def make_arcade_button(w, h, label, bg_top, bg_bot, text_col=(255, 255, 255), lit=False, font_size=34):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 6, w - 2, h - 1], radius=18, fill=(0, 0, 0, 125))
    rim = (255, 246, 160) if lit else (28, 22, 34)
    d.rounded_rectangle([0, 0, w - 5, h - 6], radius=18, fill=bg_bot + (255,), outline=rim + (255,), width=4 if lit else 3)
    d.rounded_rectangle([5, 4, w - 10, h - 14], radius=14, fill=bg_top + (255,))
    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).rounded_rectangle([12, 8, w - 17, h // 2 - 4], radius=10, fill=(255, 255, 255, 72))
    im.alpha_composite(gloss)
    d = ImageDraw.Draw(im)
    font = load_font("ArchivoBlack-Regular.ttf", font_size)
    bb = d.textbbox((0, 0), label, font=font)
    tx = (w - 5 - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (h - 10 - (bb[3] - bb[1])) // 2 - bb[1]
    d.text((tx + 2, ty + 2), label, font=font, fill=(0, 0, 0, 145))
    d.text((tx, ty), label, font=font, fill=text_col + (255,))
    return im


def make_vol_knob_strip(size=84, nframes=65):
    strip = Image.new("RGBA", (size, size * nframes), (0, 0, 0, 0))
    cx = cy = size // 2
    r = size // 2 - 6
    for i in range(nframes):
        fr = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(fr)
        frac = i / float(nframes - 1)
        d.arc([4, 4, size - 4, size - 4], start=135, end=405, fill=(60, 48, 56, 255), width=6)
        if frac > 0.01:
            d.arc([4, 4, size - 4, size - 4], start=135, end=135 + 270 * frac, fill=(255, 210, 48, 255), width=6)
        d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6],
                  fill=(40, 34, 44, 255), outline=(220, 180, 90, 255), width=3)
        ang = math.radians(135 + 270 * frac)
        d.line([(cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang)),
                (cx + (r - 9) * math.cos(ang), cy + (r - 9) * math.sin(ang))],
               fill=(255, 240, 120, 255), width=5)
        strip.paste(fr, (0, i * size))
    return strip


def draw_menu_bg():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_sky_world(im, ground_y=566)
    # Decorative pipes framing left & right edges on menu
    d = ImageDraw.Draw(im)
    for px in (54, W - 122):
        d.rectangle([px + 4, 360, px + 64, 568], fill=C_PIPE_MID + (255,), outline=C_PIPE_OUT + (255,), width=3)
        d.rectangle([px + 10, 360, px + 24, 568], fill=C_PIPE_LIGHT + (255,))
        d.rectangle([px, 336, px + 68, 364], fill=C_PIPE_MID + (255,), outline=C_PIPE_OUT + (255,), width=3)
        d.rectangle([px + 6, 339, px + 20, 361], fill=C_PIPE_LIGHT + (255,))

    # Vibrant arcade marquee card at top
    d.rounded_rectangle([140, 20, W - 140, 258], radius=26,
                        fill=(24, 46, 98, 225), outline=(255, 214, 54, 255), width=6)
    # Mascot bird enlarged
    bird = draw_bird((76, 54)).resize((136, 96), Image.Resampling.LANCZOS)
    im.alpha_composite(bird, (186, 86))
    bird_flip = bird.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im.alpha_composite(bird_flip, (W - 186 - 136, 86))

    f_title = load_font("Bangers-Regular.ttf", 136)
    draw_comic_text(im, "FLAPPERZ!", W // 2, 118, f_title, (255, 232, 74),
                    outline=C_NAVY, stroke=9, shadow=(8, 8))
    f_sub = load_font("ArchivoBlack-Regular.ttf", 24)
    draw_comic_text(im, "ANY PAD  •  ANY KEY  •  OR TAP SCREEN", W // 2, 212, f_sub, (255, 255, 255),
                    outline=(24, 96, 168), stroke=4, shadow=(3, 3))

    gc_mark.stamp(im, W - 292, 34, 128, (255, 248, 232, 245))

    f_hint = load_font("BarlowSemiCondensed-SemiBold.ttf", 23)
    draw_comic_text(im, "DODGE THE PIPES  •  COLLECT MEDALS  •  BEAT YOUR HIGH SCORE!",
                    W // 2, 594, f_hint, (255, 252, 224), outline=(44, 34, 14), stroke=3, shadow=(2, 2))
    return im


def draw_play_bg():
    """Playfield: NO top banner! Just compact LED score bar + full sky & ground."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_sky_world(im, ground_y=566)
    d = ImageDraw.Draw(im)

    # Compact dark-navy & gold LED scoreboard bar along the very top (y=6..90)
    d.rounded_rectangle([32, 6, 1148, 92], radius=14,
                        fill=(26, 38, 78, 240), outline=(255, 214, 54, 255), width=4)

    f_lbl = load_font("ArchivoBlack-Regular.ttf", 18)
    for wx, ww, title in ((84, 236, "SCORE"), (470, 224, "SPEED LVL"), (842, 236, "BEST")):
        d.rounded_rectangle([wx, 12, wx + ww, 86], radius=10,
                            fill=C_BEZEL_DARK + (255,), outline=C_BEZEL_RIM + (255,), width=3)
        bb = d.textbbox((0, 0), title, font=f_lbl)
        d.text((wx + (ww - (bb[2] - bb[0])) // 2 - bb[0], 14), title, font=f_lbl, fill=(255, 224, 108, 255))

    return im


def draw_subscreen_bg(title_text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_sky_world(im, ground_y=566)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([64, 14, W - 64, 112], radius=20,
                        fill=(24, 46, 98, 235), outline=(255, 214, 54, 255), width=5)
    f_hdr = load_font("Bangers-Regular.ttf", 72)
    draw_comic_text(im, title_text, W // 2, 62, f_hdr, (255, 238, 108),
                    outline=C_NAVY, stroke=6, shadow=(4, 4))
    gc_mark.stamp(im, W - 216, 32, 122, (255, 248, 232, 245))

    d.rounded_rectangle([92, 130, W - 92, 512], radius=20,
                        fill=(22, 20, 32, 240), outline=(255, 214, 54, 255), width=4)
    return im


def draw_scores_bg():
    im = draw_subscreen_bg("HIGH SCORES")
    d = ImageDraw.Draw(im)
    f_rank = load_font("ArchivoBlack-Regular.ttf", 34)
    f_pts  = load_font("BarlowSemiCondensed-SemiBold.ttf", 24)
    rank_cols = [(255, 218, 52), (220, 228, 238), (232, 144, 68), (240, 198, 120), (220, 178, 110)]
    labels = ["1ST PLACE", "2ND PLACE", "3RD PLACE", "4TH PLACE", "5TH PLACE"]
    for r in range(5):
        ry = 148 + r * 68
        d.rounded_rectangle([140, ry, W - 140, ry + 58], radius=12,
                            fill=(36, 30, 48, 255), outline=(92, 74, 110, 255), width=2)
        d.text((178, ry + 10), f"#{r + 1}   {labels[r]}", font=f_rank, fill=rank_cols[r] + (255,))
        d.text((W - 270, ry + 16), "PIPES", font=f_pts, fill=(195, 215, 235, 255))
    return im


def draw_options_bg():
    im = draw_subscreen_bg("OPTIONS")
    d = ImageDraw.Draw(im)
    f_sec = load_font("ArchivoBlack-Regular.ttf", 26)
    f_tip = load_font("BarlowSemiCondensed-SemiBold.ttf", 24)
    d.text((140, 160), "DIFFICULTY", font=f_sec, fill=(255, 224, 90, 255))
    d.text((140, 300), "AUDIO MODE", font=f_sec, fill=(255, 224, 90, 255))
    d.line([(680, 156), (680, 486)], fill=(110, 96, 130, 200), width=3)
    d.text((730, 160), "SFX VOLUME", font=f_sec, fill=(255, 224, 90, 255))
    d.text((730, 310), "CONTROLS", font=f_sec, fill=(255, 224, 90, 255))
    d.text((730, 356), "• ANY MPC PAD flaps", font=f_tip, fill=(230, 240, 255, 255))
    d.text((730, 392), "• ANY KEYBOARD KEY flaps", font=f_tip, fill=(230, 240, 255, 255))
    d.text((730, 428), "• TAP ANYWHERE ON SCREEN flaps", font=f_tip, fill=(230, 240, 255, 255))
    return im


def draw_gameover_bg():
    im = draw_subscreen_bg("GAME OVER!")
    d = ImageDraw.Draw(im)
    f_lbl = load_font("ArchivoBlack-Regular.ttf", 26)
    d.rounded_rectangle([150, 158, 510, 336], radius=16, fill=(18, 10, 16, 255), outline=(255, 198, 52, 255), width=3)
    d.rounded_rectangle([545, 158, 865, 336], radius=16, fill=(18, 10, 16, 255), outline=(255, 198, 52, 255), width=3)
    d.rounded_rectangle([900, 158, 1130, 336], radius=16, fill=(18, 10, 16, 255), outline=(255, 198, 52, 255), width=3)
    for cx, txt in ((330, "SCORE"), (705, "MEDAL"), (1015, "BEST")):
        bb = d.textbbox((0, 0), txt, font=f_lbl)
        d.text((cx - (bb[2] - bb[0]) // 2 - bb[0], 174), txt, font=f_lbl, fill=(255, 228, 108, 255))
    return im


def make_browser_images():
    out = os.path.join(PROJ, "browser_images")
    os.makedirs(out, exist_ok=True)
    # Sounds mode tile 270x110
    tile = Image.new("RGBA", (270, 110), (0, 0, 0, 255))
    d = ImageDraw.Draw(tile)
    for y in range(110):
        t = y / 109.0
        r = int(C_SKY_TOP[0] + (C_SKY_BOT[0] - C_SKY_TOP[0]) * t)
        g = int(C_SKY_TOP[1] + (C_SKY_BOT[1] - C_SKY_TOP[1]) * t)
        b = int(C_SKY_TOP[2] + (C_SKY_BOT[2] - C_SKY_TOP[2]) * t)
        d.line([(0, y), (270, y)], fill=(r, g, b, 255))
    d.rectangle([0, 90, 270, 110], fill=C_GRASS_TOP + (255,))
    d.rounded_rectangle([3, 3, 266, 106], radius=12, outline=(255, 214, 54, 255), width=4)
    bird = draw_bird((76, 54)).resize((54, 38), Image.Resampling.LANCZOS)
    tile.alpha_composite(bird, (12, 10))
    f = load_font("Bangers-Regular.ttf", 52)
    draw_comic_text(tile, "FLAPPERZ!", 146, 56, f, (255, 236, 80), outline=C_NAVY, stroke=5, shadow=(3, 3))
    tile.convert("RGB").save(os.path.join(out, "soundsmode.png"))

    # Track Edit icon 64x64 (circular sky-blue/gold badge with white right arrow)
    icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    di = ImageDraw.Draw(icon)
    di.ellipse([2, 2, 61, 61], fill=(255, 214, 54, 255), outline=C_NAVY + (255,), width=3)
    di.ellipse([7, 7, 56, 56], fill=C_SKY_TOP + (255,))
    di.polygon([(24, 18), (47, 32), (24, 46)], fill=(255, 255, 255, 255))
    icon.save(os.path.join(out, "trackedit.png"))


# ---------------------------------------------------------------------------
# TUI.json helpers
# ---------------------------------------------------------------------------

def entry_image_regular(name, img, x, y, w, h, cond=None):
    b = {"version": 2 if cond else 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Show",
         "whenVisible": "Always", "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}
    if cond: b["additionalInvalidatingHandles"] = [cond] if isinstance(cond, str) else list(cond)
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": "Image",
            "data": {"version": 2, "imageType": "Regular", "colour": "0", "image": img}},
            "handle remapping": {"version": 1, "map": []}, "bounds": b}


def entry_image_filmstrip(name, img, nframes, param_idx, x, y, w, h, cond=None):
    b = {"version": 2 if cond else 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Hide",
         "whenVisible": "Always", "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}
    if cond: b["additionalInvalidatingHandles"] = [cond] if isinstance(cond, str) else list(cond)
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": "Image",
            "data": {"version": 2, "imageType": "FilmStrip", "colour": "0", "image": img,
                     "numFrames": nframes, "handleName": f"Parameter {param_idx}"}},
            "handle remapping": {"version": 1, "map": []}, "bounds": b}


def entry_sprite(name, thumb_img, param_idx, x, y, w, h, cond=None, direction="Vertical"):
    b = {"version": 2 if cond else 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Hide",
         "whenVisible": "Always", "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}
    if cond: b["additionalInvalidatingHandles"] = [cond] if isinstance(cond, str) else list(cond)
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": "Slider",
            "data": {"version": 3, "sliderType": "TrackAndThumb", "direction": direction,
                     "thumbImage": thumb_img, "thumbTrackVisible": False, "revealedImage": "",
                     "handleName": f"Parameter {param_idx}"}},
            "handle remapping": {"version": 1, "map": []}, "bounds": b}


def entry_button(name, on_img, off_img, button_id, group_n, param_idx, x, y, w, h, cond=None):
    b = {"version": 2 if cond else 1, "acceptsHWFocus": "Yes", "showWhenDataModelInvalid": "Hide",
         "whenVisible": "Always", "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}
    if cond: b["additionalInvalidatingHandles"] = [cond] if isinstance(cond, str) else list(cond)
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": "Button",
            "data": {"version": 2, "onImage": on_img, "offImage": off_img, "buttonId": button_id,
                     "numButtonsInGroup": group_n, "handleName": f"Parameter {param_idx}",
                     "gestureBehaviour": "Instant"}},
            "handle remapping": {"version": 1, "map": []}, "bounds": b}


def entry_knob(name, img, nframes, param_idx, x, y, w, h, cond=None):
    b = {"version": 2 if cond else 1, "acceptsHWFocus": "Yes", "showWhenDataModelInvalid": "Hide",
         "whenVisible": "Always", "boundsType": "Absolute", "bounds": f"{x} {y} {w} {h}"}
    if cond: b["additionalInvalidatingHandles"] = [cond] if isinstance(cond, str) else list(cond)
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": "Knob",
            "data": {"version": 3, "knobType": "FilmStrip", "filmStrip": img, "numFrames": nframes,
                     "invert": False, "dragOrientation": "Vertical", "handleName": f"Parameter {param_idx}"}},
            "handle remapping": {"version": 1, "map": []}, "bounds": b}


def check_touch_overlaps(entries):
    by_cond = {}
    for e in entries:
        t = e["componentData"]["type"]
        n = e["componentData"]["name"]
        if t not in ("Button", "Knob", "Slider") or n.startswith(("bird_sprite", "pipe_")):
            continue
        b = e["bounds"]
        cond = tuple(b.get("additionalInvalidatingHandles", []))
        x, y, w, h = [int(float(v)) for v in b["bounds"].split()]
        by_cond.setdefault(cond, []).append((n, x, y, x + w, y + h))
    for cond, rects in by_cond.items():
        for i in range(len(rects)):
            n1, x1, y1, r1, b1 = rects[i]
            for j in range(i + 1, len(rects)):
                n2, x2, y2, r2, b2 = rects[j]
                if x1 < r2 and x2 < r1 and y1 < b2 and y2 < b1:
                    raise RuntimeError(f"Touch overlap on {cond}: {n1} and {n2}")


def solid(im):
    """A background without an alpha channel, over the tab's own colour: it is copied to the screen, not blended."""
    back = Image.new("RGBA", im.size, (0x38, 0xb2, 0xe0, 255))
    back.alpha_composite(im)
    return back.convert("RGB")


def cond_met(cond, param_vals):
    """IndexedEnabling/<step>/<steps>/Parameter N, with param_vals holding whole steps."""
    _, step, _, handle = cond.split("/")
    return int(param_vals.get(int(handle.split()[-1]), 0)) == int(step)


def render_preview_screen(skins_dir, entries, param_vals, screen_idx):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for e in entries:
        conds = e["bounds"].get("additionalInvalidatingHandles", [])
        if not all(cond_met(c, param_vals) for c in conds):
            continue
        x, y, w, h = [int(float(v)) for v in e["bounds"]["bounds"].split()]
        cd = e["componentData"]
        t, data = cd["type"], cd["data"]
        if t == "Image":
            img = Image.open(os.path.join(skins_dir, data["image"])).convert("RGBA")
            if data["imageType"] == "Regular":
                canvas.alpha_composite(img, (x, y))
            else:
                nf = data["numFrames"]
                pidx = int(data["handleName"].split()[-1])
                fidx = max(0, min(nf - 1, int(param_vals.get(pidx, 0))))
                fh = img.height // nf
                fr = img.crop((0, fidx * fh, img.width, (fidx + 1) * fh))
                if fr.size != (w, h):
                    fr = fr.resize((w, h), Image.Resampling.LANCZOS)
                canvas.alpha_composite(fr, (x, y))
        elif t == "Slider" and data.get("sliderType") == "TrackAndThumb":
            img = Image.open(os.path.join(skins_dir, data["thumbImage"])).convert("RGBA")
            pidx = int(data["handleName"].split()[-1])
            val = float(param_vals.get(pidx, 0.55))
            if data["direction"] == "Vertical":
                tx, ty = int(x + (w - img.width) / 2), int(y + (h - img.height) * (1.0 - val))
            else:
                tx, ty = int(x + (w - img.width) * val), int(y + (h - img.height) / 2)
            layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))    # a pipe may hang over the edge
            layer.paste(img, (tx, ty))
            canvas.alpha_composite(layer)
        elif t == "Button":
            pidx = int(data["handleName"].split()[-1])
            val = int(param_vals.get(pidx, 0))
            lit = (val == data["buttonId"])
            img = Image.open(os.path.join(skins_dir, data["onImage"] if lit else data["offImage"])).convert("RGBA")
            canvas.alpha_composite(img.crop((0, 0, min(w, img.width), min(h, img.height))), (x, y))
        elif t == "Knob":
            img = Image.open(os.path.join(skins_dir, data["filmStrip"])).convert("RGBA")
            nf = data["numFrames"]
            pidx = int(data["handleName"].split()[-1])
            frac = float(param_vals.get(pidx, 0.8))
            fidx = max(0, min(nf - 1, int(round(frac * (nf - 1)))))
            fh = img.height // nf
            fr = img.crop((0, fidx * fh, img.width, (fidx + 1) * fh))
            canvas.alpha_composite(fr, (x, y))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params_json")
    ap.add_argument("out_dir")
    ap.add_argument("--preview", default="")
    args = ap.parse_args()

    with open(args.params_json, "r", encoding="utf-8") as f:
        pdata = json.load(f)
    params = {p["name"]: p["index"] for p in pdata["params"]}

    P_VOL    = params["Volume"]
    P_SCREEN = params["Screen"]
    P_DIFF   = params["Difficulty"]
    P_AUDIO  = params["Audio Mode"]
    P_RESET  = params["Reset Scores"]
    P_FLAP   = params["Flap Tap"]
    P_BIRDY  = params["Bird Y"]
    P_READY  = params["Ready"]
    P_COL0   = params["Col 1"]
    P_SC2    = params["Score 100s"]
    P_SC1    = params["Score 10s"]
    P_SC0    = params["Score 1s"]
    P_BS2    = params["Best 100s"]
    P_BS1    = params["Best 10s"]
    P_BS0    = params["Best 1s"]
    P_LVL    = params["Level"]
    P_NEWB   = params["New Best"]
    P_MEDAL  = params["Medal"]
    P_HI1D2  = params["R1 100s"]
    P_LANEX  = params["Lane 1 X"]

    os.makedirs(args.out_dir, exist_ok=True)
    make_browser_images()

    # Shared sprites & filmstrips
    draw_bird((76, 54)).save(os.path.join(args.out_dir, "bird.png"))
    for i, im in enumerate(make_pipes()):
        im.save(os.path.join(args.out_dir, f"pipe_{i + 1}.png"))
    make_led_digit_filmstrip(34, 54).save(os.path.join(args.out_dir, "led_digit.png"))
    make_led_digit_filmstrip(48, 76).save(os.path.join(args.out_dir, "led_digit_lg.png"))
    make_level_filmstrip(64, 54).save(os.path.join(args.out_dir, "level_led.png"))
    make_ready(680, 68).save(os.path.join(args.out_dir, "ready_banner.png"))
    make_medal_filmstrip(260, 90).save(os.path.join(args.out_dir, "medal.png"))
    make_new_best_filmstrip(460, 66).save(os.path.join(args.out_dir, "new_best.png"))
    make_vol_knob_strip(84, 65).save(os.path.join(args.out_dir, "vol_knob.png"))
    # Tap catcher. The button takes taps in its whole bounds whatever its picture's size, and the picture is drawn over
    # everything that moves in every frame: a full-size clear one costs as much as the background. So it is tiny.
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(os.path.join(args.out_dir, "hit_area.png"))

    # Screen backgrounds
    solid(draw_menu_bg()).save(os.path.join(args.out_dir, "bg_menu.png"))
    solid(draw_play_bg()).save(os.path.join(args.out_dir, "bg_play.png"))
    solid(draw_scores_bg()).save(os.path.join(args.out_dir, "bg_scores.png"))
    solid(draw_options_bg()).save(os.path.join(args.out_dir, "bg_options.png"))
    solid(draw_gameover_bg()).save(os.path.join(args.out_dir, "bg_gameover.png"))

    def save_btn(stem, w, h, label, c_top, c_bot, font_size=34):
        make_arcade_button(w, h, label, c_top, c_bot, lit=False, font_size=font_size).save(
            os.path.join(args.out_dir, f"{stem}_off.png"))
        make_arcade_button(w, h, label, (min(255, c_top[0] + 35), min(255, c_top[1] + 35), min(255, c_top[2] + 35)),
                           c_top, lit=True, font_size=font_size).save(
            os.path.join(args.out_dir, f"{stem}_on.png"))
        return f"{stem}_on.png", f"{stem}_off.png"

    b_play   = save_btn("btn_play",    460, 106, "PLAY GAME",   (56, 202, 62),  (28, 134, 34), 44)
    b_scores = save_btn("btn_scores",  350,  86, "HIGH SCORES", (244, 146, 26), (176, 86, 12), 32)
    b_opts   = save_btn("btn_options", 350,  86, "OPTIONS",     (38, 142, 228), (22, 86, 164), 32)
    b_menu_s = save_btn("btn_menu_sm",  88,  68, "MENU",        (220, 48, 38),  (142, 22, 18), 18)
    b_back   = save_btn("btn_back",    300,  76, "MAIN MENU",   (220, 62, 34),  (148, 32, 18), 30)
    b_play2  = save_btn("btn_play2",   300,  76, "PLAY AGAIN",  (56, 202, 62),  (28, 134, 34), 30)
    b_playnw = save_btn("btn_playnow", 300,  76, "PLAY NOW",    (56, 202, 62),  (28, 134, 34), 30)
    b_reset  = save_btn("btn_reset",   220,  76, "RESET",       (120, 52, 56),  (74, 28, 32),  28)

    def save_opt_btn(stem, w, h, label):
        make_arcade_button(w, h, label, (76, 66, 84), (44, 36, 52),
                           text_col=(215, 210, 225), lit=False, font_size=22).save(
            os.path.join(args.out_dir, f"{stem}_off.png"))
        make_arcade_button(w, h, label, (244, 152, 26), (186, 88, 12),
                           text_col=(255, 255, 255), lit=True, font_size=22).save(
            os.path.join(args.out_dir, f"{stem}_on.png"))
        return f"{stem}_on.png", f"{stem}_off.png"

    opt_diff  = [save_opt_btn(f"opt_diff_{i}",  158, 66, lbl) for i, lbl in enumerate(("EASY", "NORMAL", "TURBO"))]
    opt_audio = [save_opt_btn(f"opt_audio_{i}", 158, 66, lbl) for i, lbl in enumerate(("FULL", "SFX", "MUTE"))]

    entries = []
    c_menu = f"IndexedEnabling/0/5/Parameter {P_SCREEN}"
    c_play = f"IndexedEnabling/1/5/Parameter {P_SCREEN}"
    c_scor = f"IndexedEnabling/2/5/Parameter {P_SCREEN}"
    c_opts = f"IndexedEnabling/3/5/Parameter {P_SCREEN}"
    c_over = f"IndexedEnabling/4/5/Parameter {P_SCREEN}"

    # --- SCREEN 0: MAIN MENU ---
    entries.append(entry_image_regular("bg_menu", "bg_menu.png", 0, 0, W, H, c_menu))
    entries.append(entry_button("menu_play",   b_play[0],   b_play[1],   1, 5, P_SCREEN, 410, 294, 460, 106, c_menu))
    entries.append(entry_button("menu_scores", b_scores[0], b_scores[1], 2, 5, P_SCREEN, 250, 434, 350,  86, c_menu))
    entries.append(entry_button("menu_opts",   b_opts[0],   b_opts[1],   3, 5, P_SCREEN, 680, 434, 350,  86, c_menu))

    # --- SCREEN 1: PLAYFIELD (NO TOP BANNER!) ---
    entries.append(entry_image_regular("bg_play", "bg_play.png", 0, 0, W, H, c_play))
    # Top compact LED bar
    for i, pidx in enumerate((P_SC2, P_SC1, P_SC0)):
        entries.append(entry_image_filmstrip(f"play_sc_{i}", "led_digit.png", 11, pidx, 144 + i * 40, 32, 34, 54, c_play))
    entries.append(entry_image_filmstrip("play_lvl", "level_led.png", 9, P_LVL, 550, 32, 64, 54, c_play))
    for i, pidx in enumerate((P_BS2, P_BS1, P_BS0)):
        entries.append(entry_image_filmstrip(f"play_bs_{i}", "led_digit.png", 11, pidx, 902 + i * 40, 32, 34, 54, c_play))
    entries.append(entry_button("play_menu", b_menu_s[0], b_menu_s[1], 0, 5, P_SCREEN, 1168, 14, 88, 68, c_play))

    # Pipes: 12 lanes, each with one slider per gap height, of which at most one is shown. The slider's box is all the
    # MPC redraws when the pipe moves (180 x 470).
    for lane in range(LANES):
        for gap in range(1, 6):
            entries.append(entry_sprite(f"pipe_{lane}_{gap}", f"pipe_{gap}.png", P_LANEX + lane,
                                        -PIPE_W + lane * LANE_PX, FIELD_Y, LANE_PX + PIPE_W, FIELD_H,
                                        [c_play, f"IndexedEnabling/{gap}/6/Parameter {P_COL0 + lane}"], "Horizontal"))

    # Smooth flying bird (x = 272..348, y = 96..566)
    entries.append(entry_sprite("bird_sprite", "bird.png", P_BIRDY, 272, FIELD_Y, 76, FIELD_H, c_play))

    # GET READY prompt (hidden once flying)
    entries.append(entry_image_regular("ready_msg", "ready_banner.png", 300, 128, 680, 68,
                                       [c_play, f"IndexedEnabling/1/2/Parameter {P_READY}"]))

    # Full-playfield invisible TAP-TO-FLAP button on top of sky/pipes/bird!
    entries.append(entry_button("flap_tap_zone", "hit_area.png", "hit_area.png", 1, 1, P_FLAP,
                                0, 96, 1280, 532, c_play))

    # --- SCREEN 2: HIGH SCORES ---
    entries.append(entry_image_regular("bg_scores", "bg_scores.png", 0, 0, W, H, c_scor))
    for r in range(5):
        ry = 150 + r * 68
        base = P_HI1D2 + r * 3
        for d_i in range(3):
            entries.append(entry_image_filmstrip(f"hi_{r}_{d_i}", "led_digit.png", 11, base + d_i,
                                                 868 + d_i * 40, ry, 34, 54, c_scor))
    entries.append(entry_button("scores_back",  b_back[0],   b_back[1],   0, 5, P_SCREEN, 190, 534, 300, 76, c_scor))
    entries.append(entry_button("scores_play",  b_playnw[0], b_playnw[1], 1, 5, P_SCREEN, 530, 534, 300, 76, c_scor))
    entries.append(entry_button("scores_reset", b_reset[0],  b_reset[1],  1, 1, P_RESET,  870, 534, 220, 76, c_scor))

    # --- SCREEN 3: OPTIONS ---
    entries.append(entry_image_regular("bg_options", "bg_options.png", 0, 0, W, H, c_opts))
    for i, (on_i, off_i) in enumerate(opt_diff):
        entries.append(entry_button(f"opt_diff_{i}", on_i, off_i, i, 3, P_DIFF, 140 + i * 170, 202, 158, 66, c_opts))
    for i, (on_i, off_i) in enumerate(opt_audio):
        entries.append(entry_button(f"opt_audio_{i}", on_i, off_i, i, 3, P_AUDIO, 140 + i * 170, 342, 158, 66, c_opts))
    entries.append(entry_knob("opt_vol", "vol_knob.png", 65, P_VOL, 730, 202, 84, 84, c_opts))
    entries.append(entry_button("opts_back", b_back[0],   b_back[1],   0, 5, P_SCREEN, 310, 534, 300, 76, c_opts))
    entries.append(entry_button("opts_play", b_playnw[0], b_playnw[1], 1, 5, P_SCREEN, 670, 534, 300, 76, c_opts))

    # --- SCREEN 4: GAME OVER ---
    entries.append(entry_image_regular("bg_gameover", "bg_gameover.png", 0, 0, W, H, c_over))
    for i, pidx in enumerate((P_SC2, P_SC1, P_SC0)):
        entries.append(entry_image_filmstrip(f"over_sc_{i}", "led_digit_lg.png", 11, pidx, 246 + i * 56, 226, 48, 76, c_over))
    entries.append(entry_image_filmstrip("over_medal", "medal.png", 5, P_MEDAL, 575, 220, 260, 90, c_over))
    for i, pidx in enumerate((P_BS2, P_BS1, P_BS0)):
        entries.append(entry_image_filmstrip(f"over_bs_{i}", "led_digit_lg.png", 11, pidx, 932 + i * 56, 226, 48, 76, c_over))
    entries.append(entry_image_filmstrip("over_newbest", "new_best.png", 2, P_NEWB, 410, 386, 460, 66, c_over))
    entries.append(entry_button("over_play", b_play2[0], b_play2[1], 1, 5, P_SCREEN, 310, 534, 300, 76, c_over))
    entries.append(entry_button("over_back", b_back[0],  b_back[1],  0, 5, P_SCREEN, 670, 534, 300, 76, c_over))

    check_touch_overlaps(entries)

    replacements = [
        {"key": f"Parameter {P_SCREEN}", "value": ["Menu", "Play", "Scores", "Options", "GameOver"]},
        {"key": f"Parameter {P_DIFF}",   "value": ["Easy", "Normal", "Turbo"]},
        {"key": f"Parameter {P_AUDIO}",  "value": ["Full", "SFX Only", "Mute"]},
        {"key": f"Parameter {P_RESET}",  "value": ["Off", "On"]},
        {"key": f"Parameter {P_FLAP}",   "value": ["Off", "On"]},
        {"key": f"Parameter {P_READY}",  "value": ["Off", "On"]},
        {"key": f"Parameter {P_NEWB}",   "value": ["Off", "On"]},
    ]

    tui = {
        "pageData": {
            "version": 1,
            "componentDefinitions": {"version": 2, "importFiles": [], "localComponentDefinitions": []},
            "replacementStrings": replacements,
            "info": {"version": 1, "type": "CompleteDescription"},
            "tabs": [{
                "version": 1,
                "tabName": "FLAPPERZ",
                "fnKeyIndex": 0,
                "fnKeySubIndex": 0,
                "componentDefinition": {
                    "version": 2,
                    "actions": [],
                    "backgroundData": {
                        "version": 1,
                        "focussed":   {"version": 1, "colour": "ff38b2e0", "image": ""},
                        "unfocussed": {"version": 1, "colour": "ff38b2e0", "image": ""},
                    },
                    "ignoreMousePresses": False,
                    "disableCoarseDataWheel": False,
                    "componentsData": entries,
                },
                "qlinkBoundsData": [],
            }],
        }
    }
    with open(os.path.join(args.out_dir, "TUI.json"), "w", encoding="utf-8") as f:
        json.dump(tui, f, indent=2)

    qlinks = {
        "version": 4,
        "info": {"version": 1, "type": "CompleteDescription"},
        "Screen Mode Q-Links": {
            "version": 4,
            "map": [{
                "Tab": 1, "SubTab": 1, "Bank Direction": "Column",
                "Q-Links": {f"Q-Link {i}": (P_VOL if i == 13 else -1) for i in range(1, 17)},
            }],
        },
        "Program Mode Q-Links": {
            f"Q-Link {i}": (P_VOL if i == 1 else (P_DIFF if i == 2 else (P_AUDIO if i == 3 else -1)))
            for i in range(1, 17)
        },
    }
    with open(os.path.join(args.out_dir, "Q-Links.json"), "w", encoding="utf-8") as f:
        json.dump(qlinks, f, indent=2)

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        render_preview_screen(args.out_dir, entries, {P_SCREEN: 0}, 0).save(os.path.join(args.preview, "01_menu.png"))
        play_vals = {
            P_SCREEN: 1, P_BIRDY: 0.62, P_READY: 0, P_LVL: 3,
            P_SC2: 10, P_SC1: 1, P_SC0: 4,
            P_BS2: 10, P_BS1: 4, P_BS0: 2,
            P_COL0 + 1: 4, P_LANEX + 1: 0.35, P_COL0 + 4: 2, P_LANEX + 4: 0.85, P_COL0 + 8: 3, P_LANEX + 8: 0.35,
            P_COL0 + 11: 5, P_LANEX + 11: 0.05,
        }
        render_preview_screen(args.out_dir, entries, play_vals, 1).save(os.path.join(args.preview, "02_play.png"))
        sc_vals = {
            P_SCREEN: 2,
            P_HI1D2 + 0: 10, P_HI1D2 + 1: 4, P_HI1D2 + 2: 2,
            P_HI1D2 + 3: 10, P_HI1D2 + 4: 3, P_HI1D2 + 5: 1,
            P_HI1D2 + 6: 10, P_HI1D2 + 7: 1, P_HI1D2 + 8: 9,
            P_HI1D2 + 9: 10, P_HI1D2 + 10: 1, P_HI1D2 + 11: 2,
            P_HI1D2 + 12: 10, P_HI1D2 + 13: 10, P_HI1D2 + 14: 7,
        }
        render_preview_screen(args.out_dir, entries, sc_vals, 2).save(os.path.join(args.preview, "03_scores.png"))
        opt_vals = {P_SCREEN: 3, P_DIFF: 1, P_AUDIO: 0, P_VOL: 0.8}
        render_preview_screen(args.out_dir, entries, opt_vals, 3).save(os.path.join(args.preview, "04_options.png"))
        over_vals = {
            P_SCREEN: 4, P_NEWB: 1, P_MEDAL: 3,
            P_SC2: 10, P_SC1: 3, P_SC0: 6,
            P_BS2: 10, P_BS1: 3, P_BS0: 6,
        }
        render_preview_screen(args.out_dir, entries, over_vals, 4).save(os.path.join(args.preview, "05_gameover.png"))

    print(f"Flapperz skin written to {args.out_dir} ({len(entries)} components across 5 screens).")


if __name__ == "__main__":
    main()
