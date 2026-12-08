# -*- coding: utf-8 -*-
"""Экраны приложения: дашборд, участники, треки, расписание,
распределение, отчёты и терминал."""

from tkinter import messagebox
import customtkinter as ctk

import queries as Q
import resources as R
import assets
from i18n import tr
from config import (
    C_TEXT, C_MUTED, C_PANEL, C_PANEL_2, C_PRIMARY, C_PRIMARY_HOVER,
    C_SUCCESS, C_WARNING, C_ERROR, C_BORDER, C_ACCENT2,
)
from widgets import (
    DataTable, Card, export_csv, row_tag_for_status, consent_tag, ui_font,
)
from db import DBError


# ============================================================ базовая страница
_TITLE_KEYS = {
    "Дашборд": "nav.dashboard",
    "Справочники": "nav.dictionaries",
    "Документы": "nav.documents",
    "Участники": "nav.participants",
    "Треки и аудитории": "nav.tracks",
    "Расписание": "nav.schedule",
    "Авто-распределение": "nav.distribution",
    "Отчёты": "nav.reports",
    "Терминал SQL": "nav.terminal",
    # Ролевые экраны.
    "Мой трек": "nav.teacher_track",
    "Журнал посещаемости": "nav.attendance",
    "Волонтёры и треки": "nav.volunteers",
    "График работы волонтёров": "nav.work_schedule",
    "Участники трека": "nav.vol_participants",
    "Расписание и аудитории": "nav.vol_schedule",
    "Моя заявка": "nav.my_application",
    "Мой трек и расписание": "nav.my_schedule",
    "Печать и бейджи": "nav.print",
}

# Заголовок раздела -> имя набора иконок (nav_<name>_*.png).
_TITLE_ICONS = {
    "Дашборд": "dashboard",
    "Справочники": "dictionaries",
    "Документы": "documents",
    "Участники": "participants",
    "Треки и аудитории": "tracks",
    "Расписание": "schedule",
    "Авто-распределение": "distribution",
    "Отчёты": "reports",
    "Терминал SQL": "terminal",
    # Ролевые экраны (переиспользуют базовые иконки).
    "Мой трек": "participants",
    "Журнал посещаемости": "schedule",
    "Волонтёры и треки": "participants",
    "График работы волонтёров": "schedule",
    "Участники трека": "participants",
    "Расписание и аудитории": "schedule",
    "Моя заявка": "documents",
    "Мой трек и расписание": "schedule",
    "Печать и бейджи": "print",
}


class BaseScreen(ctk.CTkFrame):
    title = "Экран"

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.db = app.db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(bar, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")
        # Акцентная планка слева от заголовка раздела (косметика FICSIT).
        accent = ctk.CTkFrame(title_box, width=4, height=24, fg_color=C_PRIMARY,
                              corner_radius=2)
        accent.grid(row=0, column=0, padx=(0, 10), sticky="ns")
        accent.grid_propagate(False)
        icon = assets.nav_icon(_TITLE_ICONS.get(self.title, ""), (26, 26))
        if icon is not None:
            ctk.CTkLabel(title_box, text="", image=icon).grid(row=0, column=1, padx=(0, 10))
        ctk.CTkLabel(title_box, text=tr(_TITLE_KEYS.get(self.title, self.title)),
                     font=ui_font(size=20, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=2, sticky="w")
        self.header = bar

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=1, column=0, sticky="nsew")
        self.build()

    def build(self):
        pass

    def refresh(self):
        pass

    # --- helpers -------------------------------------------------------------
    def run_query(self, sql, params=None, title="Ошибка запроса"):
        try:
            return self.db.query(sql, params)
        except DBError as exc:
            messagebox.showerror(title, str(exc), parent=self.winfo_toplevel())
            self.app.set_status(str(exc), "err")
            return None

    def run_execute(self, sql, params=None, title="Ошибка запроса"):
        try:
            return self.db.execute(sql, params)
        except DBError as exc:
            messagebox.showerror(title, str(exc), parent=self.winfo_toplevel())
            self.app.set_status(str(exc), "err")
            return None


# ================================================================== Дашборд
class DashboardScreen(BaseScreen):
    title = "Дашборд"

    def build(self):
        self.content.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.content.grid_rowconfigure(2, weight=1)

        self.card_p = Card(self.content, "Участников", "—", accent=C_PRIMARY,
                           icon=assets.image("kpi_participants.png", (30, 30)))
        self.card_t = Card(self.content, "Треков", "—", accent=C_ACCENT2,
                           icon=assets.image("kpi_tracks.png", (30, 30)))
        self.card_f = Card(self.content, "Свободно мест, %", "—", accent=C_SUCCESS,
                           icon=assets.image("kpi_free.png", (30, 30)))
        self.card_w = Card(self.content, "В листе ожидания", "—", accent=C_WARNING,
                           icon=assets.image("kpi_waitlist.png", (30, 30)))
        for i, c in enumerate((self.card_p, self.card_t, self.card_f, self.card_w)):
            c.grid(row=0, column=i, sticky="nsew", padx=6, pady=6)

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=1, column=0, columnspan=4, sticky="ew", padx=6, pady=(4, 2))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text="Статусы заявок", font=ui_font(size=15, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(bar, text="Обновить", width=110, command=self.refresh).grid(row=0, column=1)

        self.table = DataTable(self.content, height=10)
        self.table.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=6, pady=6)

    def refresh(self):
        res = self.run_query(Q.SQL_DASHBOARD)
        if res:
            _, rows = res
            if rows:
                participants, tracks, free_pct, waitlist = rows[0]
                self.card_p.set_value(participants)
                self.card_t.set_value(tracks)
                if free_pct is not None and float(free_pct) < 10:
                    self.card_f.set_value(f"{free_pct}", accent=C_ERROR)
                else:
                    self.card_f.set_value(f"{free_pct}")
                self.card_w.set_value(waitlist, accent=C_WARNING if waitlist else C_SUCCESS)

        res = self.run_query(Q.SQL_STATUS_COUNTS)
        if res:
            cols, rows = res
            tags = [row_tag_for_status(r[0]) for r in rows]
            self.table.set_data(cols, rows, tags)
        self.app.set_status("Данные дашборда обновлены", "ok")


