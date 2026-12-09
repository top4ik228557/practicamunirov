#include <DHT.h>

#define DHTPIN 2
#define DHTTYPE DHT11

#define BUZZER_PIN 8
#define ALARM_LED 7
#define COOLING_LED 6

DHT dht(DHTPIN, DHTTYPE);

bool alarmActive = false;
bool coolingActive = false;

void setup() {
    Serial.begin(9600);

    pinMode(BUZZER_PIN, OUTPUT);
    pinMode(ALARM_LED, OUTPUT);
    pinMode(COOLING_LED, OUTPUT);

    noTone(BUZZER_PIN);
    digitalWrite(ALARM_LED, LOW);
    digitalWrite(COOLING_LED, LOW);

    dht.begin();
}

void loop() {
    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();

    if (isnan(temperature) || isnan(humidity)) {
        Serial.println("ERROR");
    } else {
        Serial.print(temperature, 1);
        Serial.print(";");
        Serial.println(humidity, 1);
    }

    while (Serial.available() > 0) {
        String command = Serial.readStringUntil('\n');
        command.trim();

        if (command == "ON") {
            alarmActive = true;
        }
        else if (command == "OFF") {
            alarmActive = false;
        }
        else if (command == "COOL_ON") {
            coolingActive = true;
        }
        else if (command == "COOL_OFF") {
            coolingActive = false;
        }
    }

    if (alarmActive) {
        tone(BUZZER_PIN, 1000);
        digitalWrite(ALARM_LED, HIGH);
    } else {
        noTone(BUZZER_PIN);
        digitalWrite(ALARM_LED, LOW);
    }

    if (coolingActive) {
        digitalWrite(COOLING_LED, HIGH);
    } else {
        digitalWrite(COOLING_LED, LOW);
    }

    delay(2000);
}
