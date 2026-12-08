import sys
import sqlite3
from datetime import datetime

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, QFile
from PySide6.QtUiTools import QUiLoader

from serial_port import ArduinoSerial


app = QApplication(sys.argv)

loader = QUiLoader()
ui_file = QFile("design.ui")

if not ui_file.open(QFile.ReadOnly):
    print("Не удалось открыть design.ui")
    sys.exit(1)

window = loader.load(ui_file)
ui_file.close()

if window is None:
    print("Ошибка загрузки design.ui")
    sys.exit(1)


arduino = ArduinoSerial(port="COM3", baudrate=9600)

connection = sqlite3.connect("readings.db")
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


alarm_connection = sqlite3.connect("alarms.db")
alarm_cursor = alarm_connection.cursor()

alarm_cursor.execute("""
CREATE TABLE IF NOT EXISTS alarms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    message TEXT NOT NULL,
    temperature REAL,
    humidity REAL
)
""")
alarm_connection.commit()


last_alarm = None
manual_cooling = False


def set_status_state(widget, state):
    widget.setProperty("state", state)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def add_log(message):
    timestamp = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    window.log_text.append(f"{timestamp} — {message}")


def load_logs():
    alarm_cursor.execute(
        "SELECT timestamp, message FROM alarms ORDER BY id"
    )

    for timestamp, message in alarm_cursor.fetchall():
        try:
            formatted_time = datetime.strptime(
                timestamp, "%Y-%m-%d %H:%M:%S"
            ).strftime("%d.%m.%Y %H:%M:%S")
        except ValueError:
            formatted_time = timestamp

        window.log_text.append(f"{formatted_time} — {message}")


def save_reading(temperature, humidity):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        """
        INSERT INTO readings (timestamp, temperature, humidity)
        VALUES (?, ?, ?)
        """,
        (timestamp, temperature, humidity)
    )

    connection.commit()


def save_alarm(message, temperature, humidity):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    alarm_cursor.execute(
        """
        INSERT INTO alarms (timestamp, message, temperature, humidity)
        VALUES (?, ?, ?, ?)
        """,
        (timestamp, message, temperature, humidity)
    )

    alarm_connection.commit()

    add_log(message)


def show_alarm(message):
    arduino.buzzer_on()

    try:
        QMessageBox.warning(
            window,
            "Предупреждение",
            message
        )
    finally:
        arduino.buzzer_off()


def update_data():
    global last_alarm

    sensor_data = arduino.read_data()

    if sensor_data is None:
        window.label_temp_value.setText("Нет данных")
        window.label_hum_value.setText("Нет данных")

        window.label_temp_status.setText("Нет подключения")
        window.label_hum_status.setText("Нет подключения")

        return

    temperature, humidity = sensor_data

    window.label_temp_value.setText(f"{temperature:.1f} °C")
    window.label_hum_value.setText(f"{humidity:.1f} %")

    save_reading(temperature, humidity)

    alarm_message = None

    if temperature >= 35:
        alarm_message = "Критическая температура"

    elif temperature >= 28:
        alarm_message = "Внимание: высокая температура"

    elif humidity < 20:
        alarm_message = "Внимание: низкая влажность"

    elif humidity > 80:
        alarm_message = "Внимание: высокая влажность"

    if temperature >= 35:
        window.label_temp_status.setText(
            "Критическая температура"
        )
        set_status_state(
            window.label_temp_status,
            "critical"
        )

    elif temperature >= 28:
        window.label_temp_status.setText(
            "Повышенная температура"
        )
        set_status_state(
            window.label_temp_status,
            "warning"
        )

    else:
        window.label_temp_status.setText("Норма")
        set_status_state(
            window.label_temp_status,
            "normal"
        )

    if humidity < 20:
        window.label_hum_status.setText("Низкая влажность")
        set_status_state(
            window.label_hum_status,
            "critical"
        )

    elif humidity > 80:
        window.label_hum_status.setText("Высокая влажность")
        set_status_state(
            window.label_hum_status,
            "critical"
        )

    else:
        window.label_hum_status.setText("Норма")
        set_status_state(
            window.label_hum_status,
            "normal"
        )

    if alarm_message:
        window.label_alarm_status.setText(alarm_message)

        set_status_state(
            window.label_alarm_status,
            "critical"
        )

        if last_alarm != alarm_message:
            save_alarm(
                alarm_message,
                temperature,
                humidity
            )

            last_alarm = alarm_message

            show_alarm(alarm_message)

    else:
        window.label_alarm_status.setText(
            "Нет предупреждений"
        )

        set_status_state(
            window.label_alarm_status,
            "normal"
        )

        if last_alarm is not None:
            add_log("Показатели вернулись в норму")

        last_alarm = None

    if manual_cooling:
        arduino.cooling_on()

        window.label_cooling_status.setText(
            "Ручное охлаждение включено"
        )

        set_status_state(
            window.label_cooling_status,
            "on"
        )

    elif temperature >= 28:
        arduino.cooling_on()

        window.label_cooling_status.setText(
            "Автоматическое охлаждение включено"
        )

        set_status_state(
            window.label_cooling_status,
            "on"
        )

    else:
        arduino.cooling_off()

        window.label_cooling_status.setText(
            "Охлаждение выключено"
        )

        set_status_state(
            window.label_cooling_status,
            "off"
        )


def toggle_cooling():
    global manual_cooling

    manual_cooling = not manual_cooling

    if manual_cooling:
        arduino.cooling_on()

        window.cooling_button.setText(
            "Выключить охлаждение"
        )

        add_log("Ручное охлаждение включено")

    else:
        window.cooling_button.setText(
            "Включить охлаждение"
        )

        add_log("Ручное охлаждение выключено")

    update_data()


window.cooling_button.setText("Включить охлаждение")
window.cooling_button.clicked.connect(toggle_cooling)


load_logs()


timer = QTimer()
timer.timeout.connect(update_data)
timer.start(2000)


def close_connections():
    arduino.buzzer_off()
    arduino.cooling_off()
    arduino.close()

    connection.close()
    alarm_connection.close()


app.aboutToQuit.connect(close_connections)


window.show()

sys.exit(app.exec())