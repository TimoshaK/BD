# -*- coding: utf-8 -*-
"""Пользовательские настройки приложения (пункт ТЗ 14) и палитры (пункт ТЗ 15).

Хранятся в JSON-файле рядом с приложением и применяются при старте:
тема (светлая/тёмная), палитра/фон, шрифт и его размер, язык интерфейса.

Палитра задаёт полный набор цветов (фон, панели, текст, акценты). Функция
``apply_palette()`` подменяет цвета в модуле :mod:`config` — на месте, чтобы
все уже импортировавшие ``C_*`` модули увидели изменения.

Модуль намеренно не зависит от customtkinter.
"""

import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_settings.json")
_THEMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes")

DEFAULTS = {
    "appearance": "dark",            # light | dark
    "palette": "FICSIT",             # см. PALETTES — задаёт фон и акценты
    "font_family": "Segoe UI",       # семейство шрифта интерфейса
    "font_size": 13,                 # базовый размер (остальные масштабируются)
    "language": "ru",                # ru | en
}

# Палитры (пункт ТЗ 14/15). У каждой — цвета для светлой и тёмной темы,
# а также акцентная схема CustomTkinter ("ficsit" — собственная тема в themes/).
PALETTES = {
    "FICSIT": {
        "accent": "ficsit",
        "light": {
            "bg": "#f1ede6", "panel": "#ffffff", "panel2": "#e7e1d6", "header": "#ffffff",
            "text": "#1b1f23", "muted": "#6b7280", "primary": "#d9770f",
            "primary_hover": "#b8620b", "success": "#3e8e41", "warning": "#b7791f",
            "error": "#c0392b", "border": "#d6cfc0", "accent2": "#0e7490",
        },
        "dark": {
            "bg": "#14171a", "panel": "#1d2227", "panel2": "#262c33", "header": "#1a1f24",
            "text": "#e8e5df", "muted": "#98a1a9", "primary": "#f2a33c",
            "primary_hover": "#ffb84d", "success": "#7bc950", "warning": "#f5c542",
            "error": "#ff6b6b", "border": "#39414a", "accent2": "#37c0c8",
        },
    },
    "Классика": {
        "accent": "blue",
        "light": {
            "bg": "#eef1f7", "panel": "#ffffff", "panel2": "#e6eaf3", "header": "#ffffff",
            "text": "#1f2937", "muted": "#64748b", "primary": "#2563eb",
            "primary_hover": "#1d4ed8", "success": "#15803d", "warning": "#b45309",
            "error": "#b91c1c", "border": "#d6dce8", "accent2": "#0891b2",
        },
        "dark": {
            "bg": "#171b22", "panel": "#232a36", "panel2": "#2c3442", "header": "#1c222b",
            "text": "#e8ecf4", "muted": "#94a3b8", "primary": "#3b82f6",
            "primary_hover": "#60a5fa", "success": "#22c55e", "warning": "#f59e0b",
            "error": "#ef4444", "border": "#3a4353", "accent2": "#22d3ee",
        },
    },
    "Изумруд": {
        "accent": "green",
        "light": {
            "bg": "#e8f5ec", "panel": "#ffffff", "panel2": "#dcefe1", "header": "#ffffff",
            "text": "#14251b", "muted": "#5b7568", "primary": "#1f9d55",
            "primary_hover": "#157f43", "success": "#15803d", "warning": "#b45309",
            "error": "#b91c1c", "border": "#cfe4d6", "accent2": "#0f766e",
        },
        "dark": {
            "bg": "#111b15", "panel": "#1b2a21", "panel2": "#233a2d", "header": "#16241c",
            "text": "#e4f1e8", "muted": "#8fb09d", "primary": "#34d399",
            "primary_hover": "#6ee7b7", "success": "#22c55e", "warning": "#f59e0b",
            "error": "#ef4444", "border": "#2f4a3a", "accent2": "#2dd4bf",
        },
    },
    "Янтарь": {
        "accent": "gold",
        "light": {
            "bg": "#f7f0e3", "panel": "#ffffff", "panel2": "#efe3cc", "header": "#ffffff",
            "text": "#2b2110", "muted": "#7a6a4f", "primary": "#b7791f",
            "primary_hover": "#96631a", "success": "#15803d", "warning": "#b45309",
            "error": "#b91c1c", "border": "#e6d6b8", "accent2": "#0e7490",
        },
        "dark": {
            "bg": "#1d1810", "panel": "#2a2317", "panel2": "#362d1e", "header": "#241d13",
            "text": "#f0e8d8", "muted": "#b3a488", "primary": "#f0b429",
            "primary_hover": "#fcd34d", "success": "#22c55e", "warning": "#f59e0b",
            "error": "#ef4444", "border": "#453a26", "accent2": "#22d3ee",
        },
    },
    "Графит": {
        "accent": "dark-blue",
        "light": {
            "bg": "#e9eaee", "panel": "#ffffff", "panel2": "#dfe1e7", "header": "#ffffff",
            "text": "#1b1e24", "muted": "#626873", "primary": "#475569",
            "primary_hover": "#334155", "success": "#15803d", "warning": "#b45309",
            "error": "#b91c1c", "border": "#ced1d9", "accent2": "#0e7490",
        },
        "dark": {
            "bg": "#111318", "panel": "#1b1e24", "panel2": "#23272f", "header": "#16191f",
            "text": "#e6e8ec", "muted": "#9aa1ad", "primary": "#94a3b8",
            "primary_hover": "#cbd5e1", "success": "#22c55e", "warning": "#f59e0b",
            "error": "#ef4444", "border": "#333944", "accent2": "#22d3ee",
        },
    },
}

