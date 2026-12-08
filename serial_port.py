
import math
import time
import serial
from serial import SerialException


class ArduinoSerial:
    def __init__(self, port="COM3", baudrate=9600, timeout=1.5):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.connection = None
        self.last_data = None
        self.connect()

    def connect(self):
        self.close()

        try:
            self.connection = serial.Serial(
                self.port,
                self.baudrate,
                timeout=self.timeout
            )
            time.sleep(2)
            self.connection.reset_input_buffer()
            print(f"Arduino подключена: {self.port}")
            return True

        except (SerialException, OSError) as error:
            self.connection = None
            print(f"Ошибка подключения к Arduino: {error}")
            return False

    def send_command(self, command):
        if self.connection and self.connection.is_open:
            try:
                self.connection.write((command + "\n").encode("utf-8"))
            except (SerialException, OSError) as error:
                print(f"Ошибка отправки команды: {error}")

    def buzzer_on(self):
        self.send_command("ON")

    def buzzer_off(self):
        self.send_command("OFF")

    def cooling_on(self):
        self.send_command("COOL_ON")

    def cooling_off(self):
        self.send_command("COOL_OFF")

    def read_data(self):
        if self.connection is None or not self.connection.is_open:
            if not self.connect():
                return None

        try:
            line = self.connection.readline().decode(
                "utf-8",
                errors="ignore"
            ).strip()

            if not line or line == "ERROR":
                return self.last_data

            values = line.split(";")

            if len(values) != 2:
                return self.last_data

            temperature = float(values[0])
            humidity = float(values[1])

            if not math.isfinite(temperature) or not math.isfinite(humidity):
                return self.last_data

            if not 0 <= temperature <= 50 or not 0 <= humidity <= 100:
                return self.last_data

            self.last_data = (temperature, humidity)
            return self.last_data

        except (ValueError, SerialException, OSError) as error:
            print(f"Ошибка чтения данных: {error}")
            self.close()
            return None

    def close(self):
        if self.connection is not None:
            try:
                if self.connection.is_open:
                    self.connection.close()
            except (SerialException, OSError):
                pass

        self.connection = None