# ================================================================ Участники
class ParticipantsScreen(BaseScreen):
    title = "Участники"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Кэш загруженных строк — для клиентского поиска (аддитивно).
        self._all_cols = []
        self._all_rows = []
        self._all_tags = []

        self._load_lists()

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)

        # --- ряд поиска (аддитивно, поверх существующих фильтров)
        search_row = ctk.CTkFrame(bar, fg_color="transparent")
        search_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
        search_row.grid_columnconfigure(2, weight=1)
        self.ent_search = ctk.CTkEntry(search_row, placeholder_text="Поиск по таблице…",
                                       width=340)
        self.ent_search.grid(row=0, column=0, sticky="w")
        self.ent_search.bind("<KeyRelease>", lambda e: self._render_rows())
        ctk.CTkButton(search_row, text="Очистить", width=100, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._clear_search
                      ).grid(row=0, column=1, padx=8)
        self.lbl_found = ctk.CTkLabel(search_row, text="", text_color=C_MUTED)
        self.lbl_found.grid(row=0, column=2, sticky="e")

        # --- ряд фильтров и действий
        # Создаём их детьми ПАНЕЛИ (а не content): иначе они занимают колонки
        # контента и таблица не может растянуться до края (как в «Документах»).
        filter_row = ctk.CTkFrame(bar, fg_color="transparent")
        filter_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 10))
        filter_row.grid_columnconfigure(6, weight=1)
        self._filter_parent = filter_row

        self.opt_track = self._filter(self.track_labels)
        self.opt_track.grid(row=0, column=0, padx=(0, 6))
        self.opt_city = self._filter(self.city_labels)
        self.opt_city.grid(row=0, column=1, padx=6)
        self.opt_consent = self._filter(["— Все —", "Загружено", "Нет"])
        self.opt_consent.grid(row=0, column=2, padx=6)
        # Новый (аддитивный) фильтр по учебному заведению.
        self.opt_school = self._filter(self.school_labels)
        self.opt_school.grid(row=0, column=3, padx=6)

        ctk.CTkButton(filter_row, text="Показать", width=110, command=self.refresh
                      ).grid(row=0, column=4, padx=6)
        ctk.CTkButton(filter_row, text="Экспорт CSV", width=120, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._export).grid(row=0, column=5, padx=6)

        self.table = DataTable(self.content, height=14, on_double_click=self._open_card)
        # Без бокового отступа — таблица идёт до края, как в «Документах».
        self.table.grid(row=1, column=0, sticky="nsew")

    # ------------------------------------------------------------- widgets
    def _filter(self, values):
        parent = getattr(self, "_filter_parent", self.content)
        return ctk.CTkOptionMenu(parent, values=values, width=200)

    def _load_lists(self):
        self.track_ids = [None]
        self.track_labels = ["— Все треки —"]
        res = self.run_query(Q.SQL_TRACK_LIST)
        if res:
            for tid, name in res[1]:
                self.track_ids.append(tid)
                self.track_labels.append(name)
        self.city_ids = [None]
        self.city_labels = ["— Все города —"]
        res = self.run_query(Q.SQL_CITY_LIST)
        if res:
            for cid, name in res[1]:
                self.city_ids.append(cid)
                self.city_labels.append(name)
        # Учебные заведения — для нового фильтра (аддитивно).
        self.school_ids = [None]
        self.school_labels = ["— Все заведения —"]
        res = self.run_query(Q.SQL_SCHOOL_LIST)
        if res:
            for sid, name in res[1]:
                self.school_ids.append(sid)
                self.school_labels.append(name)

    # ------------------------------------------------------------- actions
    def refresh(self):
        ti = self.track_labels.index(self.opt_track.get()) if self.opt_track.get() in self.track_labels else 0
        ci = self.city_labels.index(self.opt_city.get()) if self.opt_city.get() in self.city_labels else 0
        si = self.school_labels.index(self.opt_school.get()) if self.opt_school.get() in self.school_labels else 0
        consent = {"Загружено": "yes", "Нет": "no"}.get(self.opt_consent.get())
        sql, params = Q.participants_sql(self.track_ids[ti], self.city_ids[ci], consent,
                                         self.school_ids[si])
        res = self.run_query(sql, params)
        if not res:
            return
        cols, rows = res
        self._all_cols = list(cols)
        self._all_rows = [list(r) for r in rows]
        self._all_tags = []
        for r in self._all_rows:
            self._all_tags.append(
                consent_tag(r[6]) if str(r[6]).strip() == "Нет" else row_tag_for_status(r[5]))
        self._render_rows()

    def _render_rows(self):
        """Показывает строки с учётом текста поиска (клиентская фильтрация)."""
        query = self.ent_search.get().strip().lower() if hasattr(self, "ent_search") else ""
        if query:
            indexes = [i for i, r in enumerate(self._all_rows)
                       if any(query in str(v).lower() for v in r)]
        else:
            indexes = list(range(len(self._all_rows)))
        rows = [self._all_rows[i] for i in indexes]
        tags = [self._all_tags[i] for i in indexes]
        self.table.set_data(self._all_cols, rows, tags)
        total = len(self._all_rows)
        if hasattr(self, "lbl_found"):
            self.lbl_found.configure(text=f"Показано: {len(rows)} / {total}")
        if query:
            self.app.set_status(f"Поиск: {len(rows)} из {total}", "ok")
        else:
            self.app.set_status(f"Показано строк: {len(rows)}", "ok")

    def _clear_search(self):
        if hasattr(self, "ent_search"):
            self.ent_search.delete(0, "end")
        self._render_rows()

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="участники.csv")

    def _open_card(self):
        idx = self.table.selected_index()
        if idx is None:
            return
        sid = self.table.rows[idx][0]
        ParticipantCard(self, sid)


