from datetime import datetime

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

def mark_paid(plate_number):
    import sqlite3
    conn = sqlite3.connect("BaritechDB.db")
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''
        UPDATE parking_events
        SET exit_time = ?, paid = 1
        WHERE plate = ? AND paid = 0
    ''', (now, plate_number))
    conn.commit()
    conn.close()
