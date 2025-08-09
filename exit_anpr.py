from flask import Flask, request
from datetime import datetime
import sqlite3
import time
import requests
from requests.auth import HTTPDigestAuth
import traceback

app = Flask(__name__)
DB_PATH = "BaritechDB.db"

# Камерын relay тохиргоо
camera_ip = "192.168.0.219"
username = "admin"
password = "Baritech123$%"

# ⛓️ Релей нээх
def open_gate():
    try:
        print("🔗 Релей ажиллуулж байна...", flush=True)
        url_on = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=1"
        response_on = requests.get(url_on, auth=HTTPDigestAuth(username, password))
        print(f"▶️ ON статус: {response_on.status_code}", flush=True)

        time.sleep(1.5)

        url_off = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=0"
        response_off = requests.get(url_off, auth=HTTPDigestAuth(username, password))
        print(f"⏹ OFF статус: {response_off.status_code}", flush=True)

        if response_on.status_code == 200 and response_off.status_code == 200:
            print("🔓 Хаалт амжилттай нээгдлээ.", flush=True)
        else:
            print("⚠️ Релей дээр асуудал гарлаа.", flush=True)
    except Exception as e:
        print("⛔ Хаалт нээх үед алдаа:", e, flush=True)
        traceback.print_exc()

# 💰 Үнийн тооцоо хийх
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
        hours_charged = -(-chargeable_minutes // 60)  # ceil without importing math
        fee = hours_charged * base_rate

    return duration, fee, discount, int(is_night)

# 🧠 JSON дотор PlateNumber-ийг гүнээс олох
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

# 📤 Гарах үеийн өгөгдөл хүлээж авах
@app.route("/NotificationInfo/TollgateExit", methods=["POST"])
def receive_exit_data():
    try:
        data = request.get_json(force=True)
        print("📥 JSON ирсэн:", data, flush=True)

        plate = find_plate_number_deep(data)
        print("🔍 Олдсон дугаар:", plate, flush=True)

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

                print(f"🚗 {plate} гарав — {now} — {duration} мин — Төлбөр: {fee}₮", flush=True)
                open_gate()
            else:
                print(f"⚠️ {plate} дугаартай бүртгэлгүй гараагүй машин олдсонгүй.", flush=True)
        else:
            print("⚠️ Дугаар олдсонгүй.", flush=True)

    except Exception as e:
        print("⛔ Алдаа:", e, flush=True)
        traceback.print_exc()

    return "OK", 200

# 🟢 Сервер эхлүүлэх
if __name__ == "__main__":
    print("🚦 Exit ANPR сервер ажиллаж байна (порт 7080)...", flush=True)
    app.run(host="0.0.0.0", port=7080)