class ParticipantCard(ctk.CTkToplevel):
    """Выдвижная карточка участника с просмотром и сменой трека."""

    def __init__(self, screen, schoolboy_id):
        super().__init__(screen.winfo_toplevel())
        self.screen = screen
        self.db = screen.db
        self.sid = schoolboy_id
        self.title("Карточка участника")
        self.geometry("560x520")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self.after(60, self.lift)
        self.grab_set()
        self._build()

    def _build(self):
        res = self.screen.run_query(Q.SQL_PARTICIPANT_CARD, (self.sid,))
        if not res or not res[1]:
            ctk.CTkLabel(self, text="Участник не найден").grid(padx=20, pady=20)
            return
        r = res[1][0]
        fields = [
            ("ФИО", f"{r[0]} {r[1]} {r[2] or ''}"),
            ("Класс", r[3]),
            ("Учебное заведение", r[4]),
            ("Город", r[5]),
            ("Телефон", r[6] or "—"),
            ("Email", r[7] or "—"),
            ("Согласие (СнОПД)", r[8] or "Нет"),
        ]
        ctk.CTkLabel(self, text="Карточка участника", font=ui_font(size=18, weight="bold"),
                     text_color=C_TEXT).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 8))
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="ew", padx=20)
        body.grid_columnconfigure(1, weight=1)
        for i, (k, v) in enumerate(fields):
            ctk.CTkLabel(body, text=k + ":", text_color=C_MUTED).grid(row=i, column=0, sticky="w", pady=3)
            color = C_ERROR if (k.startswith("Согласие") and v == "Нет") else C_TEXT
            ctk.CTkLabel(body, text=str(v), text_color=color, wraplength=380,
                         justify="left").grid(row=i, column=1, sticky="w", padx=(8, 0), pady=3)

        ctk.CTkLabel(self, text="Заявки участника", font=ui_font(size=14, weight="bold"),
                     text_color=C_TEXT).grid(row=2, column=0, sticky="w", padx=20, pady=(16, 4))
        self.apps = DataTable(self, height=4)
        self.apps.grid(row=3, column=0, sticky="nsew", padx=20)
        self.grid_rowconfigure(3, weight=1)
        self._load_apps()

        ctk.CTkLabel(self, text="Принудительно сменить трек (приоритет 1):",
                     text_color=C_MUTED).grid(row=4, column=0, sticky="w", padx=20, pady=(12, 4))
        self.track_ids, self.track_labels = [None], ["— выберите трек —"]
        res = self.screen.run_query(Q.SQL_TRACK_LIST)
        if res:
            for tid, name in res[1]:
                self.track_ids.append(tid)
                self.track_labels.append(name)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 16))
        row.grid_columnconfigure(1, weight=1)
        self.opt_track = ctk.CTkOptionMenu(row, values=self.track_labels, width=280)
        self.opt_track.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(row, text="Сохранить", width=110, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._change_track).grid(row=0, column=1, sticky="e")

    def _load_apps(self):
        res = self.screen.run_query(Q.SQL_PARTICIPANT_APPS, (self.sid,))
        if res:
            cols, rows = res
            self.apps.set_data(cols, rows, [row_tag_for_status(r[2]) for r in rows])

    def _change_track(self):
        label = self.opt_track.get()
        if label == "— выберите трек —":
            return
        tid = self.track_ids[self.track_labels.index(label)]
        n = self.screen.run_execute(Q.SQL_SET_PARTICIPANT_TRACK, (tid, self.sid))
        if n is None:
            return
        self.screen.app.set_status(f"Трек участника обновлён (строк: {n})", "ok")
        self._load_apps()
        self.screen.refresh()


# ================================================================== Треки
class TracksScreen(BaseScreen):
    title = "Треки и аудитории"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(bar, text="Обновить", width=110, command=self.refresh).grid(row=0, column=1, padx=4)
        ctk.CTkButton(bar, text="Добавить трек", width=130, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._add).grid(row=0, column=2, padx=4)
        ctk.CTkButton(bar, text="Редактировать", width=130, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._edit).grid(row=0, column=3, padx=4)

        self.table = DataTable(self.content, height=14, on_double_click=self._edit)
        self.table.grid(row=1, column=0, sticky="nsew")

    def refresh(self):
        res = self.run_query(Q.SQL_TRACKS)
        if not res:
            return
        cols, rows = res
        disp_cols = ["ID", "Трек", "Преподаватель", "Аудитория", "Заполненность", ""]
        disp_rows, tags = [], []
        for r in rows:
            filled = f"{r[4]} / {r[5]}"
            tag = "err" if r[5] and r[4] >= r[5] else ("warn" if r[5] and r[4] / r[5] >= 0.8 else "ok")
            disp_rows.append([r[0], r[1], r[2], r[3], filled, ""])
            tags.append(tag)
        self.table.set_data(disp_cols, disp_rows, tags)
        self.app.set_status(f"Треков: {len(rows)}", "ok")

    def _add(self):
        TrackDialog(self, None)

    def _edit(self):
        idx = self.table.selected_index()
        if idx is None:
            messagebox.showinfo("Треки", "Выберите трек в таблице.", parent=self.winfo_toplevel())
            return
        TrackDialog(self, int(self.table.rows[idx][0]))


