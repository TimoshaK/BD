# -*- coding: utf-8 -*-
"""Загрузка сгенерированных ассетов (стиль FICSIT) с кэшированием.

Ассеты создаёт скрипт ``assets_gen.py`` в папке ``assets/``. Если файла нет,
функции возвращают ``None`` — интерфейс просто остаётся без картинки.
"""

import os

import customtkinter as ctk
from PIL import Image

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
_cache = {}


def path(name):
    return os.path.join(_DIR, name)


def exists(name):
    return os.path.isfile(path(name))


def _open(name):
    try:
        return Image.open(path(name)).convert("RGBA")
    except (OSError, ValueError):
        return None


def image(name, size=None):
    """``CTkImage`` из одного файла (или ``None``, если файла нет)."""
    key = ("one", name, size)
    if key in _cache:
        return _cache[key]
    img = _open(name)
    ctkimg = None
    if img is not None:
        ctkimg = ctk.CTkImage(light_image=img, dark_image=img, size=size or img.size)
    _cache[key] = ctkimg
    return ctkimg


def themed(light_name, dark_name, size=None):
    """``CTkImage`` с разными картинками для светлой и тёмной темы."""
    key = ("two", light_name, dark_name, size)
    if key in _cache:
        return _cache[key]
    light = _open(light_name)
    dark = _open(dark_name)
    ctkimg = None
    if light is not None or dark is not None:
        light = light or dark
        dark = dark or light
        ctkimg = ctk.CTkImage(light_image=light, dark_image=dark, size=size or light.size)
    _cache[key] = ctkimg
    return ctkimg


def nav_icon(key, size=(18, 18)):
    """Иконка раздела для неактивной вкладки (учитывает тему)."""
    return themed(f"nav_{key}_dark.png", f"nav_{key}_light.png", size)


def nav_icon_active(key, size=(18, 18)):
    """Иконка раздела для активной (оранжевой) вкладки."""
    return image(f"nav_{key}_active.png", size)
