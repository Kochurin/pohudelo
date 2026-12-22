"""Картинки 1200×630 для пересылки и предпросмотра ссылок"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import lib
from lib import calc, human_date, num, qty

PAPER, INK, SOFT, TAPE, CUT, PACK = "#f4efe4", "#171c26", "#55596a", "#f2c230", "#a11c1c", "#e5dcc6"
FONT_DIRS = [Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/dejavu")]
FONTS = {"serif": ["georgiab.ttf", "DejaVuSerif-Bold.ttf"], "sans": ["segoeui.ttf", "DejaVuSans.ttf"], "bold": ["segoeuib.ttf", "DejaVuSans-Bold.ttf"]}


def font(kind, size):
    for folder in FONT_DIRS:
        for name in FONTS[kind]:
            if (folder / name).exists():
                return ImageFont.truetype(str(folder / name), size)
    raise RuntimeError("Нет шрифта с кириллицей: поставьте DejaVu")


def wrap(draw, text, f, width):
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if draw.textlength(trial, font=f) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def base():
    im = Image.new("RGB", (1200, 630), PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1200, 26), fill=TAPE)
    for x in range(0, 1200, 18):
        d.line((x, 0, x, 16 if x % 90 == 0 else 9), fill=INK, width=2)
    return im, d


def footer(im, d, cfg):
    """Нижняя плашка крупная: должна читаться и в уменьшенной картинке в чате"""
    if not cfg["reklama"]:
        d.text((48, 556), "kochurin.github.io/pohudelo", font=font("bold", 34), fill=INK)
        return
    d.rectangle((0, 510, 1200, 630), fill=INK)
    d.rectangle((0, 510, 1200, 516), fill="#d9413b")
    logo = Image.open(lib.ROOT / "static/skyrimvpn.png").convert("RGB").resize((88, 88), Image.LANCZOS)
    mask = Image.new("L", (88, 88), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 87, 87), fill=255)
    im.paste(logo, (40, 530), mask)
    d.text((150, 526), "SkyrimVPN", font=font("bold", 50), fill="white")
    d.text((150, 584), "Реклама · 3 дня бесплатно в Telegram", font=font("sans", 27), fill="#e6e8ef")
    f = font("bold", 44)
    d.text((1160 - d.textlength("@SkyrimVPN_bot", font=f), 546), "@SkyrimVPN_bot", font=f, fill="white")


def packs(d, c, x, bottom, w, h):
    """Два прямоугольника с площадью по весу"""
    r = c["after"] / c["before"]
    d.rectangle((x, bottom - h, x + w, bottom), fill=PACK, outline=INK, width=5)
    x2 = x + w + 44
    d.rectangle((x2, bottom - h, x2 + w, bottom), fill="#e9d3c6")
    for i in range(0, h, 20):
        d.line((x2, bottom - h + i, x2, bottom - h + min(i + 11, h)), fill=CUT, width=4)
        d.line((x2 + w, bottom - h + i, x2 + w, bottom - h + min(i + 11, h)), fill=CUT, width=4)
    for i in range(0, w, 20):
        d.line((x2 + i, bottom - h, x2 + min(i + 11, w), bottom - h), fill=CUT, width=4)
    d.rectangle((x2, bottom - round(h * r), x2 + w, bottom), fill=PACK, outline=INK, width=5)


def product_card(p, cfg):
    c = calc(p)
    im, d = base()
    d.text((48, 48), "ПОХУДЕЛО", font=font("bold", 28), fill=CUT)
    size = 58
    while True:
        f = font("serif", size)
        lines = wrap(d, p["name"], f, 660)
        if len(lines) <= 3 or size <= 36:
            break
        size -= 4
    y = 94
    for line in lines[:4]:
        d.text((48, y), line, font=f, fill=INK)
        y += size + 10
    d.text((48, 300), f"было {qty(c['before'], p['unit'])}", font=font("sans", 50), fill=SOFT)
    d.text((48, 362), f"стало {qty(c['after'], p['unit'])}", font=font("bold", 72), fill=INK)
    d.text((48, 454), f"меньше на {num(c['less_pct'])}% · замечено: {human_date(c['noticed'])}", font=font("sans", 30), fill=SOFT)
    packs(d, c, 750, 480, 180, 390)
    footer(im, d, cfg)
    return im


def main_card(count, cfg):
    im, d = base()
    d.text((48, 70), "Похудело", font=font("serif", 96), fill=INK)
    for i, line in enumerate(["Упаковка та же,", "а внутри меньше"]):
        d.text((48, 222 + i * 68), line, font=font("sans", 56), fill=INK)
    d.text((48, 400), f"Музей товаров · экспонатов: {count}", font=font("bold", 36), fill=CUT)
    packs(d, {"before": 100, "after": 75}, 750, 480, 180, 390)
    footer(im, d, cfg)
    return im


def make_all(products, dist, cfg):
    (dist / "cards").mkdir(parents=True, exist_ok=True)
    main_card(len(products), cfg).save(dist / "og.png", optimize=True)
    for p in products:
        product_card(p, cfg).convert("P", palette=Image.ADAPTIVE, colors=96).save(dist / "cards" / f"{p['id']}.png", optimize=True)
