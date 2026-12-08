# -*- coding: utf-8 -*-
"""Вспомогательные виджеты: таблица данных, KPI-карточка, экспорт."""

import csv
import os
from tkinter import ttk, filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

import config
import settings
from config import (
    C_PANEL, C_MUTED, C_PRIMARY, C_BORDER,
)


def mode_color(color):
    """Возвращает один цвет (hex) из пары (светлая, тёмная) по текущей теме.

    Нужно для ttk-виджетов (Treeview), которые не понимают пары CustomTkinter.
    """
    if isinstance(color, (list, tuple)):
        return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]
    return color


def ui_font(size=13, weight="normal", family=None):
    """Единая точка создания шрифтов интерфейса (пункт ТЗ 14).

    Учитывает выбранные пользователем семейство и базовый размер: все размеры
    масштабируются относительно базовых 13 pt.
    """
    fam = family or settings.get("font_family")
    try:
        base = float(settings.get("font_size") or 13)
    except (TypeError, ValueError):
        base = 13.0
    scaled = max(8, round(size * base / 13.0))
    return ctk.CTkFont(family=fam, size=scaled, weight=weight)


# ------------------------------------------------------------------ стили ttk
def style_treeview(is_dark: bool):
    """Настраивает ttk-таблицы под текущую тему (light/dark) и палитру."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    bg = mode_color(config.C_PANEL)
    fg = mode_color(config.C_TEXT)
    sel_bg = mode_color(config.C_PRIMARY)
    head_bg = mode_color(config.C_PANEL_2)
    border = mode_color(config.C_BORDER)
    sel_fg = "#ffffff" if is_dark else "#ffffff"
    style.configure(
        "Treeview",
        background=bg, fieldbackground=bg, foreground=fg,
        rowheight=28, borderwidth=0, relief="flat",
        bordercolor=border, lightcolor=border, darkcolor=border,
        font=("Segoe UI", 10),
    )
    style.map("Treeview", background=[("selected", sel_bg)], foreground=[("selected", sel_fg)])
    style.configure(
        "Treeview.Heading",
        background=head_bg, foreground=fg, relief="flat",
        bordercolor=border, lightcolor=border, darkcolor=border,
        font=("Segoe UI", 10, "bold"),
    )
    style.map("Treeview.Heading", background=[("active", head_bg)])
    style.configure("Vertical.TScrollbar", background=head_bg, troughcolor=bg,
                    bordercolor=border, arrowcolor=fg, borderwidth=0)
    style.configure("Horizontal.TScrollbar", background=head_bg, troughcolor=bg,
                    bordercolor=border, arrowcolor=fg, borderwidth=0)


# ---------------------------------------------------- раскладка / горячие клавиши
# На Windows Tk при включённой русской раскладке присылает для сочетаний
# Ctrl+буква keysym вида "Cyrillic_es" вместо латинского "c". Из-за этого
# стандартные Ctrl+C / Ctrl+V / Ctrl+X / Ctrl+A / Ctrl+Z / Ctrl+Y перестают
# работать, хотя в латинской раскладке те же клавиши работают.
#
# Ниже — карта «кириллический keysym → физическая клавиша QWERTY». По ней мы
# повторно вызываем нужное действие (копирование, вставку и т. п.), поэтому
# приложение остаётся полностью работоспособным в любой раскладке.
_CYRILLIC_TO_LATIN = {
    "Cyrillic_io": "`",
    "Cyrillic_shorti": "q", "Cyrillic_tse": "w", "Cyrillic_u": "e",
    "Cyrillic_ka": "r", "Cyrillic_ie": "t", "Cyrillic_en": "y",
    "Cyrillic_ghe": "u", "Cyrillic_sha": "i", "Cyrillic_shcha": "o",
    "Cyrillic_ze": "p", "Cyrillic_ha": "[", "Cyrillic_hardsign": "]",
    "Cyrillic_ef": "a", "Cyrillic_yeru": "s", "Cyrillic_ve": "d",
    "Cyrillic_a": "f", "Cyrillic_pe": "g", "Cyrillic_er": "h",
    "Cyrillic_o": "j", "Cyrillic_el": "k", "Cyrillic_de": "l",
    "Cyrillic_zhe": ";", "Cyrillic_e": "'",
    "Cyrillic_ya": "z", "Cyrillic_che": "x", "Cyrillic_es": "c",
    "Cyrillic_em": "v", "Cyrillic_i": "b", "Cyrillic_te": "n",
    "Cyrillic_softsign": "m", "Cyrillic_be": ",", "Cyrillic_yu": ".",
}

# Физическая клавиша → стандартное виртуальное событие Tk.
_CTRL_VIRTUAL = {
    "c": "<<Copy>>", "v": "<<Paste>>", "x": "<<Cut>>",
    "a": "<<SelectAll>>", "z": "<<Undo>>", "y": "<<Redo>>",
}

# Коды физических клавиш (на Windows event.keycode — это виртуальный код VK).
# Они одинаковы для любой раскладки, поэтому это основной, самый надёжный путь:
# при русской раскладке клавиша «С» присылает keysym "Cyrillic_es", а keycode
# остаётся 67 (VK_C).
_CTRL_KEYCODE = {
    67: "c",  # VK_C  — копировать
    86: "v",  # VK_V  — вставить
    88: "x",  # VK_X  — вырезать
    65: "a",  # VK_A  — выделить всё
    90: "z",  # VK_Z  — отменить
    89: "y",  # VK_Y  — повторить
}


def _on_control_key(event):
    """Повторяет Ctrl-сочетание, если оно набрано в нелатинской раскладке."""
    keysym = getattr(event, "keysym", None)
    # Если раскладка уже дала ЛАТИНСКИЙ keysym (c/v/x/a/z/y), сочетание
    # обработает сам Tk. Не вмешиваемся — иначе, например, на английской
    # раскладке вставка/копирование сработали бы дважды (родное событие +
    # сгенерированное нами).
    if keysym in _CTRL_VIRTUAL:
        return None
    # 1) По коду физической клавиши — не зависит от раскладки (основной путь).
    latin = _CTRL_KEYCODE.get(getattr(event, "keycode", None))
    # 2) Запасной путь — по keysym (для ОС/раскладок с другим нумерованием кодов).
    if latin is None:
        latin = _CYRILLIC_TO_LATIN.get(keysym)
    if latin is None:
        latin = _CYRILLIC_TO_LATIN.get(str(keysym).capitalize())
    if latin is None:
        return None
    virtual = _CTRL_VIRTUAL.get(latin)
    if virtual is None:
        return None
    try:
        event.widget.event_generate(virtual)
    except Exception:  # noqa: BLE001 — нет биндинга у этого виджета: просто пропускаем
        return None
    return "break"


def enable_layout_independent_hotkeys(root):
    """Делает Ctrl+C/V/X/A/Z (копирование/вставка/выделение) рабочими
    при любой раскладке, включая русскую."""
    root.bind_all("<Control-KeyPress>", _on_control_key, add="+")


# ------------------------------------------------------------------ сортировка
def sort_key(value):
    """Ключ сортировки: числа — численно, пустые — в конец, строки — без регистра."""
    if value is None or value == "":
        return (2, "")
    text = str(value).strip().replace(",", ".")
    try:
        return (0, float(text))
    except ValueError:
        return (1, text.lower())


# ------------------------------------------------------------------ DataTable
class DataTable(ctk.CTkFrame):
    """Табличный вывод на базе ttk.Treeview с прокруткой, сортировкой по столбцам
    и поддержкой «скрытых» колонок (значения хранятся, но не показываются)."""

    def __init__(self, master, height=12, on_double_click=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.columns = []
        self.rows = []
        self.row_tags = []
        self.hidden = set()
        self._sort_col = None
        self._sort_desc = False
        self.tree = ttk.Treeview(self, show="headings", height=height, selectmode="browse")
        self.vs = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.hs = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.vs.set, xscrollcommand=self.hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.vs.grid(row=0, column=1, sticky="ns")
        self.hs.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        if on_double_click:
            self.tree.bind("<Double-1>", lambda e: on_double_click())

    def set_data(self, columns, rows, row_tags=None, hidden=None):
        self.columns = list(columns)
        self.rows = [list(r) for r in rows]
        self.row_tags = list(row_tags) if row_tags else [""] * len(self.rows)
        if hidden is not None:
            self.hidden = set(hidden)
        self._sort_col = None
        self._sort_desc = False
        self._render()

    def _render(self):
        tree = self.tree
        tree.tag_configure("err", foreground=mode_color(config.C_ERROR))
        tree.tag_configure("warn", foreground=mode_color(config.C_WARNING))
        tree.tag_configure("ok", foreground=mode_color(config.C_SUCCESS))
        tree.delete(*tree.get_children())
        visible = [i for i, name in enumerate(self.columns) if name not in self.hidden]
        keys = [str(i) for i in range(len(visible))]
        tree.configure(columns=keys)
        for j, col in enumerate(visible):
            arrow = ""
            if self._sort_col == col:
                arrow = " \u25bc" if self._sort_desc else " \u25b2"
            tree.heading(keys[j], text=str(self.columns[col]) + arrow,
                         command=lambda k=col: self._sort_by(k))
            tree.column(keys[j], width=max(90, min(260, 9 * len(str(self.columns[col])) + 60)),
                        anchor="w", stretch=True)
        for idx, row in enumerate(self.rows):
            tag = self.row_tags[idx] if idx < len(self.row_tags) else ""
            tree.insert("", "end", values=[fmt_cell(row[i]) for i in visible],
                        tags=(tag,) if tag else ())

    def _sort_by(self, col):
        if self._sort_col == col:
            self._sort_desc = not self._sort_desc
        else:
            self._sort_col = col
            self._sort_desc = False
        order = sorted(range(len(self.rows)), key=lambda i: sort_key(self.rows[i][col]),
                       reverse=self._sort_desc)
        self.rows = [self.rows[i] for i in order]
        self.row_tags = [self.row_tags[i] for i in order]
        self._render()

    def clear(self):
        self.set_data([], [])

    def selected_row(self):
        sel = self.tree.selection()
        if not sel:
            return None
        values = self.tree.item(sel[0], "values")
        return values

    def selected_index(self):
        sel = self.tree.selection()
        if not sel:
            return None
        children = self.tree.get_children()
        return children.index(sel[0])

    def selected_full_row(self):
        """Возвращает строку целиком, включая скрытые колонки."""
        idx = self.selected_index()
        return None if idx is None else self.rows[idx]


# ---------------------------------------------------------------------- Card
class Card(ctk.CTkFrame):
    """KPI-карточка: подпись + крупное значение (+ необязательная иконка)."""

    def __init__(self, master, title, value="—", accent=C_PRIMARY, icon=None, **kwargs):
        super().__init__(master, fg_color=C_PANEL, corner_radius=14,
                         border_width=1, border_color=C_BORDER, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.lbl_title = ctk.CTkLabel(self, text=title, text_color=C_MUTED,
                                      font=ui_font(size=13))
        self.lbl_title.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 0))
        self.lbl_value = ctk.CTkLabel(self, text=str(value), text_color=accent,
                                      font=ui_font(size=30, weight="bold"))
        self.lbl_value.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))
        if icon is not None:
            ctk.CTkLabel(self, text="", image=icon
                         ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(0, 16))

    def set_value(self, value, accent=None):
        self.lbl_value.configure(text=str(value))
        if accent is not None:
            self.lbl_value.configure(text_color=accent)


# -------------------------------------------------------------------- helpers
def fmt_cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "да" if value else "нет"
    return str(value)


def export_csv(parent, columns, rows, default_name="export.csv"):
    """Сохраняет таблицу в CSV (клиентский экспорт)."""
    if not rows:
        messagebox.showinfo("Экспорт", "Нет данных для экспорта.", parent=parent)
        return
    path = filedialog.asksaveasfilename(
        parent=parent, title="Сохранить как CSV", defaultextension=".csv",
        initialfile=default_name, filetypes=[("CSV", "*.csv"), ("Все файлы", "*.*")],
    )
    if not path:
        return
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(columns)
            writer.writerows(rows)
        messagebox.showinfo("Экспорт", f"Сохранено:\n{path}", parent=parent)
    except OSError as exc:
        messagebox.showerror("Экспорт", f"Не удалось сохранить файл:\n{exc}", parent=parent)


# ------------------------------------------------------------------ экспорт PDF
# Печать таблиц/отчётов в PDF (аддитивно; отдельная функция, экспорт CSV выше
# не затронут). Рендер страниц A4-альбомной ориентации идёт через Pillow, поэтому
# не требуется дополнительных зависимостей.
_PDF_CANDS = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    r"/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_PDF_CANDS_BOLD = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\DejaVuSans-Bold.ttf",
    r"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
# Размер страницы A4 в альбомной ориентации при 150 dpi.
PDF_PAGE = (1754, 1241)


def _pdf_font(size, bold=False):
    for path in (_PDF_CANDS_BOLD if bold else _PDF_CANDS):
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size)
    except TypeError:  # старые версии Pillow
        return ImageFont.load_default()


def _text_w(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def _fit(draw, text, max_w, font):
    """Обрезает текст с многоточием по ширине колонки."""
    text = "" if text is None else str(text)
    if _text_w(draw, text, font) <= max_w:
        return text
    ell = "…"
    while text and _text_w(draw, text + ell, font) > max_w:
        text = text[:-1]
    return text + ell


def render_table_pages(title, columns, rows, page=PDF_PAGE):
    """Рисует таблицу на страницах (Pillow Image), постранично по высоте A4."""
    width, height = page
    margin = 40
    font_title = _pdf_font(30, bold=True)
    font_head = _pdf_font(18, bold=True)
    font_cell = _pdf_font(16)
    row_h, head_h = 26, 32

    cols = list(columns)
    data = [list(r) for r in rows]
    usable = width - 2 * margin
    widths = []
    for j, name in enumerate(cols):
        longest = len(str(name))
        for r in data[:300]:
            if j < len(r):
                longest = max(longest, len(fmt_cell(r[j])))
        widths.append(max(60, min(360, 9 * longest + 24)))
    total = sum(widths) or 1
    if total > usable:
        factor = usable / total
        widths = [max(48, int(w * factor)) for w in widths]
    table_w = sum(widths)

    pages = []
    idx, n = 0, len(data)
    while True:
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)
        draw.text((margin, margin), title, fill=(20, 23, 26), font=font_title)
        y = margin + 52
        draw.rectangle([margin, y, margin + table_w, y + head_h], fill=(38, 44, 51))
        x = margin
        for j, name in enumerate(cols):
            draw.text((x + 6, y + 7), _fit(draw, name, widths[j] - 12, font_head),
                      fill="white", font=font_head)
            x += widths[j]
        y += head_h
        r = 0
        while idx < n and y + row_h <= height - margin:
            row = data[idx]
            fill = (255, 255, 255) if r % 2 == 0 else (242, 240, 236)
            draw.rectangle([margin, y, margin + table_w, y + row_h], fill=fill)
            x = margin
            for j in range(len(cols)):
                val = fmt_cell(row[j]) if j < len(row) else ""
                draw.text((x + 6, y + 5), _fit(draw, val, widths[j] - 12, font_cell),
                          fill=(27, 31, 35), font=font_cell)
                x += widths[j]
            y += row_h
            idx += 1
            r += 1
        # подпись страницы
        draw.text((margin, height - margin + 2), f"Стр. {len(pages) + 1}",
                  fill=(120, 128, 137), font=font_cell)
        pages.append(img)
        if idx >= n:
            break
    return pages


def export_pdf(parent, columns, rows, title="Отчёт", default_name="отчёт.pdf"):
    """Сохраняет таблицу в PDF (постранично). Аналог export_csv для печати."""
    if not rows:
        messagebox.showinfo("Печать", "Нет данных для печати.", parent=parent)
        return
    path = filedialog.asksaveasfilename(
        parent=parent, title="Сохранить в PDF", defaultextension=".pdf",
        initialfile=default_name, filetypes=[("PDF", "*.pdf"), ("Все файлы", "*.*")],
    )
    if not path:
        return
    try:
        pages = render_table_pages(title, columns, rows)
        pages[0].save(path, "PDF", save_all=True, append_images=pages[1:],
                      resolution=150)
        messagebox.showinfo("Печать", f"Сохранено:\n{path}", parent=parent)
    except Exception as exc:  # noqa: BLE001 — показываем пользователю понятный текст
        messagebox.showerror("Печать", f"Не удалось сохранить PDF:\n{exc}",
                             parent=parent)


def row_tag_for_status(status):
    s = (status or "").strip().lower()
    if s == "одобрена":
        return "ok"
    if s in ("на рассмотрении", "в листе ожидания"):
        return "warn"
    if s == "отклонена":
        return "err"
    return ""


def consent_tag(value):
    return "err" if str(value).strip() == "Нет" else ""
