import os
import time
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, request
from requests.auth import HTTPDigestAuth
import requests
import threading
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from PIL import Image, ImageTk

# === CONFIG ===
DB_PATH = "BaritechDB.db"
SNAPSHOT_DIR = "snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

entry_camera_ip = "192.168.0.218"
exit_camera_ip = "192.168.0.219"
username = "admin"
password = "Baritech123$%"
recent_plates = {}

# === FLASK SERVER ===
app = Flask(__name__)

def log(msg):
    log_box.insert(tk.END, f"{datetime.now().strftime('%H:%M:%S')} — {msg}\n")
    log_box.see(tk.END)

def capture_snapshot(camera_ip, plate):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{plate}_{timestamp}.jpg"
    path = os.path.join(SNAPSHOT_DIR, filename)
    try:
        snapshot_url = f"http://{camera_ip}/cgi-bin/snapshot.cgi"
        response = requests.get(snapshot_url, auth=HTTPDigestAuth(username, password), timeout=5)
        if response.status_code == 200:
            with open(path, "wb") as f:
                f.write(response.content)
            return path
    except Exception as e:
        log(f"⛔ Snapshot алдаа: {e}")
    return ""

def open_gate(camera_ip):
    try:
        url_on = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=1"
        requests.get(url_on, auth=HTTPDigestAuth(username, password))
        time.sleep(1.5)
        url_off = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=0"
        requests.get(url_off, auth=HTTPDigestAuth(username, password))
        log("✅ Релей нээгдлээ.")
    except Exception as e:
        log(f"⛔ Релей алдаа: {e}")

def find_plate_number_deep(data):
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "Plate" and isinstance(value, dict) and "PlateNumber" in value:
                return value["PlateNumber"]
            result = find_plate_number_deep(value)
            if result:
                return result
    elif isinstance(data, list):
        for item in data:
            result = find_plate_number_deep(item)
            if result:
                return result
    return None

def calculate_fee(entry_time_str):
    entry_time = datetime.strptime(entry_time_str, "%Y-%m-%d %H:%M:%S")
    now = datetime.now()
    duration = int((now - entry_time).total_seconds() / 60)
    is_night = 1 if entry_time.hour >= 22 or entry_time.hour < 6 else 0
    base_rate = 2000
    if duration <= 15:
        return duration, 0, 0, is_night
    hours = -(-(duration - 15) // 60)
    return duration, hours * base_rate, 0, is_night

def insert_plate_to_db(plate, camera_ip):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM parking_events WHERE plate=? AND exit_time IS NULL", (plate,))
    count = c.fetchone()[0]
    if count > 0:
        log(f"⚠️ {plate} аль хэдийн орсон байна — бүртгэхгүй")
        conn.close()
        return
    image_path = capture_snapshot(camera_ip, plate)
    c.execute('''INSERT INTO parking_events (plate, entry_time, fee, paid, discount, is_night_tariff, image_path)
                 VALUES (?, ?, 0, 0, 0, 0, ?)''', (plate, now, image_path))
    conn.commit()
    conn.close()
    log(f"🄹 {plate} орлоо")

@app.route("/NotificationInfo/TollgateInfo", methods=["POST"])
def receive_entry():
    try:
        data = request.get_json(force=True)
        plate = find_plate_number_deep(data)
        now = datetime.now()
        if plate:
            if plate in recent_plates and now - recent_plates[plate] < timedelta(seconds=30):
                return "Skipped", 200
            recent_plates[plate] = now
            insert_plate_to_db(plate.strip(), entry_camera_ip)
            open_gate(entry_camera_ip)
        else:
            log("⚠️ Дугаар олдсонгүй.")
    except Exception as e:
        log(f"⛔ Орох алдаа: {e}")
    return "OK", 200

@app.route("/NotificationInfo/TollgateExit", methods=["POST"])
def receive_exit():
    try:
        data = request.get_json(force=True)
        plate = find_plate_number_deep(data)
        if plate:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT id, entry_time FROM parking_events WHERE plate=? AND exit_time IS NULL ORDER BY id DESC LIMIT 1", (plate,))
            row = c.fetchone()
            if row:
                record_id, entry_time = row
                duration, fee, _, is_night = calculate_fee(entry_time)
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                c.execute("""
                    UPDATE parking_events SET exit_time=?, duration_minutes=?, fee=?, is_night_tariff=?, paid=1
                    WHERE id=?
                """, (now, duration, fee, is_night, record_id))
                conn.commit()
                conn.close()
                log(f"🚗 {plate} гарав — {duration} мин — {fee}₮")
                open_gate(exit_camera_ip)
            else:
                log(f"⚠️ {plate} гараагүй байна.")
    except Exception as e:
        log(f"⛔ Гарах алдаа: {e}")
    return "OK", 200

def start_server():
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=7080, debug=False, use_reloader=False), daemon=True).start()
    log("🚦 Сервер эхэллээ (порт 7080)")

