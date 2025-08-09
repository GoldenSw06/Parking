from flask import Flask, request
from datetime import datetime, timedelta
import sqlite3
import time
import requests
from requests.auth import HTTPDigestAuth

app = Flask(__name__)
DB_PATH = "BaritechDB.db"

# Камерын relay тохиргоо
camera_ip = "192.168.0.218"
username = "admin"
password = "Baritech123$%"
recent_plates = {}

# ⛓️ Релей нээх
def open_gate():
    try:
        url_on = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=1"
        response_on = requests.get(url_on, auth=HTTPDigestAuth(username, password))
        print(f"ON статус: {response_on.status_code}, Хариу: {response_on.reason}")

        time.sleep(1.5)  # Хаалтыг 1.5 секунд нээнэ

        url_off = f"http://{camera_ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=0"
        response_off = requests.get(url_off, auth=HTTPDigestAuth(username, password))
        print(f"OFF статус: {response_off.status_code}, Хариу: {response_off.reason}")
    except Exception as e:
        print("⛐ Хаалт нээх үед алдаа:", e)

# 👥️ Тухайн дугаарыг дата санд хадгалах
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
    print(f"🄹️ {plate_number} бүртгэгдлээ — {now}")

# 🧠 JSON дотор PlateNumber-ийг гүнээс олох
def find_plate_number_deep(data):
    try:
        if isinstance(data, dict):
            for key in data:
                if key == "Plate":
                    plate_data = data["Plate"]
                    if isinstance(plate_data, dict) and "PlateNumber" in plate_data:
                        return plate_data["PlateNumber"]
                found = find_plate_number_deep(data[key])
                if found:
                    return found
        elif isinstance(data, list):
            for item in data:
                found = find_plate_number_deep(item)
                if found:
                    return found
    except Exception as e:
        print("⛐ Plate хайлт алдаа:", e)
    return None

# 📅 ANPR post хүлээж авах
@app.route("/NotificationInfo/TollgateInfo", methods=["POST"])
def receive_anpr_data():
    try:
        data = request.get_json(force=True)
        plate_number = find_plate_number_deep(data)

        if plate_number:
            now = datetime.now()
            last_time = recent_plates.get(plate_number)

            # 30 секундийн давтагдалтай шалгах
            if last_time and now - last_time < timedelta(seconds=30):
                print(f"⏱️ {plate_number} давхардахаас сэргийлж алгаслаа.")
                return "Skipped", 200

            recent_plates[plate_number] = now
            insert_plate_to_db(plate_number.strip())
            open_gate()  # 🔓 Хаалтаа нээх
        else:
            print("⚠️ Дугаар олдсонгүй (Plate талбар илэрсэнгүй).")

    except Exception as e:
        print("⛐ JSON боловсруулах үед алдаа:", e)

    return "OK", 200

# 🟢 Сервер эхлүүлэх
if __name__ == "__main__":
    print("🚀 ANPR сервер 7080 порт дээр ажиллаж эхэллээ...")
    app.run(host="0.0.0.0", port=7080)
