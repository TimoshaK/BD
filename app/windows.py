# -*- coding: utf-8 -*-
"""Служебные окна приложения (Фаза 2).

  * HelpWindow          — «Справка»: руководство пользователя и «О программе» (ТЗ 5);
  * MiscWindow          — «Разное»: «Настройка» и «Сменить пароль» (ТЗ 6);
  * SettingsWindow      — настройка темы, фона, шрифта, размера и языка (ТЗ 14);
  * ChangePasswordDialog— смена пароля учётной записи приложения (ТЗ 6).
"""

import os
from tkinter import messagebox

import customtkinter as ctk

import auth
import settings
from config import (
    C_PANEL, C_PANEL_2, C_TEXT, C_MUTED, C_PRIMARY, C_PRIMARY_HOVER, C_ERROR,
)
from i18n import tr
from widgets import ui_font

APP_VERSION = "2.0 (Фаза 2)"


# ==================================================================== Справка
class HelpWindow(ctk.CTkToplevel):
    """Окно «Справка» с двумя разделами: руководство и «О программе»."""

    GUIDE = {
        "ru": (
            "1. Вход в систему\n"
            "   • Подключение к СУБД: хост 127.0.0.1, порт 5433, база IT-SCHOOL,\n"
            "     пользователь admin_itschool.\n"
            "   • Учётная запись приложения: admin / admin_pass.\n\n"
            "2. Навигация\n"
            "   Разделы переключаются вкладками сверху. Набор вкладок зависит от роли.\n\n"
            "3. Справочники\n"
            "   Слева — список таблиц (справочники и промежуточные таблицы).\n"
            "   Кнопки: Добавить / Изменить / Удалить, поиск и экспорт в CSV.\n"
            "   Сортировка — щелчок по заголовку столбца.\n\n"
            "4. Документы\n"
            "   Выберите готовый документ или измените текст запроса и нажмите\n"
            "   «Выполнить» (Ctrl+Enter). Результат можно экспортировать в файл.\n\n"
            "5. Разное\n"
            "   «Настройка» — тема, палитра (FICSIT и другие), шрифт, размер и язык.\n"
            "   «Сменить пароль» — смена пароля учётной записи приложения.\n"
            "   «Учётные записи» (администратор) — создать персональные логины для\n"
            "   всех школьников, преподавателей и волонтёров (файл credentials.csv).\n\n"
            "6. Горячие клавиши\n"
            "   Ctrl+C / Ctrl+V / Ctrl+X / Ctrl+A — работают в любой раскладке.\n"
            "   Ctrl+Enter — выполнить запрос, F5 — обновить раздел, Esc — закрыть окно."
        ),
        "en": (
            "1. Sign in\n"
            "   • Database: host 127.0.0.1, port 5433, database IT-SCHOOL,\n"
            "     user admin_itschool.\n"
            "   • Application account: admin / admin_pass.\n\n"
            "2. Navigation\n"
            "   Switch sections with the tabs on top. Available tabs depend on the role.\n\n"
            "3. Dictionaries\n"
            "   The list of tables is on the left. Buttons: Add / Edit / Delete,\n"
            "   search and CSV export. Sorting — click a column header.\n\n"
            "4. Documents\n"
            "   Pick a ready document or edit the query and press Run (Ctrl+Enter).\n"
            "   The result can be exported to a file.\n\n"
            "5. Misc\n"
            "   Settings — theme, palette (FICSIT and others), font, size and language.\n"
            "   Change password — change the application account password.\n"
            "   User accounts (administrator) — create personal logins for all\n"
            "   students, teachers and volunteers (credentials.csv file).\n\n"
            "6. Hotkeys\n"
            "   Ctrl+C / Ctrl+V / Ctrl+X / Ctrl+A work in any keyboard layout.\n"
            "   Ctrl+Enter — run, F5 — refresh, Esc — close the window."
        ),
    }

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title(tr("help.title"))
        self.geometry("620x560")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.after(60, self.lift)
        self.transient(app)

        tabs = ctk.CTkTabview(self, fg_color=C_PANEL)
        tabs.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        tabs.add(tr("help.guide"))
        tabs.add(tr("help.about"))

        guide = tabs.tab(tr("help.guide"))
        guide.grid_columnconfigure(0, weight=1)
        guide.grid_rowconfigure(0, weight=1)
        box = ctk.CTkTextbox(guide, font=ui_font(size=13, family="Consolas"), wrap="word")
        box.grid(row=0, column=0, sticky="nsew")
        box.insert("1.0", self.GUIDE.get(self.app.lang, self.GUIDE["ru"]))
        box.configure(state="disabled")

        about = tabs.tab(tr("help.about"))
        about.grid_columnconfigure(0, weight=1)
        info = (
            f"{tr('app.brand')}\n\n"
            f"Версия: {APP_VERSION}\n"
            f"Назначение: учёт участников IT-Школы, треки, заявки, расписание.\n"
            f"СУБД: PostgreSQL 18, база «IT-SCHOOL».\n"
            f"Интерфейс: Python + CustomTkinter (Tk 8.6), стиль FICSIT.\n\n"
            f"Пароли учётных записей хранятся в виде хеша PBKDF2-HMAC-SHA256.\n"
            f"Ролевая модель: администратор, преподаватель, координатор,\n"
            f"волонтёр, участник.\n\n"
            f"© 2026, учебный проект (ЛР по базам данных)."
        )
        ctk.CTkLabel(about, text=info, justify="left", text_color=C_TEXT,
                     font=ui_font(size=13)).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        ctk.CTkButton(about, text=tr("settings.close"), width=120, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.destroy
                      ).grid(row=1, column=0, sticky="w", padx=12, pady=8)

        self.bind("<Escape>", lambda e: self.destroy())