class TrackDialog(ctk.CTkToplevel):
    def __init__(self, screen, track_id):
        super().__init__(screen.winfo_toplevel())
        self.screen = screen
        self.track_id = track_id
        self.title("Трек")
        self.geometry("460x320")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self.after(60, self.lift)
        self.grab_set()

        self.name_var = ctk.StringVar(value="")
        self.aud_values = ["— не выбрана —"]
        self.aud_names = [None]
        res = screen.run_query(Q.SQL_AUDITORIUM_LIST)
        if res:
            for name, cap in res[1]:
                self.aud_values.append(f"{name} (до {cap})")
                self.aud_names.append(name)
        self.teacher_ids = [None]
        self.teacher_labels = ["— не выбран —"]
        res = screen.run_query(Q.SQL_TEACHER_LIST)
        if res:
            for tid, fio in res[1]:
                self.teacher_ids.append(tid)
                self.teacher_labels.append(fio)

        cur_name, cur_aud, cur_teacher = "", "— не выбрана —", "— не выбран —"
        if track_id is not None:
            res = screen.run_query(Q.SQL_TRACKS)
            if res:
                for r in res[1]:
                    if r[0] == track_id:
                        cur_name, cur_aud = r[1], r[3]
                        cur_teacher = r[2]
                        break
            if cur_aud is not None:
                for lab in self.aud_values:
                    if lab.startswith(str(cur_aud)):
                        cur_aud = lab
                        break
            for lab in self.teacher_labels:
                if str(cur_teacher) and lab.startswith(str(cur_teacher)):
                    cur_teacher = lab
                    break

        ctk.CTkLabel(self, text="Создание трека" if track_id is None else "Редактирование трека",
                     font=ui_font(size=18, weight="bold"), text_color=C_TEXT
                     ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 10))

        form = ctk.CTkFrame(self, fg_color="transparent")
        form.grid(row=1, column=0, sticky="ew", padx=20)
        form.grid_columnconfigure(1, weight=1)
        self.ent_name = ctk.CTkEntry(form, textvariable=self.name_var, width=300)
        self.ent_name.insert(0, cur_name)
        self.opt_aud = ctk.CTkOptionMenu(form, values=self.aud_values, width=300)
        self.opt_teacher = ctk.CTkOptionMenu(form, values=self.teacher_labels, width=300)
        self.opt_aud.set(cur_aud if cur_aud in self.aud_values else self.aud_values[0])
        self.opt_teacher.set(cur_teacher if cur_teacher in self.teacher_labels else self.teacher_labels[0])
        for i, (lab, w) in enumerate([("Название", self.ent_name), ("Аудитория", self.opt_aud),
                                      ("Преподаватель", self.opt_teacher)]):
            ctk.CTkLabel(form, text=lab, text_color=C_MUTED).grid(row=i, column=0, sticky="w", pady=8)
            w.grid(row=i, column=1, sticky="w", pady=8)

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="e", padx=20, pady=16)
        ctk.CTkButton(btns, text="Отмена", width=100, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self.destroy).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Сохранить", width=120, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._save).grid(row=0, column=1)

    def _save(self):
        name = self.ent_name.get().strip()
        if not name:
            messagebox.showwarning("Трек", "Введите название трека.", parent=self)
            return
        aud = self.aud_names[self.aud_values.index(self.opt_aud.get())]
        if aud is None:
            messagebox.showwarning("Трек", "Выберите аудиторию.", parent=self)
            return
        if self.track_id is None:
            res = self.screen.run_query(Q.SQL_TRACK_INSERT, (name, aud))
            if not res:
                return
            self.track_id = res[1][0][0] if res[1] else None
        else:
            if self.screen.run_execute(Q.SQL_TRACK_UPDATE, (name, aud, self.track_id)) is None:
                return
        # преподаватель
        teacher = self.teacher_ids[self.teacher_labels.index(self.opt_teacher.get())]
        self.screen.run_execute(Q.SQL_TRACK_TEACHER_CLEAR, (self.track_id,))
        if teacher is not None:
            self.screen.run_execute(Q.SQL_TRACK_TEACHER_ADD, (self.track_id, teacher))
        self.screen.app.set_status("Трек сохранён", "ok")
        self.screen.refresh()
        self.destroy()


