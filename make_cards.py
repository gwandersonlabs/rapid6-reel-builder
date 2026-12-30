#!/usr/bin/env python3
"""Render headline cards + bottom gradient for a vertical news reel.

Brand kit (edit the constants below to re-skin): bg #0F172A,
surface #1E293B, accent #38BDF8, text #F8FAFC, muted #94A3B8,
border #475569. Font: DejaVu Sans Bold (any bold sans works).
Canvas: 1080x1920. Card: x=60, width=960, bottom edge y=1700.

Masthead: if a logo strip image exists at $RAPID6_LOGO (default
./assets/logo-light.png) it is pasted at 56 px tall; otherwise a plain
text masthead (BRAND_NAME below) is drawn instead.
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
# Optional logo image (light version for the dark card), scaled to a
# 56 px tall masthead strip. Falls back to a text masthead when absent.
import os
BRAND_NAME = "YOUR BRAND"
_LOGO_PATH = os.environ.get(
    "RAPID6_LOGO",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "assets", "logo-light.png"))
_LOGO_H = 56
try:
    _LOGO = Image.open(_LOGO_PATH).convert("RGBA")
    STRIP = _LOGO.resize((round(_LOGO.width * _LOGO_H / _LOGO.height), _LOGO_H),
                         Image.LANCZOS)
except Exception:
    STRIP = None

SKY = (56, 189, 248)
WHITE = (248, 250, 252)
LIGHT = (203, 213, 225)
MUTED = (148, 163, 184)
CARD = (15, 23, 42, 238)
BORDER = (71, 85, 105)
DIVIDER = (51, 65, 85)

STORIES = [
    dict(img="images/story1.jpg",
         tag="1 OF 3",
         headline="Example headline number one goes here",
         support="One or two supporting sentences with the key facts.",
         source="Source: Example Wire \u2022 1 Jan 2026"),
    dict(img="images/story2.jpg",
         tag="2 OF 3",
         headline="Example headline number two goes here",
         support="Supporting detail for the second story.",
         source="Source: Example Blog \u2022 2 Jan 2026"),
    dict(img="images/story3.jpg",
         tag="3 OF 3",
         headline="Example headline number three goes here",
         support="Supporting detail for the third story.",
         source="Source: Example Press \u2022 3 Jan 2026"),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_size(draw, text, max_w, start, minimum, max_lines):
    size = start
    while size > minimum:
        fnt = font(BOLD, size)
        if len(wrap(draw, text, fnt, max_w)) <= max_lines:
            return fnt
        size -= 2
    return font(BOLD, minimum)


def draw_tracked(draw, xy, text, fnt, fill, tracking=3):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + tracking
    return x


def render_card(story, out_path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad_l, pad_r, pad_t, pad_b = 58, 48, 38, 38
    inner_w = 960 - pad_l - pad_r

    tag_f = font(BOLD, 27)
    head_f = fit_size(d, story["headline"], inner_w, 62, 50, 2)
    head_lines = wrap(d, story["headline"], head_f, inner_w)
    sup_f = font(REG, 34)
    sup_lines = wrap(d, story["support"], sup_f, inner_w)
    while len(sup_lines) > 3 and sup_f.size > 28:
        sup_f = font(REG, sup_f.size - 2)
        sup_lines = wrap(d, story["support"], sup_f, inner_w)
    src_f = font(REG, 28)

    mast_h = STRIP.height if STRIP is not None else _LOGO_H
    head_lh = int(head_f.size * 1.22)
    sup_lh = int(sup_f.size * 1.38)
    content_h = (pad_t + mast_h + 30 + len(head_lines) * head_lh + 22
                 + len(sup_lines) * sup_lh + 26 + 2 + 18 + src_f.size + pad_b)
    top = 1700 - content_h
    # card body
    d.rounded_rectangle([60, top, 1020, 1700], radius=28, fill=CARD,
                        outline=BORDER, width=3)
    # sky accent bar, left edge
    d.rectangle([60, top + 28, 70, 1700 - 28], fill=SKY)
    x0 = 60 + pad_l
    y = top + pad_t
    # masthead + counter
    if STRIP is not None:
        img.paste(STRIP, (x0, y), STRIP)  # logo image masthead
    else:
        draw_tracked(d, (x0, y + 8), BRAND_NAME, font(BOLD, 30), WHITE)
    tag_w = d.textlength(story["tag"], font=tag_f)
    # centre the counter vertically against the 56 px logo strip
    d.text((1020 - pad_r - tag_w, y + (mast_h - tag_f.size) // 2),
           story["tag"], font=tag_f, fill=MUTED)
    y += mast_h + 30
    # headline
    for ln in head_lines:
        d.text((x0, y), ln, font=head_f, fill=WHITE)
        y += head_lh
    y += 22
    # supporting line
    for ln in sup_lines:
        d.text((x0, y), ln, font=sup_f, fill=LIGHT)
        y += sup_lh
    y += 26
    # divider
    d.line([(x0, y), (1020 - pad_r, y)], fill=DIVIDER, width=2)
    y += 18
    # source line
    d.text((x0, y), story["source"], font=src_f, fill=MUTED)

    img.save(out_path)
    print(out_path, "card top:", top, "height:", 1700 - top,
          "headline lines:", len(head_lines), "support lines:", len(sup_lines),
          "headline px:", head_f.size, "support px:", sup_f.size)


def render_gradient(out_path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        if y <= 700:
            a = 0
        elif y <= 1100:
            a = int(140 * (y - 700) / 400)
        else:
            a = int(140 + 30 * (y - 1100) / 820)
        for x in range(W):
            px[x, y] = (0, 0, 0, a)
    img.save(out_path)
    print(out_path, "done")


if __name__ == "__main__":
    for i, s in enumerate(STORIES, 1):
        render_card(s, f"card{i}.png")
    render_gradient("gradient.png")
