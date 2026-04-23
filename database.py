import psycopg2
import os

# Отримуємо URL нашої бази даних зі змінних оточення
DATABASE_URL = os.getenv("DATABASE_URL")

def get_db_connection():
    if not DATABASE_URL:
        return None
    return psycopg2.connect(DATABASE_URL)

def init_db():
    if not DATABASE_URL:
        print("Базу даних не підключено: відсутній DATABASE_URL")
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Створюємо таблицю користувачів (ПЕРШОЮ, бо на неї посилаються рецепти)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    ''')

    # 2. Створюємо таблицю рецептів (ОНОВЛЕНА, з колонкою user_id)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            total_weight REAL NOT NULL,
            total_calories REAL NOT NULL,
            calories_per_100g REAL NOT NULL
        )
    ''')

    conn.commit()
    conn.close()