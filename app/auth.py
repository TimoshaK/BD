# -*- coding: utf-8 -*-
"""Аутентификация приложения «IT-Школа».

Закрывает пункты ТЗ:
  * 1 — окно аутентификации: логин, пароль, **хеширование пароля**;
  * 2 — ролевая модель: роль хранится в таблице и определяет меню.

Пароли хранятся не в открытом виде, а как хеш PBKDF2-HMAC-SHA256 со случайной
солью (модуль hashlib из стандартной библиотеки). Формат строки:
    pbkdf2_sha256$<итерации>$<соль-hex>$<хеш-hex>
Проверка выполняется сравнением с постоянным временем (hmac.compare_digest).
"""

import csv
import hashlib
import hmac
import os

from db import DBError

USERS_TABLE = "Пользователи"
_ITERATIONS = 200_000
_ALGO = "pbkdf2_sha256"

# Файл с логинами и паролями учётных записей, созданных по данным БД.
CREDENTIALS_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "credentials.csv")

# Роли приложения: код -> (отображаемое имя, роль БД PostgreSQL)
ROLE_NAMES = {
    "admin": "Администратор",
    "teacher": "Преподаватель",
    "coordinator": "Координатор волонтёров",
    "volunteer": "Волонтёр",
    "applicant": "Участник (школьник)",
}
ROLE_DB = {
    "admin": "role_admin",
    "teacher": "role_teacher",
    "coordinator": "role_coordinator_volunteer",
    "volunteer": "role_volunteer",
    "applicant": "role_applicant",
}

# Учётные записи, которые создаются при первом запуске (логин, пароль, роль).
DEFAULT_USERS = [
    ("admin", "admin_pass", "admin", "Администратор IT-Школы"),
    ("petr_teacher", "teacher_pass", "teacher", "Преподаватель Пётр"),
    ("olga_coordinator", "coord_pass", "coordinator", "Координатор Ольга"),
    ("volunteer_itschool", "volunteer_pass", "volunteer", "Волонтёр"),
    ("pupil_itschool", "pupil_pass", "applicant", "Участник (школьник)"),
]


class AuthError(Exception):
    """Ошибка аутентификации/учётной записи."""


# --------------------------------------------------------------------- хеши
def hash_password(password, iterations=_ITERATIONS):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{_ALGO}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    if not stored:
        return False
    try:
        algo, iters, salt_hex, hash_hex = stored.split("$")
        if algo != _ALGO:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


# ------------------------------------------------------------------ схема/данные
def users_table_exists(db):
    _, rows = db.query(
        "SELECT 1 FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_name = %s", (USERS_TABLE,))
    return bool(rows)


def _link_columns_available(db):
    """Есть ли в таблице пользователей столбцы-ссылки на доменные записи."""
    try:
        _, rows = db.query(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = %s "
            "AND column_name IN ('Связь_Тип', 'Связь_ID')", (USERS_TABLE,))
    except DBError:
        return False
    return {r[0] for r in rows} >= {"Связь_Тип", "Связь_ID"}


def ensure_schema(db):
    """Создаёт таблицу пользователей и заполняет её учётками по умолчанию.

    Возвращает True, если таблица существует/создана. Может бросить DBError,
    если у подключённой роли нет прав на DDL, — вызывающий код решает, что делать.
    """
    if not users_table_exists(db):
        db.execute(f'''
            CREATE TABLE "{USERS_TABLE}" (
                "ID"          serial PRIMARY KEY,
                "Логин"       varchar(50)  NOT NULL UNIQUE,
                "Хеш_пароля"  text         NOT NULL,
                "Роль"        varchar(20)  NOT NULL,
                "ФИО"         varchar(120),
                "Роль_БД"     varchar(60),
                "Связь_Тип"   varchar(20),
                "Связь_ID"    integer,
                "Активен"     boolean      NOT NULL DEFAULT true,
                "Создан"      timestamp    NOT NULL DEFAULT now()
            )
        ''')
    else:
        # Совместимость со старыми таблицами без столбцов-ссылок.
        for col in ('"Связь_Тип" varchar(20)', '"Связь_ID" integer'):
            try:
                db.execute(f'ALTER TABLE "{USERS_TABLE}" ADD COLUMN IF NOT EXISTS {col}')
            except DBError:
                # Нет прав на DDL (таблицей владеет суперпользователь) — не критично,
                # ролевые экраны тогда предложат выбрать запись вручную.
                break
    _, rows = db.query(f'SELECT count(*) FROM "{USERS_TABLE}"')
    if rows and rows[0][0] == 0:
        for login, password, role, fio in DEFAULT_USERS:
            db.execute(
                f'INSERT INTO "{USERS_TABLE}" ("Логин","Хеш_пароля","Роль","ФИО","Роль_БД") '
                f'VALUES (%s, %s, %s, %s, %s)',
                (login, hash_password(password), role, fio, ROLE_DB.get(role)))
    return True