# ===================================================================== Разное
class MiscWindow(ctk.CTkToplevel):
    """Окно «Разное»: «Настройка» и «Сменить пароль» (пункт ТЗ 6)."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        is_admin = getattr(app, "role", "") == "admin"
        self.title(tr("misc.title"))
        self.geometry("480x410" if is_admin else "480x300")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self.after(60, self.lift)
        self.transient(app)
        self.grab_set()

        ctk.CTkLabel(self, text=tr("misc.title"), font=ui_font(size=18, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 10))

        card1 = ctk.CTkFrame(self, fg_color=C_PANEL_2, corner_radius=12)
        card1.grid(row=1, column=0, sticky="ew", padx=20, pady=6)
        card1.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card1, text=tr("misc.settings"), text_color=C_TEXT,
                     font=ui_font(size=15, weight="bold")).grid(row=0, column=0, sticky="w",
                                                                padx=14, pady=(10, 0))
        ctk.CTkLabel(card1, text=tr("misc.settings_hint"), text_color=C_MUTED
                     ).grid(row=1, column=0, sticky="w", padx=14)
        ctk.CTkButton(card1, text=tr("misc.settings"), width=120, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._open_settings
                      ).grid(row=0, column=1, rowspan=2, padx=14, pady=10)

        card2 = ctk.CTkFrame(self, fg_color=C_PANEL_2, corner_radius=12)
        card2.grid(row=2, column=0, sticky="ew", padx=20, pady=6)
        card2.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card2, text=tr("misc.change_pwd"), text_color=C_TEXT,
                     font=ui_font(size=15, weight="bold")).grid(row=0, column=0, sticky="w",
                                                                padx=14, pady=(10, 0))
        ctk.CTkLabel(card2, text=tr("misc.change_pwd_hint"), text_color=C_MUTED
                     ).grid(row=1, column=0, sticky="w", padx=14)
        ctk.CTkButton(card2, text=tr("misc.change_pwd"), width=140, fg_color=C_PANEL,
                      text_color=C_TEXT, command=self._open_password
                      ).grid(row=0, column=1, rowspan=2, padx=14, pady=10)

        next_row = 3
        # Создание персональных учётных записей — доступно только администратору.
        if getattr(app, "role", "") == "admin":
            card3 = ctk.CTkFrame(self, fg_color=C_PANEL_2, corner_radius=12)
            card3.grid(row=next_row, column=0, sticky="ew", padx=20, pady=6)
            card3.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card3, text=tr("misc.accounts"), text_color=C_TEXT,
                         font=ui_font(size=15, weight="bold")
                         ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))
            ctk.CTkLabel(card3, text=tr("misc.accounts_hint"), text_color=C_MUTED,
                         wraplength=220, justify="left"
                         ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))
            acct_btns = ctk.CTkFrame(card3, fg_color="transparent")
            acct_btns.grid(row=0, column=1, rowspan=2, padx=14, pady=10)
            ctk.CTkButton(acct_btns, text=tr("misc.accounts_create"), width=170,
                          fg_color=C_PRIMARY, hover_color=C_PRIMARY_HOVER,
                          command=self._create_accounts).grid(row=0, column=0)
            ctk.CTkButton(acct_btns, text=tr("misc.accounts_open"), width=170,
                          fg_color=C_PANEL, text_color=C_TEXT,
                          command=self._open_csv).grid(row=1, column=0, pady=(6, 0))
            next_row += 1

        ctk.CTkButton(self, text=tr("settings.close"), width=120, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.destroy
                      ).grid(row=next_row, column=0, sticky="e", padx=20, pady=(10, 16))

        self.bind("<Escape>", lambda e: self.destroy())

    def _open_settings(self):
        SettingsWindow(self.app)

    def _open_password(self):
        ChangePasswordDialog(self.app, self)

    # ------------------------------------------------- персональные учётки
    def _create_accounts(self):
        """Создаёт учётные записи по данным БД и выгружает логины/пароли в CSV."""
        try:
            rows = auth.ensure_role_accounts(self.app.db)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(tr("misc.accounts"), str(exc), parent=self)
            return
        if not rows:
            messagebox.showwarning(tr("misc.accounts"), tr("misc.accounts_nolink"),
                                   parent=self)
            return
        path = auth.export_credentials_csv(rows)
        created = sum(1 for row in rows if row["created"])
        self.app.set_status(f"Учётные записи по данным БД: создано {created}", "ok")
        messagebox.showinfo(
            tr("misc.accounts"),
            tr("misc.accounts_done", created=created, total=len(rows), path=path),
            parent=self)

    def _open_csv(self):
        """Открывает файл с логинами и паролями (создаёт при отсутствии)."""
        path = auth.CREDENTIALS_CSV
        try:
            if not os.path.isfile(path):
                auth.export_credentials_csv(auth.ensure_role_accounts(self.app.db))
            os.startfile(path)  # noqa: S606 — Windows: открыть файл программой по умолчанию
        except Exception as exc:  # noqa: BLE001
            messagebox.showinfo(tr("misc.accounts"), f"{path}\n\n{exc}", parent=self)


# ================================================================== Настройка
class SettingsWindow(ctk.CTkToplevel):
    """Окно «Настройка»: тема, фон/палитра, шрифт, размер, язык (пункт ТЗ 14)."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title(tr("settings.title"))
        self.geometry("470x470")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(1, weight=1)
        self.after(60, self.lift)
        self.transient(app)
        self.grab_set()

        self._appearance = {tr("settings.light"): "light", tr("settings.dark"): "dark"}
        self._language = {v: k for k, v in settings.LANGUAGES.items()}
        self._palette = {tr(f"palette.{name}"): name for name in settings.PALETTES}

        ctk.CTkLabel(self, text=tr("settings.title"), font=ui_font(size=18, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=0, columnspan=2, sticky="w",
                                             padx=20, pady=(18, 10))

        self.opt_appearance = ctk.CTkOptionMenu(
            self, values=list(self._appearance.keys()), width=240)
        self.opt_palette = ctk.CTkOptionMenu(
            self, values=list(self._palette.keys()), width=240)
        self.opt_font = ctk.CTkOptionMenu(
            self, values=settings.FONT_FAMILIES, width=240)
        self.opt_size = ctk.CTkOptionMenu(
            self, values=[str(s) for s in settings.FONT_SIZES], width=240)
        self.opt_language = ctk.CTkOptionMenu(
            self, values=[settings.LANGUAGES[c] for c in settings.LANGUAGES], width=240)

        rows = [
            (tr("settings.appearance"), self.opt_appearance),
            (tr("settings.palette"), self.opt_palette),
            (tr("settings.font"), self.opt_font),
            (tr("settings.font_size"), self.opt_size),
            (tr("settings.language"), self.opt_language),
        ]
        for i, (label, widget) in enumerate(rows, start=1):
            ctk.CTkLabel(self, text=label, text_color=C_MUTED, anchor="w"
                         ).grid(row=i, column=0, sticky="w", padx=(20, 12), pady=8)
            widget.grid(row=i, column=1, sticky="w", padx=(0, 20), pady=8)

        ctk.CTkLabel(self, text=tr("settings.palette_hint"), text_color=C_MUTED,
                     wraplength=410, justify="left"
                     ).grid(row=len(rows) + 1, column=0, columnspan=2, sticky="w",
                            padx=20, pady=(0, 4))

        # текущие значения
        self.opt_appearance.set({v: k for k, v in self._appearance.items()}
                                .get(settings.get("appearance"), tr("settings.light")))
        self.opt_palette.set(tr(f"palette.{settings.get('palette')}"))
        self.opt_font.set(settings.get("font_family"))
        self.opt_size.set(str(settings.get("font_size")))
        self.opt_language.set(settings.LANGUAGES.get(settings.get("language"), "Русский"))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=len(rows) + 2, column=0, columnspan=2, sticky="e", padx=20, pady=(12, 16))
        ctk.CTkButton(btns, text=tr("settings.reset"), width=110, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._reset).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text=tr("settings.close"), width=110, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.destroy).grid(row=0, column=1, padx=6)
        ctk.CTkButton(btns, text=tr("settings.apply"), width=130, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._apply).grid(row=0, column=2, padx=6)

        self.bind("<Escape>", lambda e: self.destroy())

    def _reset(self):
        settings.reset()
        self.destroy()
        self.app.apply_settings()

    def _apply(self):
        settings.update({
            "appearance": self._appearance.get(self.opt_appearance.get(), "light"),
            "palette": self._palette.get(self.opt_palette.get(), "FICSIT"),
            "font_family": self.opt_font.get(),
            "font_size": int(self.opt_size.get()),
            "language": self._language.get(self.opt_language.get(), "ru"),
        })
        settings.save()
        self.destroy()
        self.app.apply_settings()


