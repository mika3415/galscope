"""生成作品封面占位图（PNG），输出到 assets/covers/{id}.png。

- 纯本地生成，不依赖网络、无版权风险；
- 用户可以之后用「真实封面」同名文件直接替换；
- 运行方式：python scripts/generate_covers.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
GAME_FILE = BASE / "data" / "games.json"
OUT_DIR = BASE / "assets" / "covers"

W, H = 360, 480  # 3:4 竖版

FONT_SANS = r"C:\Windows\Fonts\msyh.ttc"
FONT_SERIF = r"C:\Windows\Fonts\simsun.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def hex_rgb(hex_str):
    hex_str = hex_str.lstrip("#")
    return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def load_font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.load_default()


def fit_font(draw, text, path, max_size, max_width, index=0):
    """从大到小找一个能放下一行的字号。"""
    size = max_size
    while size > 13:
        font = load_font(path, size, index)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
        size -= 2
    return load_font(path, 13, index)


def make_cover(game):
    cover = game["cover"]
    top = hex_rgb(cover["from"])
    bottom = hex_rgb(cover["to"])
    accent = hex_rgb(cover["accent"])
    glyph = cover.get("glyph", "　")

    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)

    # 1) 竖向渐变底
    for y in range(H):
        draw.line([(0, y), (W, y)], fill=lerp(top, bottom, y / (H - 1)) + (255,))

    # 2) 左上柔和光晕
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy, radius = int(W * 0.74), int(H * 0.16), int(W * 0.62)
    for i in range(48):
        t = i / 48
        r = radius * (1 - t)
        gd.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(255, 255, 255, int(70 * (1 - t))),
        )
    img = Image.alpha_composite(img, glow)

    # 3) 右下装饰圆环
    draw = ImageDraw.Draw(img)
    draw.ellipse([W * 0.58, H * 0.70, W * 1.06, H * 1.18], outline=(255, 255, 255, 30), width=3)
    draw.ellipse([W * 0.70, H * 0.82, W * 0.94, H * 1.06], outline=(255, 255, 255, 22), width=2)

    # 4) 中央大字（衬线）+ 投影
    glyph_font = load_font(FONT_SERIF, 150)
    gx, gy = W // 2, int(H * 0.44)
    draw.text((gx + 3, gy + 3), glyph, font=glyph_font, fill=(0, 0, 0, 120), anchor="mm")
    draw.text((gx, gy), glyph, font=glyph_font, fill=accent + (255,), anchor="mm")

    # 5) 底部信息带
    band_top = int(H * 0.72)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, band_top, W, H], fill=(10, 8, 18, 160))
    img = Image.alpha_composite(img, band)

    draw = ImageDraw.Draw(img)
    title_font = fit_font(draw, game["title"], FONT_BOLD, 27, W - 44)
    draw.text((W // 2, H - 58), game["title"], font=title_font, fill=(255, 255, 255, 255), anchor="mm")

    year_font = load_font(FONT_SANS, 16)
    draw.text(
        (W // 2, H - 26),
        f"{game['year']} · {game['rating']}",
        font=year_font,
        fill=(255, 255, 255, 175),
        anchor="mm",
    )

    # 6) 内框
    draw.rectangle([8, 8, W - 9, H - 9], outline=(255, 255, 255, 80), width=2)

    return img.convert("RGB")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    games = json.load(open(GAME_FILE, encoding="utf-8"))["games"]

    for game in games:
        image = make_cover(game)
        path = OUT_DIR / f"{game['id']}.png"
        image.save(path)
        print(f"saved {path.name}")

    print(f"\n共生成 {len(games)} 张封面 -> {OUT_DIR}")


if __name__ == "__main__":
    main()
