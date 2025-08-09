import requests
from requests.auth import HTTPDigestAuth
import time

# Камерын мэдээлэл
ip = "192.168.0.218"
user = "admin"
password = "Baritech123$%"

def open_gate():
    try:
        # Релей ON
        url_on = f"http://{ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=1"
        response_on = requests.get(url_on, auth=HTTPDigestAuth(user, password))
        print(f"ON статус: {response_on.status_code}, Хариу: {response_on.reason}")
        
        # 5 секунд хүлээ
        time.sleep(1.5)

        # Релей OFF
        url_off = f"http://{ip}/cgi-bin/configManager.cgi?action=setConfig&AlarmOut[0].Mode=0"
        response_off = requests.get(url_off, auth=HTTPDigestAuth(user, password))
        print(f"OFF статус: {response_off.status_code}, Хариу: {response_off.reason}")

    except Exception as e:
        print("⛔ Релей асаах үед алдаа:", e)

# Доорх хэсгийг арилга (эсвэл тайлбар болго)
# open_gate() ← энэ нь шууд ажиллуулах код тул хасах ёстой
