# -*- coding: utf-8 -*-
"""Генератор графических ассетов в стиле FICSIT (Satisfactory) для приложения.

Все изображения рисуются программно (библиотека Pillow), поэтому:
  * не нужно ничего скачивать;
  * нет проблем с авторскими правами на арт игры Satisfactory
    (используются только собственные геометрические формы и своя палитра).

Создаёт в папке ``assets/``:

  app.ico, app_icon.png      — иконка приложения/окна;
  logo.png                   — логотип-маркер для шапки (прозрачный фон);
  bg_dark.png, bg_light.png  — фоновые узоры для экрана входа;
  nav_<key>_light.png        — иконки разделов для тёмной темы (светлые);
  nav_<key>_dark.png         — иконки разделов для светлой темы (тёмные);
  kpi_<name>.png             — иконки KPI-карточек.

Запуск:  py assets_gen.py
"""

import math
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# ------------------------------------------------------------------ палитра
ORANGE = (242, 163, 60, 255)      # акцент FICSIT
ORANGE_D = (217, 119, 15, 255)    # тёмный оранжевый
TEAL = (55, 192, 200, 255)        # бирюзовый второй акцент
ICON_LIGHT = (232, 229, 223, 255)  # иконки для тёмной темы
ICON_DARK = (58, 64, 72, 255)      # иконки для светлой темы
ICON_ACTIVE = (26, 31, 36, 255)    # иконки на оранжевой (активной) вкладке
BG_DARK = (20, 23, 26, 255)
BG_LIGHT = (241, 237, 230, 255)

NAV_KEYS = ["dashboard", "dictionaries", "documents", "participants", "tracks",
            "schedule", "distribution", "reports", "terminal", "print"]

# Иконки для ролевых разделов: переиспользуют базовые формы.
NAV_SHAPES = {
    "teacher_track": "participants",
    "attendance": "schedule",
    "volunteers": "participants",
    "work_schedule": "schedule",
    "vol_participants": "participants",
    "vol_schedule": "schedule",
    "my_application": "documents",
    "my_schedule": "schedule",
}
NAV_KEYS = NAV_KEYS + list(NAV_SHAPES)


def _blank(size=48):
    return Image.new("RGBA", (size, size), (0, 0, 0, 0))


def _hexagon(cx, cy, r, rot=-90):
    return [(cx + r * math.cos(math.radians(rot + 60 * i)),
             cy + r * math.sin(math.radians(rot + 60 * i))) for i in range(6)]


# ------------------------------------------------------------------- иконки
def draw_icon(name, color):
    """Рисует иконку раздела 48x48 заданным цветом."""
    img = _blank()
    d = ImageDraw.Draw(img)
    w = 3

    if name == "dashboard":  # 2x2 плитки
        pad, gap = 9, 5
        cell = (48 - pad * 2 - gap) / 2
        for i in range(2):
            for j in range(2):
                x = pad + j * (cell + gap)
                y = pad + i * (cell + gap)
                d.rounded_rectangle([x, y, x + cell, y + cell], radius=3,
                                    outline=color, width=w)

    elif name == "dictionaries":  # книга
        d.rounded_rectangle([11, 8, 38, 40], radius=4, outline=color, width=w)
        d.line([18, 8, 18, 40], fill=color, width=w)
        d.line([24, 17, 34, 17], fill=color, width=2)
        d.line([24, 24, 34, 24], fill=color, width=2)
        d.line([24, 31, 34, 31], fill=color, width=2)

    elif name == "documents":  # страница с загнутым углом
        d.polygon([(12, 8), (30, 8), (38, 16), (38, 40), (12, 40)],
                  outline=color, width=w)
        d.line([30, 8, 30, 16], fill=color, width=w)
        d.line([30, 16, 38, 16], fill=color, width=w)
        d.line([18, 25, 32, 25], fill=color, width=2)
        d.line([18, 32, 32, 32], fill=color, width=2)

    elif name == "participants":  # человек
        d.ellipse([17, 9, 31, 23], outline=color, width=w)
        d.arc([9, 25, 39, 50], start=180, end=360, fill=color, width=w)

    elif name == "tracks":  # маршрут
        d.ellipse([8, 8, 18, 18], outline=color, width=w)
        d.ellipse([30, 30, 40, 40], outline=color, width=w)
        d.line([13, 18, 13, 35, 30, 35], fill=color, width=w, joint="curve")

    elif name == "schedule":  # календарь
        d.rounded_rectangle([8, 12, 40, 40], radius=4, outline=color, width=w)
        d.line([8, 20, 40, 20], fill=color, width=w)
        d.line([16, 8, 16, 16], fill=color, width=w)
        d.line([32, 8, 32, 16], fill=color, width=w)
        for x in (16, 24, 32):
            d.ellipse([x - 2, 26, x + 2, 30], fill=color)

    elif name == "distribution":  # ветвление
        d.ellipse([7, 20, 17, 30], outline=color, width=w)
        d.ellipse([32, 7, 41, 16], outline=color, width=w)
        d.ellipse([32, 32, 41, 41], outline=color, width=w)
        d.line([17, 25, 25, 25], fill=color, width=w)
        d.line([25, 25, 25, 11.5, 32, 11.5], fill=color, width=w, joint="curve")
        d.line([25, 25, 25, 36.5, 32, 36.5], fill=color, width=w, joint="curve")

    elif name == "reports":  # столбчатая диаграмма
        for x, top in ((12, 26), (21, 18), (30, 10)):
            d.rounded_rectangle([x, top, x + 7, 40], radius=2, fill=color)

    elif name == "terminal":  # >_
        d.rounded_rectangle([7, 9, 41, 39], radius=4, outline=color, width=w)
        d.line([14, 18, 21, 24, 14, 30], fill=color, width=w, joint="curve")
        d.line([25, 30, 34, 30], fill=color, width=w)

    elif name == "print":  # бейдж/пропуск
        d.rounded_rectangle([8, 11, 40, 37], radius=4, outline=color, width=w)
        d.ellipse([13, 17, 23, 27], outline=color, width=2)
        d.line([27, 18, 35, 18], fill=color, width=2)
        d.line([27, 24, 35, 24], fill=color, width=2)
        d.line([13, 31, 35, 31], fill=color, width=2)

    return img


