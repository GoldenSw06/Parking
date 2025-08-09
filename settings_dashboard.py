import tkinter as tk
from tkinter import messagebox
import sqlite3

DB_PATH = "BaritechDB.db"

def get_settings():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            SELECT base_price, free_minutes, night_start, night_end, night_price, is_night_tariff_enabled 
            FROM settings LIMIT 1
        """)
        row = c.fetchone()
        conn.close()
        if row:
            return {
                "base_price": row[0],
                "free_minutes": row[1],
                "night_start": row[2],
                "night_end": row[3],
                "night_price": row[4],
                "is_night_tariff_enabled": bool(row[5])
            }
    except:
        pass
    return {
        "base_price": 2000,
        "free_minutes": 15,
        "night_start": "22:00",
        "night_end": "06:00",
        "night_price": 5000,
        "is_night_tariff_enabled": False
    }

def show_settings_window(parent):
    settings_win = tk.Toplevel(parent)
    settings_win.title("Тохиргоо")
    settings_win.geometry("400x500")
    settings_win.resizable(False, False)

    current = get_settings()

    def save_settings():
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    base_price INTEGER,
                    free_minutes INTEGER,
                    night_start TEXT,
                    night_end TEXT,
                    night_price INTEGER,
                    is_night_tariff_enabled INTEGER DEFAULT 0
                )
            """)

            c.execute("DELETE FROM settings")
            c.execute("""
                INSERT INTO settings (
                    base_price, free_minutes, night_start, night_end, night_price, is_night_tariff_enabled
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                int(base_price_entry.get()),
                int(free_minutes_entry.get()),
                night_start_entry.get(),
                night_end_entry.get(),
                int(night_price_entry.get()),
                1 if is_night_tariff_enabled_var.get() else 0
            ))
            conn.commit()
            conn.close()
            messagebox.showinfo("Амжилттай", "Тохиргоо хадгалагдлаа!")
            settings_win.destroy()
        except Exception as e:
            messagebox.showerror("Алдаа", f"Хадгалах үед алдаа гарлаа:\n{e}")

    # === ФОРМ ===
    tk.Label(settings_win, text="💰 1 цагийн үнэ (₮):", anchor="w").pack(fill="x", padx=20, pady=(20, 0))
    base_price_entry = tk.Entry(settings_win)
    base_price_entry.insert(0, str(current["base_price"]))
    base_price_entry.pack(padx=20, fill="x")

    tk.Label(settings_win, text="⏱ Үнэгүй хугацаа (минут):", anchor="w").pack(fill="x", padx=20, pady=(10, 0))
    free_minutes_entry = tk.Entry(settings_win)
    free_minutes_entry.insert(0, str(current["free_minutes"]))
    free_minutes_entry.pack(padx=20, fill="x")

    tk.Label(settings_win, text="🌙 Шөнийн тариф эхлэх цаг (HH:MM):", anchor="w").pack(fill="x", padx=20, pady=(10, 0))
    night_start_entry = tk.Entry(settings_win)
    night_start_entry.insert(0, current["night_start"])
    night_start_entry.pack(padx=20, fill="x")

    tk.Label(settings_win, text="🌙 Шөнийн тариф дуусах цаг (HH:MM):", anchor="w").pack(fill="x", padx=20, pady=(10, 0))
    night_end_entry = tk.Entry(settings_win)
    night_end_entry.insert(0, current["night_end"])
    night_end_entry.pack(padx=20, fill="x")

    tk.Label(settings_win, text="🌙 Шөнийн цагийн үнэ (₮):", anchor="w").pack(fill="x", padx=20, pady=(10, 0))
    night_price_entry = tk.Entry(settings_win)
    night_price_entry.insert(0, str(current["night_price"]))
    night_price_entry.pack(padx=20, fill="x")

    # 🌙 Шөнийн тариф идэвхтэй эсэх checkbox
    is_night_tariff_enabled_var = tk.BooleanVar()
    is_night_tariff_enabled_var.set(current.get("is_night_tariff_enabled", False))
    tk.Checkbutton(
        settings_win,
        text="🌙 Шөнийн тариф идэвхтэй",
        variable=is_night_tariff_enabled_var
    ).pack(pady=(15, 5), padx=20, anchor="w")

    tk.Button(settings_win, text="Хадгалах", command=save_settings, bg="green", fg="white").pack(pady=20)

if __name__ == "__main__":
    root = tk.Tk()
    show_settings_window(root)
    root.mainloop()
