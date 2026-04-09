import folium
from folium.plugins import HeatMap, MarkerCluster
import pandas as pd
import os

# Списки ICAO кодів для функціональної класифікації
# (повинні співпадати зі словником TARGETS у Sky Radar V5.5.py)
TARGET_LISTS = {
    'diplomats': ['150657', '14F10D', '14F11D'],  # Лавров, МЗС
    'heavies_and_triad': [
        '150651', '150652', '14F117', '14F118',  # Тріада/Зв'язок
        '1531B1', '1533b4', '14FC0D',  # Кортеж/Ан-124
        '732d84', '73A05F', '732d88',  # Іл-76 Pouya
        '732fac', '73A063', '738046'  # Mahan B747, Ан-74
    ],
    'tests': ['151e55']  # Победа тест
}


def get_functional_marker_details(row):
    """Визначає іконку та колір на основі ICAO-коду та статусу"""

    # Конвертуємо ICAO в рядок та нижній регістр для надійного порівняння
    icao_hex = row['ICAO'].lower() if isinstance(row['ICAO'], str) else str(row['ICAO']).lower()

    # Default (Civilian)
    icon_color, icon_type = 'blue', 'plane'

    if row['Status'] == '🚨 ЦІЛЬ':
        # 1. Перевірка на Дипломата
        if icao_hex in [code.lower() for code in TARGET_LISTS['diplomats']]:
            icon_color = 'orange'
            icon_type = 'briefcase'  # Жовтий/Помаранчевий портфель (Дипломатія)

        # 2. Перевірка на Важкий вантаж / Тріаду
        elif icao_hex in [code.lower() for code in TARGET_LISTS['heavies_and_triad']]:
            icon_color = 'red'
            icon_type = 'rocket'  # Червона ракета (Пріоритет/Вантаж/ПУ)

        # 3. Перевірка на Тест
        elif icao_hex in [code.lower() for code in TARGET_LISTS['tests']]:
            icon_color = 'purple'
            icon_type = 'vial'  # Фіолетова колба (Тестування)

    return icon_color, icon_type


def generate_functional_osint_map(csv_file):
    print("🗺️ Генерація ФУНКЦІОНАЛЬНОЇ OSINT-карти (Теплова + Портфелі/Ракети)...")

    if not os.path.exists(csv_file):
        print(f"❌ Файл {csv_file} не знайдено.")
        return

    try:
        # Читаємо лог
        df = pd.read_csv(csv_file)
        # Очищаємо від рядків з порожніми координатами
        df = df.dropna(subset=['Lat', 'Lon'])
    except Exception as e:
        print(f"❌ Помилка у структурі CSV: {e}")
        return

    if df.empty:
        print("📭 Лог порожній. Немає даних для мапування.")
        return

    # Створюємо базову карту
    m = folium.Map(location=[df['Lat'].mean(), df['Lon'].mean()], zoom_start=6, tiles='CartoDB dark_matter')

    # ==========================================================
    # --- ШАР 1: ТЕПЛОВА КАРТА (Густота аномалій) ---
    # Цей шар накладе назви міст, доріг та аеропортів поверх темної карти
    folium.TileLayer(
        tiles='https://{s}.basemaps.cartocdn.com/dark_only_labels/{z}/{x}/{y}{r}.png',
        attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        name='📌 Назви об\'єктів',
        control=True,
        overlay=True
    ).add_to(m)


    heat_data = [[row['Lat'], row['Lon']] for index, row in df.iterrows()]
    heat_layer = folium.FeatureGroup(name="🔥 Теплова карта аномалій", show=True)
    HeatMap(heat_data, radius=15, blur=10, min_opacity=0.3).add_to(heat_layer)
    heat_layer.add_to(m)

    # ==========================================================
    # --- ШАР 2: ІНТЕРАКТИВНІ МАРКЕРИ (Функціональна класифікація) ---
    # ==========================================================
    marker_layer = folium.FeatureGroup(name="✈️ Функціональні цілі", show=True)
    # Cluster для зручності
    marker_cluster = MarkerCluster(name="✈️ Групування літаків").add_to(marker_layer)

    for index, row in df.iterrows():
        # Визначаємо візуальні деталі (Функцію)
        icon_color, icon_type = get_functional_marker_details(row)

        # HTML-popup з повною розшифровкою (використовуємо колір функції для заголовка)
        popup_html = f"""
        <div style="font-family: Arial; width: 230px;">
            <h4 style="margin-bottom:5px; color:{icon_color if icon_color != 'blue' else 'cornflowerblue'};">{row['Status']}</h4>
            <b>Тип/Опис:</b> {row['Description']}<br>
            <b>Позивний:</b> {row['Callsign']}<br>
            <b>ICAO:</b> {row['ICAO']}<br>
            <hr style="margin:5px 0;">
            <b>Координати:</b> {row['Lat']:.4f}, {row['Lon']:.4f}<br>
            <b>Час (UTC):</b> {row['Time']}
        </div>
        """

        # Додаємо маркер-іконку у кластер
        folium.Marker(
            location=[row['Lat'], row['Lon']],
            popup=folium.Popup(popup_html, max_width=250),
            icon=folium.Icon(color=icon_color, icon=icon_type, prefix='fa')  # FontAwesome
        ).add_to(marker_cluster)

    marker_layer.add_to(m)

    # Додаємо перемикач шарів
    folium.LayerControl(collapsed=False).add_to(m)

    # Зберігаємо карту (змінимо назву для розрізнення)
    output_name = "osint_functional_map.html"
    m.save(output_name)
    print(f"✅ Ультимативна OSINT-карта '{output_name}' готова! Відкрий її в браузері.")


if __name__ == "__main__":
    generate_functional_osint_map("osint_monitoring_log.csv")