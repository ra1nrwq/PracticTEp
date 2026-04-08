import sqlite3

def init_db():
    conn = sqlite3.connect("shop.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY,
        name TEXT,
        price INTEGER,
        description TEXT
    )
    """)

    cursor.execute("DELETE FROM products")

    products = [
        ("Помидоры", 800, "Сорт 'Розовый фламинго'. Крупные, сладкие, выращены без пестицидов. Идеальны для салатов."),
        ("Огурцы", 600, "Сорт 'Меринда'. Хрустящие, без горечи, небольшого размера. Сняты с ветки сегодня утром."),
        ("Зелень", 400, "Ароматный микс: укроп, петрушка и молодая кинза. Насыщенный витаминами пучок.")
    ]

    cursor.executemany(
        "INSERT INTO products (name, price, description) VALUES (?, ?, ?)",
        products
    )

    conn.commit()
    conn.close()

def get_products():
    conn = sqlite3.connect("shop.db")
    cursor = conn.cursor()
    cursor.execute("SELECT name, price, description FROM products")
    data = cursor.fetchall()
    conn.close()
    return data