def test_relay_entry():
    open_gate(entry_camera_ip)

def test_relay_exit():
    open_gate(exit_camera_ip)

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

# === LOGIN UI ===
root = tk.Tk()
root.withdraw()

def show_login_window():
    login_window = tk.Toplevel()
    login_window.title("Нэвтрэх")
    login_window.geometry("1000x500")
    login_window.resizable(False, False)

    left_frame = tk.Frame(login_window, bg="white")
    left_frame.place(relx=0, rely=0, relwidth=0.55, relheight=1)

    # === Logo image ===
    try:
        logo_img = Image.open("logo.png")  # Ensure the logo filename matches
        logo_img = logo_img.resize((180, 50))
        logo_tk = ImageTk.PhotoImage(logo_img)
        logo_label = tk.Label(left_frame, image=logo_tk, bg="white")
        logo_label.image = logo_tk
        logo_label.pack(anchor="nw", padx=40, pady=(30, 10))
    except:
        pass

    tk.Label(left_frame, text="Ухаалга", fg="red", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40, pady=(30, 0))
    tk.Label(left_frame, text="авто", fg="black", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)
    tk.Label(left_frame, text="зогсоолын", fg="black", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)
    tk.Label(left_frame, text="систем", fg="red", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)

    right_frame = tk.Frame(login_window, bg="#f7f7f7")
    right_frame.place(relx=0.55, rely=0, relwidth=0.45, relheight=1)

    tk.Label(right_frame, text="НЭВТРЭХ ХЭСЭГ", font=("Arial", 16, "bold"), bg="#f7f7f7").pack(pady=(70, 10))
    tk.Label(right_frame, text="Хэрэглэгчийн нэр нууц үгээ оруулна уу", bg="#f7f7f7", font=("Arial", 10)).pack(pady=(0, 20))

    user_entry = tk.Entry(right_frame, font=("Arial", 12), width=30)
    user_entry.pack(pady=5, ipady=5)

    pass_entry = tk.Entry(right_frame, show="*", font=("Arial", 12), width=30)
    pass_entry.pack(pady=5, ipady=5)

    error_label = tk.Label(right_frame, text="", fg="red", bg="#f7f7f7", font=("Arial", 10))
    error_label.pack(pady=(5, 5))

    def check_login():
        username = user_entry.get()
        password = pass_entry.get()
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        result = c.fetchone()
        conn.close()
        if result:
            login_window.destroy()
            root.deiconify()
        else:
            error_label.config(text="❌ Хэрэглэгчийн нэр эсвэл нууц үг буруу")

    tk.Button(right_frame, text="Нэвтрэх", command=check_login, bg="red", fg="white", font=("Arial", 12, "bold"), width=25).pack(pady=30)

show_login_window()

# === MAIN UI ===
root.title("🚘 ANPR Хаалт UI")
root.geometry("1000x650")

frame = tk.Frame(root)
frame.pack(pady=10)

tk.Button(frame, text="Сервер Эхлүүлэх", command=start_server, width=20).grid(row=0, column=0, padx=10)
tk.Button(frame, text="Орох Хаалт Тест", command=test_relay_entry, width=20).grid(row=0, column=1, padx=10)
tk.Button(frame, text="Гарах Хаалт Тест", command=test_relay_exit, width=20).grid(row=0, column=2, padx=10)

log_box = ScrolledText(root, width=120, height=8)
log_box.pack(padx=10, pady=5)

tree_frame = tk.Frame(root)
tree_frame.pack()

columns = ("plate", "entry", "exit", "duration", "fee", "is_night", "image_path")
tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)
for col in columns[:-1]:
    tree.heading(col, text=col.upper())
    tree.column(col, width=120)
tree.pack(side="left")

scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
tree.configure(yscroll=scrollbar.set)
scrollbar.pack(side="right", fill="y")

tree.bind("<<TreeviewSelect>>", on_tree_select)

preview_label = tk.Label(root)
preview_label.pack(pady=10)

update_table()
root.mainloop()
