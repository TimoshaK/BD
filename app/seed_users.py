# -*- coding: utf-8 -*-
"""Создание персональных учётных записей приложения по данным БД.

Запуск:

    py "A:\\Repos\\БД\\itschool_app\\seed_users.py"

Для каждого школьника, преподавателя и волонтёра заводится учётная запись
(если её ещё нет):

    логин  = <роль>_<фамилия латиницей>_<ID>   (например, school_smirnov_1)
    пароль = <роль><ID>                          (например, school1)

Список логинов и паролей выгружается в ``credentials.csv`` рядом со скриптом.
"""

import sys

import auth
import config
from db import Database, DBError


def main():
    db = Database()
    try:
        db.connect(config.DEFAULT_HOST, config.DEFAULT_PORT, config.DEFAULT_DB,
                   config.DEFAULT_DB_USER, config.DEFAULT_DB_PASSWORD)
    except DBError as exc:
        print("Не удалось подключиться к базе:", exc)
        return 1
    try:
        rows = auth.ensure_role_accounts(db)
        if not rows:
            print("Столбцы-ссылки не найдены — примените миграцию 01_app_user_links.sql.")
            return 1
        path = auth.export_credentials_csv(rows)
    finally:
        db.close()

    created = sum(1 for row in rows if row["created"])
    print(f"Всего учётных записей по данным БД: {len(rows)} "
          f"(создано сейчас: {created})")
    print(f"Логины и пароли выгружены в: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
