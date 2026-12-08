# -*- coding: utf-8 -*-
"""Главное окно: экран подключения и рабочая область.

Закрывает пункты ТЗ: аутентификация и роли (1–2), меню по роли, окна «Справка»
и «Разное» (5–6), «Выход» (13), а также применение пользовательских настроек
(тема, фон, шрифт, язык — пункт 14).
"""

import os

import customtkinter as ctk

import assets
import config
from config import (
    WINDOW_SIZE, MIN_SIZE, DB_USERS, DEFAULT_HOST, DEFAULT_PORT, DEFAULT_DB,
    DEFAULT_DB_USER, DEFAULT_DB_PASSWORD,
    C_PANEL, C_PANEL_2, C_HEADER, C_TEXT, C_MUTED, C_PRIMARY, C_PRIMARY_HOVER,
    C_SUCCESS, C_WARNING, C_ERROR, C_BORDER,
)
import auth
import settings
from i18n import tr, set_language
from db import Database, DBError
from widgets import (
    style_treeview, enable_layout_independent_hotkeys, ui_font, mode_color,
)
from screens import (
    DashboardScreen, ParticipantsScreen, TracksScreen, ScheduleScreen,
    DistributionScreen, ReportsScreen, TerminalScreen, DictionariesScreen,
    DocumentsScreen,
)
from role_screens import (
    TeacherTrackScreen, AttendanceJournalScreen, VolunteersScreen,
    WorkScheduleScreen, VolunteerTrackScreen, VolunteerScheduleScreen,
    MyApplicationScreen, MyScheduleScreen,
)
from print_screens import PrintScreen
from windows import HelpWindow, MiscWindow


# --------------------------------------------------------------- анимация/цвета
def _alive(widget):
    """Виджет существует (безопасно даже после destroy)."""
    try:
        return bool(widget is not None and widget.winfo_exists())
    except Exception:  # noqa: BLE001
        return False


def _hex_rgb(color):
    color = str(color).lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _blend(color_a, color_b, weight):
    """Смешивает два hex-цвета: weight=0 -> color_a, weight=1 -> color_b."""
    weight = max(0.0, min(1.0, float(weight)))
    a, b = _hex_rgb(color_a), _hex_rgb(color_b)
    rgb = [round(a[i] + (b[i] - a[i]) * weight) for i in range(3)]
    return "#%02x%02x%02x" % tuple(rgb)


# Экран -> (класс, ключ подписи вкладки в i18n)
SCREEN_CLASSES = {
    "dashboard": (DashboardScreen, "tab.dashboard"),
    "dictionaries": (DictionariesScreen, "tab.dictionaries"),
    "documents": (DocumentsScreen, "tab.documents"),
    "participants": (ParticipantsScreen, "tab.participants"),
    "tracks": (TracksScreen, "tab.tracks"),
    "schedule": (ScheduleScreen, "tab.schedule"),
    "distribution": (DistributionScreen, "tab.distribution"),
    "reports": (ReportsScreen, "tab.reports"),
    "terminal": (TerminalScreen, "tab.terminal"),
    # Ролевые экраны (см. role_screens.py).
    "teacher_track": (TeacherTrackScreen, "tab.teacher_track"),
    "attendance": (AttendanceJournalScreen, "tab.attendance"),
    "volunteers": (VolunteersScreen, "tab.volunteers"),
    "work_schedule": (WorkScheduleScreen, "tab.work_schedule"),
    "vol_participants": (VolunteerTrackScreen, "tab.vol_participants"),
    "vol_schedule": (VolunteerScheduleScreen, "tab.vol_schedule"),
    "my_application": (MyApplicationScreen, "tab.my_application"),
    "my_schedule": (MyScheduleScreen, "tab.my_schedule"),
    # Новый аддитивный раздел печати (бейджи + PDF).
    "print": (PrintScreen, "tab.print"),
}

ADMIN_MENU = ["dashboard", "dictionaries", "documents", "participants", "tracks",
              "schedule", "distribution", "reports", "print", "terminal"]

