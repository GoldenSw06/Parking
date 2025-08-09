from flask import Flask, request, render_template_string, jsonify
from datetime import datetime, timedelta
import sqlite3
import time
import base64
import os
import requests
from requests.auth import HTTPDigestAuth
import uuid

app = Flask(__name__)
DB_PATH = "BaritechDB.db"
SAVE_DIR = "static/captures"
os.makedirs(SAVE_DIR, exist_ok=True)

camera_ip = "192.168.0.218"  # ГАРАХ камерын IP
username = "admin"
password = "Baritech123$%"
recent_plates = {}
latest_plate = {"plate": None, "image": None, "timestamp": None, "updated": False, "event": None}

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

# 💰 Үнийн тооцоо (ШИНЭЧЛЭГДСЭН)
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
        hours_charged = -(-chargeable_minutes // 60)  # ceil
        fee = hours_charged * base_rate

    return duration, fee, discount, int(is_night)

@app.route("/NotificationInfo/TollgateExit", methods=["POST"])
def receive_exit():
    try:
        data = request.get_json(force=True)
        plate = find_plate_number_deep(data)
        latest_plate["plate"] = plate
        latest_plate["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        latest_plate["event"] = "Гарсан"
        latest_plate["updated"] = True

        # Зураг хадгалах
        if "Picture" in data and "NormalPic" in data["Picture"]:
            img_base64 = data["Picture"]["NormalPic"].get("Content")
            if img_base64:
                img_data = base64.b64decode(img_base64)
                filename = f"{uuid.uuid4().hex}.jpg"
                filepath = os.path.join(SAVE_DIR, filename)
                with open(filepath, "wb") as f:
                    f.write(img_data)
                latest_plate["image"] = filename

        # Parking DB-д бүртгэл шинэчлэх кодыг энд оруулах боломжтой

        return "OK", 200
    except Exception as e:
        return str(e), 500

@app.route("/exit")
def exit_ui():
    img_tag = ""
    if latest_plate["image"]:
        img_url = f"/static/captures/{latest_plate['image']}"
        img_tag = f'<img src="{img_url}" width="300">'

    color = "green" if latest_plate["event"] == "Гарсан" else "gray"
    plate = latest_plate["plate"] or "-"
    timestamp = latest_plate["timestamp"] or "-"
    event = latest_plate["event"] or "Хүлээж байна"

    html_template = f"""
        <html>
        <head>
            <meta http-equiv='refresh' content='5'>
            <style>
                .circle {{ width: 20px; height: 20px; border-radius: 50%; background: {color}; display: inline-block; }}
            </style>
        </head>
        <body>
            <h2>🚦 Гарах хэсэг</h2>
            <div class="circle"></div> {event}<br>
            <b>Дугаар:</b> {plate}<br>
            <b>Цаг:</b> {timestamp}<br>
            {img_tag}
        </body>
        </html>
    """
    return html_template

if __name__ == "__main__":
    print("🚦 Exit ANPR UI сервер ажиллаж байна (порт 7082)...")
    app.run(host="0.0.0.0", port=7080)
