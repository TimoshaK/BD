# -*- coding: utf-8 -*-
"""Экран «Печать и бейджи» (аддитивный раздел).

Закрывает пункты ТЗ, которых не было в интерфейсе:

  * печать бейджей для участников, преподавателей и волонтёров (PDF);
  * печать списков/документов/отчётов в PDF;
  * список волонтёров трека с контактными данными.

Модуль ничего не меняет в существующих экранах: он лишь добавляет новый раздел,
который переиспользует уже имеющиеся SQL-запросы (``queries.py``).
"""

import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

import badges
import queries as Q
from i18n import tr
from config import (
    C_TEXT, C_MUTED, C_PANEL, C_PANEL_2, C_PRIMARY, C_PRIMARY_HOVER, C_BORDER,
)
from widgets import DataTable, export_csv, export_pdf, ui_font
from screens import BaseScreen


class PrintScreen(BaseScreen):
    """Печать бейджей и таблиц (PDF/CSV)."""

    title = "Печать и бейджи"

    BADGE_PARTICIPANTS = "Бейджи: участники"
    BADGE_TEACHERS = "Бейджи: преподаватели"
    BADGE_VOLUNTEERS = "Бейджи: волонтёры"
    LIST_TRACK_PARTICIPANTS = "Участники трека"
    LIST_TRACK_VOLUNTEERS = "Волонтёры трека (с контактами)"

    def build(self):
        self.content.grid_rowconfigure(2, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        self.track_ids, self.track_labels = [], []
        self._badge_kind = None
        self._last_sql, self._last_params = None, ()

        bar = ctk.CTkFrame(self.content, fg_color=C_PANEL, corner_radius=12,
                           border_width=1, border_color=C_BORDER)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(bar, text=tr("print.what"), text_color=C_MUTED
                     ).grid(row=0, column=0, padx=(12, 6), pady=12)
        self.opt_what = ctk.CTkOptionMenu(bar, values=self._print_options(), width=320,
                                          command=lambda _v: self._sync())
        self.opt_what.grid(row=0, column=1, padx=6)

        ctk.CTkLabel(bar, text=tr("role.track"), text_color=C_MUTED
                     ).grid(row=0, column=2, padx=(12, 6))
        self.opt_track = ctk.CTkOptionMenu(bar, values=["—"], width=240)
        self.opt_track.grid(row=0, column=3, sticky="w", padx=6)

        ctk.CTkLabel(bar, text=tr("print.id"), text_color=C_MUTED
                     ).grid(row=0, column=4, sticky="e", padx=(12, 6))
        self.ent_id = ctk.CTkEntry(bar, width=120, placeholder_text="ID")
        self.ent_id.grid(row=0, column=5, padx=(0, 12))

        tools = ctk.CTkFrame(self.content, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", pady=(0, 4))
        tools.grid_columnconfigure(0, weight=1)
        self.lbl_info = ctk.CTkLabel(tools, text="", text_color=C_MUTED)
        self.lbl_info.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(tools, text=tr("print.preview"), width=140, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self.refresh
                      ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(tools, text=tr("role.export"), width=130, fg_color=C_PANEL_2,
                      text_color=C_TEXT, command=self._export_csv
                      ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(tools, text=tr("print.pdf"), width=150, fg_color=C_PRIMARY,
                      hover_color=C_PRIMARY_HOVER, command=self._print_pdf
                      ).grid(row=0, column=3, padx=4)

        self.table = DataTable(self.content, height=14)
        self.table.grid(row=2, column=0, sticky="nsew")

        self._load_tracks()
        self._sync()

    # ------------------------------------------------------------------ опции
    def _print_options(self):
        opts = [self.BADGE_PARTICIPANTS, self.BADGE_TEACHERS, self.BADGE_VOLUNTEERS,
                self.LIST_TRACK_PARTICIPANTS, self.LIST_TRACK_VOLUNTEERS]
        opts += [f"Документ: {t}" for t, _s, _d in Q.DOCUMENTS]
        opts += [f"Отчёт: {t}" for t in Q.REPORTS]
        return opts

    def _load_tracks(self):
        res = self.run_query(Q.SQL_TRACK_LIST)
        self.track_ids, self.track_labels = [], []
        if res:
            for tid, name in res[1]:
                self.track_ids.append(tid)
                self.track_labels.append(str(name))
        self.opt_track.configure(values=self.track_labels or ["— нет треков —"])
        if self.track_labels:
            self.opt_track.set(self.track_labels[0])

    def _sync(self):
        """Включает селектор трека только для списочных режимов, ID — для диплома."""
        what = self.opt_what.get()
        track_needed = what in (self.LIST_TRACK_PARTICIPANTS, self.LIST_TRACK_VOLUNTEERS)
        self.opt_track.configure(state="normal" if track_needed else "disabled")
        is_diploma = what.startswith("Отчёт: ") and Q.REPORTS.get(what[7:]) is None
        self.ent_id.configure(state="normal" if is_diploma else "disabled")
        self.refresh()

    # ------------------------------------------------------------------ данные
    def _track_id(self):
        label = self.opt_track.get()
        if label in self.track_labels:
            return self.track_ids[self.track_labels.index(label)]
        return None

    def _volunteers_track_sql(self):
        """SQL волонтёров трека: с контактами, если миграция применена."""
        try:
            res = self.db.query(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = %s AND column_name = %s", ("Волонтер", "Телефон"))
            if res and res[1]:
                return Q.SQL_VOLUNTEERS_OF_TRACK_CONTACTS
        except Exception:  # noqa: BLE001 — не роняем экран из-за проверки
            pass
        return Q.SQL_VOLUNTEERS_OF_TRACK

    def _query_for(self, what):
        """Возвращает ``(sql, params, badge_kind)`` для пункта или ``None``."""
        if what == self.BADGE_PARTICIPANTS:
            return Q.SQL_BADGE_PARTICIPANTS, (), "participant"
        if what == self.BADGE_TEACHERS:
            return Q.SQL_BADGE_TEACHERS, (), "teacher"
        if what == self.BADGE_VOLUNTEERS:
            return Q.SQL_BADGE_VOLUNTEERS, (), "volunteer"
        if what == self.LIST_TRACK_PARTICIPANTS:
            tid = self._track_id()
            return (Q.SQL_TRACK_STUDENTS, (tid,), None) if tid is not None else None
        if what == self.LIST_TRACK_VOLUNTEERS:
            tid = self._track_id()
            return (self._volunteers_track_sql(), (tid,), None) if tid is not None else None
        if what.startswith("Документ: "):
            title = what[len("Документ: "):]
            for t, sql, _d in Q.DOCUMENTS:
                if t == title:
                    return sql, (), None
        if what.startswith("Отчёт: "):
            title = what[len("Отчёт: "):]
            sql = Q.REPORTS.get(title)
            return ("__diploma__", (), None) if sql is None else (sql, (), None)
        return None

    def refresh(self):
        what = self.opt_what.get()
        spec = self._query_for(what)
        if spec is None:
            return
        sql, params, kind = spec
        self._badge_kind = kind
        self._last_sql, self._last_params = sql, params

        if sql == "__diploma__":
            raw = self.ent_id.get().strip()
            if not raw.isdigit():
                self.table.clear()
                self.lbl_info.configure(text="Введите числовой ID участника для диплома.")
                return
            try:
                cols, rows = self.db.call_diploma(int(raw))
            except Exception as exc:  # noqa: BLE001
                self.table.clear()
                self.app.set_status(str(exc), "err")
                messagebox.showerror("Диплом", str(exc), parent=self.winfo_toplevel())
                return
        else:
            res = self.run_query(sql, params, title="Ошибка печати")
            if res is None:
                self.table.clear()
                return
            cols, rows = res

        self.table.set_data(cols, rows)
        self.lbl_info.configure(text=f"{what} — {tr('doc.rows')}: {len(rows)}")
        self.app.set_status(f"{what}: {tr('doc.rows')} {len(rows)}", "ok")

    # ------------------------------------------------------------------ экспорт
    def _export_csv(self):
        if not self.table.rows:
            messagebox.showinfo("Экспорт", "Сначала выполните предпросмотр.",
                                parent=self.winfo_toplevel())
            return
        export_csv(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   default_name="печать.csv")

    def _print_pdf(self):
        what = self.opt_what.get()
        rows = self.table.rows
        if not rows:
            messagebox.showinfo("Печать", "Сначала выполните предпросмотр.",
                                parent=self.winfo_toplevel())
            return
        if self._badge_kind:
            path = filedialog.asksaveasfilename(
                parent=self.winfo_toplevel(), title="Сохранить бейджи в PDF",
                defaultextension=".pdf", initialfile="бейджи.pdf",
                filetypes=[("PDF", "*.pdf"), ("Все файлы", "*.*")])
            if not path:
                return
            try:
                cards = badges.build_badges(self._badge_kind, rows)
                badges.save_badges_pdf(path, cards)
                self.app.set_status(f"Бейджи: {len(cards)} шт → {path}", "ok")
                self._offer_open(path, f"Готово бейджей: {len(cards)}")
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("Печать", f"Не удалось создать PDF:\n{exc}",
                                     parent=self.winfo_toplevel())
            return
        export_pdf(self.winfo_toplevel(), self.table.columns, self.table.rows,
                   title=what, default_name="печать.pdf")

    def _offer_open(self, path, title):
        if messagebox.askyesno(title, f"Файл сохранён:\n{path}\n\nОткрыть его?",
                               parent=self.winfo_toplevel()):
            try:
                os.startfile(path)  # noqa: S606 — Windows: открыть программой по умолчанию
            except Exception as exc:  # noqa: BLE001
                messagebox.showinfo("Печать", f"{path}\n\n{exc}",
                                    parent=self.winfo_toplevel())
