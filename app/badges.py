# -*- coding: utf-8 -*-
"""Генерация бейджей для IT-Школы (участники, преподаватели, волонтёры).

Пункт ТЗ «Напечатать бейджи для участников, преподавателей и волонтёров».

Бейджи рисуются программно (Pillow) в стиле FICSIT и сохраняются одним
многостраничным PDF (по одному бейджу на страницу) — готово к печати.
Дополнительных зависимостей не требуется: используется тот же Pillow, что и
для ассетов приложения.

Модуль полностью самостоятельный и ничего в существующей логике не меняет.
"""

import os

from PIL import Image, ImageDraw, ImageFont

# Размер одного бейджа (горизонтальный пропуск, ~110×70 мм при 150 dpi).
CARD_W, CARD_H = 660, 420

# Палитра FICSIT (совпадает с интерфейсом приложения).
BG = (20, 23, 26)
ORANGE = (242, 163, 60)
TEAL = (55, 192, 200)
TEXT = (232, 229, 223)
MUTED = (152, 161, 169)
PANEL = (29, 34, 39)

_FONTS = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    r"/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_FONTS_BOLD = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\DejaVuSans-Bold.ttf",
    r"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _font(size, bold=False):
    for path in (_FONTS_BOLD if bold else _FONTS):
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _hexagon(cx, cy, r, rot=-90):
    import math
    return [(cx + r * math.cos(math.radians(rot + 60 * i)),
             cy + r * math.sin(math.radians(rot + 60 * i))) for i in range(6)]


def _fit(draw, text, max_w, font):
    text = "" if text is None else str(text)
    if draw.textlength(text, font=font) <= max_w:
        return text
    ell = "…"
    while text and draw.textlength(text + ell, font=font) > max_w:
        text = text[:-1]
    return text + ell


def _draw_barcode(draw, x, y, w, h, code):
    """Простой штрих-код из символов кода (без внешних библиотек)."""
    bits = "".join(format(ord(ch) % 64, "06b") for ch in str(code))
    if not bits:
        bits = "101010"
    unit = w / (len(bits) * 2 - 1)
    px = x
    for i, bit in enumerate(bits):
        if bit == "1":
            draw.rectangle([px, y, px + unit, y + h], fill=TEXT)
        px += unit * 2


def make_badge(role_title, fio, lines, code, accent=ORANGE):
    """Рисует один бейдж и возвращает ``PIL.Image`` (RGB).

    :param role_title: подпись роли («УЧАСТНИК», «ПРЕПОДАВАТЕЛЬ», «ВОЛОНТЁР»)
    :param fio: ФИО крупным шрифтом
    :param lines: список дополнительных строк (класс/город/трек и т. п.)
    :param code: идентификатор для штрих-кода (например, ``S-0001``)
    :param accent: акцентный цвет бейджа
    """
    img = Image.new("RGB", (CARD_W, CARD_H), BG)
    d = ImageDraw.Draw(img)

    # Верхняя акцентная полоса и рамка.
    d.rectangle([0, 0, CARD_W, 10], fill=accent)
    d.rectangle([0, 0, CARD_W - 1, CARD_H - 1], outline=(57, 65, 74), width=2)

    # Логотип-шестиугольник FICSIT.
    cx, cy = 74, 92
    d.polygon(_hexagon(cx, cy, 38), outline=accent, width=7)
    d.polygon(_hexagon(cx, cy, 16), fill=accent)

    # Название школы и подпись роли.
    d.text((132, 62), "IT-ШКОЛА", fill=TEXT, font=_font(34, bold=True))
    d.text((134, 104), role_title, fill=accent, font=_font(20, bold=True))

    # ФИО.
    fio_font = _font(40, bold=True)
    d.text((48, 176), _fit(d, fio, CARD_W - 96, fio_font), fill=TEXT, font=fio_font)

    # Дополнительные строки.
    y = 240
    for line in lines[:3]:
        if line:
            d.text((48, y), _fit(d, line, CARD_W - 96, _font(22)), fill=MUTED,
                   font=_font(22))
        y += 34

    # Штрих-код и код внизу.
    _draw_barcode(d, 48, CARD_H - 70, 360, 34, code)
    d.text((48, CARD_H - 30), str(code), fill=MUTED, font=_font(18))
    d.text((CARD_W - 210, CARD_H - 40), "IT-SCHOOL", fill=accent,
           font=_font(24, bold=True))

    return img


def save_badges_pdf(path, badges):
    """Сохраняет список бейджей (PIL.Image) в один многостраничный PDF."""
    if not badges:
        raise ValueError("Нет бейджей для сохранения")
    badges[0].save(path, "PDF", save_all=True, append_images=badges[1:],
                   resolution=150)
    return path


def save_badge_png(path, badge):
    """Сохраняет одиночный бейдж в PNG (для предпросмотра)."""
    badge.save(path, "PNG")
    return path


# --------------------------------------------------------------------- данные
# Подписи ролей и акценты для разных типов бейджей.
ROLE_STYLE = {
    "participant": ("УЧАСТНИК", ORANGE, "S"),
    "teacher": ("ПРЕПОДАВАТЕЛЬ", TEAL, "T"),
    "volunteer": ("ВОЛОНТЁР", ORANGE, "V"),
}


def build_badges(kind, rows):
    """Строит бейджи по строкам запроса и типу (participant/teacher/volunteer).

    :param kind: ``"participant"``, ``"teacher"`` или ``"volunteer"``
    :param rows: строки из соответствующих SQL-запросов (см. queries.py)
    :return: список ``PIL.Image``
    """
    title, accent, prefix = ROLE_STYLE.get(kind, ("УЧАСТНИК", ORANGE, "X"))
    badges = []
    for row in rows:
        rid = row[0]
        fio = row[1]
        if kind == "participant":
            # ID, ФИО, Класс, Уч_заведение, Город, Трек
            lines = [f"{row[2]} класс · {row[3]}", f"г. {row[4]}", f"Трек: {row[5]}"]
        elif kind == "teacher":
            lines = [f"Трек: {row[2]}"]
        elif kind == "volunteer":
            lines = [f"{row[2]} курс", f"Трек: {row[3]}"]
        else:
            lines = [f"{c}" for c in row[2:]]
        badges.append(make_badge(title, fio, lines, f"{prefix}-{int(rid):04d}", accent))
    return badges