# ============================================================== Расписание
class ScheduleScreen(BaseScreen):
    title = "Расписание"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(bar, text="Показать расписание", width=170, command=self.refresh
                      ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(bar, text="Проверить конфликты", width=170, fg_color=C_WARNING,
                      hover_color=C_ERROR, command=self._conflicts).grid(row=0, column=2, padx=4)
        self.table = DataTable(self.content, height=15)
        self.table.grid(row=1, column=0, sticky="nsew")

    def refresh(self):
        res = self.run_query(Q.SQL_SCHEDULE)
        if res:
            self.table.set_data(res[0], res[1])
            self.app.set_status(f"Занятий в расписании: {len(res[1])}", "ok")

    def _conflicts(self):
        res = self.run_query(Q.SQL_CONFLICTS)
        if not res:
            return
        cols, rows = res
        if not rows:
            messagebox.showinfo("Конфликты", "Конфликтов не найдено.", parent=self.winfo_toplevel())
            self.app.set_status("Конфликтов нет", "ok")
            return
        win = ctk.CTkToplevel(self.winfo_toplevel())
        win.title("Конфликты расписания")
        win.geometry("760x360")
        win.configure(fg_color=C_PANEL)
        ctk.CTkLabel(win, text=f"Найдено конфликтов: {len(rows)}",
                     font=ui_font(size=16, weight="bold"), text_color=C_ERROR
                     ).pack(anchor="w", padx=16, pady=12)
        t = DataTable(win, height=10)
        t.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        t.set_data(cols, rows, ["err"] * len(rows))
        win.after(60, win.lift)


# ============================================================ Распределение
class DistributionScreen(BaseScreen):
    title = "Авто-распределение"

    def build(self):
        self.content.grid_rowconfigure(3, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        info = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                            border_width=1, border_color=C_BORDER)
        info.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(
            info, justify="left", text_color=C_MUTED, wraplength=900,
            text=("Распределение идёт по приоритету заявки, затем по порядку подачи (ID).\n"
                  "Вместимость трека берётся из аудитории. При превышении участник\n"
                  "переводится в статус «В листе ожидания». Целостность защищает триггер\n"
                  "«Триггер_Вместимость_Трека»: одобрить сверх вместимости нельзя."),
        ).pack(anchor="w", padx=16, pady=14)

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=4)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(bar, text="Предпросмотр", width=150, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._preview).grid(row=0, column=1, padx=4)
        ctk.CTkButton(bar, text="Запустить авто-распределение", width=250, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._run).grid(row=0, column=2, padx=4)

        ctk.CTkLabel(self.content, text="Результат", text_color=C_TEXT,
                     font=ui_font(size=15, weight="bold")).grid(row=2, column=0, sticky="w", pady=(8, 2))
        self.table = DataTable(self.content, height=12)
        self.table.grid(row=3, column=0, sticky="nsew")

    def _preview(self):
        res = self.run_query(Q.SQL_DISTRIBUTION_PREVIEW)
        if res:
            self.table.set_data(res[0], res[1])
            self.app.set_status("Предпросмотр распределения", "info")

    def _run(self):
        if not messagebox.askyesno(
            "Авто-распределение",
            "Запустить автоматическое распределение?\n"
            "Текущие статусы «Одобрена»/«В листе ожидания» будут пересчитаны.",
            parent=self.winfo_toplevel(),
        ):
            return
        if self.run_query(Q.SQL_DISTRIBUTION) is None:
            return
        res = self.run_query(Q.SQL_STATUS_COUNTS)
        if res:
            cols, rows = res
            self.table.set_data(cols, rows, [row_tag_for_status(r[0]) for r in rows])
        self.app.set_status("Распределение выполнено", "ok")
        messagebox.showinfo("Готово", "Автоматическое распределение выполнено.",
                            parent=self.winfo_toplevel())


# ================================================================== Отчёты
class ReportsScreen(BaseScreen):
    title = "Отчёты"

    def build(self):
        self.content.grid_rowconfigure(2, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(bar, text="Тип отчёта", text_color=C_MUTED).grid(row=0, column=0, padx=(12, 6), pady=12)
        self.opt_report = ctk.CTkOptionMenu(bar, values=list(Q.REPORTS.keys()), width=340,
                                            command=lambda _v: self._sync_param())
        self.opt_report.grid(row=0, column=1, sticky="w", padx=6)
        self.ent_param = ctk.CTkEntry(bar, placeholder_text="ID участника (для диплома)", width=200)
        self.ent_param.grid(row=0, column=2, padx=6)
        ctk.CTkButton(bar, text="Сформировать", width=130, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self.refresh).grid(row=0, column=3, padx=6)
        ctk.CTkButton(bar, text="Экспорт CSV", width=120, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._export).grid(row=0, column=4, padx=(6, 12))

        bar2 = ctk.CTkFrame(self.content, fg_color="transparent")
        bar2.grid(row=1, column=0, sticky="ew", pady=(0, 4))
        bar2.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(bar2, text="Обновить матвью волонтёров", width=230, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._refresh_mv).grid(row=0, column=1)

        self.table = DataTable(self.content, height=14)
        self.table.grid(row=2, column=0, sticky="nsew")
        self._sync_param()

    def _sync_param(self):
        is_diploma = Q.REPORTS.get(self.opt_report.get()) is None
        self.ent_param.configure(state="normal" if is_diploma else "disabled")
        if not is_diploma:
            self.ent_param.delete(0, "end")

    def refresh(self):
        name = self.opt_report.get()
        sql = Q.REPORTS.get(name)
        if sql is None:  # Диплом
            raw = self.ent_param.get().strip()
            if not raw.isdigit():
                messagebox.showwarning("Отчёт", "Введите числовой ID участника.", parent=self.winfo_toplevel())
                return
            try:
                cols, rows = self.db.call_diploma(int(raw))
            except DBError as exc:
                messagebox.showerror("Диплом", str(exc), parent=self.winfo_toplevel())
                return
            self.table.set_data(cols, rows)
            self.app.set_status(f"Диплом сформирован, строк: {len(rows)}", "ok")
            return
        res = self.run_query(sql)
        if res:
            self.table.set_data(res[0], res[1])
            self.app.set_status(f"Отчёт «{name}»: строк {len(res[1])}", "ok")

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows, default_name="отчёт.csv")

    def _refresh_mv(self):
        if self.run_execute(Q.SQL_REFRESH_MV) is None:
            return
        self.app.set_status("Материализованное представление обновлено", "ok")
        messagebox.showinfo("Готово", "Волонтеры_1_4_курс обновлено.", parent=self.winfo_toplevel())


