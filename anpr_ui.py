from flask import Flask, request
from datetime import datetime, timedelta
import sqlite3
import time
import requests
from requests.auth import HTTPDigestAuth
import threading
import traceback
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

# === UI болон Flask сервер ===
app = Flask(__name__)
DB_PATH = "BaritechDB.db"

# Камерын IP
entry_camera_ip = "192.168.0.218"
exit_camera_ip = "192.168.0.219"
username = "admin"
password = "Baritech123$%"

recent_plates = {}

# ======= Релей ажиллуулах =======
def open_gate(camera_ip):
    try:
        log(f"🔗 {camera_ip} релей ажиллуулж байна...")
        url_on = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=1"
        requests.get(url_on, auth=HTTPDigestAuth(username, password))
        time.sleep(1.5)
        url_off = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=0"
        requests.get(url_off, auth=HTTPDigestAuth(username, password))
        log(f"✅ {camera_ip} — Хаалт амжилттай нээгдлээ.")
    except Exception as e:
        log(f"⛔ Хаалт нээх үед алдаа: {e}")

# ======= Plate JSON-аас олох =======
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

# ======= Орох бүртгэл =======
def insert_plate_to_db(plate_number):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT INTO parking_events (plate, entry_time, fee, paid, discount, is_night_tariff)
        VALUES (?, ?, 0, 0, 0, 0)
    ''', (plate_number, now))
    conn.commit()
    conn.close()
    log(f"🄹️ {plate_number} бүртгэгдлээ — {now}")

@app.route("/NotificationInfo/TollgateInfo", methods=["POST"])
def receive_entry():
    try:
        data = request.get_json(force=True)
        plate = find_plate_number_deep(data)
        now = datetime.now()
        if plate:
            if plate in recent_plates and now - recent_plates[plate] < timedelta(seconds=30):
                log(f"⏱️ {plate} давхардахаас сэргийлж алгаслаа.")
                return "Skipped", 200
            recent_plates[plate] = now
            insert_plate_to_db(plate.strip())
            open_gate(entry_camera_ip)
        else:
            log("⚠️ Дугаар олдсонгүй.")
    except Exception as e:
        log(f"⛔ JSON алдаа (орох): {e}")
    return "OK", 200

# ======= Үнийн тооцоолол =======
def calculate_fee(entry_time_str):
    entry_time = datetime.strptime(entry_time_str, "%Y-%m-%d %H:%M:%S")
    now = datetime.now()
    duration = int((now - entry_time).total_seconds() // 60)
    is_night = entry_time.hour >= 22 or entry_time.hour < 6
    base_rate = 2000
    discount = 0
    if duration <= 15:
        fee = 0
    else:
        chargeable_minutes = duration - 15
        hours_charged = -(-chargeable_minutes // 60)
        fee = hours_charged * base_rate
    return duration, fee, discount, int(is_night)

# ======= Гарах бүртгэл =======
@app.route("/NotificationInfo/TollgateExit", methods=["POST"])
def receive_exit():
    try:
        data = request.get_json(force=True)
        plate = find_plate_number_deep(data)
        if plate:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT id, entry_time FROM parking_events WHERE plate = ? AND exit_time IS NULL ORDER BY entry_time DESC LIMIT 1", (plate.strip(),))
            row = c.fetchone()
            if row:
                record_id, entry_time = row
                duration, fee, discount, is_night = calculate_fee(entry_time)
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                c.execute('''
                    UPDATE parking_events
                    SET exit_time = ?, duration_minutes = ?, fee = ?, discount = ?, is_night_tariff = ?, paid = 1
                    WHERE id = ?
                ''', (now, duration, fee, discount, is_night, record_id))
                conn.commit()
                conn.close()
                log(f"🚗 {plate} гарав — {now} — {duration} мин — {fee}₮")
                open_gate(exit_camera_ip)
            else:
                log(f"⚠️ {plate} бүртгэлгүй.")
        else:
            log("⚠️ Дугаар олдсонгүй.")
    except Exception as e:
        log(f"⛔ JSON алдаа (гарах): {e}")
    return "OK", 200

# ============ 🖼️ UI ============

def log(msg):
    log_box.insert(tk.END, f"{datetime.now().strftime('%H:%M:%S')} — {msg}\n")
    log_box.see(tk.END)

def start_server():
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=7080, debug=False, use_reloader=False), daemon=True).start()
    log("🚀 Сервер эхэллээ (порт 7080)")

def test_relay_entry():
    open_gate(entry_camera_ip)

def test_relay_exit():
    open_gate(exit_camera_ip)

root = tk.Tk()
root.title("🚘 ANPR Хаалт UI")
root.geometry("700x500")

frame = tk.Frame(root)
frame.pack(pady=10)

tk.Button(frame, text="Сервер Эхлүүлэх", command=start_server, width=20).grid(row=0, column=0, padx=10)
tk.Button(frame, text="Орох Хаалт Тест", command=test_relay_entry, width=20).grid(row=0, column=1, padx=10)
tk.Button(frame, text="Гарах Хаалт Тест", command=test_relay_exit, width=20).grid(row=0, column=2, padx=10)

log_box = ScrolledText(root, width=80, height=25)
log_box.pack(padx=10, pady=10)

root.mainloop()
