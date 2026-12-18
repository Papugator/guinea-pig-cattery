import sqlite3
import os

DB_PATH = "cattery.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pigs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            breed TEXT NOT NULL,
            gender TEXT NOT NULL,
            age TEXT NOT NULL,
            price INTEGER NOT NULL,
            status TEXT NOT NULL,
            image_url TEXT NOT NULL,
            description TEXT
        )
    """)
    conn.commit()

    # Заполняем демо-данными, если пусто
    cursor.execute("SELECT COUNT(*) FROM pigs")
    if cursor.fetchone()[0] == 0:
        demo_pigs = [
            ("Персик", "Тедди", "Самец", "2.5 мес.", 4500, "В наличии", "https://images.unsplash.com/photo-1548767797-d8c844163c4c?auto=format&fit=crop&w=600&q=80", "Очень ласковый, приучен к рукам."),
            ("Луна", "Скинни", "Самка", "3 мес.", 6500, "В наличии", "https://images.unsplash.com/photo-1535268647677-300dbf3d78d1?auto=format&fit=crop&w=600&q=80", "Бархатная бесшерстная свинка, гипоаллергенна."),
            ("Шерлок", "Абиссинская", "Самец", "2 мес.", 3500, "Забронирован", "https://images.unsplash.com/photo-1505628346881-b72b27e84530?auto=format&fit=crop&w=600&q=80", "Активный малыш с задорными розетками.")
        ]
        cursor.executemany("""
            INSERT INTO pigs (name, breed, gender, age, price, status, image_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, demo_pigs)
        conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn