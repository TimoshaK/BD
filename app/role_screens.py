# -*- coding: utf-8 -*-
"""Ролевые экраны: преподаватель, координатор волонтёров, волонтёр, участник.

Закрывают функциональность, положенную ролям приложения (пункт ТЗ 2):

  * Преподаватель       — участники своего трека, журнал посещаемости;
  * Координатор         — закрепление волонтёров за треками, график работы;
  * Волонтёр            — участники трека, расписание и аудитории;
  * Участник (школьник) — подача заявки, загрузка согласия, свой трек и расписание.

Учётная запись приложения связывается с доменной записью через столбцы
``"Пользователи"."Связь_Тип"`` и ``"Связь_ID"`` (миграция 01_app_user_links.sql).
Если связь не задана (например, на новой базе), экраны предлагают выбрать
нужную запись вручную — функциональность остаётся доступной.
"""

import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

import queries as Q
from i18n import tr
from config import (
    C_TEXT, C_MUTED, C_PANEL, C_PANEL_2, C_PRIMARY, C_PRIMARY_HOVER,
    C_SUCCESS, C_WARNING, C_ERROR, C_BORDER,
)
from widgets import DataTable, export_csv, ui_font, row_tag_for_status
from screens import BaseScreen


# --------------------------------------------------------------------- утилиты
def profile(app):
    """Возвращает (тип, ID) доменной записи, привязанной к текущей учётке."""
    user = app.user or {}
    return user.get("link_type"), user.get("link_id")


# Кэш доступности контактов волонтёра (миграция 02_volunteer_contacts.sql).
_VOL_CONTACTS = None


def _volunteer_contacts_available(db):
    """Есть ли у «Волонтер» столбцы контактов («Телефон»/«Email»). Кэшируется.

    Нужен для мягкой деградации: если миграция ещё не применена, экраны
    продолжают работать на старых запросах без контактов.
    """
    global _VOL_CONTACTS
    if _VOL_CONTACTS is None:
        try:
            res = db.query("SELECT 1 FROM information_schema.columns "
                           "WHERE table_name = %s AND column_name = %s",
                           ("Волонтер", "Телефон"))
            _VOL_CONTACTS = bool(res and res[1])
        except Exception:  # noqa: BLE001 — проверка не должна ронять экран
            _VOL_CONTACTS = False
    return _VOL_CONTACTS


def _options(screen, sql, params=None):
    """Готовит пары (значения, подписи) для выпадающего списка из запроса."""
    res = screen.run_query(sql, params) if params else screen.run_query(sql)
    ids, labels = [], []
    if res:
        for row in res[1]:
            ids.append(row[0])
            labels.append(str(row[1]))
    return ids, labels


# ================================================================ Преподаватель
class TeacherTrackScreen(BaseScreen):
    """Преподаватель: список участников своего трека."""

    title = "Мой трек"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=320,
                                           command=lambda _v: self.refresh())
        self.opt_track.grid(row=0, column=1, padx=6)
        ctk.CTkButton(bar, text=tr("role.export"), width=130, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._export).grid(row=0, column=2, padx=12)

        self.lbl_info = ctk.CTkLabel(self.content, text="", text_color=C_MUTED, anchor="w")
        self.lbl_info.grid(row=1, column=0, sticky="w", pady=(0, 4))
        self.table = DataTable(self.content, height=15)
        self.table.grid(row=2, column=0, sticky="nsew")
        self.content.grid_rowconfigure(2, weight=1)

    def _load_tracks(self):
        link_type, link_id = profile(self.app)
        res = None
        if link_type == "teacher" and link_id:
            res = self.run_query(Q.SQL_TEACHER_TRACK_LIST, (link_id,))
        if not res or not res[1]:
            # Связь не задана — показываем все треки (пользователь выберет свой).
            res = self.run_query(Q.SQL_TRACK_LIST)
        self.track_ids, self.track_labels = [], []
        if res:
            for tid, name in res[1]:
                self.track_ids.append(tid)
                self.track_labels.append(str(name))
        values = self.track_labels or ["— нет треков —"]
        self.opt_track.configure(values=values)
        self.opt_track.set(values[0])

    def refresh(self):
        if not self.track_ids:
            self._load_tracks()
        label = self.opt_track.get()
        if label not in self.track_labels:
            self.lbl_info.configure(text="Треки не найдены для этой учётной записи.")
            self.table.clear()
            return
        tid = self.track_ids[self.track_labels.index(label)]
        res = self.run_query(Q.SQL_TRACK_STUDENTS, (tid,))
        if not res:
            return
        self.table.set_data(res[0], res[1], hidden=["ID"])
        self.lbl_info.configure(text=f"Трек «{label}» — участников: {len(res[1])}")
        self.app.set_status(f"Участники трека «{label}»: {len(res[1])}", "ok")

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="участники_трека.csv")