# ================================================================= Терминал
class TerminalScreen(BaseScreen):
    title = "Терминал SQL"

    SAMPLES = [
        'SELECT * FROM "Школьник" LIMIT 10;',
        'SELECT * FROM "Трек" ORDER BY "Название";',
        'SELECT "Статус", count(*) FROM "Заявка" GROUP BY 1;',
    ]

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_rowconfigure(4, weight=2)
        self.content.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self.content, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        top.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(top, text="Произвольный SQL. Выполняется под текущей ролью БД.",
                     text_color=C_MUTED).grid(row=0, column=0, sticky="w")
        self.opt_sample = ctk.CTkOptionMenu(top, values=self.SAMPLES, width=340,
                                            command=self._use_sample)
        self.opt_sample.grid(row=0, column=1, padx=4)

        self.editor = ctk.CTkTextbox(self.content, height=150, font=ui_font(family="Consolas", size=13))
        self.editor.grid(row=1, column=0, sticky="nsew", pady=4)
        self.editor.insert("1.0", self.SAMPLES[0])
        self.editor.bind("<Control-Return>", lambda e: (self._run(), "break")[1])

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", pady=4)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(bar, text="Очистить", width=110, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._clear).grid(row=0, column=1, padx=4)
        ctk.CTkButton(bar, text="Выполнить (Ctrl+Enter)", width=210, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._run).grid(row=0, column=2, padx=4)

        ctk.CTkLabel(self.content, text="Результат", text_color=C_TEXT,
                     font=ui_font(size=15, weight="bold")).grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.table = DataTable(self.content, height=12)
        self.table.grid(row=4, column=0, sticky="nsew", pady=4)

    def _use_sample(self, value):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", value)

    def _clear(self):
        self.editor.delete("1.0", "end")
        self.table.clear()

    def _run(self):
        sql = self.editor.get("1.0", "end").strip()
        if not sql:
            return
        try:
            cols, rows = self.db.query(sql)
        except DBError as exc:
            self.table.clear()
            self.app.set_status(str(exc)[:160], "err")
            messagebox.showerror("Ошибка SQL", str(exc), parent=self.winfo_toplevel())
            return
        if cols:
            self.table.set_data(cols, rows)
            self.app.set_status(f"Успешно: строк {len(rows)}", "ok")
        else:
            self.table.clear()
            self.app.set_status("Запрос выполнен (без набора данных)", "ok")
            messagebox.showinfo("SQL", "Запрос выполнен успешно.", parent=self.winfo_toplevel())


