from flask import Flask, request
from parking_logic import process_plate_exit

app = Flask(__name__)

@app.route("/NotificationInfo/ExitInfo", methods=["POST"])
def receive_exit_data():
    data = request.get_json(force=True)
    plate = data.get("Plate", {}).get("PlateNumber")
    exit_time = data.get("SnapInfo", {}).get("SnapTime")
    
    if plate and exit_time:
        result = process_plate_exit(plate, exit_time)
        print(result)
    else:
        print("⚠️ Plate эсвэл цаг олдсонгүй.")
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7080)