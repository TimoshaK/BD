# -*- coding: utf-8 -*-
<#
    restore.ps1 — восстановление БД «IT-SCHOOL» и запуск приложения на другом ПК.

    Выполнять на ЦЕЛЕВОМ компьютере (Windows) из корня этого пакета.
    Требуется: Docker Desktop (запущен) и Python 3.10+.

    Скрипт:
      1) поднимает свежий контейнер PostgreSQL 18.6 с тем же портом 5433
         и тем же суперпользователем Timofey, что и на исходной машине;
      2) восстанавливает роли уровня кластера (globals.sql);
      3) создаёт базу IT-SCHOOL и восстанавливает данные (itschool.dump);
      4) сообщает, как запустить приложение.

    Порт и параметры подобраны так, чтобы приложение (config.py) заработало
    БЕЗ правок: 127.0.0.1:5433, база IT-SCHOOL, учётка admin_itschool/admin_pass.
#>

param(
    [string]$Container = "postgres-NGTU",
    [string]$Port      = "5433"
)

$ErrorActionPreference = "Stop"

$Here      = $PSScriptRoot
$SuperUser = "Timofey"     # суперпользователь и владелец базы (как на источнике)
$SuperPass = "Tima678"
$DbName    = "IT-SCHOOL"

function Fail($msg) { Write-Host "ОШИБКА: $msg" -ForegroundColor Red; exit 1 }

Write-Host "=== 1/4. Проверка окружения ===" -ForegroundColor Cyan
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Fail "Docker не найден. Установите и запустите Docker Desktop."
}
docker info *> $null
if ($LASTEXITCODE -ne 0) { Fail "Docker не запущен. Запустите Docker Desktop и повторите." }

$existing = docker ps -a --filter "name=^/$Container$" --format "{{.Names}}"
if ($existing -eq $Container) {
    Fail "Контейнер '$Container' уже существует. Удалите его (docker rm -f $Container) или переименуйте."
}

Write-Host "=== 2/4. Запуск контейнера PostgreSQL 18.6 на порту $Port ===" -ForegroundColor Cyan
docker run -d --name $Container `
    -e POSTGRES_USER=$SuperUser -e POSTGRES_PASSWORD=$SuperPass `
    -p "127.0.0.1:$Port`:5432" `
    -v itschool_data:/var/lib/postgresql `
    postgres:18.6
if ($LASTEXITCODE -ne 0) { Fail "Не удалось запустить контейнер." }

Write-Host "Ожидание готовности СУБД..."
for ($i = 0; $i -lt 60; $i++) {
    docker exec $Container pg_isready -U $SuperUser *> $null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 2
}
docker exec $Container pg_isready -U $SuperUser
if ($LASTEXITCODE -ne 0) { Fail "СУБД не поднялась за отведённое время." }

Write-Host "=== 3/4. Восстановление ролей и базы ===" -ForegroundColor Cyan
docker cp "$Here\db\globals.sql"   "${Container}:/tmp/globals.sql"
docker cp "$Here\db\itschool.dump" "${Container}:/tmp/itschool.dump"

# Роль Timofey уже создана образом как суперпользователь, поэтому строка
# CREATE ROLE "Timofey" даст ожидаемую ошибку "already exists" — её отсеиваем,
# чтобы она не пугала и не влияла на код возврата. Все остальные ошибки покажем.
Write-Host "— роли (globals.sql)…"
$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$roleOut = @(docker exec $Container psql -U $SuperUser -f /tmp/globals.sql 2>&1)
$ErrorActionPreference = $prev
$unexpected = @($roleOut | ForEach-Object { "$_" } |
    Where-Object { $_ -match 'ERROR' -and $_ -notmatch 'role "Timofey" already exists' })
if ($unexpected.Count -gt 0) {
    Write-Host "  Замечания при восстановлении ролей:" -ForegroundColor Yellow
    $unexpected | ForEach-Object { Write-Host "  $_" -ForegroundColor Yellow }
} else {
    Write-Host "  роли восстановлены штатно."
}

Write-Host "— создание базы $DbName…"
docker exec $Container createdb -U $SuperUser -O $SuperUser $DbName

Write-Host "— восстановление данных (itschool.dump)…"
docker exec $Container pg_restore -U $SuperUser -d $DbName /tmp/itschool.dump

Write-Host "=== 4/4. Проверка ===" -ForegroundColor Cyan
# Проверка намеренно без кириллицы: русские имена таблиц ненадёжно проходят
# через консоль PowerShell. Считаем таблицы и учётные записи СУБД.
$check = "SELECT current_database() AS db, " +
         "(SELECT count(*) FROM pg_roles WHERE rolcanlogin) AS login_roles, " +
         "(SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace " +
         " WHERE n.nspname = 'public' AND c.relkind = 'r') AS tables;"
docker exec $Container psql -U $SuperUser -d $DbName -c $check

Write-Host ""
Write-Host "ГОТОВО. База развёрнута на 127.0.0.1:$Port (БД $DbName)." -ForegroundColor Green
Write-Host "Запуск приложения:" -ForegroundColor Green
Write-Host "  py `"$Here\app\run.py`""
Write-Host "Вход в приложение: admin / admin_pass"
exit 0