# ------------------------------------------------------------------- логотип
def draw_logo(size=96, with_bg=False):
    """Логотип-маркер FICSIT: оранжевое шестиугольное кольцо с ядром."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if with_bg:
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 5, fill=BG_DARK)
    cx = cy = size / 2
    r = size * 0.36
    ring = _hexagon(cx, cy, r)
    d.polygon(ring, outline=ORANGE, width=max(3, size // 16))
    core = _hexagon(cx, cy, r * 0.42)
    d.polygon(core, fill=ORANGE)
    hole = _hexagon(cx, cy, r * 0.16)
    d.polygon(hole, fill=BG_DARK if with_bg else (0, 0, 0, 0))
    # бирюзовая метка-«искра» в углу
    d.ellipse([size * 0.72, size * 0.16, size * 0.84, size * 0.28], fill=TEAL)
    return img


# --------------------------------------------------------------------- фон
def draw_background(w=1600, h=1000, dark=True):
    """Фоновый узор: индустриальная сетка + диагональные полосы + знак FICSIT.

    Полупрозрачные элементы рисуются на отдельном слое и накладываются через
    ``alpha_composite`` — иначе ImageDraw затирает альфу, а не смешивает её.
    """
    base = BG_DARK if dark else BG_LIGHT
    img = Image.new("RGBA", (w, h), base)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    line = (255, 255, 255, 12) if dark else (0, 0, 0, 10)
    step = 48
    for x in range(0, w, step):
        d.line([x, 0, x, h], fill=line, width=1)
    for y in range(0, h, step):
        d.line([0, y, w, y], fill=line, width=1)

    # диагональные «предупреждающие» полосы (едва заметные)
    stripe = (242, 163, 60, 13) if dark else (217, 119, 15, 11)
    for x in range(-h, w, 150):
        d.line([x, h, x + h, 0], fill=stripe, width=22)

    # крупный водяной знак-шестиугольник
    mark = (242, 163, 60, 30) if dark else (217, 119, 15, 22)
    cx, cy, r = w - 320, h - 280, 220
    d.polygon(_hexagon(cx, cy, r), outline=mark, width=10)
    d.polygon(_hexagon(cx, cy, r * 0.42), outline=mark, width=6)

    return Image.alpha_composite(img, overlay)


# ------------------------------------------------------------------- запись
def main():
    os.makedirs(OUT, exist_ok=True)

    # иконка приложения (многоразмерный .ico + png)
    icon = draw_logo(256, with_bg=True)
    icon.save(os.path.join(OUT, "app_icon.png"))
    icon.save(os.path.join(OUT, "app.ico"),
              sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    # логотип для шапки
    draw_logo(96).save(os.path.join(OUT, "logo.png"))

    # фоны
    draw_background(dark=True).save(os.path.join(OUT, "bg_dark.png"))
    draw_background(dark=False).save(os.path.join(OUT, "bg_light.png"))

    # иконки разделов (светлая и тёмная версии) + активная (на оранжевом)
    for key in NAV_KEYS:
        shape = NAV_SHAPES.get(key, key)
        draw_icon(shape, ICON_LIGHT).save(os.path.join(OUT, f"nav_{key}_light.png"))
        draw_icon(shape, ICON_DARK).save(os.path.join(OUT, f"nav_{key}_dark.png"))
        draw_icon(shape, ICON_ACTIVE).save(os.path.join(OUT, f"nav_{key}_active.png"))

    # иконки KPI-карточек
    draw_icon("participants", ORANGE).save(os.path.join(OUT, "kpi_participants.png"))
    draw_icon("tracks", TEAL).save(os.path.join(OUT, "kpi_tracks.png"))
    draw_icon("schedule", ORANGE).save(os.path.join(OUT, "kpi_free.png"))
    draw_icon("distribution", ORANGE).save(os.path.join(OUT, "kpi_waitlist.png"))

    print("Ассеты созданы в:", OUT)
    for name in sorted(os.listdir(OUT)):
        print("  ", name)


if __name__ == "__main__":
    main()
