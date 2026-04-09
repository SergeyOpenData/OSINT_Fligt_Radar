import requests
import time
import csv
import os
import random

# --- НАЛАШТУВАННЯ ---
BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE"
CHAT_ID = "YOUR_CHAT_ID_HERE"
CSV_FILE = "osint_monitoring_log.csv"

# Стратегічні зони моніторингу
ZONES = {
    "Алтай (Бункер)": [49.0, 83.0, 53.0, 88.0],
    "Москва (Внуково/Чкаловський)": [55.0, 36.5, 56.5, 39.0],
    "Валдай (Резиденція)": [57.5, 32.5, 58.5, 34.0],
    "Фінська затока/Карелія": [59.5, 29.0, 61.5, 32.0],
    "Кавказ (Сочі)": [43.0, 38.5, 45.5, 43.5]
}

TARGETS = {
    # --- 🦅 УРЯДОВА ТРІАДА (Командні пункти та Зв'язок) ---
    '150651': '🇷🇺 RA-96021 (Борт №1 - ПУ)',
    '150652': '🇷🇺 RA-96022 (Борт №1 - Резерв ПУ)',
    '14F117': '📡 RA-64515 (Ту-214СР - Ретранслятор)',
    '14F118': '📡 RA-64516 (Ту-214СР - Ретранслятор)',

    # --- 💼 ДИПЛОМАТИЧНИЙ КОРПУС (МЗС / Лавров) ---
    '150657': '🇷🇺 RA-96023 (Іл-96-300 - Дипмісії / Лавров)',
    '14F10D': '🇷🇺 RA-64505 (Ту-214 - Спецборт МЗС)',
    '14F11D': '🇷🇺 RA-64521 (Ту-214 - Спецборт МЗС)',

    # --- 📦 КОРТЕЖ ТА ВАНТАЖ (СБП / Охорона) ---
    '1531B1': '📦 RA-78831 (Іл-76МД - Важкий супровід)',
    '1533b4': '📦 RA-76950 (Іл-76МД - Кортеж)',
    '14FC0D': '📦 RA-82013 (Ан-124 - Важкий вантаж)',

    # --- 🇮🇷 ІРАНСЬКИЙ ЕКСПРЕС (Зброя / Логістика) ---
    '732d84': '🇮🇷 EP-PUS (Pouya Air - Іл-76)',
    '73A05F': '🇮🇷 EP-PUS (Pouya Air - Alt Hex)',
    '732d88': '🇮🇷 EP-PUQ (Pouya Air - Іл-76)',
    '732fac': '🇮🇷 EP-MND (Mahan Air - B747)',
    '73A063': '🇮🇷 EP-MEE (Mahan Air - B747 Санкційний)',
    '738046': '🇮🇷 EP-SHL (Pouya Air - Ан-74)',

    # --- 🧪 ТЕСТУВАННЯ ТА ГІГІЄНА ---
    '151e55': '✈️ ТЕСТ: Победа'
}


def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, data=payload, timeout=10)
    except:
        pass


def log_data(row):
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(
                ['Time', 'Zone', 'Status', 'Callsign', 'ICAO', 'Description', 'Alt_m', 'Vel_kmh', 'Lat', 'Lon'])
        writer.writerow(row)


def run_radar():
    print("🚀 Altai Sky Radar v5.2 (Combat Edition) активовано...")
    print(f"📡 Моніторинг {len(ZONES)} стратегічних зон та {len(TARGETS)} пріоритетних цілей.")

    while True:
        current_time = time.ctime()
        print(f"\n--- 🛰️ Цикл сканування: {current_time} ---")

        for zone_name, coords in ZONES.items():
            params = {"lamin": coords[0], "lomin": coords[1], "lamax": coords[2], "lomax": coords[3]}
            try:
                r = requests.get("https://opensky-network.org/api/states/all", params=params, timeout=20)
                if r.status_code == 200:
                    data = r.json()
                    if data and 'states' in data and data['states']:
                        print(f"✅ {zone_name}: {len(data['states'])} об'єктів.")
                        for f in data['states']:
                            icao = f[0].lower()  # Приводимо до нижнього регістру для звірки зі словником
                            callsign = f[1].strip() if f[1] else "N/A"
                            lon, lat = f[5], f[6]
                            alt = int(f[7]) if f[7] else 0
                            vel = int(f[9] * 3.6) if f[9] else 0

                            status = "Цивільний"
                            desc = "Звичайний борт"

                            # Перевірка на входження в список цілей
                            if icao in TARGETS:
                                status = "🚨 ЦІЛЬ"
                                desc = TARGETS[icao]
                                alert_msg = (f"‼️ *ВИЯВЛЕНО ЦІЛЬ!*\n\n"
                                             f"*Об'єкт:* {desc}\n"
                                             f"*Зона:* {zone_name}\n"
                                             f"*Позивний:* {callsign}\n"
                                             f"*ICAO:* `{icao}`\n"
                                             f"*Висота:* {alt}м\n"
                                             f"*Швидкість:* {vel}км/г")
                                print(f"    ‼️ ТРИВОГА: {desc} ({callsign})")
                                send_telegram_alert(alert_msg)

                            # Логування (тепер desc містить назву цілі, якщо вона знайдена)
                            log_data([current_time, zone_name, status, callsign, icao, desc, alt, vel, lat, lon])

                            # Виведення в термінал
                            if status == "🚨 ЦІЛЬ":
                                pass  # Вже вивели вище через "ТРИВОГА"
                            elif alt > 0:
                                print(f"    ✈️ {callsign} ({icao}) | {alt}м | {vel}км/г | {lat}, {lon}")
                    else:
                        print(f"ℹ️ {zone_name}: Небо чисте.")

                # Невелика пауза між запитами до зон, щоб API не банило
                time.sleep(2)

            except Exception as e:
                print(f"❌ Помилка у зоні {zone_name}: {e}")

        wait_time = 300 + random.randint(10, 30)
        print(f"\n💤 Наступне сканування через {wait_time // 60} хв...")
        time.sleep(wait_time)


if __name__ == "__main__":
    run_radar()