# ------------------------------------------------- персональные учётные записи
# Транслитерация кириллицы в латиницу — для генерации логинов вида school_smirnov_1.
_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "і": "i", "ї": "i", "є": "e", "ґ": "g",
}

# Доменные таблицы, по которым создаются персональные учётные записи:
# (роль приложения, префикс логина, таблица).
ROLE_ACCOUNT_SOURCES = [
    ("teacher", "teacher", "Преподаватель"),
    ("volunteer", "volunteer", "Волонтер"),
    ("applicant", "school", "Школьник"),
]

# Пароли учётных записей по умолчанию — чтобы выгрузить их в CSV вместе с новыми.
_DEFAULT_PASSWORDS = {user: pwd for user, pwd, _role, _fio in DEFAULT_USERS}


def translit(text):
    """Транслитерация текста (кириллица → латиница); прочие символы как есть."""
    return "".join(_TRANSLIT.get(ch, ch) for ch in str(text or "").lower())


def _login_slug(text):
    """Логин-безопасный фрагмент: только строчные [a-z0-9_], без краевых «_»."""
    slug = "".join(ch if ch.isalnum() else "_" for ch in translit(text))
    while "__" in slug:
        slug = slug.replace("__", "_")
    return slug.strip("_")


def _unique_login(db, base):
    """Подбирает свободный логин (не длиннее 50 символов)."""
    login = _login_slug(base)[:50] or "user"
    _, rows = db.query(f'SELECT 1 FROM "{USERS_TABLE}" WHERE "Логин" = %s', (login,))
    if not rows:
        return login
    n = 2
    while True:
        cand = f"{login[:46]}_{n}"
        _, rows = db.query(f'SELECT 1 FROM "{USERS_TABLE}" WHERE "Логин" = %s', (cand,))
        if not rows:
            return cand
        n += 1


def ensure_role_accounts(db):
    """Создаёт персональные учётные записи по записям БД.

    Для каждого школьника, преподавателя и волонтёра заводится учётная запись,
    если её ещё нет. Формат (пункт «добавить пользователей на основе БД»):

        логин  = ``<роль>_<транслит фамилии>_<ID>``  (например, ``school_smirnov_1``)
        пароль = ``<роль><ID>``                       (например, ``school1``)

    Возвращает список словарей ``{login, password, role, fio, link_type,
    link_id, created}`` — по одной строке на каждую доменную запись. Записи,
    уже привязанные к учётной записи (например, заведённые вручную), попадают
    в результат с ``created=False`` и известным паролем (если он стандартный).

    Если в таблице пользователей нет столбцов-ссылок, вернуть нечего — [].
    """
    if not _link_columns_available(db):
        return []
    result = []
    for role, prefix, table in ROLE_ACCOUNT_SOURCES:
        _, recs = db.query(
            f'SELECT "ID","Фамилия","Имя","Отчество" FROM "{table}" ORDER BY "ID"')
        _, existing = db.query(
            f'SELECT "Связь_ID","Логин" FROM "{USERS_TABLE}" WHERE "Связь_Тип" = %s',
            (role,))
        linked = {r[0]: r[1] for r in existing}
        for rid, surname, name, patronymic in recs:
            fio = " ".join(p for p in (surname, name, patronymic) if p).strip()
            expected_login = _login_slug(f"{prefix}_{surname}_{rid}")[:50] or "user"
            password = f"{prefix}{rid}"
            if rid in linked:
                # Учётная запись уже есть. Если она заведена по этой же схеме —
                # пароль детерминированный и его можно указать; иначе (например,
                # заведённые вручную) показываем стандартный пароль, если знаем.
                existing_login = linked[rid]
                result.append({
                    "login": existing_login,
                    "password": password if existing_login == expected_login
                                else _DEFAULT_PASSWORDS.get(existing_login, ""),
                    "role": role, "fio": fio, "link_type": role, "link_id": rid,
                    "created": False,
                })
                continue
            login = _unique_login(db, f"{prefix}_{surname}_{rid}")
            db.execute(
                f'INSERT INTO "{USERS_TABLE}" '
                f'("Логин","Хеш_пароля","Роль","ФИО","Роль_БД","Связь_Тип","Связь_ID") '
                f"VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (login, hash_password(password), role, fio,
                 ROLE_DB.get(role), role, rid))
            result.append({
                "login": login, "password": password, "role": role, "fio": fio,
                "link_type": role, "link_id": rid, "created": True,
            })
    return result


