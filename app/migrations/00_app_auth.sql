-- ============================================================================
--  Приложение «IT-Школа» — своя аутентификация (пункты 1 и 2 ТЗ).
--  Таблица пользователей приложения с ХЕШИРОВАННЫМИ паролями и ролью.
--
--  Выполнять ОТ СУПЕРПОЛЬЗОВАТЕЛЯ в базе IT-SCHOOL (например, Timofey):
--      psql -U Timofey -d "IT-SCHOOL" -f 00_app_auth.sql
--  Само приложение создать таблицу не может: у role_admin нет права CREATE
--  на схему public, поэтому DDL делается один раз вручную.
--
--  Учётные записи (логин/пароль) заполнятся автоматически при первом входе
--  приложения (см. auth.DEFAULT_USERS):
--      admin / admin_pass (Администратор)   petr_teacher / teacher_pass
--      olga_coordinator / coord_pass         volunteer_itschool / volunteer_pass
--      pupil_itschool / pupil_pass
-- ============================================================================

CREATE TABLE IF NOT EXISTS "Пользователи" (
    "ID"          serial PRIMARY KEY,
    "Логин"       varchar(50)  NOT NULL UNIQUE,
    "Хеш_пароля"  text         NOT NULL,
    "Роль"        varchar(20)  NOT NULL,
    "ФИО"         varchar(120),
    "Роль_БД"     varchar(60),
    "Активен"     boolean      NOT NULL DEFAULT true,
    "Создан"      timestamp    NOT NULL DEFAULT now()
);

-- Администратор приложения управляет учётными записями.
GRANT SELECT, INSERT, UPDATE, DELETE ON "Пользователи" TO role_admin;
GRANT USAGE, SELECT ON SEQUENCE "Пользователи_ID_seq" TO role_admin;

-- Остальным ролям нужен только просмотр, чтобы приложение могло проверить
-- логин/пароль при подключении под их учётной записью СУБД.
GRANT SELECT ON "Пользователи" TO role_teacher;
GRANT SELECT ON "Пользователи" TO role_coordinator_volunteer;
GRANT SELECT ON "Пользователи" TO role_volunteer;
GRANT SELECT ON "Пользователи" TO role_applicant;
