"""
SoulSeer TikTok launch announcement video generator.
Produces a 1080x1920 (9:16) MP4 at ~15 seconds.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import subprocess
import tempfile

# ── dimensions ──────────────────────────────────────────────────────────────
W, H = 1080, 1920
FPS = 30
DURATION = 18          # seconds
TOTAL_FRAMES = FPS * DURATION

# ── palette ──────────────────────────────────────────────────────────────────
BG_TOP    = (10,  4,  30)
BG_MID    = (25,  8,  55)
BG_BOT    = (15,  4,  40)
GOLD      = (212, 175, 55)
PINK      = (255, 100, 170)
PINK_LIGHT= (255, 160, 210)
WHITE     = (255, 255, 255)
PURPLE    = (150, 80, 220)


# ── font helpers ─────────────────────────────────────────────────────────────
def get_font(size, bold=False):
    candidates = [
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
        f"/usr/share/fonts/truetype/liberation/LiberationSans{'-Bold' if bold else '-Regular'}.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def text_shadow(draw, text, pos, font, fill, shadow=(0, 0, 0), offset=3, alpha_factor=0.6):
    sx, sy = pos[0] + offset, pos[1] + offset
    draw.text((sx, sy), text, font=font, fill=(*shadow, int(255 * alpha_factor)), anchor="mm")
    draw.text(pos, text, font=font, fill=fill, anchor="mm")


# ── background ───────────────────────────────────────────────────────────────
def make_bg(t):
    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)
    # gradient
    for y in range(H):
        ratio = y / H
        if ratio < 0.5:
            r = int(BG_TOP[0] + (BG_MID[0] - BG_TOP[0]) * ratio * 2)
            g = int(BG_TOP[1] + (BG_MID[1] - BG_TOP[1]) * ratio * 2)
            b = int(BG_TOP[2] + (BG_MID[2] - BG_TOP[2]) * ratio * 2)
        else:
            r = int(BG_MID[0] + (BG_BOT[0] - BG_MID[0]) * (ratio - 0.5) * 2)
            g = int(BG_MID[1] + (BG_BOT[1] - BG_MID[1]) * (ratio - 0.5) * 2)
            b = int(BG_MID[2] + (BG_BOT[2] - BG_MID[2]) * (ratio - 0.5) * 2)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))
    return img


# ── stars ────────────────────────────────────────────────────────────────────
rng = np.random.default_rng(42)
STARS = [(int(rng.integers(0, W)), int(rng.integers(0, H)),
          float(rng.random() * 1.5 + 0.3),
          float(rng.random() * math.pi * 2)) for _ in range(180)]


def draw_stars(draw, t):
    for sx, sy, size, phase in STARS:
        brightness = 0.5 + 0.5 * math.sin(t * 2 + phase)
        alpha = int(brightness * 200)
        r = int(255)
        g = int(200 + 55 * brightness)
        b = int(150 + 105 * brightness)
        r2 = int(size)
        if r2 < 1:
            r2 = 1
        draw.ellipse([(sx - r2, sy - r2), (sx + r2, sy + r2)],
                     fill=(r, g, b, alpha))


# ── glowing orb ──────────────────────────────────────────────────────────────
def draw_orb(img, cx, cy, radius, color, t):
    orb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(orb)
    pulse = 0.85 + 0.15 * math.sin(t * 3)
    r = int(radius * pulse)
    for layer in range(6, 0, -1):
        lr = r * layer // 3
        alpha = int(40 * (1 - layer / 7))
        d.ellipse([(cx - lr, cy - lr), (cx + lr, cy + lr)],
                  fill=(*color, alpha))
    d.ellipse([(cx - r, cy - r), (cx + r, cy + r)],
              fill=(*color, 80))
    d.ellipse([(cx - r // 2, cy - r // 2), (cx + r // 2, cy + r // 2)],
              fill=(*color, 140))
    img = Image.alpha_composite(img, orb)
    return img


# ── sparkle particles ─────────────────────────────────────────────────────────
PARTICLES = [(float(rng.random()), float(rng.random()), float(rng.random()))
             for _ in range(40)]


def draw_particles(draw, t):
    for px, py, speed in PARTICLES:
        age = (t * speed * 0.4 + py) % 1.0
        x = int(W * px)
        y = int(H * (1 - age))
        alpha = int(255 * math.sin(age * math.pi))
        size = int(2 + 3 * math.sin(age * math.pi))
        draw.ellipse([(x - size, y - size), (x + size, y + size)],
                     fill=(*PINK_LIGHT, alpha))


# ── geometric constellation lines ─────────────────────────────────────────────
CONST_PTS = [
    (540, 200), (380, 350), (700, 350),
    (300, 550), (540, 480), (780, 550),
    (420, 700), (660, 700),
]
CONST_EDGES = [(0,1),(0,2),(1,3),(1,4),(2,4),(2,5),(3,6),(4,6),(4,7),(5,7)]


def draw_constellation(draw, t, alpha_base=60):
    pulse = 0.5 + 0.5 * math.sin(t * 1.5)
    line_alpha = int(alpha_base * pulse)
    for a, b in CONST_EDGES:
        x1, y1 = CONST_PTS[a]
        x2, y2 = CONST_PTS[b]
        draw.line([(x1, y1), (x2, y2)], fill=(*GOLD, line_alpha), width=1)
    for pt in CONST_PTS:
        r = 4
        draw.ellipse([(pt[0]-r, pt[1]-r), (pt[0]+r, pt[1]+r)],
                     fill=(*GOLD, int(180 * pulse)))


# ── easing ────────────────────────────────────────────────────────────────────
def ease_in_out(x):
    return x * x * (3 - 2 * x)


def fade(start, end, t):
    if t <= start:
        return 0.0
    if t >= end:
        return 1.0
    return ease_in_out((t - start) / (end - start))


def fade_out(start, end, t):
    return 1.0 - fade(start, end, t)


# ── slide-in text helper ──────────────────────────────────────────────────────
def slide_text(draw, text, cx, target_y, font, fill, t, appear_t, slide_range=80):
    a = fade(appear_t, appear_t + 0.6, t)
    y = target_y + int(slide_range * (1 - a))
    if a > 0:
        text_shadow(draw, text, (cx, y), font, (*fill, int(255 * a)))


# ── moon crescent ─────────────────────────────────────────────────────────────
def draw_moon(img, t):
    mx, my = 900, 160
    pulse = 0.9 + 0.1 * math.sin(t * 0.8)
    moon_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon_layer)
    r = int(80 * pulse)
    md.ellipse([(mx-r, my-r), (mx+r, my+r)], fill=(*GOLD, 200))
    md.ellipse([(mx+20-r, my-r), (mx+20+r, my+r)], fill=(*BG_MID, 255))
    return Image.alpha_composite(img, moon_layer)


# ── divider line ──────────────────────────────────────────────────────────────
def draw_divider(draw, y, t, appear_t, color=GOLD):
    a = fade(appear_t, appear_t + 0.8, t)
    if a <= 0:
        return
    half = int(380 * a)
    cx = W // 2
    draw.line([(cx - half, y), (cx + half, y)], fill=(*color, int(200 * a)), width=2)
    # small diamonds at ends
    for dx in [-half, half]:
        d = 5
        draw.polygon([(cx+dx, y-d),(cx+dx+d, y),(cx+dx, y+d),(cx+dx-d, y)],
                     fill=(*color, int(220 * a)))


# ── icon shapes ───────────────────────────────────────────────────────────────
def draw_envelope_icon(draw, cx, cy, size, alpha):
    hw, hh = size, size // 2
    pts = [(cx-hw, cy-hh), (cx+hw, cy-hh), (cx+hw, cy+hh), (cx-hw, cy+hh)]
    draw.rectangle([(cx-hw, cy-hh), (cx+hw, cy+hh)],
                   outline=(*GOLD, alpha), width=3)
    draw.line([(cx-hw, cy-hh), (cx, cy), (cx+hw, cy-hh)],
              fill=(*GOLD, alpha), width=3)


def draw_star_burst(draw, cx, cy, r, alpha, t, n=8):
    for i in range(n):
        angle = (2 * math.pi * i / n) + t * 0.5
        x2 = cx + int(r * math.cos(angle))
        y2 = cy + int(r * math.sin(angle))
        draw.line([(cx, cy), (x2, y2)], fill=(*GOLD, alpha), width=2)
    draw.ellipse([(cx-5, cy-5), (cx+5, cy+5)], fill=(*GOLD, alpha))


# ── benefit boxes ─────────────────────────────────────────────────────────────
BENEFITS = [
    ("FREE READING", "Winner drawn on launch day"),
    ("BETA ACCESS", "Opt-in for early tester spot"),
    ("ONGOING FREEBIES", "Always eligible for goodies"),
]


def draw_benefit_cards(draw, t, appear_t):
    card_w, card_h = 300, 130
    gap = 20
    total = len(BENEFITS) * card_w + (len(BENEFITS)-1) * gap
    start_x = (W - total) // 2
    base_y = 1480

    for i, (title, sub) in enumerate(BENEFITS):
        a = fade(appear_t + i * 0.2, appear_t + i * 0.2 + 0.7, t)
        if a <= 0:
            continue
        cx = start_x + i * (card_w + gap) + card_w // 2
        cy = base_y + card_h // 2
        # card bg
        rect = [(cx - card_w//2, cy - card_h//2), (cx + card_w//2, cy + card_h//2)]
        draw.rounded_rectangle(rect, radius=16,
                               fill=(80, 20, 120, int(160 * a)),
                               outline=(*GOLD, int(180 * a)), width=2)
        f_title = get_font(22, bold=True)
        f_sub   = get_font(17)
        draw.text((cx, cy - 22), title, font=f_title, fill=(*PINK, int(255*a)), anchor="mm")
        draw.text((cx, cy + 18), sub,   font=f_sub,   fill=(*WHITE, int(200*a)), anchor="mm")


# ── CTA button ────────────────────────────────────────────────────────────────
def draw_cta(draw, t, appear_t):
    a = fade(appear_t, appear_t + 0.8, t)
    if a <= 0:
        return
    pulse = 1.0 + 0.04 * math.sin(t * 4)
    cx, cy = W // 2, 1680
    bw, bh = int(700 * pulse), int(90 * pulse)
    rect = [(cx - bw//2, cy - bh//2), (cx + bw//2, cy + bh//2)]
    # glow behind button
    for layer in range(4, 0, -1):
        expand = layer * 8
        glow_rect = [(rect[0][0]-expand, rect[0][1]-expand),
                     (rect[1][0]+expand, rect[1][1]+expand)]
        draw.rounded_rectangle(glow_rect, radius=50,
                               fill=(*PINK, int(20 * a)))
    draw.rounded_rectangle(rect, radius=45,
                           fill=(*PINK, int(230 * a)))
    f = get_font(38, bold=True)
    draw.text((cx, cy), "LINK IN BIO — SIGN UP NOW!", font=f,
              fill=(*WHITE, int(255 * a)), anchor="mm")


# ── watermark ─────────────────────────────────────────────────────────────────
def draw_watermark(draw, t):
    a = fade(2.0, 3.0, t)
    f = get_font(28, bold=True)
    draw.text((W//2, H - 55), "SoulSeer  •  soulseer.gamma.site",
              font=f, fill=(*GOLD, int(180 * a)), anchor="mm")


# ── frame renderer ────────────────────────────────────────────────────────────
def render_frame(frame_idx):
    t = frame_idx / FPS

    img = make_bg(t)

    # stars & particles
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    draw_stars(d, t)
    draw_particles(d, t)
    draw_constellation(d, t)
    img = Image.alpha_composite(img, overlay)

    # orbs
    img = draw_orb(img, 540, 750, 320, (180, 60, 220), t)
    img = draw_orb(img, 200, 1400, 120, (255, 80, 160), t)
    img = draw_orb(img, 880, 1350, 100, (100, 60, 220), t)

    # moon
    img = draw_moon(img, t)

    # --- text layers ---
    d = ImageDraw.Draw(img)

    # ── SCENE 1: Brand intro (0–4s) ──────────────────────────────
    a_brand = fade_out(3.5, 4.5, t)

    if a_brand > 0:
        f_eyebrow = get_font(34)
        f_logo    = get_font(120, bold=True)
        f_tagline = get_font(36)

        slide_text(d, "✦  A PSYCHIC READING APP  ✦",
                   W//2, 560, f_eyebrow, GOLD, t, 0.2)

        a_logo = fade(0.6, 1.4, t)
        logo_y = 700 + int(60 * (1 - a_logo))
        if a_logo > 0:
            text_shadow(d, "SoulSeer", (W//2, logo_y), f_logo,
                        (*PINK, int(255 * a_logo * a_brand)))

        draw_divider(d, 790, t, 1.5)
        slide_text(d, "IS ALMOST HERE", W//2, 870, get_font(55, bold=True),
                   WHITE, t, 1.8)
        slide_text(d, "Launching on the web within the next couple of weeks",
                   W//2, 960, get_font(32), PINK_LIGHT, t, 2.2)

        # envelope icon
        a_env = fade(2.8, 3.4, t)
        if a_env > 0:
            draw_envelope_icon(d, W//2, 1100, 55, int(255 * a_env * a_brand))
            draw_star_burst(d, W//2, 1100, 80, int(150 * a_env * a_brand), t)

    # ── SCENE 2: Newsletter pitch (4.5–9s) ───────────────────────
    a_news = fade(4.0, 5.0, t) * fade_out(8.5, 9.5, t)

    if a_news > 0:
        f_big  = get_font(80, bold=True)
        f_med  = get_font(42, bold=True)
        f_body = get_font(34)

        slide_text(d, "SIGN UP &", W//2, 480, f_big, PINK, t, 4.2)
        slide_text(d, "WIN!", W//2, 590, f_big, GOLD, t, 4.5)
        draw_divider(d, 660, t, 4.8)

        slide_text(d, "Every newsletter subscriber is entered",
                   W//2, 730, f_body, WHITE, t, 5.0)
        slide_text(d, "to WIN a FREE READING on launch day",
                   W//2, 790, f_body, WHITE, t, 5.2)

        draw_divider(d, 860, t, 5.5, color=PINK)
        slide_text(d, "From me or ANY reader of your choosing!",
                   W//2, 930, get_font(36, bold=True), PINK_LIGHT, t, 5.8)

        slide_text(d, "★ Link in bio to subscribe ★",
                   W//2, 1040, get_font(40, bold=True), GOLD, t, 6.3)

        # pulsing arrow
        arrow_a = fade(6.8, 7.3, t)
        if arrow_a > 0:
            ay = int(1120 + 10 * math.sin(t * 5))
            d.text((W//2, ay), "▼", font=get_font(60, bold=True),
                   fill=(*PINK, int(255 * arrow_a * a_news)), anchor="mm")

    # ── SCENE 3: Benefits (9.5–13.5s) ─────────────────────────────
    a_ben = fade(9.0, 10.0, t) * fade_out(13.5, 14.5, t)

    if a_ben > 0:
        slide_text(d, "SUBSCRIBERS ALSO GET:", W//2, 420,
                   get_font(52, bold=True), GOLD, t, 9.2)
        draw_divider(d, 490, t, 9.5)

        perks = [
            ("🔔  EARLY BETA ACCESS",
             "Opt in to test the app before anyone else"),
            ("🎁  ONGOING FREEBIES",
             "I love giving goodies — subs always eligible LOL"),
            ("💜  SPECIAL OFFERS",
             "Sub-only deals, discounts & surprises"),
        ]
        for i, (perk_title, perk_sub) in enumerate(perks):
            pt = 9.5 + i * 0.5
            a_p = fade(pt, pt + 0.6, t)
            if a_p > 0:
                py = 600 + i * 220
                rect = [(120, py - 75), (W - 120, py + 75)]
                d.rounded_rectangle(rect, radius=20,
                                    fill=(80, 20, 120, int(150 * a_p * a_ben)),
                                    outline=(*GOLD, int(160 * a_p * a_ben)), width=2)
                d.text((W//2, py - 22), perk_title,
                       font=get_font(32, bold=True),
                       fill=(*PINK, int(255 * a_p * a_ben)), anchor="mm")
                d.text((W//2, py + 24), perk_sub,
                       font=get_font(26),
                       fill=(*WHITE, int(200 * a_p * a_ben)), anchor="mm")

    # ── SCENE 4: CTA close (14.5–18s) ────────────────────────────
    a_cta = fade(14.0, 15.0, t)

    if a_cta > 0:
        slide_text(d, "SoulSeer", W//2, 380, get_font(110, bold=True), PINK, t, 14.2)
        draw_divider(d, 460, t, 14.5)
        slide_text(d, "Ethical. Compassionate. Real.", W//2, 540,
                   get_font(38, bold=True), GOLD, t, 14.8)
        slide_text(d, "A community of gifted psychics", W//2, 610,
                   get_font(32), WHITE, t, 15.1)

        slide_text(d, "Don't miss your chance to win", W//2, 720,
                   get_font(38, bold=True), PINK_LIGHT, t, 15.4)
        slide_text(d, "a FREE reading on launch day!", W//2, 780,
                   get_font(38, bold=True), PINK_LIGHT, t, 15.6)

        draw_cta(d, t, 15.8)

        slide_text(d, "Trusted  •  Secure  •  Spiritual", W//2, 1750,
                   get_font(28), GOLD, t, 16.0)

    draw_watermark(d, t)

    return img.convert("RGB")


# ── main ──────────────────────────────────────────────────────────────────────
def main():
    frames_dir = "/tmp/soulseer_frames"
    os.makedirs(frames_dir, exist_ok=True)

    print(f"Rendering {TOTAL_FRAMES} frames...")
    for i in range(TOTAL_FRAMES):
        if i % 30 == 0:
            print(f"  frame {i}/{TOTAL_FRAMES}")
        frame = render_frame(i)
        frame.save(f"{frames_dir}/frame_{i:05d}.png")

    out_path = "/home/user/a0/soulseer_tiktok_ad.mp4"
    print("Encoding video with ffmpeg...")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", f"{frames_dir}/frame_%05d.png",
        "-vf", "scale=1080:1920",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        out_path,
    ]
    subprocess.run(cmd, check=True)
    print(f"Done! Video saved to {out_path}")

    # clean up frames
    import shutil
    shutil.rmtree(frames_dir)


if __name__ == "__main__":
    main()