def count_role_accounts(db):
    """Сколько персональных учётных записей ещё не создано (для быстрой проверки)."""
    if not _link_columns_available(db):
        return 0
    missing = 0
    for role, _prefix, table in ROLE_ACCOUNT_SOURCES:
        _, total = db.query(f'SELECT count(*) FROM "{table}"')
        _, have = db.query(
            f'SELECT count(*) FROM "{USERS_TABLE}" WHERE "Связь_Тип" = %s', (role,))
        missing += max(0, total[0][0] - have[0][0])
    return missing


def export_credentials_csv(rows, path=None):
    """Выгружает логины/пароли персональных учётных записей в CSV (для Excel)."""
    path = path or CREDENTIALS_CSV
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["Логин", "Пароль", "Роль", "ФИО", "Тип связи", "ID записи"])
        for row in rows:
            writer.writerow([
                row["login"], row["password"],
                ROLE_NAMES.get(row["role"], row["role"]), row["fio"],
                row["link_type"], row["link_id"],
            ])
    return path


# ---------------------------------------------------------------- проверки/CRUD
def authenticate(db, login, password):
    """Проверяет логин/пароль. Возвращает словарь пользователя или бросает AuthError."""
    login = (login or "").strip()
    if not login or not password:
        raise AuthError("Введите логин и пароль.")
    has_link = _link_columns_available(db)
    cols = '"ID","Логин","Хеш_пароля","Роль","ФИО","Активен"'
    if has_link:
        cols += ',"Связь_Тип","Связь_ID"'
    try:
        _, rows = db.query(
            f'SELECT {cols} FROM "{USERS_TABLE}" WHERE "Логин" = %s', (login,))
    except DBError as exc:
        raise AuthError(f"Не удалось проверить учётную запись: {exc}")
    if not rows:
        raise AuthError("Неверный логин или пароль.")
    row = rows[0]
    uid, uname, pwd_hash, role, fio, active = row[:6]
    link_type, link_id = (row[6], row[7]) if has_link else (None, None)
    if not verify_password(password, pwd_hash):
        raise AuthError("Неверный логин или пароль.")
    if not active:
        raise AuthError("Учётная запись отключена администратором.")
    return {"id": uid, "login": uname, "role": role if role in ROLE_NAMES else "applicant",
            "fio": fio or uname, "link_type": link_type, "link_id": link_id}


def change_password(db, user_id, old_password, new_password, confirm):
    """Меняет пароль пользователя (пункт 6 — «Сменить пароль»)."""
    if not new_password or len(new_password) < 5:
        raise AuthError("Новый пароль должен быть не короче 5 символов.")
    if new_password != confirm:
        raise AuthError("Новый пароль и подтверждение не совпадают.")
    _, rows = db.query(f'SELECT "Хеш_пароля" FROM "{USERS_TABLE}" WHERE "ID" = %s', (user_id,))
    if not rows or not verify_password(old_password, rows[0][0]):
        raise AuthError("Текущий пароль введён неверно.")
    db.execute(f'UPDATE "{USERS_TABLE}" SET "Хеш_пароля" = %s WHERE "ID" = %s',
               (hash_password(new_password), user_id))
    return True
