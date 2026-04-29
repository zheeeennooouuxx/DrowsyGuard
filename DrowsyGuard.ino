#include <Wire.h>
#include <LiquidCrystal_I2C.h>

LiquidCrystal_I2C lcd(0x27, 16, 2);

// Pin
int led = 7;
int buzzer = 6;

// Status
bool drowsy = false;
bool lastState = false;

// 🔊 kontrol alarm NON-BLOCKING
unsigned long lastBuzzTime = 0;
bool buzzState = false;

void alarmSound() {
  unsigned long now = millis();

  // kedip cepat (lebih agresif & tidak delay)
  if (now - lastBuzzTime >= 100) {
    buzzState = !buzzState;
    digitalWrite(buzzer, buzzState);
    lastBuzzTime = now;
  }
}

void setup() {
  pinMode(led, OUTPUT);
  pinMode(buzzer, OUTPUT);

  Serial.begin(9600);

  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("DrowsyGuard");
  lcd.setCursor(0, 1);
  lcd.print("Connecting...");
  delay(2000);
  lcd.clear();

  lcd.setCursor(0, 0);
  lcd.print("STATUS:");
  lcd.setCursor(0, 1);
  lcd.print("AMAN");
}

void loop() {

  // 🔌 Baca data dari Python
  if (Serial.available()) {
    char data = Serial.read();

    if (data == '1') {
      drowsy = true;
    } else if (data == '0') {
      drowsy = false;
    }
  }

  // 💡 LED
  digitalWrite(led, drowsy);

  // 🔊 Buzzer
  if (drowsy) {
    alarmSound();
  } else {
    digitalWrite(buzzer, LOW);
  }

  // 🖥️ LCD update
  if (drowsy != lastState) {
    lcd.clear();

    lcd.setCursor(0, 0);
    lcd.print("STATUS:");

    lcd.setCursor(0, 1);
    if (drowsy) {
      lcd.print("NGANTUK!");
      Serial.println("NGANTUK!");
    } else {
      lcd.print("AMAN");
      Serial.println("AMAN");
    }

    lastState = drowsy;
  }

  delay(20);
}