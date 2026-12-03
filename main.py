import sys
import sqlite3
import random
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import QApplication
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "readings.db"
UI_PATH = BASE_DIR / "design.ui"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    temperature REAL NOT NULL,
    humidity REAL NOT NULL
)
""")
connection.commit()

app = QApplication(sys.argv)

loader = QUiLoader()
ui_file = QFile(str(UI_PATH))

if not ui_file.open(QFile.ReadOnly):
    raise RuntimeError("Не удалось открыть design.ui")

window = loader.load(ui_file)
ui_file.close()

if window is None:
    raise RuntimeError("Не удалось загрузить интерфейс")

def update_data():
    temperature = round(random.uniform(20, 40), 1)
    humidity = round(random.uniform(30, 70), 1)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        "INSERT INTO readings (timestamp, temperature, humidity) VALUES (?, ?, ?)",
        (timestamp, temperature, humidity)
    )
    connection.commit()

    cursor.execute(
        "SELECT temperature, humidity FROM readings ORDER BY id DESC LIMIT 1"
    )
    row = cursor.fetchone()

    temperature, humidity = row

    window.label_temp_value.setText(f"{temperature} °C")
    window.label_hum_value.setText(f"{humidity} %")

    if temperature >= 35:
        window.label_temp_status.setText("КРИТИЧЕСКАЯ ТЕМПЕРАТУРА")
        window.label_alarm_status.setText("ТРЕВОГА")
        window.label_cooling_status.setText("ОХЛАЖДЕНИЕ ВКЛЮЧЕНО")
    elif temperature >= 28:
        window.label_temp_status.setText("ПОВЫШЕННАЯ ТЕМПЕРАТУРА")
        window.label_alarm_status.setText("ВНИМАНИЕ")
        window.label_cooling_status.setText("ОХЛАЖДЕНИЕ ВКЛЮЧЕНО")
    else:
        window.label_temp_status.setText("НОРМА")
        window.label_alarm_status.setText("НЕТ АКТИВНЫХ ТРЕВОГ")
        window.label_cooling_status.setText("ОХЛАЖДЕНИЕ ВЫКЛЮЧЕНО")

    window.label_hum_status.setText("НОРМА")
    window.log_text.append(
        f"{timestamp} | Температура: {temperature} °C | Влажность: {humidity} %"
    )

timer = QTimer()
timer.timeout.connect(update_data)
timer.start(2000)

window.show()
sys.exit(app.exec())