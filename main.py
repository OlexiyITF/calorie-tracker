from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import sqlite3
import os

app = FastAPI()
templates = Jinja2Templates(directory="templates")


# Ініціалізація бази даних
def init_db():
    conn = sqlite3.connect("recipes.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            total_weight REAL NOT NULL,
            total_calories REAL NOT NULL,
            calories_per_100g REAL NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


init_db()


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    # Отримуємо всі збережені рецепти
    conn = sqlite3.connect("recipes.db")
    cursor = conn.cursor()
    cursor.execute("SELECT name, total_weight, total_calories, calories_per_100g FROM recipes ORDER BY id DESC")
    recipes = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("index.html", {"request": request, "recipes": recipes})


@app.post("/add")
async def add_recipe(
        name: str = Form(...),
        total_weight: float = Form(...),
        total_calories: float = Form(...)
):
    # Рахуємо калорійність на 100 грамів
    cal_per_100g = round((total_calories / total_weight) * 100, 2) if total_weight > 0 else 0

    # Зберігаємо в БД
    conn = sqlite3.connect("recipes.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO recipes (name, total_weight, total_calories, calories_per_100g) VALUES (?, ?, ?, ?)",
        (name, total_weight, total_calories, cal_per_100g)
    )
    conn.commit()
    conn.close()

    # Повертаємося на головну сторінку
    return RedirectResponse(url="/", status_code=303)