class AttendanceJournalScreen(BaseScreen):
    """Преподаватель: ведение журнала посещаемости занятий своего трека."""

    title = "Журнал посещаемости"

    def build(self):
        self.content.grid_rowconfigure(2, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []
        self.lesson_ids, self.lesson_labels = [], []
        self._journal = []  # [ [sid, pid, fio, mark], ... ]

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for i in (0, 2, 4):
            bar.grid_columnconfigure(i, weight=0)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=(12, 6), pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=260,
                                           command=lambda _v: self._load_lessons())
        self.opt_track.grid(row=0, column=1, padx=6)
        ctk.CTkLabel(bar, text=tr("role.lesson"), text_color=C_MUTED
                     ).grid(row=0, column=2, sticky="w", padx=(12, 6))
        self.opt_lesson = ctk.CTkOptionMenu(bar, values=["—"], width=280,
                                            command=lambda _v: self.refresh())
        self.opt_lesson.grid(row=0, column=3, padx=6)

        tools = ctk.CTkFrame(self.content, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", pady=(0, 4))
        tools.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(tools, text=tr("role.mark_all"), width=150, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=lambda: self._mark_all(True)
                      ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(tools, text=tr("role.unmark_all"), width=150, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=lambda: self._mark_all(False)
                      ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(tools, text=tr("role.save_journal"), width=170, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._save).grid(row=0, column=3, padx=4)

        self.lbl_info = ctk.CTkLabel(self.content, text="", text_color=C_MUTED, anchor="w")
        self.lbl_info.grid(row=2, column=0, sticky="w")
        self.table = DataTable(self.content, height=14, on_double_click=self._toggle)
        self.table.grid(row=3, column=0, sticky="nsew")
        self.content.grid_rowconfigure(3, weight=1)

    def _load_tracks(self):
        link_type, link_id = profile(self.app)
        res = None
        if link_type == "teacher" and link_id:
            res = self.run_query(Q.SQL_TEACHER_TRACK_LIST, (link_id,))
        if not res or not res[1]:
            res = self.run_query(Q.SQL_TRACK_LIST)
        self.track_ids, self.track_labels = [], []
        if res:
            for tid, name in res[1]:
                self.track_ids.append(tid)
                self.track_labels.append(str(name))
        values = self.track_labels or ["— нет треков —"]
        self.opt_track.configure(values=values)
        self.opt_track.set(values[0])
        self._load_lessons()

    def _load_lessons(self):
        label = self.opt_track.get()
        self.lesson_ids, self.lesson_labels = [], []
        if label in self.track_labels:
            tid = self.track_ids[self.track_labels.index(label)]
            res = self.run_query(Q.SQL_TRACK_LESSONS, (tid,))
            if res:
                for lid, when, name in res[1]:
                    self.lesson_ids.append(lid)
                    self.lesson_labels.append(f"{when} · {name}")
        values = self.lesson_labels or ["— нет занятий —"]
        self.opt_lesson.configure(values=values)
        self.opt_lesson.set(values[0])
        self.refresh()

    def refresh(self):
        if not self.track_labels:
            self._load_tracks()
            return
        label = self.opt_lesson.get()
        if label not in self.lesson_labels:
            self._journal = []
            self.table.clear()
            self.lbl_info.configure(text="Для выбранного трека нет занятий в расписании.")
            return
        sid = self.lesson_ids[self.lesson_labels.index(label)]
        self.schedule_id = sid
        res = self.run_query(Q.SQL_JOURNAL, (sid,))
        if not res:
            return
        self._journal = [[r[0], r[3], r[1], bool(r[2])] for r in res[1]]
        self._render()
        self.app.set_status(f"Журнал занятия «{label}»: участников {len(self._journal)}", "ok")

    def _render(self):
        rows = [[j[0], j[2], "был" if j[3] else "не был"] for j in self._journal]
        tags = ["ok" if j[3] else "warn" for j in self._journal]
        self.table.set_data(["ID", "ФИО", "Отметка"], rows, tags, hidden=["ID"])
        self.lbl_info.configure(
            text=f"Посещают: {sum(1 for j in self._journal if j[3])} из {len(self._journal)} "
                 f"(двойной щелчок — переключить отметку)")

    def _toggle(self):
        idx = self.table.selected_index()
        if idx is None:
            return
        self._journal[idx][3] = not self._journal[idx][3]
        self._render()

    def _mark_all(self, value):
        for j in self._journal:
            j[3] = value
        self._render()

    def _save(self):
        if not self._journal:
            messagebox.showinfo("Журнал", "Нет данных для сохранения.",
                                parent=self.winfo_toplevel())
            return
        saved = 0
        for sid, pid, _fio, mark in self._journal:
            if pid:
                if self.run_execute(Q.SQL_ATTUPDATE, (mark, pid)) is None:
                    return
            else:
                if self.run_execute(Q.SQL_ATTINSERT, (sid, self.schedule_id, mark)) is None:
                    return
            saved += 1
        self.app.set_status(f"Журнал сохранён (отметок: {saved})", "ok")
        messagebox.showinfo("Журнал", f"Сохранено отметок: {saved}.",
                            parent=self.winfo_toplevel())
        self.refresh()


# ======================================================== Координатор волонтёров
class VolunteersScreen(BaseScreen):
    """Координатор: закрепление волонтёров за треками."""

    title = "Волонтёры и треки"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.volunteer_track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=(12, 6), pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=320)
        self.opt_track.grid(row=0, column=1, padx=6)
        ctk.CTkButton(bar, text=tr("role.assign"), width=170, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._assign).grid(row=0, column=2, padx=12)

        self.lbl_info = ctk.CTkLabel(self.content, text="", text_color=C_MUTED, anchor="w")
        self.lbl_info.grid(row=1, column=0, sticky="w", pady=(0, 4))
        self.table = DataTable(self.content, height=15)
        self.table.grid(row=2, column=0, sticky="nsew")
        self.content.grid_rowconfigure(2, weight=1)

    def _load_tracks(self):
        self.track_ids = [None]
        self.track_labels = [tr("role.unassign")]
        ids, labels = _options(self, Q.SQL_TRACK_LIST)
        self.track_ids += ids
        self.track_labels += labels
        self.opt_track.configure(values=self.track_labels)
        self.opt_track.set(self.track_labels[0])

    def refresh(self):
        if not self.track_labels:
            self._load_tracks()
        # С контактами, если применена миграция 02; иначе — прежний запрос.
        sql = (Q.SQL_VOLUNTEERS_CONTACTS if _volunteer_contacts_available(self.db)
               else Q.SQL_VOLUNTEERS)
        res = self.run_query(sql)
        if res:
            # ID_Трека скрыт, но хранится в строке.
            self.table.set_data(res[0], res[1], hidden=["ID", "ID_Трека"])
            self.lbl_info.configure(text=f"Волонтёров: {len(res[1])}. "
                                         f"Выберите волонтёра и трек, затем «Закрепить».")
        self.app.set_status("Список волонтёров обновлён", "ok")

    def _assign(self):
        row = self.table.selected_full_row()
        if row is None:
            messagebox.showinfo("Волонтёры", "Выберите волонтёра в таблице.",
                                parent=self.winfo_toplevel())
            return
        vol_id = row[0]
        label = self.opt_track.get()
        if label not in self.track_labels:
            return
        track_id = self.track_ids[self.track_labels.index(label)]
        if self.run_execute(Q.SQL_VOLUNTEER_SET_TRACK, (track_id, vol_id)) is None:
            return
        self.app.set_status("Волонтёр закреплён за треком", "ok")
        self.refresh()


class WorkScheduleScreen(BaseScreen):
    """Координатор: график работы волонтёров (по расписанию трека)."""

    title = "График работы волонтёров"

    def build(self):
        self.content.grid_rowconfigure(2, weight=2)
        self.content.grid_rowconfigure(4, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=320,
                                           command=lambda _v: self.refresh())
        self.opt_track.grid(row=0, column=1, padx=6)

        ctk.CTkLabel(self.content, text=tr("role.schedule"), text_color=C_TEXT,
                     font=ui_font(size=14, weight="bold")).grid(row=1, column=0, sticky="w")
        self.table = DataTable(self.content, height=9)
        self.table.grid(row=2, column=0, sticky="nsew", pady=(2, 8))

        ctk.CTkLabel(self.content, text=tr("role.volunteers_on_track"), text_color=C_TEXT,
                     font=ui_font(size=14, weight="bold")).grid(row=3, column=0, sticky="w")
        self.vol_table = DataTable(self.content, height=5)
        self.vol_table.grid(row=4, column=0, sticky="nsew")

    def _load_tracks(self):
        self.track_ids, self.track_labels = _options(self, Q.SQL_TRACK_LIST)
        values = self.track_labels or ["— нет треков —"]
        self.opt_track.configure(values=values)
        self.opt_track.set(values[0])

    def refresh(self):
        if not self.track_labels:
            self._load_tracks()
        label = self.opt_track.get()
        if label not in self.track_labels:
            return
        tid = self.track_ids[self.track_labels.index(label)]
        res = self.run_query(Q.SQL_TRACK_SCHEDULE, (tid,))
        if res:
            self.table.set_data(res[0], res[1])
        vol_sql = (Q.SQL_VOLUNTEERS_OF_TRACK_CONTACTS
                   if _volunteer_contacts_available(self.db)
                   else Q.SQL_VOLUNTEERS_OF_TRACK)
        res = self.run_query(vol_sql, (tid,))
        if res:
            self.vol_table.set_data(res[0], res[1])
        self.app.set_status(f"График работы по треку «{label}»", "ok")


# ======================================================================= Волонтёр
class VolunteerTrackScreen(BaseScreen):
    """Волонтёр: участники закреплённого трека."""

    title = "Участники трека"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=320,
                                           command=lambda _v: self.refresh())
        self.opt_track.grid(row=0, column=1, padx=6)
        ctk.CTkButton(bar, text=tr("role.export"), width=130, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._export).grid(row=0, column=2, padx=12)

        self.lbl_info = ctk.CTkLabel(self.content, text="", text_color=C_MUTED, anchor="w")
        self.lbl_info.grid(row=1, column=0, sticky="w", pady=(0, 4))
        self.table = DataTable(self.content, height=15)
        self.table.grid(row=2, column=0, sticky="nsew")
        self.content.grid_rowconfigure(2, weight=1)

    def _load_tracks(self):
        self.track_ids, self.track_labels = _options(self, Q.SQL_TRACK_LIST)
        # Предпочитаем трек, закреплённый за волонтёром.
        link_type, link_id = profile(self.app)
        preferred = None
        if link_type == "volunteer" and link_id:
            res = self.run_query(Q.SQL_VOLUNTEER_PROFILE, (link_id,))
            if res and res[1]:
                preferred = res[1][0][0]
        values = self.track_labels or ["— нет треков —"]
        self.opt_track.configure(values=values)
        if preferred in self.track_ids:
            self.opt_track.set(self.track_labels[self.track_ids.index(preferred)])
        else:
            self.opt_track.set(values[0])

    def refresh(self):
        if not self.track_labels:
            self._load_tracks()
        label = self.opt_track.get()
        if label not in self.track_labels:
            return
        tid = self.track_ids[self.track_labels.index(label)]
        res = self.run_query(Q.SQL_TRACK_STUDENTS, (tid,))
        if res:
            self.table.set_data(res[0], res[1], hidden=["ID"])
            self.lbl_info.configure(text=f"Трек «{label}» — участников: {len(res[1])}")
        self.app.set_status(f"Участники трека «{label}»", "ok")

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="участники_трека.csv")


