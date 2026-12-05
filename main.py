
import sys
import sqlite3
import random
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import QApplication
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer


BASE_DIR = Path(__file__).resolve().parent
UI_PATH = BASE_DIR / "design.ui"

readings_connection = sqlite3.connect(BASE_DIR / "readings.db")
readings_cursor = readings_connection.cursor()

alarms_connection = sqlite3.connect(BASE_DIR / "alarms.db")
alarms_cursor = alarms_connection.cursor()

readings_cursor.execute("""
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    temperature REAL NOT NULL,
    humidity REAL NOT NULL
)
""")

alarms_cursor.execute("""
CREATE TABLE IF NOT EXISTS alarms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    message TEXT NOT NULL,
    temperature REAL,
    humidity REAL
)
""")

readings_connection.commit()
alarms_connection.commit()

app = QApplication(sys.argv)

loader = QUiLoader()
ui_file = QFile(str(UI_PATH))
ui_file.open(QFile.ReadOnly)
window = loader.load(ui_file)
ui_file.close()

last_alarm = ""
manual_cooling = False


def set_status_color(label, color):
    label.setStyleSheet(
        f"color: {color}; font-weight: bold;"
    )


def load_alarm_history():
    alarms_cursor.execute("""
    SELECT timestamp, message, temperature, humidity
    FROM alarms
    ORDER BY id DESC
    """)

    rows = alarms_cursor.fetchall()
    text = ""

    for row in rows:
        text += (
            f"{row[0]} | {row[1]} | "
            f"Температура: {row[2]} °C | "
            f"Влажность: {row[3]} %\n"
        )

    window.log_text.setPlainText(text)


def update_data():
    global last_alarm

    temperature = round(random.uniform(20, 40), 1)
    humidity = round(random.uniform(30, 90), 1)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    readings_cursor.execute("""
    INSERT INTO readings (timestamp, temperature, humidity)
    VALUES (?, ?, ?)
    """, (timestamp, temperature, humidity))

    readings_connection.commit()

    window.label_temp_value.setText(f"{temperature} °C")
    window.label_hum_value.setText(f"{humidity} %")

    alarms = []

    if temperature >= 35:
        alarms.append("Критическая температура")
        window.label_temp_status.setText("Критический уровень")
        set_status_color(window.label_temp_status, "red")
    elif temperature >= 28:
        alarms.append("Повышенная температура")
        window.label_temp_status.setText("Температура повышена")
        set_status_color(window.label_temp_status, "orange")
    else:
        window.label_temp_status.setText("Норма")
        set_status_color(window.label_temp_status, "green")

    if humidity < 20:
        alarms.append("Низкая влажность")
        window.label_hum_status.setText("Влажность низкая")
        set_status_color(window.label_hum_status, "red")
    elif humidity > 80:
        alarms.append("Высокая влажность")
        window.label_hum_status.setText("Влажность высокая")
        set_status_color(window.label_hum_status, "red")
    else:
        window.label_hum_status.setText("Норма")
        set_status_color(window.label_hum_status, "green")

    alarm_message = "; ".join(alarms)

    if alarm_message:
        window.label_alarm_status.setText(alarm_message)
        set_status_color(window.label_alarm_status, "red")

        if alarm_message != last_alarm:
            alarms_cursor.execute("""
            INSERT INTO alarms (timestamp, message, temperature, humidity)
            VALUES (?, ?, ?, ?)
            """, (timestamp, alarm_message, temperature, humidity))

            alarms_connection.commit()
            load_alarm_history()

        last_alarm = alarm_message
    else:
        window.label_alarm_status.setText("Тревог нет")
        set_status_color(window.label_alarm_status, "green")
        last_alarm = ""

    if "АВТО" in window.mode_combo.currentText().upper() or "AUTO" in window.mode_combo.currentText().upper():
        cooling = temperature >= 28
    else:
        cooling = manual_cooling

    if cooling:
        window.label_cooling_status.setText("Охлаждение включено")
        set_status_color(window.label_cooling_status, "green")
        window.cooling_button.setText("Выключить охлаждение")
    else:
        window.label_cooling_status.setText("Охлаждение выключено")
        set_status_color(window.label_cooling_status, "gray")
        window.cooling_button.setText("Включить охлаждение")

    if temperature >= 35:
        window.label_led_status.setText("Красный индикатор")
        set_status_color(window.label_led_status, "red")
    elif temperature >= 28:
        window.label_led_status.setText("Жёлтый индикатор")
        set_status_color(window.label_led_status, "orange")
    else:
        window.label_led_status.setText("Зелёный индикатор")
        set_status_color(window.label_led_status, "green")


def toggle_cooling():
    global manual_cooling

    manual_cooling = not manual_cooling
    update_data()


def acknowledge_alarm():
    window.label_alarm_status.setText("Тревога подтверждена")
    set_status_color(window.label_alarm_status, "orange")


window.cooling_button.clicked.connect(toggle_cooling)
window.ack_button.clicked.connect(acknowledge_alarm)
window.mode_combo.currentIndexChanged.connect(update_data)

load_alarm_history()

timer = QTimer()
timer.timeout.connect(update_data)
timer.start(2000)

update_data()

window.show()

sys.exit(app.exec())
