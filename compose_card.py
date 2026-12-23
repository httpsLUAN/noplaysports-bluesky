#!/usr/bin/env python3
"""Monta o card do @NOPLAYSPORTS: foto da notícia + banner da página + título.

Uso:
  python3 compose_card.py --photo URL_OU_ARQUIVO --title "Título" \
      --category "BASTIDORES" --out /tmp/card.jpg

Layout (banner-noplaysports.png, 1638x2048):
  foto cobre a área branca de cima (0..1243), a faixa preta/vermelha
  com @NOPLAYSPORTS fica no meio (1244..1483) e o título vai na área
  branca de baixo (1484..2047), com a categoria em vermelho acima dele.
Sai com exit != 0 se a foto não baixar ou não for imagem aproveitável;
nesse caso quem chama deve postar só texto.
"""

import argparse
import io
import os
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BANNER = os.path.join(HERE, "assets", "banner-noplaysports.png")
PHOTO_H = 1244          # fim da área da foto / início da faixa
TEXT_TOP = 1484         # início da área branca do título
def _font(*candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[-1]


FONT_BLACK = _font(
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_BOLD = _font(
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
RED = (220, 0, 0)
BLACK = (10, 10, 10)
MARGIN = 90


def load_photo(source):
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(
            source,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                "Accept": "image/png,image/jpeg,image/webp,image/*;q=0.5",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        img = Image.open(io.BytesIO(data))
    else:
        img = Image.open(source)
    img = img.convert("RGB")
    if img.width < 600 or img.height < 300:
        raise ValueError(f"foto pequena demais: {img.size}")
    return img


def cover(img, w, h):
    scale = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)),
                     Image.LANCZOS)
    x = (img.width - w) // 2
    y = max(0, (img.height - h) // 3)  # favorece o topo (rostos)
    return img.crop((x, y, x + w, y + h))


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_title(card, title, category):
    draw = ImageDraw.Draw(card)
    w, h = card.size
    max_w = w - 2 * MARGIN
    y = TEXT_TOP + 56
    if category:
        cat_font = ImageFont.truetype(FONT_BLACK, 52)
        label = category.upper()
        draw.rectangle([MARGIN, y, MARGIN + 64, y + 14], fill=RED)
        draw.text((MARGIN + 84, y - 22), label, font=cat_font, fill=RED)
        y += 92
    avail_h = h - y - 56
    for size in range(118, 54, -6):
        font = ImageFont.truetype(FONT_BLACK, size)
        lines = wrap(draw, title, font, max_w)
        line_h = int(size * 1.12)
        if len(lines) * line_h <= avail_h and len(lines) <= 5:
            break
    for line in lines:
        draw.text((MARGIN, y), line, font=font, fill=BLACK)
        y += line_h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--category", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    banner = Image.open(BANNER).convert("RGB")
    photo = cover(load_photo(args.photo), banner.width, PHOTO_H)
    banner.paste(photo, (0, 0))
    draw_title(banner, args.title.strip(), args.category.strip())
    banner.save(args.out, "JPEG", quality=88)
    print(args.out)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # foto indisponível: quem chama posta só texto
        print(f"compose falhou: {exc}", file=sys.stderr)
        sys.exit(1)
