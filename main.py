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
WARNING_UI_PATH = BASE_DIR / "warning.ui"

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
if not ui_file.open(QFile.ReadOnly):
    print("Не удалось открыть design.ui")
    sys.exit(1)

window = loader.load(ui_file)
ui_file.close()

if window is None:
    print("Не удалось загрузить design.ui")
    sys.exit(1)

warning_file = QFile(str(WARNING_UI_PATH))
if not warning_file.open(QFile.ReadOnly):
    print("Не удалось открыть warning.ui")
    sys.exit(1)

warning_window = loader.load(warning_file, window)
warning_file.close()

if warning_window is None:
    print("Не удалось загрузить warning.ui")
    sys.exit(1)

warning_window.accept_button.clicked.connect(warning_window.accept)

last_alarm = ""
manual_cooling = False


def set_status_state(widget, state):
    widget.setProperty("state", state)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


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
            f"Влажность: {row[3]} %\\n"
        )

    window.log_text.setPlainText(text)


def show_alarm_warning(message):
    warning_window.warning_label.setText(message)
    warning_window.setWindowTitle("Предупреждение")
    warning_window.exec()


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
        alarms.append("Внимание: критическая температура")
        window.label_temp_status.setText("Критический уровень")
        set_status_state(window.label_temp_status, "critical")
    elif temperature >= 28:
        alarms.append("Внимание: высокая температура")
        window.label_temp_status.setText("Температура повышена")
        set_status_state(window.label_temp_status, "warning")
    else:
        window.label_temp_status.setText("Норма")
        set_status_state(window.label_temp_status, "normal")

    if humidity < 20:
        alarms.append("Внимание: низкая влажность")
        window.label_hum_status.setText("Влажность низкая")
        set_status_state(window.label_hum_status, "critical")
    elif humidity > 80:
        alarms.append("Внимание: высокая влажность")
        window.label_hum_status.setText("Влажность высокая")
        set_status_state(window.label_hum_status, "critical")
    else:
        window.label_hum_status.setText("Норма")
        set_status_state(window.label_hum_status, "normal")

    alarm_message = "; ".join(alarms)

    if alarm_message:
        window.label_alarm_status.setText(alarm_message)
        set_status_state(window.label_alarm_status, "critical")

        if alarm_message != last_alarm:
            alarms_cursor.execute("""
            INSERT INTO alarms (timestamp, message, temperature, humidity)
            VALUES (?, ?, ?, ?)
            """, (timestamp, alarm_message, temperature, humidity))

            alarms_connection.commit()
            load_alarm_history()

            last_alarm = alarm_message
            show_alarm_warning(alarm_message)
    else:
        window.label_alarm_status.setText("Тревог нет")
        set_status_state(window.label_alarm_status, "normal")
        last_alarm = ""

    mode = window.mode_combo.currentText().upper()

    if "АВТО" in mode or "AUTO" in mode:
        cooling = temperature >= 28
    else:
        cooling = manual_cooling

    if cooling:
        window.label_cooling_status.setText("Охлаждение включено")
        set_status_state(window.label_cooling_status, "on")
        window.cooling_button.setText("Выключить охлаждение")
    else:
        window.label_cooling_status.setText("Охлаждение выключено")
        set_status_state(window.label_cooling_status, "off")
        window.cooling_button.setText("Включить охлаждение")


def toggle_cooling():
    global manual_cooling

    manual_cooling = not manual_cooling
    update_data()


window.cooling_button.clicked.connect(toggle_cooling)
window.mode_combo.currentIndexChanged.connect(update_data)

load_alarm_history()

timer = QTimer()
timer.timeout.connect(update_data)
timer.start(2000)

window.show()
update_data()

sys.exit(app.exec())