# =============================================================== Справочники
class DictionariesScreen(BaseScreen):
    """Раздел «Справочники»: слева список таблиц, справа — таблица записей.

    Содержит простые справочники (Города, Улицы, ...) и промежуточные
    (связующие) таблицы (Преподаватели треков, Заявки, Посещаемость, ...).
    """

    title = "Справочники"

    def build(self):
        self.current = None
        self._all_cols = []
        self._all_rows = []
        self._all_tags = []

        self.content.grid_columnconfigure(1, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        # --- левое меню таблиц
        nav = ctk.CTkScrollableFrame(self.content, width=250, fg_color=C_PANEL,
                                     corner_radius=12, border_width=1, border_color=C_BORDER)
        nav.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        self.nav_buttons = {}
        for grp, items in R.groups():
            ctk.CTkLabel(nav, text=grp, text_color=C_MUTED,
                         font=ui_font(size=12, weight="bold")
                         ).pack(anchor="w", padx=12, pady=(12, 4))
            for res in items:
                btn = ctk.CTkButton(nav, text=res.title, anchor="w", height=30,
                                    fg_color="transparent", text_color=C_TEXT,
                                    hover_color=C_PANEL_2,
                                    command=lambda r=res: self.select(r))
                btn.pack(fill="x", padx=8, pady=2)
                self.nav_buttons[res.key] = btn

        # --- правая часть
        right = ctk.CTkFrame(self.content, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        bar = ctk.CTkFrame(right, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(3, weight=0)
        self.lbl_title = ctk.CTkLabel(bar, text="", font=ui_font(size=16, weight="bold"),
                                      text_color=C_TEXT)
        self.lbl_title.grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.lbl_count = ctk.CTkLabel(bar, text="", text_color=C_MUTED)
        self.lbl_count.grid(row=0, column=1, sticky="w", padx=8)
        self.ent_search = ctk.CTkEntry(bar, placeholder_text="Поиск по таблице…", width=240)
        self.ent_search.grid(row=0, column=3, padx=6, sticky="e")
        self.ent_search.bind("<KeyRelease>", lambda e: self._render_rows())
        ctk.CTkButton(bar, text="Сброс", width=80, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._clear_search).grid(row=0, column=4, padx=(0, 12))

        tools = ctk.CTkFrame(right, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", pady=(0, 4))
        tools.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(tools, text="Обновить", width=110, command=self.refresh
                      ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(tools, text="Добавить", width=110, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._add).grid(row=0, column=2, padx=4)
        ctk.CTkButton(tools, text="Изменить", width=110, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._edit).grid(row=0, column=3, padx=4)
        ctk.CTkButton(tools, text="Удалить", width=110, fg_color=C_ERROR,
                      hover_color="#991b1b", command=self._delete).grid(row=0, column=4, padx=4)
        ctk.CTkButton(tools, text="Экспорт CSV", width=130, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._export).grid(row=0, column=5, padx=(4, 4))

        self.table = DataTable(right, height=16, on_double_click=self._edit)
        self.table.grid(row=2, column=0, sticky="nsew")

        self.select(R.RESOURCES[0])

    # --------------------------------------------------------------- выбор
    def select(self, resource):
        self.current = resource
        self.lbl_title.configure(text=resource.title)
        for key, btn in self.nav_buttons.items():
            active = key == resource.key
            btn.configure(fg_color=C_PRIMARY if active else "transparent",
                          text_color="#ffffff" if active else C_TEXT)
        self.ent_search.delete(0, "end")
        self.refresh()

    # --------------------------------------------------------------- данные
    def refresh(self):
        if self.current is None:
            return
        res = self.run_query(self.current.list_sql)
        if not res:
            return
        cols, rows = res
        self._all_cols = list(cols)
        self._all_rows = [list(r) for r in rows]
        self._all_tags = [self._tag_for(r) for r in self._all_rows]
        self._render_rows()
        self.app.set_status(f"{self.current.title}: загружено {len(rows)} записей", "ok")

    def _tag_for(self, row):
        cols = self._all_cols
        if "Статус" in cols:
            return row_tag_for_status(row[cols.index("Статус")])
        if "Отметка" in cols:
            return "" if row[cols.index("Отметка")] else "warn"
        return ""

    def _render_rows(self):
        query = self.ent_search.get().strip().lower()
        if query:
            indexes = [i for i, r in enumerate(self._all_rows)
                       if any(query in str(v).lower() for v in r)]
        else:
            indexes = range(len(self._all_rows))
        rows = [self._all_rows[i] for i in indexes]
        tags = [self._all_tags[i] for i in indexes]
        self.table.set_data(self._all_cols, rows, tags,
                            hidden=self.current.hidden_columns())
        self.lbl_count.configure(text=f"Показано: {len(rows)} / {len(self._all_rows)}")

    def _clear_search(self):
        self.ent_search.delete(0, "end")
        self._render_rows()

    # --------------------------------------------------------------- CRUD
    def _selected_context(self):
        idx = self.table.selected_index()
        if idx is None:
            return None
        row = self.table.rows[idx]
        cols = {self.table.columns[i]: row[i] for i in range(len(self.table.columns))}
        current = {f.name: cols.get(f.name) for f in self.current.fields}
        pk_values = {name: cols.get(name) for name in self.current.pk}
        return current, pk_values

    def _add(self):
        if self.current is None:
            return
        RecordDialog(self, self.current, current=None)

    def _edit(self):
        if self.current is None:
            return
        ctx = self._selected_context()
        if ctx is None:
            messagebox.showinfo("Справочники", "Выберите строку в таблице.",
                                parent=self.winfo_toplevel())
            return
        RecordDialog(self, self.current, current=ctx[0], pk_values=ctx[1])

    def _delete(self):
        if self.current is None:
            return
        ctx = self._selected_context()
        if ctx is None:
            messagebox.showinfo("Справочники", "Выберите строку в таблице.",
                                parent=self.winfo_toplevel())
            return
        _, pk_values = ctx
        if not messagebox.askyesno("Удаление", "Удалить выбранную запись?", parent=self.winfo_toplevel()):
            return
        where = " AND ".join(f'"{c}" = %s' for c in self.current.pk)
        params = tuple(pk_values[c] for c in self.current.pk)
        n = self.run_execute(f'DELETE FROM "{self.current.table}" WHERE {where}', params)
        if n is None:
            return
        self.app.set_status(f"Удалено записей: {n}", "ok")
        self.refresh()

    def _export(self):
        cols = [c for c in self.table.columns if c not in self.table.hidden]
        indexes = [i for i, c in enumerate(self.table.columns) if c not in self.table.hidden]
        rows = [[r[i] for i in indexes] for r in self.table.rows]
        export_csv(self.winfo_toplevel(), cols, rows,
                   default_name=f"{self.current.key if self.current else 'table'}.csv")


# ----------------------------------------------------- универсальная форма
class RecordDialog(ctk.CTkToplevel):
    """Универсальная форма добавления/изменения записи ресурса (с валидацией)."""

    def __init__(self, screen, resource, current=None, pk_values=None):
        super().__init__(screen.winfo_toplevel())
        self.screen = screen
        self.resource = resource
        self.current = current or {}
        self.pk_values = pk_values or {}
        self.is_edit = current is not None
        self.fk_opts = {}
        self.widgets = {}

        self.title(f"{resource.title} — {'изменение' if self.is_edit else 'добавление'}")
        self.configure(fg_color=C_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self.resizable(False, False)
        self.after(60, self.lift)
        self.grab_set()
        self._load_fk()
        self._build()

    # ------------------------------------------------------------- данные
    def _load_fk(self):
        for f in self.resource.fields:
            if f.kind != "fk":
                continue
            res = self.screen.run_query(
                f'SELECT "{f.fk_value}", {f.fk_label} FROM "{f.fk_table}" ORDER BY 2')
            values, labels = [None], ["— не выбрано —"]
            if res:
                for vid, lbl in res[1]:
                    values.append(vid)
                    labels.append(str(lbl))
            self.fk_opts[f.name] = (values, labels)

    # ------------------------------------------------------------- построение
    def _build(self):
        ctk.CTkLabel(self, text=self.resource.title,
                     font=ui_font(size=18, weight="bold"), text_color=C_TEXT
                     ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 10))

        form = ctk.CTkFrame(self, fg_color="transparent")
        form.grid(row=1, column=0, sticky="ew", padx=20)
        form.grid_columnconfigure(1, weight=1)
        for i, f in enumerate(self.resource.fields):
            ctk.CTkLabel(form, text=f.label + (" *" if f.required else ""), text_color=C_MUTED
                         ).grid(row=i, column=0, sticky="w", pady=6, padx=(0, 12))
            widget = self._make_widget(form, f)
            widget.grid(row=i, column=1, sticky="ew", pady=6)
            self.widgets[f.name] = widget

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="e", padx=20, pady=(12, 16))
        ctk.CTkButton(btns, text="Отмена", width=100, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self.destroy).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Сохранить", width=130, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._save).grid(row=0, column=1)

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _make_widget(self, parent, f):
        cur = self.current.get(f.name)
        if f.kind == "bool":
            sw = ctk.CTkSwitch(parent, text="")
            value = cur if cur is not None else (f.default if f.default is not None else False)
            if value:
                sw.select()
            return sw
        if f.kind == "choice":
            choices = [str(c) for c in (f.choices or [])]
            om = ctk.CTkOptionMenu(parent, values=choices, width=280)
            value = cur if cur is not None else f.default
            om.set(str(value) if value in choices else (choices[0] if choices else ""))
            return om
        if f.kind == "fk":
            values, labels = self.fk_opts.get(f.name, ([None], ["— не выбрано —"]))
            om = ctk.CTkOptionMenu(parent, values=labels, width=340)
            if cur is not None and cur in values:
                om.set(labels[values.index(cur)])
            elif f.required and len(values) > 1:
                om.set(labels[1])
            else:
                om.set(labels[0])
            return om
        ent = ctk.CTkEntry(parent, width=340)
        value = cur if cur is not None else f.default
        if value is not None:
            ent.insert(0, str(value))
        return ent

    # ------------------------------------------------------------- сбор/сохранение
    def _collect(self):
        result = {}
        for f in self.resource.fields:
            w = self.widgets[f.name]
            if f.kind == "bool":
                result[f.name] = bool(w.get())
                continue
            if f.kind == "choice":
                result[f.name] = w.get()
            elif f.kind == "fk":
                values, labels = self.fk_opts[f.name]
                result[f.name] = values[labels.index(w.get())]
            else:
                raw = w.get().strip()
                if f.kind == "int":
                    if raw == "":
                        result[f.name] = None
                    else:
                        try:
                            number = int(raw)
                        except ValueError:
                            raise ValueError(f"Поле «{f.label}» должно быть целым числом.")
                        if f.min_value is not None and number < f.min_value:
                            raise ValueError(f"«{f.label}» не может быть меньше {f.min_value}.")
                        if f.max_value is not None and number > f.max_value:
                            raise ValueError(f"«{f.label}» не может быть больше {f.max_value}.")
                        result[f.name] = number
                else:
                    result[f.name] = raw
            if f.required and result[f.name] in (None, ""):
                raise ValueError(f"Поле «{f.label}» обязательно для заполнения.")
        return result

    def _save(self):
        try:
            values = self._collect()
        except ValueError as exc:
            messagebox.showwarning("Проверка данных", str(exc), parent=self)
            return
        table = self.resource.table
        if self.is_edit:
            set_cols = [f.name for f in self.resource.fields]
            set_sql = ", ".join(f'"{c}" = %s' for c in set_cols)
            where = " AND ".join(f'"{c}" = %s' for c in self.resource.pk)
            params = [values[c] for c in set_cols] + [self.pk_values[c] for c in self.resource.pk]
            affected = self.screen.run_execute(f'UPDATE "{table}" SET {set_sql} WHERE {where}',
                                               tuple(params))
        else:
            cols = [f.name for f in self.resource.fields]
            placeholders = ", ".join(["%s"] * len(cols))
            columns = ", ".join(f'"{c}"' for c in cols)
            affected = self.screen.run_execute(
                f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders})',
                tuple(values[c] for c in cols))
        if affected is None:
            return
        self.screen.app.set_status("Запись сохранена", "ok")
        self.screen.refresh()
        self.destroy()


# ================================================================== Документы
class DocumentsScreen(BaseScreen):
    """Раздел «Документы» (пункт ТЗ 4).

    Поле текста запроса, набор готовых документов (≥3), вывод результата
    таблицей и кнопка экспорта в файл.
    """

    title = "Документы"

    def build(self):
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(4, weight=1)

        top = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(top, text=tr("doc.pick"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=10)
        titles = [t for t, _, _ in Q.DOCUMENTS]
        self.opt_doc = ctk.CTkOptionMenu(top, values=titles, width=300, command=self._pick)
        self.opt_doc.grid(row=0, column=1, sticky="w", padx=8)
        self.lbl_desc = ctk.CTkLabel(top, text="", text_color=C_MUTED, wraplength=460,
                                     justify="left")
        self.lbl_desc.grid(row=0, column=2, sticky="w", padx=12)

        ctk.CTkLabel(self.content, text=tr("doc.query"), text_color=C_TEXT,
                     font=ui_font(size=14, weight="bold")
                     ).grid(row=1, column=0, sticky="w", pady=(10, 2))
        self.editor = ctk.CTkTextbox(self.content, height=130,
                                     font=ui_font(size=13, family="Consolas"))
        self.editor.grid(row=2, column=0, sticky="ew")
        self.editor.bind("<Control-Return>", lambda e: (self._run(), "break")[1])

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.grid(row=3, column=0, sticky="ew", pady=6)
        bar.grid_columnconfigure(0, weight=1)
        self.lbl_count = ctk.CTkLabel(bar, text="", text_color=C_MUTED)
        self.lbl_count.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(bar, text=tr("doc.clear"), width=110, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._clear).grid(row=0, column=1, padx=4)
        ctk.CTkButton(bar, text=tr("doc.export"), width=150, fg_color=C_PANEL_2, text_color=C_TEXT,
                      command=self._export).grid(row=0, column=2, padx=4)
        ctk.CTkButton(bar, text=f"{tr('doc.run')} (Ctrl+Enter)", width=190, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._run).grid(row=0, column=3, padx=4)

        self.table = DataTable(self.content, height=14)
        self.table.grid(row=4, column=0, sticky="nsew", pady=(4, 0))

        self._pick(Q.DOCUMENTS[0][0])

    # ------------------------------------------------------------------ логика
    def _pick(self, title):
        for t, sql, desc in Q.DOCUMENTS:
            if t == title:
                self.editor.delete("1.0", "end")
                self.editor.insert("1.0", sql.strip())
                self.lbl_desc.configure(text=desc)
                break
        self._run()

    def _clear(self):
        self.editor.delete("1.0", "end")
        self.table.clear()
        self.lbl_count.configure(text="")

    def _run(self):
        sql = self.editor.get("1.0", "end").strip()
        if not sql:
            return
        try:
            cols, rows = self.db.query(sql)
        except DBError as exc:
            self.table.clear()
            self.app.set_status(str(exc)[:160], "err")
            messagebox.showerror("Ошибка запроса", str(exc), parent=self.winfo_toplevel())
            return
        if cols:
            self.table.set_data(cols, rows)
            self.lbl_count.configure(text=f"{tr('doc.rows')}: {len(rows)}")
            self.app.set_status(f"{tr('doc.rows')}: {len(rows)}", "ok")
        else:
            self.table.clear()
            self.lbl_count.configure(text="")
            self.app.set_status("Запрос выполнен (без набора данных)", "ok")

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="документ.csv")
