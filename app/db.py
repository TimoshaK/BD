# -*- coding: utf-8 -*-
"""Слой доступа к PostgreSQL.

Вся бизнес-логика и разграничение прав живут в самой СУБД. Приложение лишь
выполняет SQL от имени выбранной учётной записи (роли PostgreSQL).
"""

import psycopg2


class DBError(Exception):
    """Понятная пользователю ошибка БД."""


def _clean_err(exc):
    """Превращает исключение psycopg2 в одну короткую строку.

    Сообщения сервера на русской Windows приходят в cp1251, из-за чего
    psycopg2 может не суметь декодировать строку — тогда даём общий текст.
    """
    diag = getattr(exc, "diag", None)
    if diag is not None and getattr(diag, "message_primary", None):
        text = diag.message_primary
        detail = getattr(diag, "message_detail", None)
        return f"{text} ({detail})" if detail else text
    try:
        msg = str(exc).strip()
    except UnicodeDecodeError:
        return "Ошибка подключения: проверьте логин, пароль и доступность базы."
    if not msg:
        return exc.__class__.__name__
    # Отбрасываем техническую многострочную обвязку, оставляем суть.
    lines = [ln.strip() for ln in msg.splitlines() if ln.strip()]
    for ln in lines:
        if ln.upper().startswith("ВАЖНО") or ln.upper().startswith("ERROR") or ln.upper().startswith("FATAL"):
            return ln
    return lines[-1]


def _connection_error(host, port, exc):
    """Понятное сообщение для ошибок установления соединения."""
    raw = ""
    try:
        raw = str(exc)
    except UnicodeDecodeError:
        pass
    low = raw.lower()
    if ("is the server running" in low or "accepting tcp" in low
            or "could not connect" in low or "connection refused" in low
            or "timed out" in low or "timeout" in low):
        return (f"Нет соединения с {host}:{port}. Проверьте, что сервер PostgreSQL запущен "
                f"и что порт указан верно (для этой базы — 5433, не 5432/5434).")
    if "password authentication failed" in low or "authentication failed" in low:
        return "Неверный пароль пользователя СУБД. Проверьте логин и пароль."
    if "does not exist" in low and "database" in low:
        return "База данных не найдена. Проверьте имя базы (по умолчанию «IT-SCHOOL»)."
    return _clean_err(exc)


class Database:
    def __init__(self):
        self.conn = None
        self.host = None
        self.port = None
        self.dbname = None
        self.user = None
        self.role = None

    @property
    def connected(self):
        return self.conn is not None and self.conn.closed == 0

    # ------------------------------------------------------------------ connect
    def connect(self, host, port, dbname, user, password, role=None):
        try:
            self.conn = psycopg2.connect(
                host=host,
                port=int(port),
                dbname=dbname,
                user=user,
                password=password,
                connect_timeout=6,
                client_encoding="UTF8",
            )
        except UnicodeDecodeError:
            raise DBError("Не удалось подключиться: неверный логин или пароль.")
        except psycopg2.OperationalError as exc:
            raise DBError(_connection_error(host, port, exc))
        except psycopg2.Error as exc:
            raise DBError(_clean_err(exc))
        self.conn.autocommit = False
        self.host, self.port, self.dbname = host, port, dbname
        self.user, self.role = user, role
        # Уточняем фактического пользователя/базу.
        try:
            _, rows = self.query("SELECT current_user, current_database()")
            self.user, self.dbname = rows[0][0], rows[0][1]
        except DBError:
            pass
        return True

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
        self.conn = None

    # ------------------------------------------------------------------- helpers
    def _cursor(self):
        if not self.connected:
            raise DBError("Нет соединения с базой данных.")
        return self.conn.cursor()

    def query(self, sql, params=None):
        """Выполняет любой SQL. Возвращает (колонки, строки) для SELECT."""
        cur = self._cursor()
        try:
            cur.execute(sql, params)
            if cur.description is not None:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
            else:
                cols, rows = [], []
            self.conn.commit()
            return cols, rows
        except psycopg2.Error as exc:
            self.conn.rollback()
            raise DBError(_clean_err(exc))
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def execute(self, sql, params=None):
        """Для INSERT/UPDATE/DELETE. Возвращает число затронутых строк."""
        cur = self._cursor()
        try:
            cur.execute(sql, params)
            count = cur.rowcount
            self.conn.commit()
            return count
        except psycopg2.Error as exc:
            self.conn.rollback()
            raise DBError(_clean_err(exc))
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def call_diploma(self, schoolboy_id):
        """Вызов процедуры формирования диплома (курсор в одной транзакции)."""
        cur = self._cursor()
        try:
            cur.execute('CALL "СформироватьДиплом"(%s, %s)', (int(schoolboy_id), "diploma"))
            cur.execute('FETCH ALL FROM "diploma"')
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            self.conn.commit()
            return cols, rows
        except psycopg2.Error as exc:
            self.conn.rollback()
            raise DBError(_clean_err(exc))
        finally:
            cur.close()
