# -*- coding: utf-8 -*-
"""Реестр «ресурсов» приложения: справочники и промежуточные (связующие) таблицы.

Каждый ресурс описывает таблицу БД и набор полей, достаточный для
универсального экрана «Справочники»: просмотр, поиск, добавление,
изменение и удаление записей (CRUD) без написания отдельного экрана
под каждую таблицу.

Пункты ТЗ, которые закрывает этот модуль:
  * 3  — просмотр/изменение/добавление/удаление/поиск по справочникам;
  * 9  — работа с промежуточными (связующими) таблицами;
  * 10 — замена внешних ключей на понятные названия в списках;
  * 12 — значения по умолчанию в формах добавления;
  * 16 — промежуточные таблицы вынесены в раздел «Справочники».
"""

from dataclasses import dataclass, field as dc_field
from typing import List, Optional


@dataclass
class Field:
    """Описание одного столбца/поля формы."""

    name: str                       # имя столбца в БД
    label: str                      # подпись в форме и таблице
    kind: str = "text"              # text | int | bool | choice | fk
    required: bool = False
    default: object = None          # значение по умолчанию в форме добавления
    choices: Optional[list] = None  # [(значение, подпись)] для kind="choice"
    fk_table: Optional[str] = None  # таблица-источник для kind="fk"
    fk_value: str = "ID"            # значение внешнего ключа
    fk_label: str = '"Название"'    # SQL-выражение подписи внешнего ключа
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    display: bool = True            # показывать колонку в списке


@dataclass
class Resource:
    key: str
    title: str
    table: str
    pk: List[str]
    fields: List[Field]
    list_sql: str
    group: str = "Справочники"
    serial_pk: bool = False
    hidden: List[str] = dc_field(default_factory=list)
    order_hint: int = 0

    def field(self, name):
        for f in self.fields:
            if f.name == name:
                return f
        return None

    def hidden_columns(self):
        return set(self.hidden)


# ------------------------------------------------------------------ генераторы
def dict_resource(key, title, table, group="Справочники", order=0):
    """Простой справочник «ID + Название»."""
    return Resource(
        key=key, title=title, table=table, pk=["ID"], serial_pk=True,
        fields=[Field("Название", "Название", required=True)],
        list_sql=f'SELECT "ID", "Название" FROM "{table}" ORDER BY "Название"',
        hidden=["ID"], group=group, order_hint=order,
    )


def _fk(name, label, table, expr='"Название"', required=True, display=True):
    return Field(name, label, kind="fk", required=required, fk_table=table,
                 fk_label=expr, display=display)


# ============================================================ простые справочники
_SIMPLE = [
    ("city", "Города", "Город"),
    ("street", "Улицы", "Улица"),
    ("school", "Учебные заведения", "Учебное заведение"),
    ("degree", "Учёные степени", "Ученая степень"),
    ("position", "Должности", "Должность"),
    ("workplace", "Места работы", "Место работы"),
    ("specialty", "Специальности", "Специальность"),
    ("faculty", "Факультеты", "Факультет"),
]

GROUP_DICT = "Справочники"
GROUP_LINK = "Промежуточные таблицы"

RESOURCES: List[Resource] = [
    dict_resource(k, t, tbl, order=i) for i, (k, t, tbl) in enumerate(_SIMPLE)
]

# Учебная группа — два поля
RESOURCES.append(Resource(
    key="group", title="Учебные группы", table="Учебная группа",
    pk=["ID"], serial_pk=True,
    fields=[Field("Название", "Название", required=True),
            Field("Шифр", "Шифр", required=True)],
    list_sql='SELECT "ID", "Название", "Шифр" FROM "Учебная группа" ORDER BY "Название"',
    hidden=["ID"], group=GROUP_DICT, order_hint=20,
))

# Аудитория — первичный ключ «Название»
RESOURCES.append(Resource(
    key="auditorium", title="Аудитории", table="Аудитория",
    pk=["Название"], serial_pk=False,
    fields=[Field("Название", "Название", required=True),
            Field("Вместимость", "Вместимость", kind="int", required=True, default=15,
                  min_value=1, max_value=1000)],
    list_sql='SELECT "Название", "Вместимость" FROM "Аудитория" ORDER BY "Название"',
    hidden=[], group=GROUP_DICT, order_hint=21,
))

# ==================================================== промежуточные таблицы (п.16)
RESOURCES.append(Resource(
    key="track_teachers", title="Преподаватели треков",
    table="Преподаватели трека", pk=["ID"], serial_pk=True,
    fields=[_fk("ID_Трека", "Трек", "Трек"),
            _fk("ID_Преподавателя", "Преподаватель", "Преподаватель",
                expr='"Фамилия" || \' \' || "Имя"')],
    list_sql="""
        SELECT pt."ID"                 AS "ID",
               pt."ID_Трека"           AS "ID_Трека",
               pt."ID_Преподавателя"   AS "ID_Преподавателя",
               "Трек"."Название"                   AS "Трек",
               "Преподаватель"."Фамилия" || ' ' || "Преподаватель"."Имя" AS "Преподаватель"
        FROM "Преподаватели трека" pt
        JOIN "Трек"          ON pt."ID_Трека" = "Трек"."ID"
        JOIN "Преподаватель" ON pt."ID_Преподавателя" = "Преподаватель"."ID"
        ORDER BY "Трек"."Название", "Преподаватель"."Фамилия"
    """,
    hidden=["ID", "ID_Трека", "ID_Преподавателя"], group=GROUP_LINK, order_hint=0,
))