# Меню по ролям (пункт ТЗ 2): у каждой роли свой набор экранов.
ROLE_MENUS = {
    "admin": ADMIN_MENU,
    "teacher": ["teacher_track", "attendance", "documents", "print", "terminal"],
    "coordinator": ["volunteers", "work_schedule", "documents", "print", "terminal"],
    "volunteer": ["vol_participants", "vol_schedule", "documents", "print", "terminal"],
    "applicant": ["my_application", "my_schedule", "documents", "terminal"],
}
# Меню по умолчанию для неизвестной роли.
GUEST_MENU = ["documents", "terminal"]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        settings.load()
        set_language(settings.get("language"))
        ctk.set_appearance_mode(settings.get("appearance"))
        ctk.set_default_color_theme(settings.accent_theme())
        style_treeview(settings.get("appearance") == "dark")

        self.title(tr("app.title"))
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_SIZE)
        self.configure(fg_color=settings.bg_color())
        self._set_window_icon()

        self.db = Database()
        self.role = "admin"
        self.user = None
        self.screens = {}
        self.current_key = None
        self.side_buttons = {}
        self.status_label = None
        self.status_dot = None
        self.accent_strip = None

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        # Ctrl+C/V/X/A/Z работают при любой раскладке (в т. ч. русской).
        enable_layout_independent_hotkeys(self)
        self.bind_all("<F5>", lambda e: self._refresh_current())
        self.show_login()

    # ------------------------------------------------------------------ status
    @property
    def lang(self):
        return settings.get("language")

    def set_status(self, text, kind="info"):
        if self.status_label is None:
            return
        colors = {"info": C_MUTED, "ok": C_SUCCESS, "warn": C_WARNING, "err": C_ERROR}
        color = colors.get(kind, C_MUTED)
        self.status_label.configure(text=text, text_color=color)
        # Точка-индикатор окрашивается в цвет состояния (косметика).
        if self.status_dot is not None:
            try:
                self.status_dot.configure(text_color=color)
            except Exception:  # noqa: BLE001
                pass

    def _clear_root(self):
        for w in self.winfo_children():
            w.destroy()
        self.status_label = None
        self.status_dot = None
        self.accent_strip = None

    def _set_window_icon(self):
        """Иконка окна/панели задач (assets/app.ico)."""
        ico = assets.path("app.ico")
        try:
            if os.path.isfile(ico):
                self.iconbitmap(ico)
        except Exception:  # noqa: BLE001 — иконка не критична
            pass

    # ------------------------------------------------------------------- login
    def show_login(self):
        self._clear_root()
        self.title(tr("app.title"))
        LoginView(self)

    def on_connected(self, role, user=None):
        self.role = role
        if user:
            self.user = user
        self.show_main()
        if role == "admin":
            # Идемпотентно заводим персональные учётные записи по данным БД
            # (если их ещё нет). Запускаем после отрисовки окна.
            self.after(300, self._seed_accounts)

    def _seed_accounts(self):
        """Создаёт персональные учётные записи по записям БД, если их не хватает."""
        try:
            if auth.count_role_accounts(self.db) <= 0:
                return
            rows = auth.ensure_role_accounts(self.db)
            auth.export_credentials_csv(rows)
            created = sum(1 for r in rows if r["created"])
            self.set_status(f"Созданы учётные записи по данным БД: {created}", "ok")
        except Exception as exc:  # noqa: BLE001
            self.set_status(f"Учётные записи: {exc}", "err")

    @property
    def role_name(self):
        return auth.ROLE_NAMES.get(self.role, self.role)

    # -------------------------------------------------------------------- main
    def show_main(self):
        self._clear_root()
        # Сбрасываем ссылки на экраны и вкладки прежней сессии (после _clear_root
        # их виджеты уже уничтожены).
        self.screens = {}
        self.side_buttons = {}
        self.current_key = None
        self.title(tr("app.title"))
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # -------- header
        header = ctk.CTkFrame(self, fg_color=C_HEADER, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        # Логотип-маркер FICSIT (assets/logo.png) + название.
        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w", padx=(16, 0), pady=12)
        logo = assets.image("logo.png", (28, 28))
        if logo is not None:
            ctk.CTkLabel(brand, text="", image=logo).grid(row=0, column=0, padx=(0, 10))
        else:
            mark = ctk.CTkFrame(brand, width=16, height=16, fg_color=C_PRIMARY, corner_radius=3)
            mark.grid(row=0, column=0, padx=(0, 9))
            mark.grid_propagate(False)
        ctk.CTkLabel(brand, text=tr("app.brand"), font=ui_font(size=18, weight="bold"),
                     text_color=C_PRIMARY).grid(row=0, column=1)

        who = self.user["login"] if self.user else self.db.user
        ctk.CTkLabel(header, text=f"{who} · {self.role_name} · {self.db.dbname}",
                     text_color=C_MUTED).grid(row=0, column=1, padx=12, sticky="w")

        ctk.CTkButton(header, text=tr("header.help"), width=100, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.open_help).grid(row=0, column=2, padx=4)
        ctk.CTkButton(header, text=tr("header.misc"), width=100, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.open_misc).grid(row=0, column=3, padx=4)
        self.theme_switch = ctk.CTkSwitch(header, text=tr("header.theme_dark"),
                                          command=self.toggle_theme)
        self.theme_switch.grid(row=0, column=4, padx=12)
        if ctk.get_appearance_mode() == "Dark":
            self.theme_switch.select()
        ctk.CTkButton(header, text=tr("header.logout"), width=110, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.logout).grid(row=0, column=5, padx=(4, 16))

        # Оранжевая акцентная полоса под шапкой (стиль FICSIT).
        self.accent_strip = ctk.CTkFrame(header, fg_color=C_PRIMARY, height=3,
                                         corner_radius=0)
        self.accent_strip.grid(row=1, column=0, columnspan=6, sticky="ew")

        # -------- вкладки разделов (сверху)
        menu = ROLE_MENUS.get(self.role, GUEST_MENU)
        nav = ctk.CTkFrame(self, fg_color=C_PANEL, corner_radius=0)
        nav.grid(row=1, column=0, sticky="ew")
        for key in menu:
            _, label_key = SCREEN_CLASSES[key]
            label = tr(label_key)
            width = 30 + 8 * len(label)
            btn = ctk.CTkButton(nav, text=label, width=width, anchor="w", height=32,
                                corner_radius=8, image=assets.nav_icon(key), compound="left",
                                fg_color="transparent", text_color=C_TEXT,
                                hover_color=C_PANEL_2, command=lambda k=key: self.switch_screen(k))
            btn.pack(side="left", padx=(4, 0), pady=6)
            self.side_buttons[key] = btn
        if self.role != "admin":
            ctk.CTkLabel(nav, text=tr("header.role_note", role=self.role_name),
                         text_color=C_MUTED).pack(side="left", padx=12)

        # -------- content
        self.holder = ctk.CTkFrame(self, fg_color=settings.bg_color(), corner_radius=0)
        self.holder.grid(row=2, column=0, sticky="nsew")
        self.holder.grid_rowconfigure(0, weight=1)
        self.holder.grid_columnconfigure(0, weight=1)

        # -------- status bar
        status = ctk.CTkFrame(self, fg_color=C_PANEL, corner_radius=0, height=28)
        status.grid(row=3, column=0, sticky="ew")
        # Цветная точка-индикатор состояния (косметика).
        self.status_dot = ctk.CTkLabel(status, text="\u25cf", text_color=C_MUTED,
                                       font=ui_font(size=13))
        self.status_dot.pack(side="left", padx=(14, 6), pady=4)
        self.status_label = ctk.CTkLabel(status, text=tr("status.ready"), text_color=C_MUTED,
                                         font=ui_font(size=12))
        self.status_label.pack(side="left", padx=(0, 14), pady=4)

        self.switch_screen(menu[0])

    def switch_screen(self, key):
        if self.current_key == key:
            return
        for k, btn in self.side_buttons.items():
            if k == key:
                btn.configure(fg_color=C_PRIMARY, hover_color=C_PRIMARY_HOVER,
                              text_color=mode_color(config.C_ON_PRIMARY),
                              image=assets.nav_icon_active(k))
            else:
                btn.configure(fg_color="transparent", hover_color=C_PANEL_2,
                              text_color=C_TEXT, image=assets.nav_icon(k))

        for child in self.holder.winfo_children():
            child.grid_forget()
        screen = self.screens.get(key)
        if screen is None:
            cls, _ = SCREEN_CLASSES[key]
            screen = cls(self.holder, self)
            self.screens[key] = screen
        screen.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        self.current_key = key
        try:
            screen.refresh()
        except Exception as exc:  # noqa: BLE001 — не роняем UI из-за одного экрана
            self.set_status(f"Ошибка экрана: {exc}", "err")
        # Лёгкая анимация перехода между разделами (мерцание акцента + въезд).
        self._play_transition(screen)

    # ---------------------------------------------------------------- анимации
    def _play_transition(self, screen):
        """Анимирует переход: «мерцание» акцентной полосы и мягкий въезд экрана."""
        # 1) Мерцание оранжевой полосы под шапкой (в стиле FICSIT):
        # плавный «разгорающийся» всплеск акцента с возвратом к базовому цвету.
        strip = self.accent_strip
        if _alive(strip):
            base = mode_color(C_PRIMARY)
            flash = mode_color(C_PRIMARY_HOVER)
            curve = [0.0, 0.45, 0.9, 1.0, 0.6, 0.3, 0.0]
            colors = [_blend(base, flash, w) for w in curve]
            self._pulse(strip, colors, 0, 45)
        # 2) Мягкий «въезд» содержимого: отступ сверху плавно уменьшается.
        self._ease_pady(screen, 0)

    def _pulse(self, widget, colors, i, delay):
        if not _alive(widget):
            return
        try:
            widget.configure(fg_color=colors[i % len(colors)])
        except Exception:  # noqa: BLE001
            return
        if i + 1 < len(colors):
            try:
                self.after(delay, lambda: self._pulse(widget, colors, i + 1, delay))
            except Exception:  # noqa: BLE001
                return

    def _ease_pady(self, screen, i, steps=5):
        if not _alive(screen):
            return
        if i >= steps:
            try:
                screen.grid_configure(pady=12)
            except Exception:  # noqa: BLE001
                pass
            return
        top = 12 + round(16 * (steps - i) / steps)
        try:
            screen.grid_configure(pady=(top, 12))
            self.after(28, lambda: self._ease_pady(screen, i + 1, steps))
        except Exception:  # noqa: BLE001
            pass

    def _refresh_current(self):
        """F5 — обновить данные текущего раздела."""
        screen = self.screens.get(self.current_key)
        if screen is not None:
            try:
                screen.refresh()
                self.set_status("Данные обновлены (F5)", "ok")
            except Exception as exc:  # noqa: BLE001
                self.set_status(f"Ошибка обновления: {exc}", "err")

    # --------------------------------------------------------------- окна ТЗ 5-6
    def open_help(self):
        HelpWindow(self)

    def open_misc(self):
        MiscWindow(self)

    # ------------------------------------------------------------ настройки ТЗ 14
    def apply_settings(self):
        """Применяет сохранённые настройки и перестраивает интерфейс."""
        settings.save()
        settings.apply_palette()
        ctk.set_appearance_mode(settings.get("appearance"))
        ctk.set_default_color_theme(settings.accent_theme())
        set_language(settings.get("language"))
        style_treeview(settings.get("appearance") == "dark")
        self.configure(fg_color=settings.bg_color())
        self.screens.clear()
        self.side_buttons.clear()
        self.current_key = None
        if self.user is not None:
            self.show_main()
        else:
            self.show_login()
        self.set_status(tr("settings.saved"), "ok")

    # ------------------------------------------------------------------- misc
    def toggle_theme(self):
        mode = "dark" if ctk.get_appearance_mode() == "Light" else "light"
        ctk.set_appearance_mode(mode)
        settings.set_value("appearance", mode)
        settings.save()
        style_treeview(mode == "dark")

    def logout(self):
        self.db.close()
        self.screens.clear()
        self.current_key = None
        self.side_buttons.clear()
        self.user = None
        self.show_login()

    def _on_close(self):
        self.db.close()
        self.destroy()


# ================================================================== логин
class LoginView(ctk.CTkFrame):
    """Окно аутентификации: подключение к СУБД + вход по логину/паролю приложения."""

    def __init__(self, app):
        super().__init__(app, fg_color=settings.bg_color())
        self.app = app
        self.pack(fill="both", expand=True)
        self._build()

    def _build(self):
        # Фон в стиле FICSIT (assets/bg_dark.png / bg_light.png) под карточкой.
        bg = assets.themed("bg_light.png", "bg_dark.png")
        if bg is not None:
            ctk.CTkLabel(self, text="", image=bg).place(relx=0.5, rely=0.5, anchor="center")

        card = ctk.CTkFrame(self, fg_color=C_PANEL, corner_radius=16,
                            border_width=1, border_color=C_BORDER)
        card.place(relx=0.5, rely=0.5, anchor="center")

        # Логотип + название.
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.grid(row=0, column=0, pady=(24, 0), padx=36)
        logo = assets.image("logo.png", (40, 40))
        if logo is not None:
            ctk.CTkLabel(head, text="", image=logo).grid(row=0, column=0, padx=(0, 12))
        ctk.CTkLabel(head, text=tr("app.brand"), font=ui_font(size=26, weight="bold"),
                     text_color=C_PRIMARY).grid(row=0, column=1)
        ctk.CTkLabel(card, text=tr("login.subtitle"), text_color=C_MUTED
                     ).grid(row=1, column=0, pady=(0, 14), padx=36)

        # -------- учётная запись приложения
        ctk.CTkLabel(card, text=tr("login.account"), text_color=C_TEXT,
                     font=ui_font(size=13, weight="bold")).grid(row=2, column=0, sticky="w", padx=36)
        acc = ctk.CTkFrame(card, fg_color="transparent")
        acc.grid(row=3, column=0, padx=36, pady=(4, 4))
        acc.grid_columnconfigure(1, weight=1)
        self.ent_login = ctk.CTkEntry(acc, width=260)
        self.ent_pwd = ctk.CTkEntry(acc, width=260, show="*")
        for i, (lab, widget) in enumerate([(tr("login.login"), self.ent_login),
                                           (tr("login.password"), self.ent_pwd)]):
            ctk.CTkLabel(acc, text=lab, text_color=C_MUTED, anchor="w"
                         ).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))
            widget.grid(row=i, column=1, sticky="ew", pady=4)

        self.ent_login.insert(0, "admin")
        for w in (self.ent_pwd, self.ent_login):
            w.bind("<Return>", lambda e: self._connect())

        self.lbl_err = ctk.CTkLabel(card, text="", text_color=C_ERROR, wraplength=340, justify="left")
        self.lbl_err.grid(row=4, column=0, padx=36, pady=(8, 0))

        self.btn = ctk.CTkButton(card, text=tr("login.enter"), width=260, height=40, fg_color=C_PRIMARY,
                                 hover_color=C_PRIMARY_HOVER, command=self._connect)
        self.btn.grid(row=5, column=0, padx=36, pady=(8, 4))
        ctk.CTkLabel(card, text="По умолчанию: admin / admin_pass",
                     text_color=C_MUTED, font=ui_font(size=10)
                     ).grid(row=6, column=0, padx=36, pady=(0, 4))
        ctk.CTkLabel(card, text=tr("login.hint"),
                     text_color=C_MUTED, font=ui_font(size=10), justify="center"
                     ).grid(row=7, column=0, padx=36, pady=(0, 20))

    # ------------------------------------------------------------------ работа
    def _error(self, text):
        self.lbl_err.configure(text=text)
        self.btn.configure(state="normal", text=tr("login.enter"))

    def _role_from_db_user(self, db_user):
        for _label, user, role in DB_USERS:
            if user == db_user:
                return role
        return "admin"

    def _connect(self):
        login = self.ent_login.get().strip()
        pwd = self.ent_pwd.get()
        if not login:
            self._error("Введите логин.")
            return
        self.btn.configure(state="disabled", text=tr("login.connecting"))
        self.lbl_err.configure(text="")
        self.update_idletasks()

        # Параметры подключения к СУБД фиксированы в config.py.
        try:
            self.app.db.connect(DEFAULT_HOST, DEFAULT_PORT, DEFAULT_DB,
                                DEFAULT_DB_USER, DEFAULT_DB_PASSWORD)
        except DBError as exc:
            self._error(str(exc))
            return

        # Проверяем/создаём таблицу пользователей приложения.
        table_ok = False
        try:
            table_ok = auth.users_table_exists(self.app.db)
            if not table_ok:
                auth.ensure_schema(self.app.db)
                table_ok = True
        except DBError:
            table_ok = False

        if not table_ok:
            # Нет прав на служебную таблицу — входим по учётной записи СУБД.
            role = self._role_from_db_user(DEFAULT_DB_USER)
            self.app.on_connected(role, {"login": DEFAULT_DB_USER, "role": role,
                                         "fio": DEFAULT_DB_USER})
            return

        try:
            user = auth.authenticate(self.app.db, login, pwd)
        except auth.AuthError as exc:
            self.app.db.close()
            self._error(str(exc))
            return
        self.app.on_connected(user["role"], user)
