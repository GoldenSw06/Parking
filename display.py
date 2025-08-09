from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

ip = "10.10.21.3"
username = "admin"
password = "Baritech123$%"
text_to_display = "УБА1234 орж ирлээ"

chrome_options = Options()
chrome_options.add_argument("--start-maximized")

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

try:
    driver.get(f"http://{ip}")
    time.sleep(3)

    # 👉 iframe шалгах ба шилжих
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    print(f"🧩 Iframe тоо: {len(iframes)}")
    if len(iframes) > 0:
        driver.switch_to.frame(iframes[0])
        print("➡ iframe рүү шилжлээ")

    # 🛠 Login form бөглөх
    driver.find_element(By.XPATH, '//input[@type="text"]').send_keys(username)
    driver.find_element(By.XPATH, '//input[@type="password"]').send_keys(password)
    driver.find_element(By.XPATH, '//button[contains(@class, "login")]').click()
    time.sleep(5)

    # 👉 iframe-оос буцна
    driver.switch_to.default_content()

    # LED тохиргооны хуудас
    driver.get(f"http://{ip}/#/setting/ledScreen")
    time.sleep(5)

    vehicle_tab = driver.find_element(By.XPATH, "//div[contains(text(), 'Vehicle Passing')]")
    vehicle_tab.click()
    time.sleep(2)

    all_inputs = driver.find_elements(By.CSS_SELECTOR, "input.el-input__inner")
    content_input = all_inputs[8]
    content_input.clear()
    content_input.send_keys(text_to_display)
    time.sleep(1)

    apply_btn = driver.find_element(By.XPATH, "//button/span[contains(text(), 'Apply')]")
    apply_btn.click()

    print("✅ LED текст илгээгдлээ.")
    time.sleep(3)

except Exception as e:
    print("⛔ Алдаа:", e)

finally:
    driver.quit()
