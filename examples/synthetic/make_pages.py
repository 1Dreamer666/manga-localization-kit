# -*- coding: utf-8 -*-
"""Compose the original synthetic manga sample pages.

The art is generated locally (MOSS-Image / Krea2 text-to-image) and contains no
third-party characters.  This script only draws panel borders, speech bubbles,
captions and typesetting.  Every story and line of dialogue below is original.

Usage:
    python examples/synthetic/make_pages.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
ART = ROOT / "art"
PAGES = ROOT / "pages"
TRANSLATED = ROOT / "translated"
for directory in (PAGES, TRANSLATED):
    directory.mkdir(parents=True, exist_ok=True)

W, H = 1200, 1700
JP_FONT = "C:/Windows/Fonts/NotoSansJP-VF.ttf"
CN_FONT = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
JP_TITLE = "C:/Windows/Fonts/YuGothB.ttc"
CN_TITLE = "C:/Windows/Fonts/msyhbd.ttc"
INK = (20, 18, 16)
PAPER = (248, 245, 237)
WHITE = (255, 255, 255)


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size, index=0)


def new_page() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    page = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(page)
    draw.rectangle((18, 18, W - 18, H - 18), outline=INK, width=4)
    return page, draw


def add_panel(page: Image.Image, art: str, box: tuple[int, int, int, int],
              border: int = 4, crop: str = "center") -> None:
    x1, y1, x2, y2 = box
    path = ART / art
    if not path.exists():
        raise FileNotFoundError(path)
    img = Image.open(path).convert("RGB")
    if crop == "top":
        w, h = img.size
        img = img.crop((0, 0, w, h // 2))
    elif crop == "bottom":
        w, h = img.size
        img = img.crop((0, h // 2, w, h))
    img = ImageOps.fit(img, (x2 - x1, y2 - y1), Image.LANCZOS)
    page.paste(img, (x1, y1))
    ImageDraw.Draw(page).rectangle(box, outline=INK, width=border)


def vtext(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str,
          fnt: ImageFont.FreeTypeFont, fill=INK, line_gap: int = 8,
          char_gap: int = 4) -> None:
    """Draw vertical CJK text, columns right-to-left, inside ``box``."""
    x1, y1, x2, y2 = box
    text = text.replace("\n", "")
    size = fnt.size
    max_chars = max(1, int((y2 - y1) // (size + char_gap)))
    cols = max(1, math.ceil(len(text) / max_chars))
    col_w = size + line_gap
    total_w = cols * col_w
    start_x = x2 - (x2 - x1 - total_w) / 2 - size / 2
    for ci in range(cols):
        chunk = text[ci * max_chars:(ci + 1) * max_chars]
        if not chunk:
            continue
        cx = start_x - ci * col_w
        block_h = len(chunk) * (size + char_gap) - char_gap
        top = y1 + (y2 - y1 - block_h) / 2
        for ri, ch in enumerate(chunk):
            cy = top + ri * (size + char_gap) + size / 2
            draw.text((cx, cy), ch, font=fnt, fill=fill, anchor="mm")


def bubble(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str,
           fnt: ImageFont.FreeTypeFont, tail: tuple[tuple[int, int], ...] | None = None,
           width: int = 4) -> None:
    if tail:
        draw.polygon(list(tail), fill=WHITE, outline=INK, width=width)
    draw.ellipse(box, fill=WHITE, outline=INK, width=width)
    pad = 16
    vtext(draw, (box[0] + pad, box[1] + pad, box[2] - pad, box[3] - pad), text, fnt)


def caption(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str,
            fnt: ImageFont.FreeTypeFont) -> None:
    draw.rectangle(box, fill=WHITE, outline=INK, width=3)
    x1, y1, x2, y2 = box
    max_w = x2 - x1 - 20
    lines = []
    for para in text.split("\n"):
        line = ""
        for ch in para:
            if draw.textlength(line + ch, font=fnt) <= max_w:
                line += ch
            else:
                lines.append(line)
                line = ch
        lines.append(line)
    total_h = len(lines) * (fnt.size + 6) - 6
    y = y1 + (y2 - y1 - total_h) / 2
    for line in lines:
        draw.text(((x1 + x2) / 2, y), line, font=fnt, fill=INK, anchor="mt")
        y += fnt.size + 6


def sfx(page: Image.Image, text: str, xy: tuple[int, int], size: int,
        angle: int = 0, fill=INK, stroke=WHITE) -> None:
    layer = Image.new("RGBA", (700, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(JP_TITLE, size)
    d.text((350, 150), text, font=f, fill=fill, anchor="mm",
           stroke_width=8, stroke_fill=stroke)
    layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    page.paste(layer, (xy[0] - layer.width // 2, xy[1] - layer.height // 2), layer)


def page_number(draw: ImageDraw.ImageDraw, n: int) -> None:
    draw.text((W - 60, H - 52), f"{n:02d}", font=font(JP_FONT, 22), fill=INK, anchor="mm")
    draw.text((60, H - 52), "SYNTHETIC SAMPLE", font=font(JP_FONT, 16), fill=(110, 105, 98), anchor="lm")


def save(page: Image.Image, book: str, n: int, lang: str) -> None:
    out_dir = PAGES if lang == "jp" else TRANSLATED
    page.save(out_dir / f"{book}{n:02d}_{lang}.jpg", quality=88, optimize=True)


def cover(art: str, title: str, subtitle: str, book: str, lang: str,
          title_size: int = 86) -> None:
    img = Image.open(ART / art).convert("RGB")
    img = ImageOps.fit(img, (W, H), Image.LANCZOS)
    # Soft dark gradient for legible title text.
    overlay = Image.new("L", (W, H), 0)
    od = ImageDraw.Draw(overlay)
    for y in range(H):
        a = int(215 * max(0.0, (y - H * 0.45) / (H * 0.55)))
        od.line((0, y, W, y), fill=a)
    shade = Image.new("RGB", (W, H), (10, 12, 20))
    img = Image.composite(shade, img, overlay)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((30, H - 240, W - 30, H - 30), fill=(0, 0, 0, 185))
    img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.rectangle((30, 30, W - 30, H - 30), outline=WHITE, width=3)
    f_title = font(JP_TITLE if lang == "jp" else CN_TITLE, title_size)
    vtext(draw, (W - 250, 120, W - 80, H - 260), title, f_title, fill=WHITE, line_gap=16)
    f_sub = font(JP_FONT if lang == "jp" else CN_FONT, 30)
    draw.text((80, H - 180), subtitle, font=f_sub, fill=(245, 240, 230), anchor="lm")
    draw.text((80, H - 130), "ORIGINAL SYNTHETIC MANGA / 合成样本",
              font=font(JP_FONT, 20), fill=(220, 215, 205), anchor="lm")
    draw.text((80, 80), "SYNTHETIC", font=font(JP_TITLE, 28), fill=WHITE, anchor="lm")
    cover_dir = PAGES if lang == "jp" else TRANSLATED
    img.save(cover_dir / f"{book}00_{lang}.jpg", quality=90, optimize=True)


# ---------------------------------------------------------------------------
# Book A — Vanillaware-inspired hand-painted fantasy / slice of life
# ---------------------------------------------------------------------------

def book_a(lang: str) -> None:
    t = {
        "jp": {
            "cover": ("星屑商店街の\nレコード", "古いレコード屋さんと、小さな音の物語"),
            "p1a": "商店街の端っこ。\n古いレコード屋さん。",
            "p1b": "おはよう。\n今日も開店準備。",
            "p1c": "小織ちゃん、\nまた早起きだね。",
            "p2a": "この盤、\n針が飛んじゃうな…",
            "p2b": "その盤、\n反りが出てるだけだよ。",
            "p2c": "えっ、\nどなたですか？",
            "p3a": "直せるよ。\n少し貸して。",
            "p3b": "音、きれい…",
            "p4a": "この曲、昔この街で\n流れてたんだって。",
            "p4b": "知ってる。\nお母さんがよく聴いてた。",
            "p4c": "雨の音が、\nレコードのノイズに重なる。",
            "p5a": "また来てください。\n今度は一緒に選びましょう。",
            "p5b": "うん。次は、\n君の好きな曲を。",
            "p5c": "星屑商店街に、\n小さな音が帰ってきた。",
        },
        "cn": {
            "cover": ("星屑商店街的\n唱片", "一家老唱片店，和一段小小的声音"),
            "p1a": "商店街的尽头，\n有一家老唱片店。",
            "p1b": "早上好。\n今天也准备开店。",
            "p1c": "小织，\n你又起这么早啊。",
            "p2a": "这张唱片，\n唱针老是跳…",
            "p2b": "这张盘，\n只是翘边了而已。",
            "p2c": "咦，\n请问您是？",
            "p3a": "能修好。\n借我一下。",
            "p3b": "声音，\n真好听…",
            "p4a": "这首歌，以前\n在这条街上放过。",
            "p4b": "我知道。\n妈妈以前常听。",
            "p4c": "雨声，\n叠在唱片的底噪上。",
            "p5a": "请再来。\n下次一起挑唱片吧。",
            "p5b": "嗯。下次，\n放你喜欢的歌。",
            "p5c": "小小的声音，\n回到了星屑商店街。",
        },
    }[lang]

    cover("A_cover.png", t["cover"][0], t["cover"][1], "A", lang)

    page, d = new_page()
    add_panel(page, "A_street.png", (36, 36, 1164, 690))
    add_panel(page, "A_shutter.png", (36, 720, 1164, 1664))
    caption(d, (80, 760, 760, 900), t["p1a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (120, 980, 660, 1210), t["p1b"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    bubble(d, (720, 940, 1130, 1190), t["p1c"], font(JP_FONT if lang == "jp" else CN_FONT, 30))
    page_number(d, 1)
    save(page, "A", 1, lang)

    page, d = new_page()
    add_panel(page, "A_record.png", (36, 36, 1164, 700))
    add_panel(page, "A_kanade.png", (36, 730, 1164, 1664), crop="top")
    bubble(d, (120, 160, 700, 420), t["p2a"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    bubble(d, (520, 820, 1120, 1080), t["p2b"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (120, 1180, 620, 1400), t["p2c"], font(JP_FONT if lang == "jp" else CN_FONT, 42))
    page_number(d, 2)
    save(page, "A", 2, lang)

    page, d = new_page()
    add_panel(page, "A_hands.png", (36, 36, 1164, 820))
    add_panel(page, "A_listen.png", (36, 850, 1164, 1664))
    bubble(d, (120, 120, 760, 380), t["p3a"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    bubble(d, (450, 1020, 1120, 1280), t["p3b"], font(JP_FONT if lang == "jp" else CN_FONT, 42))
    sfx(page, "♪", (260, 1420), 120, -12)
    page_number(d, 3)
    save(page, "A", 3, lang)

    page, d = new_page()
    add_panel(page, "A_rain.png", (36, 36, 1164, 860))
    add_panel(page, "A_listen.png", (36, 890, 1164, 1664))
    bubble(d, (120, 140, 780, 420), t["p4a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (440, 980, 1120, 1260), t["p4b"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    caption(d, (70, 1330, 1130, 1450), t["p4c"], font(JP_FONT if lang == "jp" else CN_FONT, 28))
    page_number(d, 4)
    save(page, "A", 4, lang)

    page, d = new_page()
    add_panel(page, "A_morning.png", (36, 36, 1164, 900))
    add_panel(page, "A_street.png", (36, 930, 1164, 1664))
    bubble(d, (120, 140, 800, 390), t["p5a"], font(JP_FONT if lang == "jp" else CN_FONT, 32))
    bubble(d, (460, 1010, 1120, 1250), t["p5b"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    caption(d, (70, 1340, 1130, 1470), t["p5c"], font(JP_FONT if lang == "jp" else CN_FONT, 30))
    page_number(d, 5)
    save(page, "A", 5, lang)


# ---------------------------------------------------------------------------
# Book B — bright cel-shaded 4-koma comedy
# ---------------------------------------------------------------------------

def book_b(lang: str) -> None:
    t = {
        "jp": {
            "cover": ("宇宙コンビニ\n夜勤", "深夜二時、ここは宇宙。"),
            "p1a": "いらっしゃいませ！\n今夜もお疲れさまです！",
            "p1b": "声、大きい…",
            "p2a": "新発売、\n隕石おにぎりです！",
            "p2b": "見た目が宇宙…",
            "p3a": "うまい！",
            "p3b": "でしょ？\n明日も頑張れますね！",
            "p4a": "またのお越しを！",
            "p4b": "うん、明日も来る。",
        },
        "cn": {
            "cover": ("宇宙便利店\n夜班", "深夜两点，这里是宇宙。"),
            "p1a": "欢迎光临！\n今晚也辛苦了！",
            "p1b": "声音，好大…",
            "p2a": "新品上市，\n陨石饭团！",
            "p2b": "外表很宇宙…",
            "p3a": "好吃！",
            "p3b": "对吧？\n明天也能加油了！",
            "p4a": "欢迎再来！",
            "p4b": "嗯，明天也来。",
        },
    }[lang]

    cover("B_cover.png", t["cover"][0], t["cover"][1], "B", lang, title_size=76)

    page, d = new_page()
    add_panel(page, "B_store.png", (36, 36, 1164, 420))
    add_panel(page, "B_girl.png", (36, 450, 1164, 830))
    add_panel(page, "B_robot.png", (36, 860, 1164, 1240))
    add_panel(page, "B_riceball.png", (36, 1270, 1164, 1664))
    bubble(d, (540, 500, 1120, 760), t["p1a"], font(JP_FONT if lang == "jp" else CN_FONT, 30))
    bubble(d, (110, 540, 500, 740), t["p1b"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (120, 930, 760, 1160), t["p2a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (620, 1300, 1120, 1500), t["p2b"], font(JP_FONT if lang == "jp" else CN_FONT, 30))
    page_number(d, 1)
    save(page, "B", 1, lang)

    page, d = new_page()
    add_panel(page, "B_riceball.png", (36, 36, 1164, 500))
    add_panel(page, "B_girl.png", (36, 530, 1164, 1100))
    add_panel(page, "B_robot.png", (36, 1130, 1164, 1664))
    bubble(d, (120, 150, 700, 380), t["p3a"], font(JP_FONT if lang == "jp" else CN_FONT, 52))
    bubble(d, (560, 640, 1120, 960), t["p3b"], font(JP_FONT if lang == "jp" else CN_FONT, 32))
    sfx(page, "キラッ", (300, 760), 92, -8)
    page_number(d, 2)
    save(page, "B", 2, lang)

    page, d = new_page()
    add_panel(page, "B_store.png", (36, 36, 1164, 900))
    add_panel(page, "B_robot.png", (36, 930, 1164, 1664))
    bubble(d, (480, 200, 1120, 520), t["p4a"], font(JP_FONT if lang == "jp" else CN_FONT, 36))
    bubble(d, (100, 1080, 680, 1360), t["p4b"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    sfx(page, "パタパタ", (900, 1280), 64, 8)
    page_number(d, 3)
    save(page, "B", 3, lang)


# ---------------------------------------------------------------------------
# Book C — chibi fantasy 4-koma
# ---------------------------------------------------------------------------

def book_c(lang: str) -> None:
    t = {
        "jp": {
            "cover": ("勇者、\nスライムと暮らす", "討伐対象が、同居人になりました。"),
            "p1a": "討伐対象、\n発見！",
            "p1b": "ぷる？",
            "p2a": "ついてきちゃった…",
            "p2b": "ぷるるん。",
            "p3a": "カレー、\n食べる？",
            "p3b": "ぷる！",
            "p4a": "明日から、\nよろしくね。",
            "p4b": "ぷる。",
        },
        "cn": {
            "cover": ("勇者，\n与史莱姆同居", "讨伐对象，变成了室友。"),
            "p1a": "发现\n讨伐对象！",
            "p1b": "噗噜？",
            "p2a": "它跟回家了…",
            "p2b": "噗噜噜。",
            "p3a": "咖喱，\n要吃吗？",
            "p3b": "噗噜！",
            "p4a": "明天开始，\n请多关照。",
            "p4b": "噗噜。",
        },
    }[lang]

    cover("C_cover.png", t["cover"][0], t["cover"][1], "C", lang, title_size=80)

    page, d = new_page()
    add_panel(page, "C_hero.png", (36, 36, 1164, 760))
    add_panel(page, "C_slime.png", (36, 790, 1164, 1664))
    bubble(d, (120, 140, 760, 400), t["p1a"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    bubble(d, (620, 980, 1120, 1200), t["p1b"], font(JP_FONT if lang == "jp" else CN_FONT, 46))
    sfx(page, "ぷる", (250, 1280), 80, -10)
    page_number(d, 1)
    save(page, "C", 1, lang)

    page, d = new_page()
    add_panel(page, "C_slime.png", (36, 36, 1164, 780))
    add_panel(page, "C_castle.png", (36, 810, 1164, 1664))
    bubble(d, (120, 160, 720, 420), t["p2a"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    bubble(d, (600, 1000, 1120, 1220), t["p2b"], font(JP_FONT if lang == "jp" else CN_FONT, 42))
    page_number(d, 2)
    save(page, "C", 2, lang)

    page, d = new_page()
    add_panel(page, "C_curry.png", (36, 36, 1164, 900))
    add_panel(page, "C_hero.png", (36, 930, 1164, 1664))
    bubble(d, (120, 150, 760, 400), t["p3a"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    bubble(d, (620, 1050, 1120, 1300), t["p3b"], font(JP_FONT if lang == "jp" else CN_FONT, 48))
    sfx(page, "もぐもぐ", (300, 1420), 70, -6)
    page_number(d, 3)
    save(page, "C", 3, lang)


# ---------------------------------------------------------------------------
# Book D — semi-realistic / seinen cafe story
# ---------------------------------------------------------------------------

def book_d(lang: str) -> None:
    t = {
        "jp": {
            "cover": ("雨上がりの\n喫茶店", "雨の日は、少しだけ長居を。"),
            "p1a": "雨、やみませんね。",
            "p1b": "もう少し、\nいてもいいですか？",
            "p2a": "もちろん。\n今日は静かなので。",
            "p2b": "コーヒー、\nもう一杯どうぞ。",
            "p3a": "これ、\nうちの店ですか？",
            "p3b": "…見つかっちゃいました。",
            "p4a": "今度、看板を\n描いてくれませんか？",
            "p4b": "いいですよ。\n雨上がりに。",
        },
        "cn": {
            "cover": ("雨后的\n咖啡馆", "下雨天，就多坐一会儿吧。"),
            "p1a": "雨，一直不停呢。",
            "p1b": "我可以，\n再坐一会儿吗？",
            "p2a": "当然。\n今天店里很安静。",
            "p2b": "再来一杯\n咖啡吧。",
            "p3a": "这个，\n画的是我们店？",
            "p3b": "…被发现了。",
            "p4a": "下次，能帮我\n画个招牌吗？",
            "p4b": "好啊。\n等雨停了。",
        },
    }[lang]

    cover("D_cover.png", t["cover"][0], t["cover"][1], "D", lang, title_size=82)

    page, d = new_page()
    add_panel(page, "D_cafe.png", (36, 36, 1164, 820))
    add_panel(page, "D_rin.png", (36, 850, 1164, 1664))
    bubble(d, (120, 150, 760, 400), t["p1a"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    bubble(d, (480, 1020, 1120, 1320), t["p1b"], font(JP_FONT if lang == "jp" else CN_FONT, 36))
    page_number(d, 1)
    save(page, "D", 1, lang)

    page, d = new_page()
    add_panel(page, "D_sora.png", (36, 36, 1164, 860))
    add_panel(page, "D_cafe.png", (36, 890, 1164, 1664))
    bubble(d, (120, 160, 800, 420), t["p2a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (500, 1000, 1120, 1260), t["p2b"], font(JP_FONT if lang == "jp" else CN_FONT, 36))
    page_number(d, 2)
    save(page, "D", 2, lang)

    page, d = new_page()
    add_panel(page, "D_sketch.png", (36, 36, 1164, 900))
    add_panel(page, "D_rin.png", (36, 930, 1164, 1664))
    bubble(d, (120, 150, 780, 420), t["p3a"], font(JP_FONT if lang == "jp" else CN_FONT, 36))
    bubble(d, (520, 1060, 1120, 1320), t["p3b"], font(JP_FONT if lang == "jp" else CN_FONT, 36))
    page_number(d, 3)
    save(page, "D", 3, lang)

    page, d = new_page()
    add_panel(page, "D_rin.png", (36, 36, 1164, 900))
    add_panel(page, "D_cafe.png", (36, 930, 1164, 1664))
    bubble(d, (120, 150, 800, 420), t["p4a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (500, 1020, 1120, 1280), t["p4b"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    page_number(d, 4)
    save(page, "D", 4, lang)


# ---------------------------------------------------------------------------
# Book E — 3D rendered sci-fi cafe
# ---------------------------------------------------------------------------

def book_e(lang: str) -> None:
    t = {
        "jp": {
            "cover": ("月面カフェへ\nようこそ", "地球の出を、一杯のラテと。"),
            "p1a": "いらっしゃいませ。\n月面カフェへようこそ。",
            "p1b": "本当に月に\nカフェがあるなんて…",
            "p2a": "地球の出、\nラテです。",
            "p2b": "きれいだ…",
            "p3a": "毎日、この景色を見ながら\n淹れてるんです。",
            "p3b": "いい仕事ですね。",
            "p4a": "地球に帰っても、\nまた来ます。",
            "p4b": "お待ちしてます。",
        },
        "cn": {
            "cover": ("欢迎来到\n月面咖啡馆", "把地球升起，装进一杯拿铁。"),
            "p1a": "欢迎光临。\n欢迎来到月面咖啡馆。",
            "p1b": "月球上\n真的有咖啡馆…",
            "p2a": "这是“地球升起”\n拿铁。",
            "p2b": "好漂亮…",
            "p3a": "我每天看着这片景色\n做咖啡。",
            "p3b": "真是份好工作。",
            "p4a": "回地球之后，\n我还会再来。",
            "p4b": "恭候光临。",
        },
    }[lang]

    cover("E_cover.png", t["cover"][0], t["cover"][1], "E", lang, title_size=78)

    page, d = new_page()
    add_panel(page, "E_dome.png", (36, 36, 1164, 820))
    add_panel(page, "E_noa.png", (36, 850, 1164, 1664))
    bubble(d, (120, 150, 820, 420), t["p1a"], font(JP_FONT if lang == "jp" else CN_FONT, 32))
    bubble(d, (480, 1020, 1120, 1280), t["p1b"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    page_number(d, 1)
    save(page, "E", 1, lang)

    page, d = new_page()
    add_panel(page, "E_latte.png", (36, 36, 1164, 900))
    add_panel(page, "E_earth.png", (36, 930, 1164, 1664))
    bubble(d, (120, 160, 800, 420), t["p2a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (520, 1040, 1120, 1280), t["p2b"], font(JP_FONT if lang == "jp" else CN_FONT, 40))
    page_number(d, 2)
    save(page, "E", 2, lang)

    page, d = new_page()
    add_panel(page, "E_earth.png", (36, 36, 1164, 860))
    add_panel(page, "E_noa.png", (36, 890, 1164, 1664))
    bubble(d, (120, 160, 840, 440), t["p3a"], font(JP_FONT if lang == "jp" else CN_FONT, 32))
    bubble(d, (500, 1040, 1120, 1280), t["p3b"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    page_number(d, 3)
    save(page, "E", 3, lang)

    page, d = new_page()
    add_panel(page, "E_toast.png", (36, 36, 1164, 900))
    add_panel(page, "E_dome.png", (36, 930, 1164, 1664))
    bubble(d, (120, 150, 800, 420), t["p4a"], font(JP_FONT if lang == "jp" else CN_FONT, 34))
    bubble(d, (500, 1020, 1120, 1280), t["p4b"], font(JP_FONT if lang == "jp" else CN_FONT, 38))
    page_number(d, 4)
    save(page, "E", 4, lang)


def main() -> int:
    for lang in ("jp", "cn"):
        book_a(lang)
        book_b(lang)
        book_c(lang)
        book_d(lang)
        book_e(lang)
    print("wrote synthetic pages to", PAGES, "and", TRANSLATED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
