"""Генератор иконки приложения (запускается один раз, результат лежит в res/mipmap-*)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "app" / "src" / "main" / "res"
SIZE = 512


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def font(name, size):
    for p in (Path("C:/Windows/Fonts") / name, Path("/usr/share/fonts/truetype/dejavu") / name):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def make_card(w, h, face, suit, color, suit_font, rank_font):
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((1, 1, w - 2, h - 2), radius=16, fill=(252, 248, 238, 255),
                        outline=(212, 175, 55, 255), width=4)
    d.rounded_rectangle((10, 10, w - 11, h - 11), radius=11, outline=color, width=2)
    d.text((w // 2, int(h * 0.34)), face, font=rank_font, fill=color, anchor="mm")
    d.text((w // 2, int(h * 0.68)), suit, font=suit_font, fill=color, anchor="mm")
    return card


def paste_rotated(base, img, center, angle):
    rot = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    shadow = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    alpha = rot.split()[3]
    shadow.paste((0, 0, 0, 120), (0, 0), alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    x = int(center[0] - rot.width / 2)
    y = int(center[1] - rot.height / 2)
    base.alpha_composite(shadow, (x + 5, y + 8))
    base.alpha_composite(rot, (x, y))


def build_master():
    # Фон: вертикальный градиент тёмно-зелёного сукна
    bg = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    top = (22, 58, 43)
    bottom = (10, 30, 22)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
        d.line((0, y, SIZE, y), fill=col)
    # Мягкое золотое свечение за короной
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((110, 10, 402, 300), fill=(212, 175, 55, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(55))
    bg.alpha_composite(glow)

    # Золотая рамка
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((26, 26, SIZE - 27, SIZE - 27), radius=92, outline=(212, 175, 55, 230), width=10)
    d.rounded_rectangle((42, 42, SIZE - 43, SIZE - 43), radius=80, outline=(255, 230, 150, 90), width=3)

    # Карты веером
    red = (176, 32, 42, 255)
    black = (28, 28, 32, 255)
    suit_font = font("seguisym.ttf", 108)
    suit_font_big = font("seguisym.ttf", 120)
    rank_font = font("timesbd.ttf", 92)

    back_card = Image.new("RGBA", (190, 264), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back_card)
    bd.rounded_rectangle((1, 1, 188, 262), radius=16, fill=(120, 28, 38, 255),
                         outline=(212, 175, 55, 255), width=4)
    bd.rounded_rectangle((13, 13, 176, 250), radius=10, outline=(240, 210, 140, 180), width=3)
    for gy in range(28, 240, 24):
        for gx in range(28, 170, 24):
            bd.rounded_rectangle((gx - 5, gy - 5, gx + 5, gy + 5), radius=2,
                                 outline=(240, 210, 140, 110), width=2)
    paste_rotated(bg, back_card, (205, 342), 14)

    front = make_card(190, 264, "A", "♥", red, suit_font_big, rank_font)
    paste_rotated(bg, front, (315, 340), -10)

    # Корона
    crown = Image.new("RGBA", (280, 190), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crown)
    gold = (232, 196, 92, 255)
    gold_dark = (184, 144, 48, 255)
    highlight = (255, 232, 160, 255)
    # Основание
    cd.rounded_rectangle((52, 132, 228, 170), radius=12, fill=gold_dark, outline=(120, 90, 24, 255), width=4)
    cd.rounded_rectangle((58, 132, 222, 148), radius=8, fill=gold)
    # Зубцы
    body = [(48, 132), (28, 58), (92, 94), (140, 28), (188, 94), (252, 58), (232, 132)]
    cd.polygon(body, fill=gold, outline=(120, 90, 24, 255))
    # Блики
    cd.line([(48, 130), (30, 62), (90, 96)], fill=highlight, width=6)
    cd.line([(140, 32), (188, 94), (250, 62)], fill=highlight, width=6)
    cd.line([(140, 32), (92, 94)], fill=highlight, width=5)
    # Жемчужины на вершинах
    for px, py, r in ((28, 54, 13), (140, 24, 15), (252, 54, 13)):
        cd.ellipse((px - r, py - r, px + r, py + r), fill=highlight, outline=(120, 90, 24, 255), width=4)
    # Камни на основании
    for px, col in ((92, (176, 32, 42, 255)), (140, (46, 92, 180, 255)), (188, (42, 132, 82, 255))):
        cd.ellipse((px - 11, 140 - 4, px + 11, 162 - 4), fill=col, outline=(80, 55, 15, 255), width=3)
    crown_rot = crown.rotate(0, resample=Image.BICUBIC)
    shadow = Image.new("RGBA", crown_rot.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 110), (0, 0), crown_rot.split()[3])
    shadow = shadow.filter(ImageFilter.GaussianBlur(9))
    bg.alpha_composite(shadow, (121, 60))
    bg.alpha_composite(crown_rot, (116, 38))

    return bg


def main():
    master = build_master()
    sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, size in sizes.items():
        out_dir = RES / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        icon = master.resize((size, size), Image.LANCZOS)
        icon.save(out_dir / "ic_launcher.png", optimize=True)
    print("Icons generated.")


if __name__ == "__main__":
    main()