class VolunteerScheduleScreen(BaseScreen):
    """Волонтёр: расписание и аудитории закреплённого трека."""

    title = "Расписание и аудитории"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=320,
                                           command=lambda _v: self.refresh())
        self.opt_track.grid(row=0, column=1, padx=6)
        ctk.CTkButton(bar, text=tr("role.export"), width=130, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._export).grid(row=0, column=2, padx=12)

        self.table = DataTable(self.content, height=16)
        self.table.grid(row=1, column=0, sticky="nsew")

    def _load_tracks(self):
        self.track_ids, self.track_labels = _options(self, Q.SQL_TRACK_LIST)
        link_type, link_id = profile(self.app)
        preferred = None
        if link_type == "volunteer" and link_id:
            res = self.run_query(Q.SQL_VOLUNTEER_PROFILE, (link_id,))
            if res and res[1]:
                preferred = res[1][0][0]
        values = self.track_labels or ["— нет треков —"]
        self.opt_track.configure(values=values)
        if preferred in self.track_ids:
            self.opt_track.set(self.track_labels[self.track_ids.index(preferred)])
        else:
            self.opt_track.set(values[0])

    def refresh(self):
        if not self.track_labels:
            self._load_tracks()
        label = self.opt_track.get()
        if label not in self.track_labels:
            return
        tid = self.track_ids[self.track_labels.index(label)]
        res = self.run_query(Q.SQL_TRACK_SCHEDULE, (tid,))
        if res:
            self.table.set_data(res[0], res[1])
        self.app.set_status(f"Расписание трека «{label}»", "ok")

    def _export(self):
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="расписание.csv")