RESOURCES.append(Resource(
    key="teacher_degrees", title="Учёные степени преподавателей",
    table="Ученые степени преподавателя",
    pk=["ID"], serial_pk=True,
    fields=[_fk("ID_Преподавателя", "Преподаватель", "Преподаватель",
                expr='"Фамилия" || \' \' || "Имя"'),
            _fk("ID_Ученой_степени", "Учёная степень", "Ученая степень")],
    list_sql="""
        SELECT ust."ID"                    AS "ID",
               ust."ID_Преподавателя"      AS "ID_Преподавателя",
               ust."ID_Ученой_степени"     AS "ID_Ученой_степени",
               "Преподаватель"."Фамилия" || ' ' || "Преподаватель"."Имя" AS "Преподаватель",
               "Ученая степень"."Название" AS "Учёная степень"
        FROM "Ученые степени преподавателя" ust
        JOIN "Преподаватель" ON ust."ID_Преподавателя" = "Преподаватель"."ID"
        JOIN "Ученая степень" ON ust."ID_Ученой_степени" = "Ученая степень"."ID"
        ORDER BY "Преподаватель"."Фамилия"
    """,
    hidden=["ID", "ID_Преподавателя", "ID_Ученой_степени"], group=GROUP_LINK, order_hint=1,
))

RESOURCES.append(Resource(
    key="application", title="Заявки", table="Заявка",
    pk=["ID"], serial_pk=True,
    fields=[_fk("ID_Школьника", "Школьник", "Школьник",
                expr='"Фамилия" || \' \' || "Имя"'),
            _fk("ID_Трека", "Трек", "Трек"),
            Field("Приоритет", "Приоритет", kind="int", required=True, default=1,
                  min_value=1, max_value=10),
            Field("Статус", "Статус", kind="choice", required=True,
                  default="На рассмотрении",
                  choices=["На рассмотрении", "Одобрена", "Отклонена", "В листе ожидания"])],
    list_sql="""
        SELECT "Заявка"."ID"            AS "ID",
               "Заявка"."ID_Школьника"  AS "ID_Школьника",
               "Заявка"."ID_Трека"      AS "ID_Трека",
               "Школьник"."Фамилия" || ' ' || "Школьник"."Имя" AS "Школьник",
               "Трек"."Название"        AS "Трек",
               "Заявка"."Приоритет"     AS "Приоритет",
               "Заявка"."Статус"        AS "Статус"
        FROM "Заявка"
        JOIN "Школьник" ON "Заявка"."ID_Школьника" = "Школьник"."ID"
        JOIN "Трек"     ON "Заявка"."ID_Трека" = "Трек"."ID"
        ORDER BY "Школьник"."Фамилия", "Заявка"."Приоритет"
    """,
    hidden=["ID", "ID_Школьника", "ID_Трека"], group=GROUP_LINK, order_hint=2,
))

RESOURCES.append(Resource(
    key="attendance", title="Посещаемость", table="Посещаемость",
    pk=["ID"], serial_pk=True,
    fields=[_fk("ID_Школьника", "Школьник", "Школьник",
                expr='"Фамилия" || \' \' || "Имя"'),
            _fk("ID_Расписания", "Занятие", "Расписание занятий",
                expr='"День"::text || \' \' || "Время_начала"'),
            Field("Отметка", "Отметка", kind="bool", default=True)],
    list_sql="""
        SELECT "Посещаемость"."ID"           AS "ID",
               "Посещаемость"."ID_Школьника" AS "ID_Школьника",
               "Посещаемость"."ID_Расписания" AS "ID_Расписания",
               "Школьник"."Фамилия" || ' ' || "Школьник"."Имя" AS "Школьник",
               "Трек"."Название" || ' · ' || "Занятие"."Название"
                   || ' · ' || "Расписание занятий"."День"      AS "Занятие",
               "Посещаемость"."Отметка"      AS "Отметка"
        FROM "Посещаемость"
        JOIN "Школьник" ON "Посещаемость"."ID_Школьника" = "Школьник"."ID"
        JOIN "Расписание занятий" ON "Посещаемость"."ID_Расписания" = "Расписание занятий"."ID"
        JOIN "Трек"    ON "Расписание занятий"."ID_Трека" = "Трек"."ID"
        JOIN "Занятие" ON "Расписание занятий"."ID_Занятия" = "Занятие"."ID"
        ORDER BY "Школьник"."Фамилия"
    """,
    hidden=["ID", "ID_Школьника", "ID_Расписания"], group=GROUP_LINK, order_hint=3,
))


def groups():
    """Возвращает [(группа, [ресурсы...]), ...] в порядке отображения."""
    result = []
    for grp in (GROUP_DICT, GROUP_LINK):
        items = sorted((r for r in RESOURCES if r.group == grp), key=lambda r: r.order_hint)
        if items:
            result.append((grp, items))
    return result
