import os
import sqlite3
from datetime import datetime
from tkinter import *
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from PIL import Image, ImageTk
from settings_dashboard import show_settings_window

DB_PATH = "BaritechDB.db"

root = Tk()
root.title("🚘 ANPR Хаалт UI")
root.geometry("1000x650")

# === ЛОГ ===
def log(msg):
    log_box.insert(END, f"{datetime.now().strftime('%H:%M:%S')} — {msg}\n")
    log_box.see(END)

# === ТАЙЛБАР ===
def update_table():
    tree.delete(*tree.get_children())
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT plate, entry_time, exit_time, duration_minutes, fee, is_night_tariff, image_path FROM parking_events ORDER BY id DESC LIMIT 20")
    rows = c.fetchall()
    for row in rows:
        tree.insert("", "end", values=row)
    conn.close()
    root.after(5000, update_table)

def on_tree_select(event):
    selected_item = tree.selection()
    if selected_item:
        item = tree.item(selected_item[0])
        image_path = item["values"][6]
        if image_path and os.path.exists(image_path):
            img = Image.open(image_path)
            img = img.resize((250, 150))
            img_tk = ImageTk.PhotoImage(img)
            preview_label.configure(image=img_tk)
            preview_label.image = img_tk
        else:
            preview_label.configure(image='')

def start_server():
    log("🚦 Сервер эхэллээ (порт 7080)")

def test_relay_entry():
    log("🚗 Орох релей туршив")

def test_relay_exit():
    log("🚗 Гарах релей туршив")

# === UI ===
frame = Frame(root)
frame.pack(pady=10)

Button(frame, text="Сервер Эхлүүлэх", command=start_server, width=20).grid(row=0, column=0, padx=10)
Button(frame, text="Орох Хаалт Тест", command=test_relay_entry, width=20).grid(row=0, column=1, padx=10)
Button(frame, text="Гарах Хаалт Тест", command=test_relay_exit, width=20).grid(row=0, column=2, padx=10)
Button(frame, text="⚙️ Тохиргоо", command=lambda: show_settings_window(root), width=20).grid(row=0, column=3, padx=10)

log_box = ScrolledText(root, width=120, height=8)
log_box.pack(padx=10, pady=5)

tree_frame = Frame(root)
tree_frame.pack()

columns = ("plate", "entry", "exit", "duration", "fee", "is_night", "image_path")
tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)
for col in columns[:-1]:  # image_path-ийг үлдээх
    tree.heading(col, text=col.upper())
    tree.column(col, width=120)
tree.pack(side="left")

scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
tree.configure(yscroll=scrollbar.set)
scrollbar.pack(side="right", fill="y")

tree.bind("<<TreeviewSelect>>", on_tree_select)

preview_label = Label(root)
preview_label.pack(pady=10)

update_table()
root.mainloop()