# ============================================================= Участник (школьник)
class MyApplicationScreen(BaseScreen):
    """Участник: своя карточка, подача заявки и загрузка согласия."""

    title = "Моя заявка"

    def build(self):
        self.content.grid_columnconfigure(0, weight=1)
        self.schoolboy_ids, self.schoolboy_labels = [], []
        self.track_ids, self.track_labels = [], []

        # Карточка участника.
        self.card = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                                 border_width=1, border_color=C_BORDER)
        self.card.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.card.grid_columnconfigure(1, weight=1)
        self.lbl_card = ctk.CTkLabel(self.card, text="", text_color=C_TEXT, justify="left",
                                     anchor="w")
        self.lbl_card.grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 4))
        self.lbl_consent = ctk.CTkLabel(self.card, text="", text_color=C_MUTED)
        self.lbl_consent.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
        ctk.CTkButton(self.card, text=tr("role.upload_consent"), width=200, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._upload_consent
                      ).grid(row=1, column=1, sticky="e", padx=16, pady=(0, 12))

        # Форма подачи заявки.
        form = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                            border_width=1, border_color=C_BORDER)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        form.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(form, text=tr("role.new_application"), text_color=C_TEXT,
                     font=ui_font(size=14, weight="bold")
                     ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        row.grid_columnconfigure(0, weight=1)
        self.opt_track = ctk.CTkOptionMenu(row, values=["—"], width=300)
        self.opt_track.grid(row=0, column=1, padx=(0, 8))
        self.ent_priority = ctk.CTkEntry(row, width=110, placeholder_text="приоритет")
        self.ent_priority.insert(0, "1")
        self.ent_priority.grid(row=0, column=2, padx=8)
        ctk.CTkButton(row, text=tr("role.submit"), width=150, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._submit).grid(row=0, column=3)

        ctk.CTkLabel(self.content, text=tr("role.my_applications"), text_color=C_TEXT,
                     font=ui_font(size=14, weight="bold")).grid(row=2, column=0, sticky="w")
        self.table = DataTable(self.content, height=8)
        self.table.grid(row=3, column=0, sticky="nsew")
        self.content.grid_rowconfigure(3, weight=1)

    # --------------------------------------------------------------- данные
    def _resolve_schoolboy(self):
        link_type, link_id = profile(self.app)
        if link_type == "applicant" and link_id:
            return link_id
        # Запасной вариант: выбираем первого школьника.
        ids, labels = _options(self, Q.SQL_SCHOOLBOY_LIST)
        self.schoolboy_ids, self.schoolboy_labels = ids, labels
        return ids[0] if ids else None

    def refresh(self):
        self.sid = self._resolve_schoolboy()
        if not self.sid:
            self.lbl_card.configure(text="Учётная запись не привязана к участнику.")
            self.table.clear()
            return
        res = self.run_query(Q.SQL_SCHOOLBOY_CARD, (self.sid,))
        if res and res[1]:
            r = res[1][0]
            fio = " ".join(x for x in (r[0], r[1], r[2]) if x)
            self.lbl_card.configure(
                text=f"{fio}\nКласс: {r[3]} · Город: {r[4]}\nУчебное заведение: {r[5]}")
            consent = str(r[6]).strip().lower()
            loaded = consent not in ("", "нет", "none")
            self.lbl_consent.configure(
                text=("Согласие (СнОПД): загружено" if loaded else "Согласие (СнОПД): не загружено"),
                text_color=C_SUCCESS if loaded else C_ERROR)

        res = self.run_query(Q.SQL_SCHOOLBOY_APPS, (self.sid,))
        if res:
            self.table.set_data(res[0], res[1],
                                [row_tag_for_status(r[2]) for r in res[1]])

        if not self.track_labels:
            self.track_ids, self.track_labels = _options(self, Q.SQL_TRACK_LIST)
            values = self.track_labels or ["— нет треков —"]
            self.opt_track.configure(values=values)
            self.opt_track.set(values[0])
        self.app.set_status("Данные заявок обновлены", "ok")

    # --------------------------------------------------------------- действия
    def _submit(self):
        if not getattr(self, "sid", None):
            messagebox.showwarning("Заявка", "Учётная запись не привязана к участнику.",
                                   parent=self.winfo_toplevel())
            return
        label = self.opt_track.get()
        if label not in self.track_labels:
            messagebox.showwarning("Заявка", "Выберите трек.", parent=self.winfo_toplevel())
            return
        tid = self.track_ids[self.track_labels.index(label)]
        raw = self.ent_priority.get().strip() or "1"
        if not raw.isdigit() or not (1 <= int(raw) <= 10):
            messagebox.showwarning("Заявка", "Приоритет — целое число от 1 до 10.",
                                   parent=self.winfo_toplevel())
            return
        if self.run_execute(Q.SQL_APP_INSERT,
                            (self.sid, tid, int(raw), "На рассмотрении")) is None:
            return
        self.app.set_status("Заявка подана", "ok")
        messagebox.showinfo("Заявка", "Заявка подана и находится на рассмотрении.",
                            parent=self.winfo_toplevel())
        self.refresh()

    def _upload_consent(self):
        if not getattr(self, "sid", None):
            return
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(), title="Выберите файл согласия (СнОПД)",
            filetypes=[("PDF", "*.pdf"), ("Изображения", "*.png *.jpg *.jpeg"),
                       ("Документы", "*.doc *.docx"), ("Все файлы", "*.*")])
        if not path:
            return
        name = os.path.basename(path)
        if self.run_execute(Q.SQL_SET_CONSENT, (name, self.sid)) is None:
            return
        self.app.set_status(f"Согласие загружено: {name}", "ok")
        self.refresh()


class MyScheduleScreen(BaseScreen):
    """Участник: свой трек и расписание занятий."""

    title = "Мой трек и расписание"

    def build(self):
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.lbl_info = ctk.CTkLabel(self.content, text="", text_color=C_MUTED, anchor="w")
        self.lbl_info.grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.table = DataTable(self.content, height=16)
        self.table.grid(row=1, column=0, sticky="nsew")

    def refresh(self):
        link_type, link_id = profile(self.app)
        sid = link_id if (link_type == "applicant" and link_id) else None
        if sid is None:
            ids, _labels = _options(self, Q.SQL_SCHOOLBOY_LIST)
            sid = ids[0] if ids else None
        if sid is None:
            self.lbl_info.configure(text="Учётная запись не привязана к участнику.")
            self.table.clear()
            return
        res = self.run_query(Q.SQL_SCHOOLBOY_SCHEDULE, (sid,))
        if res:
            self.table.set_data(res[0], res[1])
            if not res[1]:
                self.lbl_info.configure(
                    text="По вашему треку пока нет одобренных заявок или занятий.")
            else:
                self.lbl_info.configure(text=f"Занятий в расписании: {len(res[1])}")
        self.app.set_status("Расписание обновлено", "ok")
