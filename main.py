from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import jwt
import psycopg2

# Імпортуємо наші власні модулі
from security import get_password_hash, verify_password, create_access_token, SECRET_KEY, ALGORITHM
from database import init_db, get_db_connection

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Викликаємо створення таблиці при старті сервера
init_db()


def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            result = cursor.fetchone()
            conn.close()
            if result:
                return {"id": result[0], "username": username}
    except jwt.InvalidTokenError:
        pass
    return None


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    user = get_current_user(request)  # Дізнаємося, хто зайшов
    recipes = []

    # Якщо юзер залогінений, дістаємо ТІЛЬКИ його рецепти
    if user:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name, total_weight, total_calories, calories_per_100g FROM recipes WHERE user_id = %s ORDER BY id DESC",
                (user["id"],)
            )
            recipes = cursor.fetchall()
            conn.close()

    current_user_name = user["username"] if user else None
    return templates.TemplateResponse("index.html",
                                      {"request": request, "recipes": recipes, "current_user": current_user_name})


@app.post("/add")
async def add_recipe(
        request: Request,  # Додали request сюди
        name: str = Form(...),
        total_weight: float = Form(...),
        total_calories: float = Form(...)
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)  # Викидаємо на логін, якщо не авторизований

    cal_per_100g = round((total_calories / total_weight) * 100, 2) if total_weight > 0 else 0

    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        # ЗБЕРІГАЄМО user_id РАЗОМ З РЕЦЕПТОМ
        cursor.execute(
            "INSERT INTO recipes (user_id, name, total_weight, total_calories, calories_per_100g) VALUES (%s, %s, %s, %s, %s)",
            (user["id"], name, total_weight, total_calories, cal_per_100g)
        )
        conn.commit()
        conn.close()

    return RedirectResponse(url="/", status_code=303)


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.post("/register")
async def register_user(
        username: str = Form(...),
        password: str = Form(...)
):
    hashed_password = get_password_hash(password)

    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                (username, hashed_password)
            )
            conn.commit()
            conn.close()
    except psycopg2.errors.UniqueViolation:
        return {"error": "Користувач з таким іменем вже існує"}

    return RedirectResponse(url="/", status_code=303)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
async def login_user(username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    if not conn:
        return {"error": "Помилка підключення до бази даних"}

    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username = %s", (username,))
    result = cursor.fetchone()
    conn.close()

    if result is None:
        return {"error": "Такого користувача не існує"}

    hashed_password = result[0]

    if not verify_password(password, hashed_password):
        return {"error": "Неправильний пароль"}

    token = create_access_token(username)
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="access_token", value=token, httponly=True)
    return response


@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    return response