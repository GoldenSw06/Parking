import sqlite3  # 👈 энэ мөр өмнө нь дутуу байсан

DB_PATH = "BaritechDB.db"

def add_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # users хүснэгт үүсгэх (байхгүй бол)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    try:
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        print(f"✅ Хэрэглэгч '{username}' нэмэгдлээ.")
    except sqlite3.IntegrityError:
        print(f"⚠️ Хэрэглэгч '{username}' аль хэдийн бүртгэгдсэн байна.")
    finally:
        conn.close()

# 🔽 ЭНД шинэ хэрэглэгчээ нэмнэ
add_user("admin", "admin123")
# Та хүсвэл өөр хэрэглэгч бас нэмж болно:
# add_user("test", "1234")