# ============================================================== Смена пароля
class ChangePasswordDialog(ctk.CTkToplevel):
    """Диалог смены пароля учётной записи приложения (пункт ТЗ 6)."""

    def __init__(self, app, parent=None):
        super().__init__(parent or app)
        self.app = app
        self.title(tr("pwd.title"))
        self.geometry("420x320")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(1, weight=1)
        self.after(60, self.lift)
        self.transient(app)
        self.grab_set()

        ctk.CTkLabel(self, text=tr("pwd.title"), font=ui_font(size=18, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=0, columnspan=2, sticky="w",
                                             padx=20, pady=(18, 10))

        self.ent_old = ctk.CTkEntry(self, width=240, show="*")
        self.ent_new = ctk.CTkEntry(self, width=240, show="*")
        self.ent_confirm = ctk.CTkEntry(self, width=240, show="*")
        for i, (label, widget) in enumerate([
            (tr("pwd.old"), self.ent_old),
            (tr("pwd.new"), self.ent_new),
            (tr("pwd.confirm"), self.ent_confirm),
        ], start=1):
            ctk.CTkLabel(self, text=label, text_color=C_MUTED, anchor="w"
                         ).grid(row=i, column=0, sticky="w", padx=(20, 12), pady=8)
            widget.grid(row=i, column=1, sticky="w", padx=(0, 20), pady=8)

        self.lbl_err = ctk.CTkLabel(self, text="", text_color=C_ERROR, wraplength=360, justify="left")
        self.lbl_err.grid(row=4, column=0, columnspan=2, padx=20, pady=(4, 0))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=5, column=0, columnspan=2, sticky="e", padx=20, pady=16)
        ctk.CTkButton(btns, text=tr("pwd.cancel"), width=110, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self.destroy).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text=tr("pwd.save"), width=130, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._save).grid(row=0, column=1, padx=6)

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _save(self):
        user = self.app.user or {}
        if "id" not in user:
            self.lbl_err.configure(
                text="Смена пароля доступна только для учётных записей приложения.")
            return
        try:
            auth.change_password(self.app.db, user["id"], self.ent_old.get(),
                                 self.ent_new.get(), self.ent_confirm.get())
        except auth.AuthError as exc:
            self.lbl_err.configure(text=str(exc))
            return
        self.app.set_status(tr("pwd.ok"), "ok")
        messagebox.showinfo(tr("pwd.title"), tr("pwd.ok"), parent=self)
        self.destroy()
