import os

import psycopg2
from flask import Flask, abort, flash, redirect, render_template, request, url_for
from psycopg2 import errors, sql

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "planner-study")
DSN = os.environ.get("DATABASE_URL", "postgres://postgres:postgres@localhost:5432/planner")


def text(label, size):
    return {"label": label, "type": "text", "size": size}


def ref(label, table, column):
    return {"label": label, "type": "ref", "table": table, "column": column}


def field(label, kind, choices=None):
    return {"label": label, "type": kind, "choices": choices}


PLACE = {"name": text("Название", 100), "city": text("Город", 80), "address": text("Адрес", 200)}
TRIP = ref("Поездка", "trips", "title")

TABLES = {
    "users": {"title": "Люди", "key": ["id"], "fields": {
        "name": text("Имя", 100), "phone": text("Телефон", 20)}},
    "trips": {"title": "Поездки", "key": ["id"], "fields": {
        "title": text("Название", 150), "starts_on": field("Начало", "date"),
        "ends_on": field("Конец", "date")}},
    "places": {"title": "Места", "key": ["id"], "fields": PLACE},
    "lodgings": {"title": "Жильё", "key": ["id"], "fields": PLACE},
    "eateries": {"title": "Заведения", "key": ["id"], "fields": {
        "name": text("Название", 100), "cuisine": text("Кухня", 40),
        "address": text("Адрес", 200)}},
    "trip_members": {"title": "Состав", "key": ["trip_id", "user_id"], "fields": {
        "trip_id": TRIP, "user_id": ref("Человек", "users", "name"),
        "role": field("Роль", "choice", ["участник", "организатор"])}},
    "visits": {"title": "Посещения", "key": ["trip_id", "place_id", "visited_on"], "fields": {
        "trip_id": TRIP, "place_id": ref("Место", "places", "name"),
        "visited_on": field("День визита", "date")}},
    "stays": {"title": "Ночёвки", "key": ["trip_id", "lodging_id", "check_in"], "fields": {
        "trip_id": TRIP, "lodging_id": ref("Жильё", "lodgings", "name"),
        "check_in": field("Заезд", "datetime-local"),
        "check_out": field("Выезд", "datetime-local")}},
    "meals": {"title": "Приёмы пищи", "key": ["trip_id", "eatery_id", "eaten_on", "meal_type"],
              "fields": {
        "trip_id": TRIP, "eatery_id": ref("Заведение", "eateries", "name"),
        "eaten_on": field("День", "date"),
        "meal_type": field("Приём пищи", "choice", ["завтрак", "обед", "ужин"])}},
}

CHECKS = {
    "trip_dates": "Конец поездки не может быть раньше начала.",
    "known_role": "Роль: только организатор или участник.",
    "stay_times": "Выезд должен быть позже заезда.",
    "known_meal": "Приём пищи: только завтрак, обед или ужин.",
    "unique_phone": "Такой телефон уже есть.",
    "unique_place": "Такое место в этом городе уже есть.",
    "unique_lodging": "Такое жильё в этом городе уже есть.",
    "unique_eatery": "Такое заведение по этому адресу уже есть.",
}


def query(statement, params=()):
    connection = psycopg2.connect(DSN)
    try:
        with connection, connection.cursor() as cursor:
            cursor.execute(statement, params)
            if cursor.description is None:
                return []
            names = [c[0] for c in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]
    finally:
        connection.close()


def message(error):
    if isinstance(error, errors.ForeignKeyViolation):
        return "Нельзя удалить: на эту запись есть ссылки."
    name = error.diag.constraint_name
    if name in CHECKS:
        return CHECKS[name]
    if isinstance(error, errors.UniqueViolation):
        return "Такая запись уже есть."
    return "База отклонила данные. Проверьте значения."


def table_or_404(name):
    if name not in TABLES:
        abort(404)
    return TABLES[name]


def where(table):
    condition = sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(sql.Identifier(k)) for k in table["key"])
    if any(k not in request.args for k in table["key"]):
        abort(404)
    return condition, [request.args[k] for k in table["key"]]


def options(table):
    result = {}
    for column, f in table["fields"].items():
        if f["type"] == "ref":
            rows = query(sql.SQL("SELECT id, {} AS label FROM {} ORDER BY 2").format(
                sql.Identifier(f["column"]), sql.Identifier(f["table"])))
            result[column] = {r["id"]: r["label"] for r in rows}
    return result


def shown(value):
    if hasattr(value, "hour"):
        return value.strftime("%d.%m.%Y %H:%M")
    if hasattr(value, "year"):
        return value.strftime("%d.%m.%Y")
    return value


@app.route("/")
def index():
    return redirect(url_for("rows", name="users"))


@app.route("/<name>")
def rows(name):
    table = table_or_404(name)
    lists = options(table)
    search = request.args.get("q", "").strip().lower()
    result = []
    order = sql.SQL(", ").join(map(sql.Identifier, table["key"]))
    for row in query(sql.SQL("SELECT * FROM {} ORDER BY {}").format(sql.Identifier(name), order)):
        cells = [lists[c][row[c]] if c in lists else shown(row[c]) for c in table["fields"]]
        if search in " ".join(map(str, cells)).lower():
            result.append({"cells": cells, "key": {k: row[k] for k in table["key"]}})
    return render_template("list.html", tables=TABLES, name=name, table=table,
                           rows=result, search=search)


@app.route("/<name>/add", methods=["GET", "POST"], defaults={"mode": "add"})
@app.route("/<name>/edit", methods=["GET", "POST"], defaults={"mode": "edit"})
def form(name, mode):
    table = table_or_404(name)
    columns = list(table["fields"])
    values = {}
    if mode == "edit":
        condition, key = where(table)
        found = query(sql.SQL("SELECT * FROM {} WHERE {}").format(
            sql.Identifier(name), condition), key)
        if not found:
            abort(404)
        values = found[0]
        for column, f in table["fields"].items():
            if f["type"] == "datetime-local":
                values[column] = values[column].strftime("%Y-%m-%dT%H:%M")
    if request.method == "POST":
        values = {c: request.form.get(c, "").strip() for c in columns}
        if not all(values.values()):
            flash("Заполните все поля.")
        else:
            data = [values[c] for c in columns]
            if mode == "add":
                statement = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    sql.Identifier(name), sql.SQL(", ").join(map(sql.Identifier, columns)),
                    sql.SQL(", ").join(sql.Placeholder() * len(columns)))
            else:
                statement = sql.SQL("UPDATE {} SET {} WHERE {}").format(
                    sql.Identifier(name), sql.SQL(", ").join(
                        sql.SQL("{} = %s").format(sql.Identifier(c)) for c in columns),
                    condition)
                data += key
            try:
                query(statement, data)
                return redirect(url_for("rows", name=name))
            except (psycopg2.IntegrityError, psycopg2.DataError) as error:
                flash(message(error))
    return render_template("form.html", tables=TABLES, name=name, table=table,
                           values=values, lists=options(table), mode=mode)


@app.post("/<name>/delete")
def delete(name):
    table = table_or_404(name)
    condition, key = where(table)
    try:
        query(sql.SQL("DELETE FROM {} WHERE {}").format(sql.Identifier(name), condition), key)
    except psycopg2.IntegrityError as error:
        flash(message(error))
    return redirect(url_for("rows", name=name))