# Ключ палитры -> имя атрибута в модуле config.
_COLOR_ATTRS = {
    "bg": "C_BG", "panel": "C_PANEL", "panel2": "C_PANEL_2", "header": "C_HEADER",
    "text": "C_TEXT", "muted": "C_MUTED", "primary": "C_PRIMARY",
    "primary_hover": "C_PRIMARY_HOVER", "success": "C_SUCCESS", "warning": "C_WARNING",
    "error": "C_ERROR", "border": "C_BORDER", "accent2": "C_ACCENT2",
}

FONT_FAMILIES = ["Segoe UI", "Roboto", "Consolas", "Arial", "Verdana", "Times New Roman"]
FONT_SIZES = [11, 12, 13, 14, 15, 16, 18]
LANGUAGES = {"ru": "Русский", "en": "English"}

_state = dict(DEFAULTS)


def load():
    """Загружает настройки из файла (отсутствующие — по умолчанию)."""
    global _state
    _state = dict(DEFAULTS)
    try:
        with open(_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for key in DEFAULTS:
                if key in data:
                    _state[key] = data[key]
    except (OSError, ValueError):
        pass
    apply_palette()
    return _state


def save():
    try:
        with open(_PATH, "w", encoding="utf-8") as f:
            json.dump(_state, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def get(key, default=None):
    return _state.get(key, DEFAULTS.get(key, default))


def set_value(key, value):  # noqa: A001 — короткое понятное имя
    _state[key] = value


def update(mapping):
    _state.update(mapping)


def reset():
    _state.clear()
    _state.update(DEFAULTS)
    apply_palette()
    save()


def palette():
    return PALETTES.get(get("palette"), PALETTES["FICSIT"])


def apply_palette():
    """Переносит цвета выбранной палитры в модуль :mod:`config` (на месте)."""
    import config

    pal = palette()
    for key, attr in _COLOR_ATTRS.items():
        lst = getattr(config, attr, None)
        light, dark = pal["light"][key], pal["dark"][key]
        if isinstance(lst, list):
            lst[0], lst[1] = light, dark
        else:  # на всякий случай, если атрибут ещё не список
            setattr(config, attr, [light, dark])
    config.ACTIVE_PALETTE = get("palette")


def bg_color():
    """Цвет фона (светлая, тёмная) по выбранной палитре."""
    return palette()["light"]["bg"], palette()["dark"]["bg"]


def accent_theme():
    """Акцентная схема CustomTkinter: имя встроенной темы или путь к своей."""
    name = palette().get("accent", "blue")
    if name == "ficsit":
        return os.path.join(_THEMES_DIR, "ficsit.json")
    return name
